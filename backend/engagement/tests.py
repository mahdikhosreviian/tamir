from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from customers.models import Customer

from .models import Campaign, LoyaltyAccount, LoyaltyLevel, LoyaltyTransaction, Segment

User = get_user_model()


class EngagementApiTest(APITestCase):
    def setUp(self):
        u = User.objects.create_user("owner", password="x", user_type="owner")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        LoyaltyLevel.objects.create(name="Bronze", threshold=0, order=1)
        LoyaltyLevel.objects.create(name="Gold", threshold=100, order=2)
        self.ali = Customer.objects.create(name="علی", mobile="09120000001")
        self.sara = Customer.objects.create(name="سارا", mobile="09120000002")

    def test_earn_and_redeem(self):
        acc, _ = LoyaltyAccount.objects.get_or_create(customer=self.ali)
        self.client.post("/api/v1/engage/transactions/", {"account": acc.id, "delta": 50, "reason": "مراجعه"}, format="json")
        res = self.client.get(f"/api/v1/engage/accounts/{acc.id}/")
        self.assertEqual(res.data["points"], 50)
        self.assertEqual(res.data["level"], "Bronze")
        bad = self.client.post(
            "/api/v1/engage/transactions/", {"account": acc.id, "delta": -60, "reason": "x"}, format="json"
        )
        self.assertEqual(bad.status_code, 400)

    def test_referral_antibuse_and_qualify(self):
        self_ref = self.client.post(
            "/api/v1/engage/events/", {"referrer": self.ali.id, "referred": self.ali.id}, format="json"
        )
        self.assertEqual(self_ref.status_code, 400)
        ok = self.client.post(
            "/api/v1/engage/events/", {"referrer": self.ali.id, "referred": self.sara.id}, format="json"
        )
        self.assertEqual(ok.status_code, 201)
        dup = self.client.post(
            "/api/v1/engage/events/", {"referrer": self.ali.id, "referred": self.sara.id}, format="json"
        )
        self.assertEqual(dup.status_code, 400)
        q = self.client.post(f"/api/v1/engage/events/{ok.data['id']}/qualify/", {"points": 100}, format="json")
        self.assertTrue(q.data["rewarded"])
        acc = LoyaltyAccount.objects.get(customer=self.ali)
        self.assertEqual(acc.points, 100)
        q2 = self.client.post(f"/api/v1/engage/events/{ok.data['id']}/qualify/", {}, format="json")
        self.assertFalse(q2.data["rewarded"])
        self.assertEqual(LoyaltyAccount.objects.get(customer=self.ali).points, 100)

    def test_segment_and_campaign_funnel(self):
        seg = self.client.post("/api/v1/engage/segments/", {"name": "غیرفعال", "rule": {}}, format="json")
        ev = self.client.get(f"/api/v1/engage/segments/{seg.data['id']}/evaluate/")
        self.assertEqual(ev.data["count"], 2)
        camp = self.client.post(
            "/api/v1/engage/campaigns/",
            {"title": "سرویس", "segment": seg.data["id"], "channel": "sms"},
            format="json",
        )
        build = self.client.post(f"/api/v1/engage/campaigns/{camp.data['id']}/build-audience/")
        self.assertEqual(build.data["added"], 2)
        build2 = self.client.post(f"/api/v1/engage/campaigns/{camp.data['id']}/build-audience/")
        self.assertEqual(build2.data["added"], 0)
        funnel = self.client.get(f"/api/v1/engage/campaigns/{camp.data['id']}/funnel/")
        self.assertEqual(funnel.data["sent"], 0)

    def test_apprentice_forbidden(self):
        u = User.objects.create_user("shagerd", password="x", user_type="apprentice")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        res = self.client.get("/api/v1/engage/campaigns/")
        self.assertEqual(res.status_code, 403)

    def test_loyalty_idempotent_ref(self):
        acc, _ = LoyaltyAccount.objects.get_or_create(customer=self.ali)
        first = self.client.post(
            "/api/v1/engage/transactions/",
            {"account": acc.id, "delta": 50, "reason": "مراجعه", "ref": "earn-1"},
            format="json",
        )
        second = self.client.post(
            "/api/v1/engage/transactions/",
            {"account": acc.id, "delta": 50, "reason": "مراجعه", "ref": "earn-1"},
            format="json",
        )
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(first.data["id"], second.data["id"])
        self.assertEqual(LoyaltyTransaction.objects.filter(account=acc, ref="earn-1").count(), 1)

    def test_transaction_syncs_customer_loyalty_points(self):
        acc, _ = LoyaltyAccount.objects.get_or_create(customer=self.ali)
        LoyaltyTransaction.objects.create(account=acc, delta=70, reason="مراجعه")
        self.ali.refresh_from_db()
        self.assertEqual(self.ali.loyalty_points, 70)
        LoyaltyTransaction.objects.create(account=acc, delta=-20, reason="استفاده")
        self.ali.refresh_from_db()
        self.assertEqual(self.ali.loyalty_points, 50)

    def test_qualify_points_validated(self):
        ok = self.client.post(
            "/api/v1/engage/events/", {"referrer": self.ali.id, "referred": self.sara.id}, format="json"
        )
        bad = self.client.post(f"/api/v1/engage/events/{ok.data['id']}/qualify/", {"points": -5}, format="json")
        self.assertEqual(bad.status_code, 400)
        huge = self.client.post(
            f"/api/v1/engage/events/{ok.data['id']}/qualify/", {"points": 99999999}, format="json"
        )
        self.assertEqual(huge.status_code, 400)
