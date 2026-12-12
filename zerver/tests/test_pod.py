from zerver.lib.test_classes import ZulipTestCase
from zerver.models import Realm, UserProfile


class PodOrganizationTest(ZulipTestCase):
    def create(self, subdomain: str, secret: str = "s3cret") -> int:
        with self.settings(POD_PROVISION_SECRET="s3cret"):
            result = self.client_post(
                "/api/pod/organizations",
                {
                    "subdomain": subdomain,
                    "name": "Acme",
                    "owner_email": "owner@example.net",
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
        self.assertEqual(self.create("acme", "wrong"), 403)
        self.assertEqual(self.create("zulipinternal"), 400)
        self.assertEqual(self.create("a_b"), 400)
        self.assertFalse(Realm.objects.filter(string_id="acme").exists())
