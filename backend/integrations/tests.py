from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from config.jalali import jalali_date
from customers.models import Customer
from finance.models import Invoice, Payment

from .models import MessageLog, MessageProvider

User = get_user_model()


class IntegrationsApiTest(APITestCase):
    def setUp(self):
        u = User.objects.create_user("owner", password="x", user_type="owner")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        self.customer = Customer.objects.create(name="علی", mobile="09120000001")

    def test_send_without_provider_fails_logged(self):
        res = self.client.post(
            "/api/v1/integrate/logs/send/",
            {"channel": "sms", "customer": self.customer.id, "body": "سلام"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["status"], "failed")
        self.assertEqual(MessageLog.objects.count(), 1)

    def test_send_with_provider_and_retry(self):
        MessageProvider.objects.create(name="kavenegar", kind="sms", is_active=True)
        res = self.client.post(
            "/api/v1/integrate/logs/send/",
            {"channel": "sms", "customer": self.customer.id, "body": "سلام"},
            format="json",
        )
        self.assertEqual(res.data["status"], "sent")

    def test_payment_intent_confirm_idempotent(self):
        inv = Invoice.objects.create(customer=self.customer)
        self.client.post(
            "/api/v1/finance/items/",
            {"invoice": inv.id, "kind": "service", "title": "اجرت", "qty": 1, "unit_price": 500000},
            format="json",
        )
        self.client.post(f"/api/v1/finance/invoices/{inv.id}/finalize/")
        intent = self.client.post(
            "/api/v1/integrate/intents/",
            {"invoice": inv.id, "amount": 500000, "ref": "pay-1"},
            format="json",
        )
        self.assertEqual(intent.status_code, 201)
        c1 = self.client.post(f"/api/v1/integrate/intents/{intent.data['id']}/confirm/")
        c2 = self.client.post(f"/api/v1/integrate/intents/{intent.data['id']}/confirm/")
        self.assertEqual(c1.status_code, 200)
        self.assertEqual(c2.status_code, 200)
        self.assertEqual(Payment.objects.filter(invoice=inv).count(), 1)
        inv.refresh_from_db()
        self.assertEqual(inv.paid_amount, 500000)

    def test_apprentice_forbidden(self):
        u = User.objects.create_user("shagerd", password="x", user_type="apprentice")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        res = self.client.get("/api/v1/integrate/providers/")
        self.assertEqual(res.status_code, 403)


class RealProviderTest(APITestCase):
    def setUp(self):
        u = User.objects.create_user("owner", password="x", user_type="owner")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        self.customer = Customer.objects.create(name="علی", mobile="09120000001")

    def _fake_ok(self, payload=None):
        from unittest.mock import MagicMock

        m = MagicMock()
        m.status = 200
        m.read.return_value = b'{"ok": true}'
        m.__enter__.return_value = m
        m.__exit__.return_value = False
        return m

    def test_telegram_real_send_success(self):
        from unittest.mock import patch

        MessageProvider.objects.create(
            name="tg", kind="telegram", is_active=True,
            config={"bot_token": "TOK123", "admin_to": "999"},
        )
        with patch("urllib.request.urlopen", return_value=self._fake_ok()) as uo:
            res = self.client.post(
                "/api/v1/integrate/logs/send/",
                {"channel": "telegram", "to": "999", "body": "سلام"},
                format="json",
            )
        self.assertEqual(res.data["status"], "sent")
        called_url = uo.call_args[0][0].full_url
        self.assertIn("api.telegram.org", called_url)
        self.assertIn("TOK123", called_url)

    def test_smsir_real_send_success(self):
        import json
        from unittest.mock import MagicMock, patch

        MessageProvider.objects.create(
            name="smsir", kind="sms", is_active=True,
            config={"api_key": "KEY123", "line_number": "30001234", "api": "smsir"},
        )
        m = MagicMock()
        m.status = 200
        m.read.return_value = b'{"status":1,"message":"ok"}'
        m.__enter__.return_value = m
        m.__exit__.return_value = False
        with patch("urllib.request.urlopen", return_value=m) as uo:
            res = self.client.post(
                "/api/v1/integrate/logs/send/",
                {"channel": "sms", "to": "09120000001", "body": "سلام"},
                format="json",
            )
        self.assertEqual(res.data["status"], "sent")
        req = uo.call_args[0][0]
        self.assertIn("https://api.sms.ir/v1/send/bulk", req.full_url)
        sent = json.loads(req.data.decode("utf-8"))
        self.assertEqual(sent["mobiles"], ["09120000001"])
        self.assertEqual(sent["lineNumber"], 30001234)
        self.assertEqual(sent["messageText"], "سلام")
        headers = {k.lower(): v for k, v in req.header_items()}
        self.assertEqual(headers["x-api-key"], "KEY123")

    def test_telegram_failure_redacts_token(self):
        from unittest.mock import patch

        MessageProvider.objects.create(
            name="tg", kind="telegram", is_active=True, config={"bot_token": "SECRETTOK"}
        )
        with patch("urllib.request.urlopen", side_effect=Exception("boom SECRETTOK net")):
            res = self.client.post(
                "/api/v1/integrate/logs/send/",
                {"channel": "telegram", "to": "999", "body": "سلام"},
                format="json",
            )
        self.assertEqual(res.data["status"], "failed")
        self.assertNotIn("SECRETTOK", res.data["error"])
        self.assertIn("***", res.data["error"])

    def test_retry_actually_redelivers(self):
        from unittest.mock import patch

        MessageProvider.objects.create(
            name="tg", kind="telegram", is_active=True,
            config={"bot_token": "TOK", "admin_to": "1"},
        )
        log = MessageLog.objects.create(channel="telegram", to="1", body="x", status="failed")
        with patch("urllib.request.urlopen", return_value=self._fake_ok()):
            res = self.client.post(f"/api/v1/integrate/logs/{log.id}/retry/")
        self.assertEqual(res.data["status"], "sent")

    def test_provider_config_writeonly(self):
        MessageProvider.objects.create(
            name="tg", kind="telegram", is_active=True, config={"bot_token": "TOK"}
        )
        res = self.client.get("/api/v1/integrate/providers/")
        row = [r for r in res.data["results"] if r["name"] == "tg"][0]
        self.assertNotIn("config", row)
        self.assertNotIn("TOK", str(row))
        self.assertTrue(row["configured"])


class BotLinkTest(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", password="x", user_type="owner")
        self.customer = Customer.objects.create(name="c1", mobile="09120000001")
        MessageProvider.objects.create(
            name="tg", kind="telegram", is_active=True,
            config={"bot_token": "TOK", "webhook_secret": "SEC123", "mode": "real"},
        )

    def _fake_send(self, calls):
        from unittest.mock import MagicMock

        def _fake(req, timeout=10):
            import json

            calls.append(json.loads(req.data.decode("utf-8")))
            m = MagicMock()
            m.status = 200
            m.read.return_value = b'{"ok": true}'
            m.__enter__.return_value = m
            m.__exit__.return_value = False
            return m

        return _fake

    def test_contact_links_chat_to_customer(self):
        from unittest.mock import patch

        calls = []
        update = {"message": {"chat": {"id": 111}, "contact": {"phone_number": "+989120000001"}}}
        with patch("urllib.request.urlopen", side_effect=self._fake_send(calls)):
            res = self.client.post(
                "/api/v1/integrate/bots/telegram/SEC123/webhook/", update, format="json"
            )
        self.assertEqual(res.status_code, 200)
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.telegram_chat_id, "111")
        self.assertTrue(calls)  # reply sent

    def test_text_number_links_too(self):
        from unittest.mock import patch

        calls = []
        update = {"message": {"chat": {"id": 222}, "text": "09120000001"}}
        with patch("urllib.request.urlopen", side_effect=self._fake_send(calls)):
            self.client.post("/api/v1/integrate/bots/telegram/SEC123/webhook/", update, format="json")
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.telegram_chat_id, "222")

    def test_unknown_number_no_link(self):
        from unittest.mock import patch

        calls = []
        update = {"message": {"chat": {"id": 333}, "text": "09129999999"}}
        with patch("urllib.request.urlopen", side_effect=self._fake_send(calls)):
            res = self.client.post(
                "/api/v1/integrate/bots/telegram/SEC123/webhook/", update, format="json"
            )
        self.assertEqual(res.status_code, 200)
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.telegram_chat_id, "")

    def test_bad_secret_404(self):
        res = self.client.post(
            "/api/v1/integrate/bots/telegram/WRONG/webhook/",
            {"message": {"chat": {"id": 1}, "text": "/start"}},
            format="json",
        )
        self.assertEqual(res.status_code, 404)

    def test_send_uses_linked_chat_id(self):
        from .models import send_message

        self.customer.telegram_chat_id = "555"
        self.customer.save()
        MessageProvider.objects.create(name="c", kind="telegram", is_active=True)
        # console provider (no config) → stdout + sent, to resolved from link
        log = send_message("telegram", "hi", customer=self.customer)
        self.assertEqual(log.status, "sent")
        self.assertEqual(log.to, "555")

    def test_send_without_link_fails_honestly(self):
        from .models import send_message

        MessageProvider.objects.create(name="c", kind="telegram", is_active=True)
        log = send_message("telegram", "hi", customer=self.customer)
        self.assertEqual(log.status, "failed")


class JalaliDateTest(SimpleTestCase):
    def test_known_dates(self):
        from datetime import date

        self.assertEqual(jalali_date(date(2026, 11, 29)), "1405/09/08")
        self.assertEqual(jalali_date(date(2026, 3, 21)), "1405/01/01")
        self.assertEqual(jalali_date(date(2025, 3, 20)), "1403/12/30")
        self.assertEqual(jalali_date(None), "")
