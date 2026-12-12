from typing import Any

from django.conf import settings

from zerver.actions.create_user import do_create_user
from zerver.actions.users import do_change_user_role
from zerver.models import Realm, UserProfile


def pod_role(realm: Realm, response: dict[str, Any]) -> int | None:
    if not settings.POD_PROVISION_SECRET:
        return None
    for organization in response.get("zulip_organizations") or []:
        if organization.get("url") == realm.url:
            if organization.get("role") == "owner":
                return UserProfile.ROLE_REALM_OWNER
            return UserProfile.ROLE_MEMBER
    return None


def apply_pod_access(
    realm: Realm,
    user_profile: UserProfile | None,
    email: str,
    full_name: str,
    response: dict[str, Any],
) -> UserProfile | None:
    role = pod_role(realm, response)
    if role is None:
        return user_profile

    if user_profile is None:
        return do_create_user(
            email,
            None,
            realm,
            full_name or email.split("@")[0],
            role=role,
            tos_version=UserProfile.TOS_VERSION_BEFORE_FIRST_LOGIN,
            acting_user=None,
        )

    is_owner = user_profile.role == UserProfile.ROLE_REALM_OWNER
    if is_owner != (role == UserProfile.ROLE_REALM_OWNER):
        do_change_user_role(user_profile, role, acting_user=None, notify=True)
    return user_profile
