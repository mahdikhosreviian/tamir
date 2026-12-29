from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from customers.models import Customer
from vehicles.models import Vehicle

from .models import Inspection

User = get_user_model()


class InspectionApiTest(APITestCase):
    def setUp(self):
        u = User.objects.create_user("owner", password="x", user_type="owner")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        self.customer = Customer.objects.create(name="علی", mobile="09120000001")
        self.vehicle = Vehicle.objects.create(customer=self.customer, brand="پژو", model="206")

    def test_inspection_with_items_and_finding(self):
        res = self.client.post(
            "/api/v1/inspections/",
            {"vehicle": self.vehicle.id, "note": "بازدید کلی"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        insp_id = res.data["id"]
        item = self.client.post(
            "/api/v1/items/",
            {"inspection": insp_id, "category": "brake", "title": "لنت جلو ساییده", "status": "repair_needed"},
            format="json",
        )
        self.assertEqual(item.status_code, 201)
        finding = self.client.post(
            "/api/v1/findings/",
            {
                "inspection": insp_id,
                "item": item.data["id"],
                "title": "لنت جلو ساییده شده",
                "severity": "high",
                "suggested_repair": "تعویض لنت جلو",
            },
            format="json",
        )
        self.assertEqual(finding.status_code, 201)
        detail = self.client.get(f"/api/v1/inspections/{insp_id}/")
        self.assertEqual(len(detail.data["items"]), 1)
        self.assertEqual(len(detail.data["findings"]), 1)

    def test_customer_forbidden(self):
        u = User.objects.create_user("moshtari", password="x", user_type="customer")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        res = self.client.get("/api/v1/inspections/")
        self.assertEqual(res.status_code, 403)
