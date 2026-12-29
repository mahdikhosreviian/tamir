from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from customers.models import Customer

from .models import Expense, Invoice, Payment

User = get_user_model()


def auth(username="owner", user_type="owner"):
    u = User.objects.create_user(username, password="x", user_type=user_type)
    return Token.objects.create(user=u).key


class FinanceApiTest(APITestCase):
    def setUp(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token " + auth())
        self.customer = Customer.objects.create(name="علی", mobile="09120000001")

    def make_invoice(self, items=(("اجرت", 1, 4000000), ("لنت", 1, 1000000)), discount=500000):
        res = self.client.post(
            "/api/v1/finance/invoices/",
            {"customer": self.customer.id, "discount": discount},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        inv_id = res.data["id"]
        for title, qty, price in items:
            r = self.client.post(
                "/api/v1/finance/items/",
                {"invoice": inv_id, "kind": "service", "title": title, "qty": qty, "unit_price": price},
                format="json",
            )
            self.assertEqual(r.status_code, 201)
        return inv_id

    def test_totals_snapshot(self):
        inv_id = self.make_invoice()
        res = self.client.get(f"/api/v1/finance/invoices/{inv_id}/")
        self.assertEqual(res.data["subtotal"], 5000000)
        self.assertEqual(res.data["total"], 4500000)
        self.assertEqual(res.data["balance"], 4500000)

    def test_finalize_locks_editing(self):
        inv_id = self.make_invoice()
        self.client.post(f"/api/v1/finance/invoices/{inv_id}/finalize/")
        from accounts.models import AuditLog

        self.assertTrue(
            AuditLog.objects.filter(action="invoice.finalize", object_ref=f"invoice:{inv_id}").exists()
        )
        res = self.client.patch(f"/api/v1/finance/invoices/{inv_id}/", {"discount": 0}, format="json")
        self.assertEqual(res.status_code, 400)
        item = self.client.post(
            "/api/v1/finance/items/",
            {"invoice": inv_id, "kind": "service", "title": "x", "qty": 1, "unit_price": 1},
            format="json",
        )
        self.assertEqual(item.status_code, 400)

    def test_multi_payment_and_balance(self):
        inv_id = self.make_invoice()
        self.client.post(f"/api/v1/finance/invoices/{inv_id}/finalize/")
        self.client.post(
            "/api/v1/finance/payments/", {"invoice": inv_id, "amount": 2000000, "method": "card"}, format="json"
        )
        self.client.post(
            "/api/v1/finance/payments/", {"invoice": inv_id, "amount": 2500000, "method": "cash"}, format="json"
        )
        res = self.client.get(f"/api/v1/finance/invoices/{inv_id}/")
        self.assertEqual(res.data["paid_amount"], 4500000)
        self.assertEqual(res.data["balance"], 0)
        self.assertEqual(res.data["status"], "paid")

    def test_idempotent_payment(self):
        inv_id = self.make_invoice()
        self.client.post(f"/api/v1/finance/invoices/{inv_id}/finalize/")
        p1 = self.client.post(
            "/api/v1/finance/payments/",
            {"invoice": inv_id, "amount": 1000000, "key": "idem-1"},
            format="json",
        )
        p2 = self.client.post(
            "/api/v1/finance/payments/",
            {"invoice": inv_id, "amount": 1000000, "key": "idem-1"},
            format="json",
        )
        self.assertEqual(p1.status_code, 201)
        self.assertEqual(p2.status_code, 201)
        self.assertEqual(Payment.objects.filter(invoice_id=inv_id).count(), 1)

    def test_cancel_and_summary(self):
        inv_id = self.make_invoice()
        self.client.post(f"/api/v1/finance/invoices/{inv_id}/finalize/")
        self.client.post(f"/api/v1/finance/invoices/{inv_id}/cancel/")
        res = self.client.post(
            "/api/v1/finance/payments/", {"invoice": inv_id, "amount": 100}, format="json"
        )
        self.assertEqual(res.status_code, 400)
        Expense.objects.create(category="other", amount=500000, date="2026-10-07")
        s = self.client.get("/api/v1/finance/summary/")
        self.assertEqual(s.status_code, 200)
        self.assertIn("profit_today", s.data)

    def test_apprentice_forbidden(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token " + auth("shagerd", "apprentice"))
        res = self.client.get("/api/v1/finance/invoices/")
        self.assertEqual(res.status_code, 403)

    def test_idempotency_mismatch_rejected(self):
        inv_id = self.make_invoice()
        self.client.post(f"/api/v1/finance/invoices/{inv_id}/finalize/")
        ok = self.client.post(
            "/api/v1/finance/payments/",
            {"invoice": inv_id, "amount": 1000000, "key": "idem-x"},
            format="json",
        )
        self.assertEqual(ok.status_code, 201)
        other = self.make_invoice()
        bad_amount = self.client.post(
            "/api/v1/finance/payments/",
            {"invoice": inv_id, "amount": 2000000, "key": "idem-x"},
            format="json",
        )
        self.assertEqual(bad_amount.status_code, 400)
        bad_invoice = self.client.post(
            "/api/v1/finance/payments/",
            {"invoice": other, "amount": 1000000, "key": "idem-x"},
            format="json",
        )
        self.assertEqual(bad_invoice.status_code, 400)
        self.assertEqual(Payment.objects.filter(key="idem-x").count(), 1)

    def test_overpayment_rejected(self):
        inv_id = self.make_invoice()  # total 4500000
        self.client.post(f"/api/v1/finance/invoices/{inv_id}/finalize/")
        res = self.client.post(
            "/api/v1/finance/payments/",
            {"invoice": inv_id, "amount": 99999999, "method": "card"},
            format="json",
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(Payment.objects.filter(invoice_id=inv_id).count(), 0)

    def test_cancel_with_payment_blocked(self):
        inv_id = self.make_invoice()
        self.client.post(f"/api/v1/finance/invoices/{inv_id}/finalize/")
        self.client.post(
            "/api/v1/finance/payments/", {"invoice": inv_id, "amount": 1000000}, format="json"
        )
        res = self.client.post(f"/api/v1/finance/invoices/{inv_id}/cancel/")
        self.assertEqual(res.status_code, 400)

    def test_status_patch_ignored(self):
        inv_id = self.make_invoice()
        res = self.client.patch(
            f"/api/v1/finance/invoices/{inv_id}/", {"status": "paid"}, format="json"
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["status"], "draft")

    def test_item_patch_on_issued_blocked(self):
        inv_id = self.make_invoice()
        item_id = self.client.get(f"/api/v1/finance/invoices/{inv_id}/").data["items"][0]["id"]
        self.client.post(f"/api/v1/finance/invoices/{inv_id}/finalize/")
        res = self.client.patch(
            f"/api/v1/finance/items/{item_id}/", {"unit_price": 1}, format="json"
        )
        self.assertEqual(res.status_code, 400)
