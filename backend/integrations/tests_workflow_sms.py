from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from customers.models import Customer
from integrations.models import MessageLog, MessageProvider, send_message, send_otp
from receptions.models import Reception
from repairs.models import RepairOrder
from vehicles.models import Vehicle

User = get_user_model()
TEST_MOBILE = "09130243779"


class WorkflowSmsTest(APITestCase):
    def setUp(self):
        MessageProvider.objects.create(
            name="console-sms", kind="sms", is_active=True, config={"mode": "console"}
        )
        owner = User.objects.create_user("owner", password="x", user_type="owner")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=owner).key)
        self.customer = Customer.objects.create(name="Test Customer", mobile=TEST_MOBILE)
        self.vehicle = Vehicle.objects.create(customer=self.customer, brand="Samand", model="Sefid")

    def sms_logs(self):
        return MessageLog.objects.filter(channel="sms", customer=self.customer)

    def create_reception(self):
        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(
                "/api/v1/receptions/",
                {
                    "customer": self.customer.id,
                    "vehicle": self.vehicle.id,
                    "km": 1000,
                    "problem": "test",
                },
                format="json",
            )
        self.assertEqual(res.status_code, 201)
        return Reception.objects.get(pk=res.data["id"])

    def set_status(self, reception, status, **extra):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(
                f"/api/v1/receptions/{reception.id}/status/",
                {"status": status, **extra},
                format="json",
            )

    def test_reception_and_every_stage_sends_one_sms(self):
        reception = self.create_reception()
        self.assertEqual(self.sms_logs().count(), 1)
        self.assertIn(reception.number, self.sms_logs().first().body)
        self.assertEqual(self.sms_logs().first().to, TEST_MOBILE)

        for status in ("diagnosis", "repair", "testing"):
            self.assertEqual(self.set_status(reception, status).status_code, 200)

        repair = RepairOrder.objects.get(reception=reception)
        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(
                f"/api/v1/repair-orders/{repair.id}/test/",
                {"passed": True, "result": "ok"},
                format="json",
            )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.sms_logs().count(), 5)  # reception + 3 status + ready

        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(f"/api/v1/receptions/{reception.id}/deliver/", {}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.sms_logs().count(), 6)
        keys = list(self.sms_logs().values_list("dedupe_key", flat=True))
        self.assertEqual(len(keys), len(set(keys)))

    def test_repeated_transition_does_not_resend(self):
        reception = self.create_reception()
        self.assertEqual(self.set_status(reception, "diagnosis").status_code, 200)
        before = self.sms_logs().count()
        self.assertEqual(self.set_status(reception, "diagnosis").status_code, 200)
        self.assertEqual(self.sms_logs().count(), before)

    def test_appointment_create_and_accept_sends_sms(self):
        with self.captureOnCommitCallbacks(execute=True):
            res = self.client.post(
                "/api/v1/appointments/",
                {
                    "customer": self.customer.id,
                    "vehicle": self.vehicle.id,
                    "service": "general",
                    "date": "2026-12-01",
                    "time": "10:00",
                },
                format="json",
            )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(self.sms_logs().count(), 1)

        with self.captureOnCommitCallbacks(execute=True):
            ok = self.client.post(
                f"/api/v1/appointments/{res.data['id']}/accept/", {}, format="json"
            )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(self.sms_logs().count(), 2)

        with self.captureOnCommitCallbacks(execute=True):
            again = self.client.post(
                f"/api/v1/appointments/{res.data['id']}/accept/", {}, format="json"
            )
        self.assertEqual(again.status_code, 200)
        self.assertEqual(self.sms_logs().count(), 2)

    def test_estimate_notify_and_approval_sms(self):
        reception = self.create_reception()
        estimate = self.client.post(
            "/api/v1/panel/estimates/",
            {"reception": reception.id, "vehicle": self.vehicle.id},
            format="json",
        )
        self.assertEqual(estimate.status_code, 201)
        estimate_id = estimate.data["id"]
        line = self.client.post(
            "/api/v1/panel/estimate-lines/",
            {
                "estimate": estimate_id,
                "kind": "service",
                "title": "test",
                "qty": 1,
                "unit_price": 100000,
            },
            format="json",
        )
        self.assertEqual(line.status_code, 201)

        notify = self.client.post(f"/api/v1/panel/estimates/{estimate_id}/notify/", {}, format="json")
        self.assertEqual(notify.status_code, 200)
        self.assertTrue(notify.data["sent"])
        self.assertEqual(self.sms_logs().count(), 2)  # reception + estimate

        # ارسال دوباره همان برآورد پیامک تکراری نمی‌فرستد.
        notify2 = self.client.post(f"/api/v1/panel/estimates/{estimate_id}/notify/", {}, format="json")
        self.assertEqual(notify2.status_code, 200)
        self.assertEqual(self.sms_logs().count(), 2)

        with self.captureOnCommitCallbacks(execute=True):
            approval = self.client.post(
                "/api/v1/panel/approvals/",
                {"estimate": estimate_id, "decision": "approved"},
                format="json",
            )
        self.assertEqual(approval.status_code, 201)
        self.assertEqual(self.sms_logs().count(), 3)

    def test_invoice_finalize_and_payment_sends_sms(self):
        reception = self.create_reception()
        invoice = self.client.post(
            "/api/v1/finance/invoices/",
            {
                "customer": self.customer.id,
                "vehicle": self.vehicle.id,
                "reception": reception.id,
            },
            format="json",
        )
        self.assertEqual(invoice.status_code, 201)
        invoice_id = invoice.data["id"]
        item = self.client.post(
            "/api/v1/finance/items/",
            {
                "invoice": invoice_id,
                "kind": "service",
                "title": "test",
                "qty": 1,
                "unit_price": 100000,
            },
            format="json",
        )
        self.assertEqual(item.status_code, 201)

        with self.captureOnCommitCallbacks(execute=True):
            finalize = self.client.post(f"/api/v1/finance/invoices/{invoice_id}/finalize/")
        self.assertEqual(finalize.status_code, 200)
        self.assertEqual(self.sms_logs().count(), 2)  # reception + invoice

        with self.captureOnCommitCallbacks(execute=True):
            payment = self.client.post(
                "/api/v1/finance/payments/",
                {"invoice": invoice_id, "amount": 40000, "method": "card", "key": "test-pay-1"},
                format="json",
            )
        self.assertEqual(payment.status_code, 201)
        self.assertEqual(self.sms_logs().count(), 3)

        # همان کلید پرداخت دوباره = بدون پرداخت و پیامک تکراری.
        with self.captureOnCommitCallbacks(execute=True):
            again = self.client.post(
                "/api/v1/finance/payments/",
                {"invoice": invoice_id, "amount": 40000, "method": "card", "key": "test-pay-1"},
                format="json",
            )
        self.assertEqual(again.status_code, 201)
        self.assertEqual(self.sms_logs().count(), 3)


