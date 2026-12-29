from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from customers.models import Customer

from .models import MileageEvent, Vehicle

User = get_user_model()


class VehicleApiTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("owner", password="x", user_type="owner")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=self.user).key)
        self.customer = Customer.objects.create(name="علی", mobile="09120000001")

    def test_create_vehicle(self):
        res = self.client.post(
            "/api/v1/vehicles/",
            {"customer": self.customer.id, "brand": "پژو", "model": "206", "plate": "۱۲الف۳۴۵"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["current_km"], 0)

    def test_filter_by_customer(self):
        Vehicle.objects.create(customer=self.customer, brand="الف", model="x")
        other = Customer.objects.create(name="ب", mobile="09120000002")
        Vehicle.objects.create(customer=other, brand="ب", model="y")
        res = self.client.get(f"/api/v1/vehicles/?customer={self.customer.id}")
        self.assertEqual(res.data["count"], 1)

    def test_mileage_updates_current_km(self):
        v = Vehicle.objects.create(customer=self.customer, brand="پژو", model="206", current_km=1000)
        res = self.client.post(
            "/api/v1/mileage/", {"vehicle": v.id, "km": 1500, "source": "reception"}, format="json"
        )
        self.assertEqual(res.status_code, 201)
        v.refresh_from_db()
        self.assertEqual(v.current_km, 1500)

    def test_lower_mileage_rejected(self):
        v = Vehicle.objects.create(customer=self.customer, brand="پژو", model="206", current_km=5000)
        MileageEvent.objects.create(vehicle=v, km=5000, source="reception")
        res = self.client.post(
            "/api/v1/mileage/", {"vehicle": v.id, "km": 4000, "source": "manual"}, format="json"
        )
        self.assertEqual(res.status_code, 400)

    def test_unauthenticated_blocked(self):
        self.client.credentials()
        res = self.client.get("/api/v1/vehicles/")
        self.assertEqual(res.status_code, 401)


class VehicleIsolationTest(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", password="x", user_type="owner")
        self.a = Customer.objects.create(name="الف", mobile="09120000001")
        self.b = Customer.objects.create(name="ب", mobile="09120000002")
        self.va = Vehicle.objects.create(customer=self.a, brand="پژو", model="206")
        self.vb = Vehicle.objects.create(customer=self.b, brand="سمند", model="LX")
        self.au = User.objects.create_user("09120000001", password="x", user_type="customer")
        self.a.user = self.au
        self.a.save()

    def _as(self, user):
        self.client.credentials(
            HTTP_AUTHORIZATION="Token " + Token.objects.create(user=user).key
        )

    def test_customer_sees_only_own_vehicles(self):
        self._as(self.au)
        res = self.client.get("/api/v1/vehicles/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["count"], 1)
        self.assertEqual(res.data["results"][0]["id"], self.va.id)

    def test_customer_cannot_read_other_vehicle(self):
        self._as(self.au)
        res = self.client.get(f"/api/v1/vehicles/{self.vb.id}/")
        self.assertEqual(res.status_code, 404)
        res = self.client.get(f"/api/v1/vehicles/{self.vb.id}/history/")
        self.assertEqual(res.status_code, 404)

    def test_customer_can_create_own_vehicle_only(self):
        self._as(self.au)
        res = self.client.post(
            "/api/v1/vehicles/",
            {"brand": "x", "model": "y", "plate": "12A345", "current_km": 5000},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        v = Vehicle.objects.get(pk=res.data["id"])
        self.assertEqual(v.customer_id, self.a.id)
        self.assertEqual(v.status, Vehicle.HEALTHY)
        self.assertTrue(
            MileageEvent.objects.filter(vehicle=v, km=5000, source="manual").exists()
        )

    def test_customer_create_ignores_other_customer_and_status(self):
        self._as(self.au)
        res = self.client.post(
            "/api/v1/vehicles/",
            {"customer": self.b.id, "brand": "x", "model": "y", "status": "ready"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        v = Vehicle.objects.get(pk=res.data["id"])
        self.assertEqual(v.customer_id, self.a.id)
        self.assertEqual(v.status, Vehicle.HEALTHY)

    def test_customer_cannot_update_delete(self):
        self._as(self.au)
        res = self.client.patch(
            f"/api/v1/vehicles/{self.va.id}/", {"color": "قرمز"}, format="json"
        )
        self.assertEqual(res.status_code, 403)
        res = self.client.delete(f"/api/v1/vehicles/{self.va.id}/")
        self.assertEqual(res.status_code, 403)

    def test_customer_cannot_post_mileage(self):
        self._as(self.au)
        res = self.client.post(
            "/api/v1/mileage/",
            {"vehicle": self.va.id, "km": 9999, "source": "manual"},
            format="json",
        )
        self.assertEqual(res.status_code, 403)

    def test_staff_still_sees_all(self):
        self._as(self.owner)
        res = self.client.get("/api/v1/vehicles/")
        self.assertEqual(res.data["count"], 2)
