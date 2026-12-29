from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from customers.models import Customer
from vehicles.models import Vehicle

from accounts.models import Shop

User = get_user_model()


class AssistantApiTest(APITestCase):
    def setUp(self):
        u = User.objects.create_user("owner", password="x", user_type="owner")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        self.customer = Customer.objects.create(name="علی", mobile="09120000001")
        self.vehicle = Vehicle.objects.create(customer=self.customer, brand="پژو", model="206")

    def test_ask_guidance_not_diagnosis(self):
        conv = self.client.post(
            "/api/v1/ai/", {"customer": self.customer.id, "vehicle": self.vehicle.id}, format="json"
        )
        res = self.client.post(
            f"/api/v1/ai/{conv.data['id']}/ask/",
            {"text": "ماشین صبح‌ها صدای تق‌تق میده"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertIn("جایگزین بررسی تخصصی", res.data["text"])
        self.assertNotIn("خراب است", res.data["text"])
        self.assertFalse(res.data["safety"])

    def test_safety_fuel_leak(self):
        conv = self.client.post("/api/v1/ai/", {"customer": self.customer.id}, format="json")
        res = self.client.post(
            f"/api/v1/ai/{conv.data['id']}/ask/", {"text": "بوی بنزین و نشت سوخت حس می‌کنم"}, format="json"
        )
        self.assertTrue(res.data["safety"])
        self.assertEqual(res.data["urgency"], "critical")

    def test_general_questions_get_answers(self):
        Shop.objects.create(
            name="MobinMotor",
            slug="mobin",
            phone="09130243779",
            address="تهران، خیابان نمونه",
            is_active=True,
        )
        conv = self.client.post("/api/v1/ai/", {"customer": self.customer.id}, format="json")
        address = self.client.post(
            f"/api/v1/ai/{conv.data['id']}/ask/",
            {"text": "آدرس تعمیرگاه کجاست؟"},
            format="json",
        )
        self.assertEqual(address.status_code, 201)
        self.assertIn("تهران، خیابان نمونه", address.data["text"])
        self.assertIn("جایگزین بررسی تخصصی", address.data["text"])

        price = self.client.post(
            f"/api/v1/ai/{conv.data['id']}/ask/",
            {"text": "هزینه سرویس دوره‌ای چقدر است؟"},
            format="json",
        )
        self.assertEqual(price.status_code, 201)
        self.assertIn("لیست قیمت صنفی", price.data["text"])

        unknown = self.client.post(
            f"/api/v1/ai/{conv.data['id']}/ask/",
            {"text": "آب و هوای فردا چطور است؟"},
            format="json",
        )
        self.assertEqual(unknown.status_code, 201)
        self.assertTrue(unknown.data["text"].strip())
        self.assertIn("جایگزین بررسی تخصصی", unknown.data["text"])

    def test_mechanic_summary(self):
        conv = self.client.post(
            "/api/v1/ai/", {"customer": self.customer.id, "vehicle": self.vehicle.id}, format="json"
        )
        self.client.post(f"/api/v1/ai/{conv.data['id']}/ask/", {"text": "کولر باد گرم میده"}, format="json")
        res = self.client.get(f"/api/v1/ai/{conv.data['id']}/summary/")
        self.assertIn("complaint", res.data)
        self.assertIn("suggested_checks", res.data)
        self.assertIn("urgency", res.data)

    def test_customer_isolation(self):
        conv = self.client.post("/api/v1/ai/", {"customer": self.customer.id}, format="json")
        user = User.objects.create_user("moshtari", password="x", user_type="customer")
        other = Customer.objects.create(name="ب", mobile="09120000002")
        other.user = user
        other.save()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=user).key)
        res = self.client.get(f"/api/v1/ai/{conv.data['id']}/ask/".replace("/ask/", "/summary/"))
        self.assertEqual(res.status_code, 404)

    def test_customer_cannot_link_other_vehicle(self):
        user = User.objects.create_user("moshtari", password="x", user_type="customer")
        other = Customer.objects.create(name="ب", mobile="09120000002")
        other.user = user
        other.save()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=user).key)
        res = self.client.post(
            "/api/v1/ai/", {"vehicle": self.vehicle.id}, format="json"
        )
        self.assertEqual(res.status_code, 403)
