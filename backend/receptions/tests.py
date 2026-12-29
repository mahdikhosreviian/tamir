import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from customers.models import Customer
from repairs.models import RepairOrder
from vehicles.models import MileageEvent, Vehicle

from .models import Reception, ReceptionPhoto

User = get_user_model()


def make_staff(username="owner", user_type="owner"):
    u = User.objects.create_user(username, password="x", user_type=user_type)
    token = Token.objects.create(user=u)
    return u, token


class ReceptionApiTest(APITestCase):
    def setUp(self):
        _, token = make_staff()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token.key)
        self.customer = Customer.objects.create(name="علی", mobile="09120000001")
        self.vehicle = Vehicle.objects.create(customer=self.customer, brand="پژو", model="206")

    def create_reception(self, vehicle=None, km=5000, problem="صدا"):
        return self.client.post(
            "/api/v1/receptions/",
            {
                "customer": self.customer.id,
                "vehicle": (vehicle or self.vehicle).id,
                "km": km,
                "problem": problem,
            },
            format="json",
        )

    def set_status(self, reception_id, status, **extra):
        return self.client.post(
            f"/api/v1/receptions/{reception_id}/status/",
            {"status": status, **extra},
            format="json",
        )

    def repair_of(self, reception_id):
        return RepairOrder.objects.get(reception_id=reception_id)

    def drive_to_testing(self, reception_id):
        self.assertEqual(self.set_status(reception_id, "diagnosis").status_code, 200)
        self.assertEqual(self.set_status(reception_id, "repair").status_code, 200)
        self.assertEqual(self.set_status(reception_id, "testing").status_code, 200)

    def test_create_reception_30s_flow(self):
        res = self.create_reception(km=145200)
        self.assertEqual(res.status_code, 201)
        self.assertTrue(res.data["number"].startswith("REC-"))
        self.assertEqual(MileageEvent.objects.filter(vehicle=self.vehicle, source="reception").count(), 1)
        self.vehicle.refresh_from_db()
        self.assertEqual(self.vehicle.current_km, 145200)
        self.assertEqual(self.vehicle.status, Vehicle.IN_SHOP)
        self.assertIsNotNone(res.data["repair_id"])
        self.assertIsNotNone(res.data["repair_number"])

        repair = self.repair_of(res.data["id"])
        self.assertEqual(repair.status, "waiting")
        self.assertEqual(repair.vehicle_id, self.vehicle.id)

    def test_reception_repair_order_is_single_and_idempotent(self):
        res = self.create_reception()
        self.assertEqual(res.status_code, 201)
        self.assertEqual(RepairOrder.objects.filter(reception_id=res.data["id"]).count(), 1)
        duplicate = self.client.post(
            "/api/v1/repair-orders/",
            {"reception": res.data["id"], "vehicle": self.vehicle.id, "title": "دوباره"},
            format="json",
        )
        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(RepairOrder.objects.filter(reception_id=res.data["id"]).count(), 1)

    def test_lower_km_rejected(self):
        MileageEvent.objects.create(vehicle=self.vehicle, km=100000, source="reception")
        res = self.create_reception(km=90000)
        self.assertEqual(res.status_code, 400)

    def test_valid_transition(self):
        rec = self.create_reception().data
        res = self.set_status(rec["id"], "diagnosis")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["status"], "diagnosis")
        repair = self.repair_of(rec["id"])
        self.assertEqual(repair.status, "waiting")
        self.assertEqual(repair.status_events.count(), 2)

    def test_invalid_transition_blocked(self):
        rec = self.create_reception().data
        res = self.set_status(rec["id"], "ready")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(Reception.objects.get(pk=rec["id"]).status, "reception")

    def test_waiting_part_details_and_sync(self):
        rec = self.create_reception().data
        self.set_status(rec["id"], "diagnosis")
        self.set_status(rec["id"], "repair")
        bad_date = self.set_status(rec["id"], "waiting_part", reason="سفارش", part_eta="فردا")
        self.assertEqual(bad_date.status_code, 400)

        res = self.set_status(
            rec["id"], "waiting_part",
            reason="سفارش داده شد", part_name="لنت ترمز", part_eta="2026-11-01",
        )
        self.assertEqual(res.status_code, 200)
        repair = self.repair_of(rec["id"])
        self.assertEqual(repair.status, "waiting_part")
        self.assertEqual(repair.part_name, "لنت ترمز")
        self.assertEqual(repair.waiting_reason, "سفارش داده شد")
        self.assertEqual(repair.part_eta.isoformat(), "2026-11-01")
        self.assertIsNotNone(repair.waiting_since)
        self.vehicle.refresh_from_db()
        self.assertEqual(self.vehicle.status, Vehicle.WAITING_PART)

        back = self.set_status(rec["id"], "repair")
        self.assertEqual(back.status_code, 200)
        repair.refresh_from_db()
        self.assertEqual(repair.part_name, "")
        self.assertIsNone(repair.waiting_since)
        self.vehicle.refresh_from_db()
        self.assertEqual(self.vehicle.status, Vehicle.IN_SHOP)

    def test_test_and_delivery_gating(self):
        rec = self.create_reception().data
        self.drive_to_testing(rec["id"])
        repair = self.repair_of(rec["id"])

        blocked = self.set_status(rec["id"], "ready")
        self.assertEqual(blocked.status_code, 400)

        tested = self.client.post(
            f"/api/v1/repair-orders/{repair.id}/test/",
            {"passed": True, "result": "تست ترمز و موتور"},
            format="json",
        )
        self.assertEqual(tested.status_code, 200)
        self.assertEqual(tested.data["test_passed"], True)
        self.assertEqual(tested.data["status"], "ready")
        self.assertEqual(Reception.objects.get(pk=rec["id"]).status, "ready")
        self.vehicle.refresh_from_db()
        self.assertEqual(self.vehicle.status, Vehicle.READY)

        delivered = self.client.post(f"/api/v1/receptions/{rec['id']}/deliver/", {}, format="json")
        self.assertEqual(delivered.status_code, 200)
        self.assertEqual(delivered.data["status"], "delivered")
        repair.refresh_from_db()
        self.assertEqual(repair.status, "delivered")
        self.assertIsNotNone(repair.ended_at)
        self.vehicle.refresh_from_db()
        self.assertEqual(self.vehicle.status, Vehicle.DELIVERED)

    def test_failed_test_returns_to_repair(self):
        rec = self.create_reception().data
        self.drive_to_testing(rec["id"])
        repair = self.repair_of(rec["id"])
        res = self.client.post(
            f"/api/v1/repair-orders/{repair.id}/test/",
            {"passed": False, "result": "لرزش در ترمز"},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["status"], "in_progress")
        self.assertFalse(res.data["test_passed"])
        self.assertEqual(res.data["test_result"], "لرزش در ترمز")
        self.assertEqual(Reception.objects.get(pk=rec["id"]).status, "repair")
        self.assertEqual(self.set_status(rec["id"], "ready").status_code, 400)

    def test_delivery_owner_only(self):
        rec = self.create_reception().data
        self.drive_to_testing(rec["id"])
        repair = self.repair_of(rec["id"])
        self.client.post(
            f"/api/v1/repair-orders/{repair.id}/test/",
            {"passed": True, "result": "اوکی"},
            format="json",
        )
        _, token = make_staff("shagerd_deliver", "apprentice")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token.key)
        forbidden = self.client.post(f"/api/v1/receptions/{rec['id']}/deliver/", {}, format="json")
        self.assertEqual(forbidden.status_code, 403)
        direct = self.set_status(rec["id"], "delivered")
        self.assertEqual(direct.status_code, 403)
        self.assertEqual(Reception.objects.get(pk=rec["id"]).status, "ready")

    def test_test_endpoint_requires_testing_stage(self):
        rec = self.create_reception().data
        repair = self.repair_of(rec["id"])
        not_testing = self.client.post(
            f"/api/v1/repair-orders/{repair.id}/test/",
            {"passed": True, "result": "x"},
            format="json",
        )
        self.assertEqual(not_testing.status_code, 400)
        self.drive_to_testing(rec["id"])
        empty = self.client.post(
            f"/api/v1/repair-orders/{repair.id}/test/",
            {"passed": True, "result": "  "},
            format="json",
        )
        self.assertEqual(empty.status_code, 400)

    def test_active_endpoint_and_search(self):
        rec = self.create_reception().data
        other_customer = Customer.objects.create(name="ب", mobile="09120000002")
        other_vehicle = Vehicle.objects.create(customer=other_customer, brand="x", model="y")
        Reception.objects.create(
            customer=other_customer, vehicle=other_vehicle, km=10, problem="تحویل‌شده",
            status="delivered",
        )
        res = self.client.get("/api/v1/receptions/active/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["count"], 1)
        row = res.data["results"][0]
        self.assertEqual(row["id"], rec["id"])
        self.assertIsNotNone(row["repair"])
        self.assertEqual(row["vehicle"]["id"], self.vehicle.id)

        found = self.client.get("/api/v1/receptions/active/?search=پژو")
        self.assertEqual(found.data["count"], 1)
        none = self.client.get("/api/v1/receptions/active/?search=vaghti-nist")
        self.assertEqual(none.data["count"], 0)

        by_status = self.client.get("/api/v1/receptions/active/?status=reception")
        self.assertEqual(by_status.data["count"], 1)
        not_active = self.client.get("/api/v1/receptions/active/?status=delivered")
        self.assertEqual(not_active.data["count"], 0)

    def test_casefile_hides_finance_from_apprentice(self):
        rec = self.create_reception().data
        est = self.client.post(
            "/api/v1/panel/estimates/",
            {"reception": rec["id"], "vehicle": self.vehicle.id},
            format="json",
        )
        self.assertEqual(est.status_code, 201)
        line = self.client.post(
            "/api/v1/panel/estimate-lines/",
            {"estimate": est.data["id"], "kind": "labor", "title": "اجرت", "qty": 1, "unit_price": 700000},
            format="json",
        )
        self.assertEqual(line.status_code, 201)
        owner_view = self.client.get(f"/api/v1/receptions/{rec['id']}/casefile/")
        self.assertEqual(owner_view.status_code, 200)
        self.assertEqual(owner_view.data["estimate"]["total"], 700000)
        self.assertIsNotNone(owner_view.data["invoices"])

        _, token = make_staff("shagerd_case", "apprentice")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token.key)
        apprentice_view = self.client.get(f"/api/v1/receptions/{rec['id']}/casefile/")
        self.assertEqual(apprentice_view.status_code, 200)
        self.assertNotIn("total", apprentice_view.data["estimate"])
        self.assertNotIn("lines", apprentice_view.data["estimate"])
        self.assertIsNone(apprentice_view.data["invoices"])

    def test_filter_by_status(self):
        self.create_reception()
        res = self.client.get("/api/v1/receptions/?status=reception")
        self.assertEqual(res.data["count"], 1)

    def test_customer_forbidden(self):
        u = User.objects.create_user("moshtari", password="x", user_type="customer")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        res = self.client.get("/api/v1/receptions/")
        self.assertEqual(res.status_code, 403)

    def test_apprentice_allowed(self):
        _, token = make_staff("shagerd", "apprentice")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token.key)
        res = self.client.get("/api/v1/receptions/")
        self.assertEqual(res.status_code, 200)

    def test_photo_upload_validated(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        rec = Reception.objects.create(
            customer=self.customer, vehicle=self.vehicle, km=1000, problem="x"
        )
        good = self.client.post(
            "/api/v1/receptions/photos/",
            {"reception": rec.id, "kind": "km", "file": SimpleUploadedFile("km.jpg", b"\xff\xd8fake", content_type="image/jpeg")},
            format="multipart",
        )
        self.assertEqual(good.status_code, 201)
        bad_ext = self.client.post(
            "/api/v1/receptions/photos/",
            {"reception": rec.id, "file": SimpleUploadedFile("evil.exe", b"x", content_type="application/x-msdownload")},
            format="multipart",
        )
        self.assertEqual(bad_ext.status_code, 400)
        big = self.client.post(
            "/api/v1/receptions/photos/",
            {"reception": rec.id, "file": SimpleUploadedFile("big.jpg", b"x" * (11 * 1024 * 1024), content_type="image/jpeg")},
            format="multipart",
        )
        self.assertEqual(big.status_code, 400)

    def test_customer_vehicle_mismatch_blocked(self):
        other = Customer.objects.create(name="ب", mobile="09120000002")
        other_vehicle = Vehicle.objects.create(customer=other, brand="x", model="y")
        mismatch = self.client.post(
            "/api/v1/receptions/",
            {"customer": self.customer.id, "vehicle": other_vehicle.id, "km": 6000, "problem": "x"},
            format="json",
        )
        self.assertEqual(mismatch.status_code, 400)

    def test_duplicate_open_reception_blocked(self):
        first = self.create_reception()
        self.assertEqual(first.status_code, 201)
        second = self.create_reception(km=5100, problem="y")
        self.assertEqual(second.status_code, 400)

# ---------------------------------------------------------------------------
# آپلود عکس پذیرش (multipart). رگرسیون: Content-Type: application/json روی
# FormData باعث 400 می‌شد و پاسخ POST هم id/آدرس فایل را null برمی‌گرداند.
# ---------------------------------------------------------------------------
PNG_1PX = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc\xf8\xcf"
    b"\xc0\xf0\x1f\x00\x05\x00\x01\xff\xab\xce6\x89\x00\x00\x00\x00IEND\xaeB`\x82"
)


