from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from customers.models import Customer

from .models import PhoneOTP, Shop
from .views import hash_code

User = get_user_model()


class AccountsTest(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", password="x", user_type=User.OWNER)

    def test_roles_exist(self):
        User.objects.create_user("shagerd", password="x", user_type=User.APPRENTICE)
        User.objects.create_user("moshtari", password="x", user_type=User.CUSTOMER)
        self.assertEqual(User.objects.filter(user_type=User.APPRENTICE).count(), 1)

    def test_me_requires_auth(self):
        res = self.client.get("/api/v1/auth/me/")
        self.assertEqual(res.status_code, 401)

    def test_me_returns_user(self):
        token = Token.objects.create(user=self.owner)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token.key)
        res = self.client.get("/api/v1/auth/me/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["user_type"], "owner")


class PublicShopTest(APITestCase):
    def test_public_shop_contact_is_anonymous_and_prefers_active(self):
        Shop.objects.create(name="غیرفعال", slug="old", phone="02100000000", is_active=False)
        active = Shop.objects.create(
            name="MobinMotor",
            slug="mobin",
            phone="09130243779",
            address="تهران، خیابان نمونه",
            is_active=True,
        )
        res = self.client.get("/api/v1/auth/shop/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["id"], active.id)
        self.assertEqual(res.data["name"], "MobinMotor")
        self.assertEqual(res.data["phone"], "09130243779")
        self.assertEqual(res.data["address"], "تهران، خیابان نمونه")

    def test_public_shop_404_when_no_shop(self):
        res = self.client.get("/api/v1/auth/shop/")
        self.assertEqual(res.status_code, 404)


class OtpAuthTest(APITestCase):
    def setUp(self):
        from integrations.models import MessageProvider

        MessageProvider.objects.create(
            name="console", kind="sms", is_active=True, config={"mode": "console"}
        )

    def _make_otp(self, phone="09120000001", code="123456"):
        return PhoneOTP.objects.create(
            phone=phone,
            code_hash=hash_code(code),
            expires_at=timezone.now() + timedelta(minutes=5),
        )

    def test_request_creates_otp_and_log_without_leaking_code(self):
        res = self.client.post("/api/v1/auth/otp/request/", {"phone": "09120000001"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertNotIn("code", res.data)
        self.assertEqual(PhoneOTP.objects.filter(phone="09120000001", consumed=False).count(), 1)

    def test_request_invalid_phone(self):
        res = self.client.post("/api/v1/auth/otp/request/", {"phone": "1234"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_request_reports_sms_failure(self):
        from types import SimpleNamespace
        from unittest.mock import patch

        with patch("integrations.models.send_message", return_value=SimpleNamespace(status="failed")):
            res = self.client.post("/api/v1/auth/otp/request/", {"phone": "09120000005"}, format="json")
        self.assertEqual(res.status_code, 503)
        self.assertFalse(PhoneOTP.objects.filter(phone="09120000005", consumed=False).exists())

    def test_request_rate_limited(self):
        for _ in range(3):
            self.client.post("/api/v1/auth/otp/request/", {"phone": "09120000002"}, format="json")
        res = self.client.post("/api/v1/auth/otp/request/", {"phone": "09120000002"}, format="json")
        self.assertEqual(res.status_code, 429)

    def test_verify_wrong_code_counts_attempts(self):
        self._make_otp()
        res = self.client.post(
            "/api/v1/auth/otp/verify/", {"phone": "09120000001", "code": "000000"}, format="json"
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(PhoneOTP.objects.get(phone="09120000001").attempts, 1)

    def test_verify_locked_after_five_attempts(self):
        otp = self._make_otp()
        otp.attempts = 5
        otp.save()
        res = self.client.post(
            "/api/v1/auth/otp/verify/", {"phone": "09120000001", "code": "123456"}, format="json"
        )
        self.assertEqual(res.status_code, 400)

    def test_verify_expired(self):
        otp = self._make_otp()
        otp.expires_at = timezone.now() - timedelta(minutes=1)
        otp.save()
        res = self.client.post(
            "/api/v1/auth/otp/verify/", {"phone": "09120000001", "code": "123456"}, format="json"
        )
        self.assertEqual(res.status_code, 400)

    def test_verify_ok_returns_token_and_links_customer(self):
        self._make_otp()
        res = self.client.post(
            "/api/v1/auth/otp/verify/", {"phone": "09120000001", "code": "123456"}, format="json"
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn("token", res.data)
        customer = Customer.objects.filter(mobile="09120000001").first()
        self.assertIsNotNone(customer)
        self.assertIsNotNone(customer.user_id)
        # کد مصرف‌شده دوباره کار نمی‌کند
        again = self.client.post(
            "/api/v1/auth/otp/verify/", {"phone": "09120000001", "code": "123456"}, format="json"
        )
        self.assertEqual(again.status_code, 400)
        # توکن معتبر است و نوبت بدون customer هم ثبت می‌شود
        self.client.credentials(HTTP_AUTHORIZATION="Token " + res.data["token"])
        me = self.client.get("/api/v1/auth/me/")
        self.assertEqual(me.data["user_type"], "customer")

    def test_verify_staff_phone_forbidden(self):
        User.objects.create_user("09120000003", password="x", user_type=User.OWNER)
        self._make_otp(phone="09120000003")
        res = self.client.post(
            "/api/v1/auth/otp/verify/", {"phone": "09120000003", "code": "123456"}, format="json"
        )
        self.assertEqual(res.status_code, 403)

    def test_verify_with_name_creates_customer_with_that_name(self):
        self._make_otp(phone="09120000009")
        res = self.client.post(
            "/api/v1/auth/otp/verify/",
            {"phone": "09120000009", "code": "123456", "name": "علی رضایی"},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        customer = Customer.objects.filter(mobile="09120000009").first()
        self.assertIsNotNone(customer)
        self.assertEqual(customer.name, "علی رضایی")

    def test_verify_short_name_rejected(self):
        self._make_otp(phone="09120000008")
        res = self.client.post(
            "/api/v1/auth/otp/verify/",
            {"phone": "09120000008", "code": "123456", "name": "ا"},
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    def test_verify_does_not_overwrite_real_name(self):
        Customer.objects.create(name="نام واقعی", mobile="09120000007")
        self._make_otp(phone="09120000007")
        res = self.client.post(
            "/api/v1/auth/otp/verify/",
            {"phone": "09120000007", "code": "123456", "name": "نام جدید"},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(Customer.objects.get(mobile="09120000007").name, "نام واقعی")


class RegisterTest(APITestCase):
    def test_register_creates_customer_user_and_token(self):
        res = self.client.post(
            "/api/v1/auth/register/",
            {"phone": "09123334455", "password": "Sakht12345!", "name": "مشتری تست"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertIn("token", res.data)
        user = User.objects.get(username="09123334455")
        self.assertEqual(user.user_type, User.CUSTOMER)
        self.assertTrue(user.check_password("Sakht12345!"))
        customer = Customer.objects.get(mobile="09123334455")
        self.assertEqual(customer.name, "مشتری تست")
        self.assertEqual(customer.user_id, user.id)
        # ورود با رمز کار می‌کند
        login = self.client.post(
            "/api/v1/auth/token/",
            {"username": "09123334455", "password": "Sakht12345!"},
            format="json",
        )
        self.assertEqual(login.status_code, 200)

    def test_register_ignores_usertype_escalation(self):
        res = self.client.post(
            "/api/v1/auth/register/",
            {"phone": "09123334456", "password": "Sakht12345!", "name": "نفوذ", "user_type": "owner"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(User.objects.get(username="09123334456").user_type, User.CUSTOMER)

    def test_register_existing_user_rejected(self):
        User.objects.create_user("09123334457", password="x", user_type=User.CUSTOMER)
        res = self.client.post(
            "/api/v1/auth/register/",
            {"phone": "09123334457", "password": "Sakht12345!", "name": "تکراری"},
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    def test_register_staff_phone_rejected(self):
        User.objects.create_user("09123334458", password="x", user_type=User.OWNER)
        res = self.client.post(
            "/api/v1/auth/register/",
            {"phone": "09123334458", "password": "Sakht12345!", "name": "نفوذ"},
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    def test_register_existing_customer_without_user_requires_sms(self):
        Customer.objects.create(name="قدیمی", mobile="09123334459")
        res = self.client.post(
            "/api/v1/auth/register/",
            {"phone": "09123334459", "password": "Sakht12345!", "name": "قدیمی"},
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    def test_register_weak_password_and_bad_phone_rejected(self):
        weak = self.client.post(
            "/api/v1/auth/register/",
            {"phone": "09123334460", "password": "123", "name": "ضعیف"},
            format="json",
        )
        self.assertEqual(weak.status_code, 400)
        bad = self.client.post(
            "/api/v1/auth/register/",
            {"phone": "1234", "password": "Sakht12345!", "name": "بد"},
            format="json",
        )
        self.assertEqual(bad.status_code, 400)

    def test_set_password_after_otp_then_token_login(self):
        PhoneOTP.objects.create(
            phone="09123334461",
            code_hash=hash_code("123456"),
            expires_at=timezone.now() + timedelta(minutes=5),
        )
        verify = self.client.post(
            "/api/v1/auth/otp/verify/", {"phone": "09123334461", "code": "123456"}, format="json"
        )
        self.assertEqual(verify.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + verify.data["token"])
        setpw = self.client.post(
            "/api/v1/auth/password/", {"password": "Sakht12345!"}, format="json"
        )
        self.assertEqual(setpw.status_code, 200)
        self.client.credentials()
        login = self.client.post(
            "/api/v1/auth/token/",
            {"username": "09123334461", "password": "Sakht12345!"},
            format="json",
        )
        self.assertEqual(login.status_code, 200)

    def test_set_password_requires_auth(self):
        res = self.client.post("/api/v1/auth/password/", {"password": "Sakht12345!"}, format="json")
        self.assertIn(res.status_code, (401, 403))

    def test_audit_log_owner_only(self):
        from .models import AuditLog, audit

        owner = User.objects.create_user("boss", password="x", user_type=User.OWNER)
        audit(owner, "test.action", "obj:1", "detail")
        token = Token.objects.create(user=owner)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + token.key)
        res = self.client.get("/api/v1/auth/audit/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["count"], 1)
        self.assertEqual(res.data["results"][0]["action"], "test.action")
        user = User.objects.create_user("moshtari", password="x", user_type=User.CUSTOMER)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=user).key)
        res = self.client.get("/api/v1/auth/audit/")
        self.assertEqual(res.status_code, 403)

    def test_shop_crud_owner_only(self):
        boss = User.objects.create_user("boss2", password="x", user_type=User.OWNER)
        self.client.credentials(
            HTTP_AUTHORIZATION="Token " + Token.objects.create(user=boss).key
        )
        shop = self.client.post(
            "/api/v1/auth/shops/",
            {"name": "شعبه مرکزی", "slug": "markazi", "phone": "02100000000"},
            format="json",
        )
        self.assertEqual(shop.status_code, 201)
        got = self.client.get(f"/api/v1/auth/shops/{shop.data['id']}/")
        self.assertEqual(got.data["name"], "شعبه مرکزی")
        apprentice = User.objects.create_user("shagerd", password="x", user_type=User.APPRENTICE)
        self.client.credentials(
            HTTP_AUTHORIZATION="Token " + Token.objects.create(user=apprentice).key
        )
        denied = self.client.get("/api/v1/auth/shops/")
        self.assertEqual(denied.status_code, 403)

    def test_users_manage_owner_only(self):
        staff = User.objects.create_user("owner2", password="x", user_type=User.OWNER)
        self.client.credentials(
            HTTP_AUTHORIZATION="Token " + Token.objects.create(user=staff).key
        )
        res = self.client.get("/api/v1/auth/users/")
        self.assertEqual(res.status_code, 200)
        target = User.objects.create_user("shagerd", password="x", user_type=User.APPRENTICE)
        patch = self.client.patch(
            f"/api/v1/auth/users/{target.id}/", {"is_active": False}, format="json"
        )
        self.assertEqual(patch.status_code, 200)
        customer = User.objects.create_user("moshtari", password="x", user_type=User.CUSTOMER)
        self.client.credentials(
            HTTP_AUTHORIZATION="Token " + Token.objects.create(user=customer).key
        )
        denied = self.client.get("/api/v1/auth/users/")
        self.assertEqual(denied.status_code, 403)
