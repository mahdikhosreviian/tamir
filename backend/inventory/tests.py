from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import (
    InventoryTransaction,
    Part,
    PartPriceHistory,
    PurchaseItem,
    PurchaseOrder,
    Supplier,
    TradePriceList,
)

User = get_user_model()


def auth(username="owner", user_type="owner"):
    u = User.objects.create_user(username, password="x", user_type=user_type)
    return Token.objects.create(user=u).key


class InventoryApiTest(APITestCase):
    def setUp(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token " + auth())
        self.part = Part.objects.create(name="لنت", sale_price=1000, purchase_price=700, min_stock=2)
        self.supplier = Supplier.objects.create(name="یدک")

    def test_purchase_receive_increases_stock(self):
        order = PurchaseOrder.objects.create(supplier=self.supplier, status="ordered")
        item = PurchaseItem.objects.create(order=order, part=self.part, qty=10, purchase_price=700)
        res = self.client.post(
            f"/api/v1/inventory/orders/{order.id}/receive/",
            {"lines": [{"item_id": item.id, "qty": 6}]},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["status"], "partial")
        self.part.refresh_from_db()
        self.assertEqual(self.part.stock, 6)

    def test_consume_reduces_stock(self):
        InventoryTransaction.apply(self.part, "purchase_in", 5, reason="init")
        res = self.client.post("/api/v1/inventory/consume/", {"part": self.part.id, "qty": 2}, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["stock"], 3)

    def test_over_consume_blocked(self):
        InventoryTransaction.apply(self.part, "purchase_in", 1, reason="init")
        res = self.client.post("/api/v1/inventory/consume/", {"part": self.part.id, "qty": 5}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_override_needs_reason(self):
        InventoryTransaction.apply(self.part, "purchase_in", 1, reason="init")
        res = self.client.post(
            "/api/v1/inventory/consume/",
            {"part": self.part.id, "qty": 5, "override": True},
            format="json",
        )
        self.assertEqual(res.status_code, 400)
        res = self.client.post(
            "/api/v1/inventory/consume/",
            {"part": self.part.id, "qty": 5, "override": True, "reason": "اضطرار"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["stock"], -4)

    def test_price_history_recorded(self):
        self.part.sale_price = 1200
        self.part.save()
        self.assertEqual(PartPriceHistory.objects.filter(part=self.part).count(), 1)

    def test_purchase_price_hidden(self):
        res = self.client.get(f"/api/v1/inventory/parts/{self.part.id}/")
        self.assertNotIn("purchase_price", res.data)

    def test_apprentice_cannot_see_suppliers(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token " + auth("shagerd", "apprentice"))
        res = self.client.get("/api/v1/inventory/suppliers/")
        self.assertEqual(res.status_code, 403)

    def test_customer_forbidden(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token " + auth("moshtari", "customer"))
        res = self.client.get("/api/v1/inventory/parts/")
        self.assertEqual(res.status_code, 403)

    def test_apprentice_hides_purchase_and_trade_prices(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token " + auth("shagerd", "apprentice"))
        res = self.client.get(f"/api/v1/inventory/parts/{self.part.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertNotIn("purchase_price", res.data)
        self.assertNotIn("trade_price", res.data)
        self.assertIn("sale_price", res.data)

    def test_apprentice_cannot_write_prices(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token " + auth("shagerd", "apprentice"))
        res = self.client.patch(
            f"/api/v1/inventory/parts/{self.part.id}/", {"sale_price": 9999}, format="json"
        )
        self.assertEqual(res.status_code, 403)
        res = self.client.patch(
            f"/api/v1/inventory/parts/{self.part.id}/", {"name": "لنت جدید"}, format="json"
        )
        self.assertEqual(res.status_code, 200)

    def test_apprentice_override_forbidden(self):
        InventoryTransaction.apply(self.part, "purchase_in", 1, reason="init")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + auth("shagerd", "apprentice"))
        res = self.client.post(
            "/api/v1/inventory/consume/",
            {"part": self.part.id, "qty": 5, "override": True, "reason": "اضطرار"},
            format="json",
        )
        self.assertEqual(res.status_code, 403)

    def test_trade_list_versioned_and_customer_readable(self):
        v1 = self.client.post(
            "/api/v1/inventory/trade-lists/",
            {"name": "اجرت", "version": 1, "effective_from": "2026-01-01"},
            format="json",
        )
        self.assertEqual(v1.status_code, 201)
        item = self.client.post(
            "/api/v1/inventory/trade-items/",
            {"price_list": v1.data["id"], "kind": "service", "title": "تعویض لنت", "price": 800000},
            format="json",
        )
        self.assertEqual(item.status_code, 201)
        v2 = self.client.post(
            "/api/v1/inventory/trade-lists/",
            {"name": "اجرت", "version": 2, "effective_from": "2026-06-01"},
            format="json",
        )
        self.assertEqual(v2.status_code, 201)
        # نسخه قبلی سر جایش است
        old = self.client.get(f"/api/v1/inventory/trade-lists/{v1.data['id']}/")
        self.assertEqual(old.status_code, 200)
        self.assertEqual(len(old.data["items"]), 1)
        # مشتری فقط خواندن
        self.client.credentials(HTTP_AUTHORIZATION="Token " + auth("moshtari", "customer"))
        res = self.client.get("/api/v1/inventory/trade-lists/")
        self.assertEqual(res.status_code, 200)
        denied = self.client.post(
            "/api/v1/inventory/trade-lists/",
            {"name": "x", "version": 1, "effective_from": "2026-01-01"},
            format="json",
        )
        self.assertEqual(denied.status_code, 403)

    def test_trade_item_origin_categories(self):
        lst = self.client.post(
            "/api/v1/inventory/trade-lists/",
            {"name": "قیمت صنفی", "version": 1, "effective_from": "2026-01-01"},
            format="json",
        )
        self.assertEqual(lst.status_code, 201)
        chinese = self.client.post(
            "/api/v1/inventory/trade-items/",
            {
                "price_list": lst.data["id"],
                "kind": "part",
                "origin": "chinese",
                "title": "لنت چینی",
                "price": 1200000,
            },
            format="json",
        )
        self.assertEqual(chinese.status_code, 201)
        self.assertEqual(chinese.data["origin"], "chinese")
        self.assertEqual(chinese.data["origin_label"], "چینی")

        default = self.client.post(
            "/api/v1/inventory/trade-items/",
            {
                "price_list": lst.data["id"],
                "kind": "service",
                "title": "دیاگ",
                "price": 300000,
            },
            format="json",
        )
        self.assertEqual(default.status_code, 201)
        self.assertEqual(default.data["origin"], "iranian")

        bad = self.client.post(
            "/api/v1/inventory/trade-items/",
            {
                "price_list": lst.data["id"],
                "kind": "service",
                "origin": "mars",
                "title": "نامعتبر",
                "price": 1,
            },
            format="json",
        )
        self.assertEqual(bad.status_code, 400)

    def test_seeded_trade_cars_by_origin(self):
        self.assertTrue(
            TradePriceList.objects.filter(name="MVM315", origin="chinese", version=1).exists()
        )
        self.assertTrue(
            TradePriceList.objects.filter(
                name="پژو ۲۰۶ تیپ ۲", origin="iranian", version=1
            ).exists()
        )

    def test_trade_item_inherits_car_origin(self):
        lst = self.client.post(
            "/api/v1/inventory/trade-lists/",
            {
                "name": "تست خودرو چینی",
                "version": 1,
                "effective_from": "2026-01-01",
                "origin": "chinese",
            },
            format="json",
        )
        self.assertEqual(lst.status_code, 201)
        item = self.client.post(
            "/api/v1/inventory/trade-items/",
            {
                "price_list": lst.data["id"],
                "title": "تعمیر موتور",
                "price": 1000000,
            },
            format="json",
        )
        self.assertEqual(item.status_code, 201)
        self.assertEqual(item.data["origin"], "chinese")
        self.assertEqual(item.data["vehicle_type"], "تست خودرو چینی")

    def test_customer_only_sees_active_trade_cars(self):
        active = TradePriceList.objects.create(
            name="خودروی فعال تست", version=1, effective_from="2026-01-01", is_active=True
        )
        inactive = TradePriceList.objects.create(
            name="خودروی غیرفعال تست", version=1, effective_from="2026-01-01", is_active=False
        )
        self.client.credentials(HTTP_AUTHORIZATION="Token " + auth("moshtari2", "customer"))
        res = self.client.get("/api/v1/inventory/trade-lists/", {"page_size": 200})
        self.assertEqual(res.status_code, 200)
        ids = [row["id"] for row in res.data["results"]]
        self.assertIn(active.id, ids)
        self.assertNotIn(inactive.id, ids)

    def test_transactions_and_price_history(self):
        InventoryTransaction.apply(self.part, "purchase_in", 5, reason="init")
        res = self.client.get("/api/v1/inventory/transactions/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["count"], 1)
        self.assertEqual(res.data["results"][0]["after"], 5)
        self.part.sale_price = 1200
        self.part.save()
        hist = self.client.get("/api/v1/inventory/price-history/")
        self.assertEqual(hist.status_code, 200)
        self.assertEqual(hist.data["count"], 1)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + auth("shagerd", "apprentice"))
        ok = self.client.get("/api/v1/inventory/transactions/")
        self.assertEqual(ok.status_code, 200)
        denied = self.client.get("/api/v1/inventory/price-history/")
        self.assertEqual(denied.status_code, 403)
