from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Customer
from vehicles.models import Vehicle

User = get_user_model()


class CustomerApiTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("owner", password="x", user_type="owner")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=self.user).key)

    def test_create_minimal(self):
        res = self.client.post("/api/v1/customers/", {"name": "علی", "mobile": "09120000001"}, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertRegex(res.data["code"], r"^CUS-\d{6}$")
        self.assertEqual(res.data["loyalty_points"], 0)

    def test_loyalty_read_only(self):
        res = self.client.post(
            "/api/v1/customers/",
            {"name": "تقلبی", "mobile": "09120000002", "loyalty_points": 9999},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["loyalty_points"], 0)

    def test_search_by_mobile(self):
        Customer.objects.create(name="الف", mobile="09121111111")
        Customer.objects.create(name="ب", mobile="09122222222")
        res = self.client.get("/api/v1/customers/?search=09121111111")
        self.assertEqual(res.data["count"], 1)

    def test_list_includes_customer_vehicles(self):
        customer = Customer.objects.create(name="علی", mobile="09123333333")
        Vehicle.objects.create(
            customer=customer, brand="پژو", model="206", plate="11ب111", year=1400
        )
        res = self.client.get("/api/v1/customers/?search=09123333333")
        self.assertEqual(res.status_code, 200)
        row = res.data["results"][0]
        self.assertEqual(len(row["vehicles"]), 1)
        self.assertEqual(row["vehicles"][0]["brand"], "پژو")
        self.assertEqual(row["vehicles"][0]["plate"], "11ب111")

    def test_unauthenticated_blocked(self):
        self.client.credentials()
        res = self.client.get("/api/v1/customers/")
        self.assertEqual(res.status_code, 401)

    def test_customer_sees_only_self(self):
        from accounts.models import Shop

        shop = Shop.objects.create(name="شعبه ۱", slug="branch-1")
        ali = Customer.objects.create(name="علی", mobile="09120000001", shop=shop)
        Customer.objects.create(name="ب", mobile="09120000002", shop=shop)
        user = User.objects.create_user("moshtari", password="x", user_type="customer")
        ali.user = user
        ali.save()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=user).key)
        res = self.client.get("/api/v1/customers/")
        self.assertEqual(res.data["count"], 1)
        self.assertEqual(res.data["results"][0]["name"], "علی")

    def test_customer_cannot_write(self):
        user = User.objects.create_user("moshtari", password="x", user_type="customer")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=user).key)
        res = self.client.post(
            "/api/v1/customers/", {"name": "جعلی", "mobile": "09120000009"}, format="json"
        )
        self.assertEqual(res.status_code, 403)