class ReceptionPhotoApiTest(APITestCase):
    def setUp(self):
        self.media_dir = tempfile.mkdtemp(prefix="tamir-test-media-")
        self.override = override_settings(MEDIA_ROOT=self.media_dir)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.addCleanup(shutil.rmtree, self.media_dir, True)

        self.owner, token = make_staff()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token.key)
        customer = Customer.objects.create(name="علی", mobile="09120000001")
        vehicle = Vehicle.objects.create(customer=customer, brand="پژو", model="206")
        self.reception = Reception.objects.create(
            customer=customer, vehicle=vehicle, km=1000, problem="ترمز"
        )

    def _png(self, name="photo.png"):
        return SimpleUploadedFile(name, PNG_1PX, content_type="image/png")

    def test_upload_photo(self):
        res = self.client.post(
            "/api/v1/receptions/photos/",
            {"reception": self.reception.id, "kind": "damage", "file": self._png()},
            format="multipart",
        )
        self.assertEqual(res.status_code, 201, res.data)
        self.assertIsNotNone(res.data["id"])
        self.assertIn("reception_photos/", res.data["file"])
        self.assertEqual(res.data["taken_by"], self.owner.id)
        self.assertEqual(ReceptionPhoto.objects.count(), 1)

    def test_reject_bad_extension(self):
        bad = SimpleUploadedFile("notes.txt", b"hello", content_type="text/plain")
        res = self.client.post(
            "/api/v1/receptions/photos/",
            {"reception": self.reception.id, "file": bad},
            format="multipart",
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(ReceptionPhoto.objects.count(), 0)

    def test_delete_photo(self):
        res = self.client.post(
            "/api/v1/receptions/photos/",
            {"reception": self.reception.id, "file": self._png()},
            format="multipart",
        )
        photo_id = res.data["id"]
        dele = self.client.delete(f"/api/v1/receptions/photos/{photo_id}/")
        self.assertEqual(dele.status_code, 204)
        self.assertEqual(ReceptionPhoto.objects.count(), 0)

    def test_casefile_lists_photos(self):
        self.client.post(
            "/api/v1/receptions/photos/",
            {"reception": self.reception.id, "file": self._png()},
            format="multipart",
        )
        res = self.client.get(f"/api/v1/receptions/{self.reception.id}/casefile/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data["photos"]), 1)
        self.assertIn("/media/reception_photos/", res.data["photos"][0]["file"])
