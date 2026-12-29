from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from customers.models import Customer
from finance.models import Expense
from receptions.models import Reception
from repairs.models import RepairOrder
from vehicles.models import Vehicle

User = get_user_model()


class ReportsApiTest(APITestCase):
    def setUp(self):
        u = User.objects.create_user("owner", password="x", user_type="owner")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)

    def test_overview(self):
        c = Customer.objects.create(name="علی", mobile="09120000001")
        v = Vehicle.objects.create(customer=c, brand="پژو", model="206")
        r = Reception.objects.create(customer=c, vehicle=v, km=1000, problem="x")
        RepairOrder.objects.create(reception=r, vehicle=v, title="t", status="in_progress")
        Expense.objects.create(category="other", amount=100000, date="2026-10-07")
        res = self.client.get("/api/v1/reports/overview/")
        self.assertEqual(res.status_code, 200)
        for key in ["revenue_month", "repairs_by_status", "new_customers", "debtors", "stock_value"]:
            self.assertIn(key, res.data)
        self.assertEqual(res.data["new_customers"], 1)

    def test_apprentice_forbidden(self):
        u = User.objects.create_user("shagerd", password="x", user_type="apprentice")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        res = self.client.get("/api/v1/reports/overview/")
        self.assertEqual(res.status_code, 403)
