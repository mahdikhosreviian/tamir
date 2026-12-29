from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from customers.models import Customer
from receptions.models import Reception
from vehicles.models import Vehicle

from .models import Estimate, Warranty

User = get_user_model()


def make_user(username, user_type):
    u = User.objects.create_user(username, password="x", user_type=user_type)
    return u, Token.objects.create(user=u).key


class PanelApiTest(APITestCase):
    def setUp(self):
        self.owner, self.staff_token = make_user("owner", "owner")
        self.customer = Customer.objects.create(name="علی", mobile="09120000001")
        self.other = Customer.objects.create(name="ب", mobile="09120000002")
        self.vehicle = Vehicle.objects.create(customer=self.customer, brand="پژو", model="206")
        self.reception = Reception.objects.create(
            customer=self.customer, vehicle=self.vehicle, km=10000, problem="ترمز"
        )

    def staff(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token " + self.staff_token)

    def test_estimate_and_approval_audit(self):
        self.staff()
        est = self.client.post(
            "/api/v1/panel/estimates/",
            {"reception": self.reception.id, "vehicle": self.vehicle.id, "discount": 100000},
            format="json",
        )
        self.assertEqual(est.status_code, 201)
        self.client.post(
            "/api/v1/panel/estimate-lines/",
            {"estimate": est.data["id"], "kind": "labor", "title": "اجرت", "qty": 1, "unit_price": 2000000},
            format="json",
        )
        appr = self.client.post(
            "/api/v1/panel/approvals/",
            {"estimate": est.data["id"], "decision": "approved"},
            format="json",
        )
        self.assertEqual(appr.status_code, 201)
        self.assertEqual(appr.data["amount"], 1900000)
        self.assertEqual(appr.data["decided_by"], self.owner.id)
        est_obj = Estimate.objects.get(pk=est.data["id"])
        self.assertEqual(est_obj.status, "approved")

    def test_customer_approves_own(self):
        self.staff()
        est = self.client.post(
            "/api/v1/panel/estimates/",
            {"reception": self.reception.id, "vehicle": self.vehicle.id},
            format="json",
        )
        user, token = make_user("moshtari", "customer")
        self.customer.user = user
        self.customer.save()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token)
        res = self.client.post(
            "/api/v1/panel/approvals/",
            {"estimate": est.data["id"], "decision": "deferred", "note": "ماه بعد"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)

    def test_customer_cannot_approve_other(self):
        self.staff()
        other_vehicle = Vehicle.objects.create(customer=self.other, brand="x", model="y")
        other_rec = Reception.objects.create(customer=self.other, vehicle=other_vehicle, km=1, problem="x")
        est = self.client.post(
            "/api/v1/panel/estimates/",
            {"reception": other_rec.id, "vehicle": other_vehicle.id},
            format="json",
        )
        user, token = make_user("moshtari", "customer")
        self.customer.user = user
        self.customer.save()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token)
        res = self.client.post(
            "/api/v1/panel/approvals/", {"estimate": est.data["id"], "decision": "approved"}, format="json"
        )
        self.assertEqual(res.status_code, 403)

    def test_warranty_check(self):
        self.staff()
        today = date.today()
        Warranty.objects.create(
            vehicle=self.vehicle, part_name="لنت",
            start_date=today - timedelta(days=10), end_date=today + timedelta(days=80),
            mileage_limit=20000,
        )
        res = self.client.get(
            f"/api/v1/panel/warranties/check/?vehicle={self.vehicle.id}&date={today}&km=15000"
        )
        self.assertTrue(res.data["covered"])
        res = self.client.get(
            f"/api/v1/panel/warranties/check/?vehicle={self.vehicle.id}&date={today}&km=25000"
        )
        self.assertFalse(res.data["covered"])

    def test_passport_isolation(self):
        self.staff()
        user, token = make_user("moshtari", "customer")
        self.customer.user = user
        self.customer.save()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token)
        ok = self.client.get(f"/api/v1/panel/passport/?vehicle={self.vehicle.id}")
        self.assertEqual(ok.status_code, 200)
        self.assertNotIn("internal_note", str(ok.data))
        other_vehicle = Vehicle.objects.create(customer=self.other, brand="x", model="y")
        denied = self.client.get(f"/api/v1/panel/passport/?vehicle={other_vehicle.id}")
        self.assertEqual(denied.status_code, 403)

    def test_duplicate_approval_rejected(self):
        self.staff()
        est = self.client.post(
            "/api/v1/panel/estimates/",
            {"reception": self.reception.id, "vehicle": self.vehicle.id},
            format="json",
        )
        first = self.client.post(
            "/api/v1/panel/approvals/",
            {"estimate": est.data["id"], "decision": "approved"},
            format="json",
        )
        self.assertEqual(first.status_code, 201)
        second = self.client.post(
            "/api/v1/panel/approvals/",
            {"estimate": est.data["id"], "decision": "rejected"},
            format="json",
        )
        self.assertEqual(second.status_code, 400)

    def test_estimate_line_locked_after_approval(self):
        self.staff()
        est = self.client.post(
            "/api/v1/panel/estimates/",
            {"reception": self.reception.id, "vehicle": self.vehicle.id},
            format="json",
        )
        self.client.post(
            "/api/v1/panel/approvals/",
            {"estimate": est.data["id"], "decision": "approved"},
            format="json",
        )
        res = self.client.post(
            "/api/v1/panel/estimate-lines/",
            {"estimate": est.data["id"], "kind": "labor", "title": "x", "qty": 1, "unit_price": 1},
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    def test_apprentice_estimate_lines_forbidden(self):
        _, token = make_user("shagerd", "apprentice")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token)
        res = self.client.get("/api/v1/panel/estimate-lines/")
        self.assertEqual(res.status_code, 403)

    def test_apprentice_estimates_hide_prices(self):
        self.staff()
        est = self.client.post(
            "/api/v1/panel/estimates/",
            {"reception": self.reception.id, "vehicle": self.vehicle.id},
            format="json",
        )
        self.assertEqual(est.status_code, 201)
        _, token = make_user("shagerd", "apprentice")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token)
        res = self.client.get("/api/v1/panel/estimates/")
        self.assertEqual(res.status_code, 200)
        row = res.data["results"][0]
        self.assertNotIn("lines", row)
        self.assertNotIn("total", row)
        self.assertNotIn("discount", row)
        self.assertIn("status", row)

    def test_delivery_lists_unlinked_open_vehicle_invoices(self):
        from finance.models import Invoice, InvoiceItem

        self.staff()
        linked = Invoice.objects.create(customer=self.customer, vehicle=self.vehicle, reception=self.reception)
        open_other = Invoice.objects.create(customer=self.customer, vehicle=self.vehicle)
        InvoiceItem.objects.create(invoice=open_other, kind="labor", title="a", qty=1, unit_price=500000)
        res = self.client.get(f"/api/v1/panel/delivery/?reception={self.reception.id}")
        self.assertEqual(res.status_code, 200)
        self.assertEqual([i["number"] for i in res.data["invoices"]], [linked.number])
        self.assertEqual([i["number"] for i in res.data["other_invoices"]], [open_other.number])

    def test_delivery_send_creates_customer_notification(self):
        from automation.models import Notification

        self.staff()
        res = self.client.post(
            "/api/v1/panel/delivery/send/", {"reception": self.reception.id}, format="json"
        )
        self.assertEqual(res.status_code, 201)
        notif = Notification.objects.get(pk=res.data["notification"])
        self.assertEqual(notif.customer_id, self.customer.id)
        self.assertEqual(notif.kind, "status")

    def test_delivery_send_needs_staff_and_valid_reception(self):
        self.staff()
        bad = self.client.post(
            "/api/v1/panel/delivery/send/", {"reception": 99999}, format="json"
        )
        self.assertEqual(bad.status_code, 404)
        user, token = make_user("moshtari", "customer")
        self.customer.user = user
        self.customer.save()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token)
        res = self.client.post(
            "/api/v1/panel/delivery/send/", {"reception": self.reception.id}, format="json"
        )
        self.assertIn(res.status_code, (401, 403))

    def test_estimates_filter_by_reception_and_vehicle(self):
        self.staff()
        e = self.client.post(
            "/api/v1/panel/estimates/",
            {"reception": self.reception.id, "vehicle": self.vehicle.id},
            format="json",
        )
        self.assertEqual(e.status_code, 201)
        by_rec = self.client.get(f"/api/v1/panel/estimates/?reception={self.reception.id}")
        self.assertEqual(by_rec.data["count"], 1)
        by_veh = self.client.get(f"/api/v1/panel/estimates/?vehicle={self.vehicle.id}")
        self.assertEqual(by_veh.data["count"], 1)
        by_none = self.client.get("/api/v1/panel/estimates/?reception=99999")
        self.assertEqual(by_none.data["count"], 0)

    def test_estimate_lines_filter_by_estimate(self):
        self.staff()
        e1 = self.client.post(
            "/api/v1/panel/estimates/",
            {"reception": self.reception.id, "vehicle": self.vehicle.id},
            format="json",
        )
        e2 = self.client.post(
            "/api/v1/panel/estimates/",
            {"reception": self.reception.id, "vehicle": self.vehicle.id},
            format="json",
        )
        self.client.post(
            "/api/v1/panel/estimate-lines/",
            {"estimate": e1.data["id"], "kind": "labor", "title": "a", "qty": 1, "unit_price": 100},
            format="json",
        )
        res = self.client.get(f"/api/v1/panel/estimate-lines/?estimate={e1.data['id']}")
        self.assertEqual(res.data["count"], 1)
        res2 = self.client.get(f"/api/v1/panel/estimate-lines/?estimate={e2.data['id']}")
        self.assertEqual(res2.data["count"], 0)

    def test_my_cases_only_own_and_waiting_part(self):
        from repairs.models import RepairOrder

        self.reception.status = "waiting_part"
        self.reception.save()
        RepairOrder.objects.create(
            reception=self.reception,
            vehicle=self.vehicle,
            title="ترمز",
            status="waiting_part",
            waiting_reason="سفارش داده شد",
            part_name="لنت ترمز",
            waiting_since=timezone.now(),
        )
        user, token = make_user("moshtari_cases", "customer")
        self.customer.user = user
        self.customer.save()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token)
        res = self.client.get("/api/v1/panel/my-cases/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["count"], 1)
        row = res.data["results"][0]
        self.assertEqual(row["id"], self.reception.id)
        self.assertEqual(row["vehicle"]["id"], self.vehicle.id)
        self.assertEqual(row["waiting"]["part_name"], "لنت ترمز")
        self.assertNotIn("total", row)
        self.assertNotIn("invoices", row)

        other_user, other_token = make_user("moshtari_other", "customer")
        self.other.user = other_user
        self.other.save()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + other_token)
        other = self.client.get("/api/v1/panel/my-cases/")
        self.assertEqual(other.data["count"], 0)

    def test_my_cases_excludes_delivered(self):
        self.reception.status = "delivered"
        self.reception.save()
        user, token = make_user("moshtari_done", "customer")
        self.customer.user = user
        self.customer.save()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token)
        res = self.client.get("/api/v1/panel/my-cases/")
        self.assertEqual(res.data["count"], 0)

    def test_delivery_is_owner_only(self):
        _, token = make_user("shagerd_delivery", "apprentice")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token)
        get_res = self.client.get(f"/api/v1/panel/delivery/?reception={self.reception.id}")
        self.assertEqual(get_res.status_code, 403)
        post_res = self.client.post(
            "/api/v1/panel/delivery/send/", {"reception": self.reception.id}, format="json"
        )
        self.assertEqual(post_res.status_code, 403)

    def test_entry_qr_public_and_valid_svg(self):
        self.client.credentials()
        res = self.client.get("/api/v1/panel/qr/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("/login", res.data["url"])
        self.assertIn("<svg", res.data["svg"])

    def test_vehicle_qr_has_customer_and_vehicle(self):
        self.staff()
        res = self.client.get(f"/api/v1/panel/vehicle-qr/?vehicle={self.vehicle.id}")
        self.assertEqual(res.status_code, 200)
        self.assertIn("<svg", res.data["svg"])
        self.assertIn("علی", res.data["payload"])
        self.assertIn("09120000001", res.data["payload"])
        self.assertIn("پژو", res.data["payload"])
        self.assertEqual(res.data["customer"]["name"], "علی")
        self.assertEqual(res.data["vehicle"]["id"], self.vehicle.id)

    def test_vehicle_qr_customer_scope(self):
        user = User.objects.create_user("customer_qr", password="x", user_type="customer")
        self.customer.user = user
        self.customer.save(update_fields=["user"])
        token = Token.objects.create(user=user).key
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token)

        own = self.client.get(f"/api/v1/panel/vehicle-qr/?vehicle={self.vehicle.id}")
        self.assertEqual(own.status_code, 200)

        other_vehicle = Vehicle.objects.create(
            customer=self.other, brand="پراید", model="131", plate="۱۱ب۱۱۱"
        )
        other = self.client.get(f"/api/v1/panel/vehicle-qr/?vehicle={other_vehicle.id}")
        self.assertEqual(other.status_code, 404)

        self.client.credentials()
        anon = self.client.get(f"/api/v1/panel/vehicle-qr/?vehicle={self.vehicle.id}")
        self.assertEqual(anon.status_code, 401)
