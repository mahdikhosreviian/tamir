from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from customers.models import Customer
from receptions.models import Reception
from vehicles.models import Vehicle

from .models import RepairOperation, RepairOrder, RepairStatusEvent

User = get_user_model()


def make_staff(username="owner", user_type="owner"):
    u = User.objects.create_user(username, password="x", user_type=user_type)
    return u, Token.objects.create(user=u)


class RepairOrderApiTest(APITestCase):
    def setUp(self):
        u, token = make_staff()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token.key)
        self.customer = Customer.objects.create(name="علی", mobile="09120000001")
        self.vehicle = Vehicle.objects.create(customer=self.customer, brand="پژو", model="206")
        self.reception_data = self.client.post(
            "/api/v1/receptions/",
            {
                "customer": self.customer.id,
                "vehicle": self.vehicle.id,
                "km": 5000,
                "problem": "ترمز",
            },
            format="json",
        ).data
        self.reception = Reception.objects.get(pk=self.reception_data["id"])
        self.repair = RepairOrder.objects.get(reception=self.reception)

    def set_status(self, status, **extra):
        return self.client.post(
            f"/api/v1/receptions/{self.reception.id}/status/",
            {"status": status, **extra},
            format="json",
        )

    def drive_to_testing(self):
        self.assertEqual(self.set_status("diagnosis").status_code, 200)
        self.assertEqual(self.set_status("repair").status_code, 200)
        self.assertEqual(self.set_status("testing").status_code, 200)

    def test_reception_creates_exactly_one_repair_order(self):
        self.assertTrue(self.repair.number.startswith("RO-"))
        self.assertEqual(self.repair.status, "waiting")
        res = self.client.post(
            "/api/v1/repair-orders/",
            {"reception": self.reception.id, "vehicle": self.vehicle.id, "title": "تعویض لنت"},
            format="json",
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(RepairOrder.objects.filter(reception=self.reception).count(), 1)

    def test_vehicle_must_match_reception(self):
        other_customer = Customer.objects.create(name="ب", mobile="09120000002")
        other_vehicle = Vehicle.objects.create(customer=other_customer, brand="x", model="y")
        fresh = Reception.objects.create(
            customer=other_customer, vehicle=other_vehicle, km=10, problem="x"
        )
        res = self.client.post(
            "/api/v1/repair-orders/",
            {"reception": fresh.id, "vehicle": self.vehicle.id, "title": "x"},
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    def test_status_patch_is_read_only(self):
        res = self.client.patch(
            f"/api/v1/repair-orders/{self.repair.id}/", {"status": "ready"}, format="json"
        )
        self.assertEqual(res.status_code, 200)
        self.repair.refresh_from_db()
        self.assertEqual(self.repair.status, "waiting")

    def test_full_flow_through_reception(self):
        self.assertEqual(self.set_status("diagnosis").status_code, 200)
        self.assertEqual(self.set_status("repair").status_code, 200)
        self.assertEqual(self.set_status("waiting_part", reason="قطعه در راه").status_code, 200)
        self.repair.refresh_from_db()
        self.assertEqual(self.repair.status, "waiting_part")
        self.assertEqual(self.set_status("repair").status_code, 200)
        self.assertEqual(self.set_status("testing").status_code, 200)
        self.repair.refresh_from_db()
        self.assertEqual(self.repair.status, "testing")
        test = self.client.post(
            f"/api/v1/repair-orders/{self.repair.id}/test/",
            {"passed": True, "result": "تست نهایی موفق"},
            format="json",
        )
        self.assertEqual(test.status_code, 200)
        self.assertEqual(test.data["status"], "ready")
        self.assertEqual(test.data["test_result"], "تست نهایی موفق")
        self.assertIsNotNone(test.data["tested_at"])

        delivered = self.client.post(
            f"/api/v1/receptions/{self.reception.id}/deliver/", {}, format="json"
        )
        self.assertEqual(delivered.status_code, 200)
        self.repair.refresh_from_db()
        self.assertEqual(self.repair.status, "delivered")
        self.assertEqual(RepairStatusEvent.objects.filter(repair_order=self.repair).count(), 8)

    def test_waiting_lathe_status_transition(self):
        self.assertEqual(self.set_status("diagnosis").status_code, 200)
        self.assertEqual(self.set_status("waiting_lathe").status_code, 200)
        self.reception.refresh_from_db()
        self.repair.refresh_from_db()
        self.assertEqual(self.reception.status, "waiting_lathe")
        self.assertEqual(self.repair.status, "waiting_lathe")
        self.assertEqual(self.set_status("lathe").status_code, 200)
        self.reception.refresh_from_db()
        self.assertEqual(self.reception.status, "lathe")
        self.assertEqual(self.set_status("repair").status_code, 200)
        self.assertEqual(self.set_status("testing").status_code, 200)

    def test_lathe_status_transition(self):
        self.assertEqual(self.set_status("diagnosis").status_code, 200)
        self.assertEqual(self.set_status("lathe").status_code, 200)
        self.reception.refresh_from_db()
        self.repair.refresh_from_db()
        self.assertEqual(self.reception.status, "lathe")
        self.assertEqual(self.repair.status, "in_progress")
        self.assertEqual(self.set_status("repair").status_code, 200)
        self.assertEqual(self.set_status("lathe").status_code, 200)
        self.assertEqual(self.set_status("testing").status_code, 200)
        self.reception.refresh_from_db()
        self.assertEqual(self.reception.status, "testing")

    def test_deliver_sends_repairs_and_invoice_report_once(self):
        from automation.models import Notification
        from finance.models import Invoice, InvoiceItem

        self.drive_to_testing()
        tested = self.client.post(
            f"/api/v1/repair-orders/{self.repair.id}/test/",
            {"passed": True, "result": "تست نهایی موفق"},
            format="json",
        )
        self.assertEqual(tested.status_code, 200)
        invoice = Invoice.objects.create(
            customer=self.customer, vehicle=self.vehicle, reception=self.reception
        )
        InvoiceItem.objects.create(
            invoice=invoice, kind="labor", title="تعویض لنت", qty=1, unit_price=500000
        )

        delivered = self.client.post(
            f"/api/v1/receptions/{self.reception.id}/deliver/", {}, format="json"
        )
        self.assertEqual(delivered.status_code, 200)
        notifs = Notification.objects.filter(
            customer=self.customer, title="گزارش تحویل خودرو"
        )
        self.assertEqual(notifs.count(), 1)
        body = notifs.first().body
        self.assertIn(self.repair.number, body)
        self.assertIn(invoice.number, body)
        self.assertIn("تعویض لنت", body)

        again = self.client.post(
            f"/api/v1/receptions/{self.reception.id}/deliver/", {}, format="json"
        )
        self.assertEqual(again.status_code, 200)
        self.assertEqual(notifs.count(), 1)

    def test_delivery_schedules_future_reminder_and_notifies_at_due_date(self):
        from datetime import timedelta

        from django.utils import timezone
        from automation.models import Notification, Reminder
        from integrations.models import MessageLog

        self.drive_to_testing()
        tested = self.client.post(
            f"/api/v1/repair-orders/{self.repair.id}/test/",
            {"passed": True, "result": "تست نهایی موفق"},
            format="json",
        )
        self.assertEqual(tested.status_code, 200)
        due_date = timezone.localdate() + timedelta(days=60)

        delivered = self.client.post(
            f"/api/v1/receptions/{self.reception.id}/deliver/",
            {
                "reminder_date": due_date.isoformat(),
                "reminder_km": 10000,
                "reminder_title": "تعویض لنت",
            },
            format="json",
        )
        self.assertEqual(delivered.status_code, 200, delivered.data)
        reminder = Reminder.objects.get(vehicle=self.vehicle, kind="service")
        self.assertEqual(reminder.due_date, due_date)
        self.assertEqual(reminder.due_km, 10000)
        self.assertEqual(reminder.title, "تعویض لنت")
        self.assertIn("تعویض لنت", reminder.message)
        self.assertIsNone(reminder.notified_at)
        self.assertEqual(delivered.data["reminder"]["id"], reminder.pk)
        self.assertEqual(delivered.data["reminder"]["title"], "تعویض لنت")
        self.assertFalse(delivered.data["reminder"]["notified"])
        self.assertFalse(
            Notification.objects.filter(
                customer=self.customer, title="یادآوری سرویس: تعویض لنت"
            ).exists()
        )

        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(Reminder.notify_due(today=timezone.localdate()), 0)
            self.assertEqual(Reminder.notify_due(today=due_date), 1)
        self.assertEqual(
            Notification.objects.filter(
                customer=self.customer, title="یادآوری سرویس: تعویض لنت"
            ).count(),
            1,
        )
        sms_log = MessageLog.objects.filter(
            customer=self.customer, dedupe_key=f"reminder:{reminder.pk}:service"
        ).first()
        self.assertIsNotNone(sms_log)
        self.assertIn("تعویض لنت", sms_log.body)
        reminder.refresh_from_db()
        self.assertIsNotNone(reminder.notified_at)
        self.assertEqual(Reminder.notify_due(today=due_date), 0)

    def test_delivery_rejects_past_reminder_date(self):
        from datetime import timedelta

        from django.utils import timezone
        from automation.models import Reminder

        self.drive_to_testing()
        tested = self.client.post(
            f"/api/v1/repair-orders/{self.repair.id}/test/",
            {"passed": True, "result": "تست نهایی موفق"},
            format="json",
        )
        self.assertEqual(tested.status_code, 200)
        past = timezone.localdate() - timedelta(days=1)
        res = self.client.post(
            f"/api/v1/receptions/{self.reception.id}/deliver/",
            {"reminder_date": past.isoformat()},
            format="json",
        )
        self.assertEqual(res.status_code, 400)
        self.reception.refresh_from_db()
        self.assertEqual(self.reception.status, "ready")
        self.assertEqual(Reminder.objects.count(), 0)

    def test_test_failure_returns_to_repair(self):
        self.drive_to_testing()
        res = self.client.post(
            f"/api/v1/repair-orders/{self.repair.id}/test/",
            {"passed": False, "result": "صدا در موتور"},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["status"], "in_progress")
        self.assertFalse(res.data["test_passed"])
        self.reception.refresh_from_db()
        self.assertEqual(self.reception.status, "repair")

    def test_test_requires_stage_and_result(self):
        before = self.client.post(
            f"/api/v1/repair-orders/{self.repair.id}/test/",
            {"passed": True, "result": "x"},
            format="json",
        )
        self.assertEqual(before.status_code, 400)
        self.drive_to_testing()
        empty = self.client.post(
            f"/api/v1/repair-orders/{self.repair.id}/test/",
            {"passed": True, "result": ""},
            format="json",
        )
        self.assertEqual(empty.status_code, 400)

    def test_operations_create_list_and_validate(self):
        created = self.client.post(
            f"/api/v1/repair-orders/{self.repair.id}/operations/",
            {"kind": "work", "text": "لنت‌ها تعویض شد"},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data["user_name"], "owner")
        listed = self.client.get(f"/api/v1/repair-orders/{self.repair.id}/operations/")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.data), 1)
        self.assertEqual(RepairOperation.objects.count(), 1)

        empty = self.client.post(
            f"/api/v1/repair-orders/{self.repair.id}/operations/",
            {"kind": "note", "text": " "},
            format="json",
        )
        self.assertEqual(empty.status_code, 400)
        bad_kind = self.client.post(
            f"/api/v1/repair-orders/{self.repair.id}/operations/",
            {"kind": "hack", "text": "x"},
            format="json",
        )
        self.assertEqual(bad_kind.status_code, 400)

    def test_customer_forbidden(self):
        u = User.objects.create_user("moshtari", password="x", user_type="customer")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        res = self.client.get("/api/v1/repair-orders/")
        self.assertEqual(res.status_code, 403)