class OtpSmsTest(APITestCase):
    def test_otp_uses_verify_template_when_configured(self):
        MessageProvider.objects.create(
            name="smsir",
            kind="sms",
            is_active=True,
            config={
                "api": "smsir",
                "api_key": "test-key",
                "line_number": "500032565562514",
                "mode": "real",
                "otp_template_id": 12345,
                "otp_param_name": "CODE",
            },
        )
        with patch(
            "integrations.models._http_post_json",
            return_value=(200, {"status": 1, "message": "ok", "data": {"messageId": 777}}),
        ) as post:
            log = send_otp(TEST_MOBILE, "123456")
        self.assertEqual(log.status, "sent")
        self.assertEqual(log.provider_ref, "777")
        url = post.call_args.args[0]
        payload = post.call_args.args[1]
        self.assertTrue(url.endswith("/v1/send/verify"))
        self.assertEqual(payload["templateId"], 12345)
        self.assertEqual(payload["parameters"][0]["value"], "123456")
        self.assertEqual(payload["mobile"], TEST_MOBILE)

    def test_bulk_blacklist_is_reported_as_failure(self):
        MessageProvider.objects.create(
            name="smsir",
            kind="sms",
            is_active=True,
            config={
                "api": "smsir",
                "api_key": "test-key",
                "line_number": "500032565562514",
                "mode": "real",
            },
        )
        with patch(
            "integrations.models._http_post_json",
            return_value=(
                200,
                {"status": 1, "message": "ok", "data": {"packId": "p", "messageIds": [0]}},
            ),
        ):
            log = send_message("sms", "test", to=TEST_MOBILE)
        self.assertEqual(log.status, "failed")
        self.assertIn("لیست سیاه", log.error)

    def test_bulk_success_stores_message_id(self):
        MessageProvider.objects.create(
            name="smsir",
            kind="sms",
            is_active=True,
            config={
                "api": "smsir",
                "api_key": "test-key",
                "line_number": "500032565562514",
                "mode": "real",
            },
        )
        with patch(
            "integrations.models._http_post_json",
            return_value=(
                200,
                {"status": 1, "message": "ok", "data": {"packId": "p", "messageIds": [12345]}},
            ),
        ):
            log = send_message("sms", "test", to=TEST_MOBILE)
        self.assertEqual(log.status, "sent")
        self.assertEqual(log.provider_ref, "12345")
