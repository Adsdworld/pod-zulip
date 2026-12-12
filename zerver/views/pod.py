from django.conf import settings
from django.core.exceptions import ValidationError
from django.http import HttpRequest, HttpResponse
from django.utils.crypto import constant_time_compare
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from zerver.actions.create_realm import do_create_realm
from zerver.actions.create_user import do_create_user
from zerver.forms import check_subdomain_available
from zerver.lib.exceptions import AccessDeniedError, JsonableError
from zerver.lib.response import json_success
from zerver.lib.typed_endpoint import typed_endpoint
from zerver.models import Realm, UserProfile


@csrf_exempt
@require_POST
@typed_endpoint
def create_pod_organization(
    request: HttpRequest, *, subdomain: str, name: str, owner_email: str, owner_name: str
) -> HttpResponse:
    secret = settings.POD_PROVISION_SECRET
    if not secret or not constant_time_compare(
        request.headers.get("Authorization", ""), f"Bearer {secret}"
    ):
        raise AccessDeniedError
    if subdomain in [Realm.SUBDOMAIN_FOR_ROOT_DOMAIN, settings.SYSTEM_BOT_REALM]:
        raise JsonableError("Subdomain reserved.")

    realm = Realm.objects.filter(string_id=subdomain).first()
    if realm is None:
        try:
            check_subdomain_available(subdomain, allow_reserved_subdomain=True)
        except ValidationError as error:
            raise JsonableError(error.message)
        realm = do_create_realm(string_id=subdomain, name=name)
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

    return json_success(request, data={"url": realm.url})
