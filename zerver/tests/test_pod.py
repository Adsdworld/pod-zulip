from zerver.lib.pod_access import apply_pod_access
from zerver.lib.test_classes import ZulipTestCase
from zerver.models import Realm, UserProfile
from zerver.models.realms import get_realm


class PodOrganizationTest(ZulipTestCase):
    def create(
        self, subdomain: str, secret: str = "s3cret", owner: str = "owner@example.net"
    ) -> int:
        with self.settings(POD_PROVISION_SECRET="s3cret"):
            result = self.client_post(
                "/api/pod/organizations",
                {
                    "subdomain": subdomain,
                    "name": "Acme",
                    "owner_email": owner,
                    "owner_name": "Owner",
                },
                HTTP_AUTHORIZATION=f"Bearer {secret}",
            )
        return result.status_code

    def test_create_organization_once(self) -> None:
        self.assertEqual(self.create("acme"), 200)
        self.assertEqual(self.create("acme"), 200)
        self.assertEqual(self.create("team"), 200)
        self.assertEqual(self.create("sd"), 200)
        realm = Realm.objects.get(string_id="acme")
        self.assertEqual(
            UserProfile.objects.get(realm=realm, delivery_email="owner@example.net").role,
            UserProfile.ROLE_REALM_OWNER,
        )

    def test_refusals(self) -> None:
        self.assertEqual(self.create("zulip"), 400)
        self.assertEqual(self.create("acme", "wrong"), 403)
        self.assertEqual(self.create("zulipinternal"), 400)
        self.assertEqual(self.create("a_b"), 400)
        self.assertFalse(Realm.objects.filter(string_id="acme").exists())

    def test_users_follow_the_stack(self) -> None:
        hamlet = self.example_user("hamlet")
        for active in [False, True]:
            with self.settings(POD_PROVISION_SECRET="s3cret"):
                result = self.client_post(
                    "/api/pod/users",
                    {"email": hamlet.delivery_email, "active": "true" if active else "false"},
                    HTTP_AUTHORIZATION="Bearer s3cret",
                )
            self.assert_json_success(result)
            hamlet.refresh_from_db()
            self.assertEqual(hamlet.is_active, active)

    def test_members_of_the_group_are_admitted(self) -> None:
        realm = get_realm("zulip")
        response = {"zulip_organizations": [{"url": realm.url, "role": "owner"}]}
        with self.settings(POD_PROVISION_SECRET="s3cret"):
            user = apply_pod_access(realm, None, "new@example.net", "New", response)
            assert user is not None
            self.assertEqual(user.role, UserProfile.ROLE_REALM_OWNER)
            self.assertIsNone(apply_pod_access(realm, None, "other@example.net", "Other", {}))
