from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from customers.models import Customer
from receptions.models import Reception
from vehicles.models import MileageEvent, Vehicle

from .models import AutomationExecution, AutomationRule, Notification, Reminder

User = get_user_model()


class AutomationApiTest(APITestCase):
    def setUp(self):
        u = User.objects.create_user("owner", password="x", user_type="owner")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        self.ali = Customer.objects.create(name="علی", mobile="09120000001")
        self.vehicle = Vehicle.objects.create(customer=self.ali, brand="پژو", model="206", current_km=4600)
        MileageEvent.objects.create(vehicle=self.vehicle, km=0, source="service")

    def test_service_reminder_generate_idempotent(self):
        r1 = self.client.post("/api/v1/auto/reminders/generate-service/")
        self.assertEqual(r1.data["created"], 1)
        r2 = self.client.post("/api/v1/auto/reminders/generate-service/")
        self.assertEqual(r2.data["created"], 0)

    def test_service_reminder_uses_last_reception_km_and_sends_sms(self):
        from integrations.models import MessageLog

        MileageEvent.objects.create(vehicle=self.vehicle, km=66000, source="reception")
        Vehicle.objects.filter(pk=self.vehicle.pk).update(current_km=70800)
        with self.captureOnCommitCallbacks(execute=True):
            r = self.client.post("/api/v1/auto/reminders/generate-service/")
        self.assertEqual(r.data["created"], 1)
        rem = Reminder.objects.get(vehicle=self.vehicle, kind="service")
        self.assertEqual(rem.due_km, 71000)
        self.assertTrue(
            Notification.objects.filter(kind="reminder", customer=self.ali).exists()
        )
        log = MessageLog.objects.filter(
            customer=self.ali, dedupe_key=f"reminder:{rem.pk}:service"
        ).first()
        self.assertIsNotNone(log)
        self.assertEqual(log.to, "09120000001")

    def test_service_reminder_for_overdue_vehicle(self):
        MileageEvent.objects.create(vehicle=self.vehicle, km=60000, source="reception")
        Vehicle.objects.filter(pk=self.vehicle.pk).update(current_km=70000)
        with self.captureOnCommitCallbacks(execute=True):
            r = self.client.post("/api/v1/auto/reminders/generate-service/")
        self.assertEqual(r.data["created"], 1)
        rem = Reminder.objects.get(vehicle=self.vehicle, kind="service")
        self.assertEqual(rem.due_km, 65000)
        self.assertIn("گذشته", rem.message)

    def test_manual_reminder_notifies_customer_and_derives_customer_from_vehicle(self):
        from integrations.models import MessageLog

        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(
                "/api/v1/auto/reminders/",
                {
                    "vehicle": self.vehicle.id,
                    "kind": "service",
                    "due_km": 4800,
                    "message": "برای سرویس بعدی وقت بگیرید.",
                },
                format="json",
            )
        self.assertEqual(res.status_code, 201, res.data)
        rem = Reminder.objects.get(pk=res.data["id"])
        self.assertEqual(rem.customer_id, self.ali.id)
        self.assertEqual(res.data["customer_name"], "علی")
        self.assertEqual(res.data["vehicle_label"], "پژو 206")
        self.assertEqual(res.data["kind_label"], "سرویس")
        self.assertTrue(
            Notification.objects.filter(
                customer=self.ali, kind="reminder", title="یادآوری سرویس"
            ).exists()
        )
        log = MessageLog.objects.filter(
            customer=self.ali, dedupe_key=f"reminder:{rem.id}:service"
        ).first()
        self.assertIsNotNone(log)
        self.assertEqual(log.to, "09120000001")
        self.assertIn("یادآوری سرویس", log.body)

    def test_manual_reminder_without_vehicle_still_works(self):
        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(
                "/api/v1/auto/reminders/",
                {
                    "customer": self.ali.id,
                    "kind": "custom",
                    "message": "تماس تلفنی برای هماهنگی.",
                },
                format="json",
            )
        self.assertEqual(res.status_code, 201, res.data)
        self.assertTrue(
            Notification.objects.filter(
                customer=self.ali, title="یادآوری سفارشی"
            ).exists()
        )

    def test_manual_reminder_rejects_vehicle_of_other_customer(self):
        other = Customer.objects.create(name="ب", mobile="09120000002")
        res = self.client.post(
            "/api/v1/auto/reminders/",
            {
                "customer": other.id,
                "vehicle": self.vehicle.id,
                "kind": "service",
                "message": "x",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(Reminder.objects.count(), 0)

    def test_reminders_filter_by_kind_and_state(self):
        Reminder.objects.create(customer=self.ali, kind="service", message="s")
        Reminder.objects.create(customer=self.ali, kind="custom", message="c", is_done=True)
        res = self.client.get("/api/v1/auto/reminders/?kind=service&is_done=0")
        self.assertEqual(res.data["count"], 1)
        self.assertEqual(res.data["results"][0]["kind"], "service")

    def test_future_manual_reminder_waits_for_due_date(self):
        from integrations.models import MessageLog

        future = timezone.localdate() + timedelta(days=30)
        res = self.client.post(
            "/api/v1/auto/reminders/",
            {
                "vehicle": self.vehicle.id,
                "kind": "service",
                "due_date": future.isoformat(),
                "message": "یادآوری آینده",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.data)
        reminder = Reminder.objects.get(pk=res.data["id"])
        self.assertIsNone(reminder.notified_at)
        self.assertFalse(Notification.objects.filter(customer=self.ali, kind="reminder").exists())
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(Reminder.notify_due(today=timezone.localdate()), 0)
            self.assertEqual(Reminder.notify_due(today=future), 1)
        self.assertEqual(
            Notification.objects.filter(customer=self.ali, kind="reminder").count(), 1
        )
        self.assertTrue(
            MessageLog.objects.filter(
                customer=self.ali, dedupe_key=f"reminder:{reminder.pk}:service"
            ).exists()
        )
        reminder.refresh_from_db()
        self.assertIsNotNone(reminder.notified_at)
        # یک‌بار بیشتر ارسال نمی‌شود.
        self.assertEqual(Reminder.notify_due(today=future), 0)

    def test_rule_run_and_cooldown(self):
        rule = AutomationRule.objects.create(name="سرویس", trigger="service_due", template="نزدیک سرویس")
        run1 = self.client.post(f"/api/v1/auto/rules/{rule.id}/run/")
        self.assertEqual(run1.data["ran"], 1)
        run2 = self.client.post(f"/api/v1/auto/rules/{rule.id}/run/")
        self.assertEqual(run2.data["ran"], 0)
        self.assertEqual(run2.data["skipped"], 1)
        self.assertEqual(
            Notification.objects.filter(customer=self.ali, title="سرویس").count(), 1
        )

    def test_vehicle_ready_trigger(self):
        Reception.objects.create(customer=self.ali, vehicle=self.vehicle, km=4600, problem="x", status="ready")
        rule = AutomationRule.objects.create(name="آماده", trigger="vehicle_ready", template="آماده تحویل")
        run = self.client.post(f"/api/v1/auto/rules/{rule.id}/run/")
        self.assertEqual(run.data["ran"], 1)

    def test_customer_reads_own_only(self):
        Notification.objects.create(customer=self.ali, title="t1")
        other = Customer.objects.create(name="ب", mobile="09120000002")
        Notification.objects.create(customer=other, title="t2")
        user = User.objects.create_user("moshtari", password="x", user_type="customer")
        self.ali.user = user
        self.ali.save()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=user).key)
        res = self.client.get("/api/v1/auto/notifications/")
        self.assertEqual(res.data["count"], 1)

    def test_customer_reads_own_service_reminders_only(self):
        due = timezone.localdate() + timedelta(days=20)
        mine = Reminder.objects.create(
            customer=self.ali,
            vehicle=self.vehicle,
            kind="service",
            title="تعویض لنت",
            due_date=due,
            message="سرویس دوره‌ای تعویض لنت شما فرا رسیده است.",
        )
        other = Customer.objects.create(name="ب", mobile="09120000002")
        Reminder.objects.create(
            customer=other,
            kind="service",
            title="سرویس دیگر",
            due_date=due,
            message="x",
        )
        user = User.objects.create_user("moshtari2", password="x", user_type="customer")
        self.ali.user = user
        self.ali.save()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=user).key)

        res = self.client.get("/api/v1/auto/reminders/?kind=service&is_done=0")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["count"], 1)
        row = res.data["results"][0]
        self.assertEqual(row["title"], "تعویض لنت")
        self.assertEqual(row["days_left"], 20)
        self.assertGreaterEqual(row["total_days"], 1)

        # دسترسی به یادآوری مشتری دیگر و ساخت یادآوری ممنوع است.
        denied = self.client.get(f"/api/v1/auto/reminders/{Reminder.objects.get(customer=other).pk}/")
        self.assertEqual(denied.status_code, 404)
        create = self.client.post(
            "/api/v1/auto/reminders/",
            {"kind": "service", "message": "x"},
            format="json",
        )
        self.assertEqual(create.status_code, 403)

    def test_failed_executions_filter(self):
        rule = AutomationRule.objects.create(name="x", trigger="service_due", template="t")
        AutomationExecution.objects.create(rule=rule, action="a", success=False, error="boom")
        res = self.client.get("/api/v1/auto/executions/?failed=1")
        self.assertEqual(res.data["count"], 1)

    def test_customer_cannot_forge_notification(self):
        other = Customer.objects.create(name="ب", mobile="09120000002")
        user = User.objects.create_user("moshtari", password="x", user_type="customer")
        self.ali.user = user
        self.ali.save()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=user).key)
        res = self.client.post(
            "/api/v1/auto/notifications/",
            {"customer": other.id, "kind": "custom", "title": "جعلی", "body": "x"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["customer"], self.ali.id)
        mine = Notification.objects.get(customer=self.ali)
        res = self.client.patch(
            f"/api/v1/auto/notifications/{mine.id}/",
            {"customer": other.id, "is_read": True},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        mine.refresh_from_db()
        self.assertEqual(mine.customer_id, self.ali.id)
        self.assertTrue(mine.is_read)

class BulkReminderTest(APITestCase):
    def setUp(self):
        from integrations.models import MessageProvider

        u = User.objects.create_user("owner", password="x", user_type="owner")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        MessageProvider.objects.create(
            name="sms", kind="sms", is_active=True, config={"mode": "console"}
        )
        self.ali = Customer.objects.create(name="علی", mobile="09120000001")
        self.sara = Customer.objects.create(name="سارا", mobile="09120000002")
        self.reza = Customer.objects.create(name="رضا", mobile="")
        Vehicle.objects.create(customer=self.ali, brand="پژو", model="206", current_km=1000)
        Vehicle.objects.create(customer=self.sara, brand="پراید", model="131", current_km=1000)
        Vehicle.objects.create(customer=self.sara, brand="سمند", model="EF7", current_km=6000)
        self.future = (timezone.localdate() + timedelta(days=30)).isoformat()

    def test_bulk_selected_customers_creates_one_reminder_each(self):
        res = self.client.post(
            "/api/v1/auto/reminders/bulk/",
            {
                "customers": [self.ali.id, self.sara.id],
                "kind": "service",
                "due_date": self.future,
                "message": "یادآوری گروهی تست",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data["created"], 2)
        self.assertEqual(res.data["targeted"], 2)
        self.assertFalse(Reminder.objects.filter(customer=self.reza).exists())
        reminder = Reminder.objects.get(customer=self.ali)
        self.assertEqual(reminder.vehicle, Vehicle.objects.get(customer=self.ali))
        # مشتری دو خودرویی: یادآوری مشتری‌محور بدون انتخاب خودروی اشتباه.
        self.assertIsNone(Reminder.objects.get(customer=self.sara).vehicle)
        self.assertFalse(Notification.objects.filter(kind="reminder").exists())

        again = self.client.post(
            "/api/v1/auto/reminders/bulk/",
            {
                "customers": [self.ali.id, self.sara.id],
                "kind": "service",
                "due_date": self.future,
                "message": "یادآوری گروهی تست",
            },
            format="json",
        )
        self.assertEqual(again.data["created"], 0)
        self.assertEqual(again.data["skipped"], 2)

    def test_bulk_all_sends_immediately_and_skips_missing_mobile(self):
        from integrations.models import MessageLog

        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(
                "/api/v1/auto/reminders/bulk/",
                {"all": True, "message": "برای سرویس خودرو وقت بگیرید."},
                format="json",
            )
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data["created"], 3)
        self.assertEqual(res.data["notified"], 3)
        self.assertEqual(res.data["without_mobile"], 1)
        self.assertEqual(Notification.objects.filter(kind="reminder").count(), 3)
        self.assertEqual(MessageLog.objects.filter(dedupe_key__startswith="reminder:").count(), 2)

    def test_bulk_rejects_past_date(self):
        past = (timezone.localdate() - timedelta(days=1)).isoformat()
        res = self.client.post(
            "/api/v1/auto/reminders/bulk/",
            {"all": True, "due_date": past, "message": "x"},
            format="json",
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(Reminder.objects.count(), 0)

    def test_bulk_km_reminder_for_multi_vehicle_customer_is_due(self):
        res = self.client.post(
            "/api/v1/auto/reminders/bulk/",
            {
                "customers": [self.sara.id],
                "kind": "service",
                "due_km": 5000,
                "message": "سرویس نزدیک است.",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data["notified"], 1)
        self.assertTrue(Notification.objects.filter(customer=self.sara, kind="reminder").exists())


class DigestTest(APITestCase):
    def setUp(self):
        u = User.objects.create_user("owner", password="x", user_type="owner")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        self.ali = Customer.objects.create(name="ali", mobile="09120000001")

    def test_digest_creates_admin_notification_idempotent(self):
        r1 = self.client.post("/api/v1/auto/digest/send/")
        self.assertEqual(r1.status_code, 200)
        self.assertTrue(r1.data["created"])
        self.assertIn("receptions_today", r1.data.get("stats", {}) or {})
        r2 = self.client.post("/api/v1/auto/digest/send/")
        self.assertFalse(r2.data["created"])
        self.assertEqual(r2.data["notification"], r1.data["notification"])
        self.assertEqual(Notification.objects.filter(kind="digest").count(), 1)

    def test_digest_visible_to_staff_in_notifications(self):
        self.client.post("/api/v1/auto/digest/send/")
        res = self.client.get("/api/v1/auto/notifications/?kind=digest")
        self.assertEqual(res.data["count"], 1)

    def test_digest_sends_configured_channels_honestly(self):
        from unittest.mock import MagicMock, patch
        from integrations.models import MessageProvider

        MessageProvider.objects.create(
            name="tg", kind="telegram", is_active=True,
            config={"bot_token": "TOK", "admin_to": "777"},
        )
        m = MagicMock()
        m.status = 200
        m.read.return_value = b'{"ok": true}'
        m.__enter__.return_value = m
        m.__exit__.return_value = False
        with patch("urllib.request.urlopen", return_value=m):
            r = self.client.post("/api/v1/auto/digest/send/")
        self.assertEqual(r.data["channels"]["telegram"], "sent")
        self.assertIn("skipped", r.data["channels"]["sms"])
        self.assertIn("skipped", r.data["channels"]["bale"])

    def test_digest_sends_admin_sms_to_all_recipients(self):
        from unittest.mock import MagicMock, patch
        from integrations.models import MessageProvider

        MessageProvider.objects.create(
            name="sms", kind="sms", is_active=True,
            config={"api": "console", "admin_to": "09120000002, 09120000003"},
        )
        sent = MagicMock(status="sent")
        with patch("integrations.models.send_message", return_value=sent) as mocked:
            r = self.client.post("/api/v1/auto/digest/send/")
        self.assertEqual(r.data["channels"]["sms"], ["sent", "sent"])
        self.assertEqual(
            [call.kwargs["to"] for call in mocked.call_args_list],
            ["09120000002", "09120000003"],
        )

    def test_digest_owner_only(self):
        u = User.objects.create_user("shagerd", password="x", user_type="apprentice")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        res = self.client.post("/api/v1/auto/digest/send/")
        self.assertEqual(res.status_code, 403)


class MonthlyInspectionTest(APITestCase):
    def setUp(self):
        from accounts.models import Shop
        from integrations.models import MessageProvider

        u = User.objects.create_user("owner", password="x", user_type="owner")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        MessageProvider.objects.create(
            name="sms", kind="sms", is_active=True, config={"mode": "console"}
        )
        self.shop = Shop.objects.create(
            name="MobinMotor",
            slug="mobinmotor",
            inspection_enabled=True,
            inspection_start_date=timezone.localdate(),
            inspection_repeat_monthly=True,
        )
        self.ali = Customer.objects.create(name="علی", mobile="09120000001")
        self.sara = Customer.objects.create(name="سارا", mobile="09120000002")
        self.without_vehicle = Customer.objects.create(name="رضا", mobile="09120000003")
        Vehicle.objects.create(customer=self.ali, brand="پژو", model="206")
        Vehicle.objects.create(customer=self.sara, brand="پراید", model="131")

    def test_sends_once_per_customer_and_skips_customers_without_vehicle(self):
        from integrations.models import MessageLog

        r1 = self.client.post("/api/v1/auto/inspection/send/", {}, format="json")
        self.assertEqual(r1.status_code, 200, r1.data)
        self.assertEqual(r1.data["sent"], 2)
        self.assertEqual(r1.data["targeted"], 2)
        self.assertEqual(
            Notification.objects.filter(kind="campaign", title="بازدید رایگان ماهانه").count(), 2
        )
        self.assertEqual(MessageLog.objects.filter(dedupe_key__startswith="inspection:").count(), 2)
        self.assertFalse(MessageLog.objects.filter(customer=self.without_vehicle).exists())

        r2 = self.client.post("/api/v1/auto/inspection/send/", {"force": True}, format="json")
        self.assertEqual(r2.status_code, 200, r2.data)
        self.assertEqual(r2.data["sent"], 0)
        self.assertEqual(r2.data["skipped"], 2)
        self.assertEqual(
            Notification.objects.filter(kind="campaign", title="بازدید رایگان ماهانه").count(), 2
        )

    def test_disabled_shop_sends_nothing(self):
        from accounts.models import Shop

        Shop.objects.filter(pk=self.shop.pk).update(inspection_enabled=False)
        r = self.client.post("/api/v1/auto/inspection/send/", {"force": True}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["sent"], 0)
        self.assertEqual(Notification.objects.filter(kind="campaign").count(), 0)

    def test_repeat_monthly_sends_again_next_month(self):
        from automation.services import send_monthly_inspection
        from integrations.models import MessageLog

        r1 = self.client.post("/api/v1/auto/inspection/send/", {}, format="json")
        self.assertEqual(r1.data["sent"], 2)
        today = timezone.localdate()
        next_month = (today.replace(day=28) + timedelta(days=4)).replace(day=1)
        result = send_monthly_inspection(today=next_month)
        self.assertEqual(result["sent"], 2)
        ym = next_month.strftime("%Y-%m")
        self.assertEqual(
            MessageLog.objects.filter(dedupe_key__endswith=f"{ym}:{self.ali.id}").count(), 1
        )

    def test_without_repeat_sends_only_once_ever(self):
        from accounts.models import Shop
        from automation.services import send_monthly_inspection

        Shop.objects.filter(pk=self.shop.pk).update(inspection_repeat_monthly=False)
        r1 = self.client.post("/api/v1/auto/inspection/send/", {"force": True}, format="json")
        self.assertEqual(r1.data["sent"], 2)
        today = timezone.localdate()
        next_month = (today.replace(day=28) + timedelta(days=4)).replace(day=1)
        result = send_monthly_inspection(today=next_month)
        self.assertEqual(result["sent"], 0)
        self.assertEqual(result["skipped"], 2)

    def test_test_mode_sends_only_to_given_number(self):
        from integrations.models import MessageLog

        r = self.client.post(
            "/api/v1/auto/inspection/send/",
            {"test": True, "test_to": "09120000009"},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["sent"], 1)
        self.assertTrue(r.data["test"])
        logs = MessageLog.objects.filter(to="09120000009")
        self.assertEqual(logs.count(), 1)
        self.assertEqual(Notification.objects.filter(kind="campaign").count(), 0)
        self.assertFalse(MessageLog.objects.filter(customer__isnull=False).exists())


class RunAutomationCommandTest(TestCase):
    def test_digest_only_skips_reminders_and_customer_tasks(self):
        from io import StringIO
        from unittest.mock import patch

        from django.core.management import call_command

        with patch(
            "automation.management.commands.run_automation.send_daily_digest"
        ) as digest, patch(
            "automation.management.commands.run_automation.Reminder.generate_service_due"
        ) as generate:
            digest.return_value = {"created": True, "channels": {}}
            out = StringIO()
            call_command("run_automation", "--digest-only", stdout=out)
        digest.assert_called_once_with()
        generate.assert_not_called()
        self.assertIn("digest:", out.getvalue())
