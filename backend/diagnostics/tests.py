from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from customers.models import Customer
from vehicles.models import Vehicle

from .models import DTC, DiagnosticSession, ECU

User = get_user_model()


class DiagnosticsApiTest(APITestCase):
    def setUp(self):
        u = User.objects.create_user("owner", password="x", user_type="owner")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        customer = Customer.objects.create(name="علی", mobile="09120000001")
        self.vehicle = Vehicle.objects.create(customer=customer, brand="پژو", model="206")

    def test_session_ecu_dtc_chain(self):
        s = self.client.post(
            "/api/v1/diag/sessions/",
            {"vehicle": self.vehicle.id, "protocol": "CAN11", "mileage": 80000},
            format="json",
        )
        self.assertEqual(s.status_code, 201)
        e = self.client.post(
            "/api/v1/diag/ecus/", {"session": s.data["id"], "name": "Engine"}, format="json"
        )
        self.assertEqual(e.status_code, 201)
        d = self.client.post(
            "/api/v1/diag/dtcs/",
            {"ecu": e.data["id"], "code": "P0302", "description": "Cylinder 2 Misfire"},
            format="json",
        )
        self.assertEqual(d.status_code, 201)
        self.vehicle.refresh_from_db()
        self.assertEqual(self.vehicle.current_km, 80000)

    def test_repeat_dtc_visible_in_history(self):
        s = DiagnosticSession.objects.create(vehicle=self.vehicle)
        ecu = ECU.objects.create(session=s, name="Engine")
        DTC.objects.create(ecu=ecu, code="P0302")
        DTC.objects.create(ecu=ecu, code="P0302", status="stored")
        res = self.client.get("/api/v1/diag/dtcs/?vehicle=%s&code=P0302" % self.vehicle.id)
        self.assertEqual(res.data["count"], 2)

    def test_vehicle_history_endpoint(self):
        s = DiagnosticSession.objects.create(vehicle=self.vehicle)
        ecu = ECU.objects.create(session=s, name="Engine")
        DTC.objects.create(ecu=ecu, code="P0302")
        res = self.client.get(f"/api/v1/vehicles/{self.vehicle.id}/history/")
        self.assertEqual(res.status_code, 200)
        kinds = [e["kind"] for e in res.data["timeline"]]
        self.assertIn("dtc", kinds)

    def test_customer_forbidden(self):
        u = User.objects.create_user("moshtari", password="x", user_type="customer")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        res = self.client.get("/api/v1/diag/dtcs/")
        self.assertEqual(res.status_code, 403)
