import re

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.utils.crypto import constant_time_compare
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from pydantic import Json

from zerver.actions.create_realm import do_create_realm
from zerver.actions.create_user import do_create_user, do_reactivate_user
from zerver.actions.users import do_deactivate_user
from zerver.lib.exceptions import AccessDeniedError, JsonableError
from zerver.lib.response import json_success
from zerver.lib.typed_endpoint import typed_endpoint
from zerver.models import Realm, RealmAuditLog, UserProfile
from zerver.models.realm_audit_logs import AuditLogEventType


def check_pod_secret(request: HttpRequest) -> None:
    secret = settings.POD_PROVISION_SECRET
    if not secret or not constant_time_compare(
        request.headers.get("Authorization", ""), f"Bearer {secret}"
    ):
        raise AccessDeniedError


def deactivated_by_pod(user_profile: UserProfile) -> bool:
    last = (
        RealmAuditLog.objects.filter(
            modified_user=user_profile, event_type=AuditLogEventType.USER_DEACTIVATED
        )
        .order_by("-id")
        .first()
    )
    return last is not None and last.acting_user_id is None


@csrf_exempt
@require_POST
@typed_endpoint
def create_pod_organization(
    request: HttpRequest, *, subdomain: str, name: str, owner_email: str, owner_name: str
) -> HttpResponse:
    check_pod_secret(request)
    if subdomain in [Realm.SUBDOMAIN_FOR_ROOT_DOMAIN, settings.SYSTEM_BOT_REALM]:
        raise JsonableError("Subdomain reserved.")

    realm = Realm.objects.filter(string_id=subdomain).first()
    if realm is None:
        if not re.fullmatch(r"[a-z0-9]([a-z0-9-]{0,38}[a-z0-9])?", subdomain):
            raise JsonableError("Invalid subdomain.")
        realm = do_create_realm(string_id=subdomain, name=name)

    humans = UserProfile.objects.filter(realm=realm, is_bot=False)
    if not humans.exists():
        do_create_user(
            owner_email,
            None,
            realm,
            owner_name,
            role=UserProfile.ROLE_REALM_OWNER,
            realm_creation=True,
            tos_version=UserProfile.TOS_VERSION_BEFORE_FIRST_LOGIN,
            acting_user=None,
        )
    elif not humans.filter(
        delivery_email__iexact=owner_email, role=UserProfile.ROLE_REALM_OWNER, is_active=True
    ).exists():
        raise JsonableError("Subdomain is already in use.")

    return json_success(request, data={"url": realm.url})


@csrf_exempt
@require_POST
@typed_endpoint
def set_pod_user_state(request: HttpRequest, *, email: str, active: Json[bool]) -> HttpResponse:
    check_pod_secret(request)
    users = UserProfile.objects.filter(
        delivery_email__iexact=email, is_bot=False, is_active=not active
    ).exclude(realm__string_id=settings.SYSTEM_BOT_REALM)

    changed = 0
    for user_profile in users:
        if not active:
            do_deactivate_user(user_profile, acting_user=None)
        elif deactivated_by_pod(user_profile):
            do_reactivate_user(user_profile, acting_user=None)
        else:
            continue
        changed += 1
    return json_success(request, data={"changed": changed})
