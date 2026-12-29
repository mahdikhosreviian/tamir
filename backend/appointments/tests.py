from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from customers.models import Customer
from vehicles.models import Vehicle

User = get_user_model()


class AppointmentApiTest(APITestCase):
    def setUp(self):
        u = User.objects.create_user("owner", password="x", user_type="owner")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=u).key)
        self.customer = Customer.objects.create(name="علی", mobile="09120000001")
        self.vehicle = Vehicle.objects.create(customer=self.customer, brand="پژو", model="206")

    @staticmethod
    def day(offset):
        return (timezone.localdate() + timedelta(days=offset)).isoformat()

    def test_create_and_overlap_blocked(self):
        payload = {
            "customer": self.customer.id, "vehicle": self.vehicle.id,
            "service": "periodic", "date": self.day(1), "time": "10:00",
        }
        r1 = self.client.post("/api/v1/appointments/", payload, format="json")
        self.assertEqual(r1.status_code, 201)
        r2 = self.client.post("/api/v1/appointments/", payload, format="json")
        self.assertEqual(r2.status_code, 400)

    def test_accept_reject_notify_customer_once(self):
        from automation.models import Notification

        r = self.client.post(
            "/api/v1/appointments/",
            {"customer": self.customer.id, "service": "diag", "date": self.day(2), "time": "11:00"},
            format="json",
        )
        ok = self.client.post(f"/api/v1/appointments/{r.data['id']}/accept/")
        self.assertEqual(ok.data["status"], "accepted")
        self.assertTrue(
            Notification.objects.filter(
                customer=self.customer, kind="appointment", title="نوبت تأیید شد"
            ).exists()
        )
        # accept تکراری اعلان تکراری نمی‌سازد
        again = self.client.post(f"/api/v1/appointments/{r.data['id']}/accept/")
        self.assertEqual(again.status_code, 200)
        self.assertEqual(
            Notification.objects.filter(customer=self.customer, kind="appointment").count(), 1
        )
        r2 = self.client.post(
            "/api/v1/appointments/",
            {"customer": self.customer.id, "service": "brake", "date": self.day(9), "time": "11:00"},
            format="json",
        )
        no = self.client.post(f"/api/v1/appointments/{r2.data['id']}/reject/")
        self.assertEqual(no.data["status"], "rejected")
        self.assertTrue(
            Notification.objects.filter(
                customer=self.customer, kind="appointment", title="نوبت رد شد"
            ).exists()
        )

    def test_customer_sees_own_only(self):
        self.client.post(
            "/api/v1/appointments/",
            {"customer": self.customer.id, "service": "diag", "date": self.day(3), "time": "12:00"},
            format="json",
        )
        user = User.objects.create_user("moshtari", password="x", user_type="customer")
        other = Customer.objects.create(name="ب", mobile="09120000002")
        other.user = user
        other.save()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=user).key)
        res = self.client.get("/api/v1/appointments/")
        self.assertEqual(res.data["count"], 0)
        mine = self.client.post(
            "/api/v1/appointments/", {"service": "diag", "date": self.day(4), "time": "12:00"}, format="json"
        )
        self.assertEqual(mine.status_code, 201)
        self.assertEqual(mine.data["customer"], other.id)

    def test_staff_sees_customer_self_booking_with_name(self):
        # سناریوی گزارش‌شده: مشتری از پنل خودش نوبت می‌گیرد، مالک باید ببیند.
        user = User.objects.create_user("moshtari", password="x", user_type="customer")
        self.customer.user = user
        self.customer.save()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=user).key)
        mine = self.client.post(
            "/api/v1/appointments/",
            {"service": "periodic", "date": self.day(5), "time": "09:00"},
            format="json",
        )
        self.assertEqual(mine.status_code, 201)
        owner = User.objects.get(username="owner")
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.get(user=owner).key)
        res = self.client.get("/api/v1/appointments/", {"page_size": 20})
        ids = [r["id"] for r in res.data["results"]]
        self.assertIn(mine.data["id"], ids)
        row = [r for r in res.data["results"] if r["id"] == mine.data["id"]][0]
        self.assertEqual(row["customer_name"], self.customer.name)
        # فیلتر وضعیت هم واقعی است
        pending = self.client.get("/api/v1/appointments/", {"status": "pending"})
        self.assertIn(mine.data["id"], [r["id"] for r in pending.data["results"]])
        done = self.client.get("/api/v1/appointments/", {"status": "done"})
        self.assertNotIn(mine.data["id"], [r["id"] for r in done.data["results"]])

    def test_customer_cannot_book_other_vehicle(self):
        user = User.objects.create_user("moshtari", password="x", user_type="customer")
        other = Customer.objects.create(name="ب", mobile="09120000002")
        other.user = user
        other.save()
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=user).key)
        res = self.client.post(
            "/api/v1/appointments/",
            {"vehicle": self.vehicle.id, "service": "diag", "date": self.day(6), "time": "12:00"},
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    def test_past_and_far_future_dates_rejected(self):
        past = self.client.post(
            "/api/v1/appointments/",
            {"customer": self.customer.id, "service": "diag", "date": "2020-01-01", "time": "12:00"},
            format="json",
        )
        self.assertEqual(past.status_code, 400)
        jalali_typo = self.client.post(
            "/api/v1/appointments/",
            {"customer": self.customer.id, "service": "diag", "date": "1405-07-25", "time": "12:00"},
            format="json",
        )
        self.assertEqual(jalali_typo.status_code, 400)
        far = self.client.post(
            "/api/v1/appointments/",
            {"customer": self.customer.id, "service": "diag", "date": "2030-01-01", "time": "12:00"},
            format="json",
        )
        self.assertEqual(far.status_code, 400)

    def test_customer_cannot_change_status(self):
        user = User.objects.create_user("moshtari", password="x", user_type="customer")
        self.customer.user = user
        self.customer.save()
        mine = self.client.post(
            "/api/v1/appointments/",
            {"customer": self.customer.id, "service": "diag", "date": self.day(7), "time": "12:00"},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=user).key)
        res = self.client.patch(
            f"/api/v1/appointments/{mine.data['id']}/", {"status": "accepted"}, format="json"
        )
        self.assertEqual(res.status_code, 403)

    def test_accept_past_appointment_allowed(self):
        """نوبتی که تاریخش گذشته باید قابل تأیید/رد باشد (قبلاً 500 می‌داد)."""
        from datetime import timedelta

        from django.utils import timezone

        from .models import Appointment

        appt = Appointment.objects.create(
            customer=self.customer,
            service="diag",
            date=timezone.localdate() + timedelta(days=3),
            time="10:00",
        )
        # شبیه‌سازی نوبتی که با گذشت زمان «گذشته» شده
        Appointment.objects.filter(pk=appt.pk).update(
            date=timezone.localdate() - timedelta(days=5)
        )
        appt.refresh_from_db()

        ok = self.client.post(f"/api/v1/appointments/{appt.id}/accept/")
        self.assertEqual(ok.status_code, 200, ok.data)
        self.assertEqual(ok.data["status"], "accepted")

        no = self.client.post(f"/api/v1/appointments/{appt.id}/reject/")
        self.assertEqual(no.status_code, 200, no.data)
        self.assertEqual(no.data["status"], "rejected")

    def test_reschedule_to_past_still_rejected(self):
        """جابه‌جایی نوبت به تاریخ گذشته هنوز باید 400 بدهد."""
        from datetime import timedelta

        from django.utils import timezone

        r = self.client.post(
            "/api/v1/appointments/",
            {"customer": self.customer.id, "service": "diag", "date": self.day(10), "time": "15:00"},
            format="json",
        )
        self.assertEqual(r.status_code, 201)
        past = (timezone.localdate() - timedelta(days=2)).isoformat()
        res = self.client.patch(
            f"/api/v1/appointments/{r.data['id']}/", {"date": past}, format="json"
        )
        self.assertEqual(res.status_code, 400)
