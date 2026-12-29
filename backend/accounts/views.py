import hashlib
import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.generics import RetrieveAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet, ReadOnlyModelViewSet

from accounts.permissions import OwnerOnly

from .models import AuditLog, PhoneOTP, Shop
from .serializers import AuditLogSerializer, ShopSerializer, UserManageSerializer, UserSerializer

User = get_user_model()


class TokenLoginView(APIView):
    """ورود همکار با رمز (throttle ضد brute-force)."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        from rest_framework.authtoken.models import Token
        from rest_framework.authtoken.serializers import AuthTokenSerializer

        serializer = AuthTokenSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        token, _ = Token.objects.get_or_create(user=serializer.validated_data["user"])
        return Response({"token": token.key})

OTP_TTL_SECONDS = 300
OTP_MAX_ATTEMPTS = 5
OTP_MAX_REQUESTS_PER_HOUR = 3


def normalize_phone(raw):
    digits = "".join(ch for ch in str(raw or "") if ch.isdigit())
    if len(digits) == 11 and digits.startswith("09"):
        return digits
    return ""


def hash_code(code):
    return hashlib.sha256(str(code).encode("utf-8")).hexdigest()


class MeView(RetrieveAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class AuditLogViewSet(ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related("user").all()
    serializer_class = AuditLogSerializer
    permission_classes = [OwnerOnly]


class ShopViewSet(ModelViewSet):
    """تنظیمات تعمیرگاه (تک‌شعبه): فقط مالک."""

    queryset = Shop.objects.all()
    serializer_class = ShopSerializer
    permission_classes = [OwnerOnly]
    http_method_names = ["get", "post", "patch", "put", "head", "options"]


class PublicShopView(APIView):
    """اطلاعات تماس تعمیرگاه برای صفحه اصلی (بدون نیاز به ورود)."""

    permission_classes = [AllowAny]

    def get(self, request):
        shop = (
            Shop.objects.filter(is_active=True).order_by("id").first()
            or Shop.objects.order_by("id").first()
        )
        if not shop:
            return Response({"detail": "تعمیرگاهی ثبت نشده است."}, status=status.HTTP_404_NOT_FOUND)
        return Response(
            {
                "id": shop.id,
                "name": shop.name,
                "slug": shop.slug,
                "phone": shop.phone,
                "address": shop.address,
            }
        )


class UserManageViewSet(ModelViewSet):
    """کاربران و نقش‌ها: فقط مالک (username قابل تغییر نیست)."""

    queryset = User.objects.all().order_by("id")
    serializer_class = UserManageSerializer
    permission_classes = [OwnerOnly]
    http_method_names = ["get", "patch", "put", "head", "options"]


class OtpRequestView(APIView):
    """POST {phone} → ساخت کد ۶رقمی + ارسال با send_message (کنسول در dev)."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp"

    def post(self, request):
        from integrations.models import send_otp

        phone = normalize_phone(request.data.get("phone"))
        if not phone:
            return Response({"detail": "شماره موبایل معتبر نیست (مثل 09120000000)."}, status=400)
        since = timezone.now() - timedelta(hours=1)
        if PhoneOTP.objects.filter(phone=phone, created_at__gte=since).count() >= OTP_MAX_REQUESTS_PER_HOUR:
            return Response(
                {"detail": "تعداد درخواست زیاد است؛ یک ساعت بعد تلاش کنید."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        code = str(secrets.randbelow(900000) + 100000)
        otp = PhoneOTP.objects.create(
            phone=phone,
            code_hash=hash_code(code),
            expires_at=timezone.now() + timedelta(seconds=OTP_TTL_SECONDS),
        )
        log = send_otp(phone, code)
        if log.status != "sent":
            # پیامک واقعاً ارسال نشده؛ کد بی‌مصرف را حذف و خطا را صادقانه اعلام کن.
            otp.delete()
            return Response(
                {"detail": "ارسال پیامک ممکن نیست؛ لطفاً بعداً تلاش کنید یا با تعمیرگاه تماس بگیرید."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response({"detail": "کد ورود ارسال شد.", "expires_in": OTP_TTL_SECONDS})


class OtpVerifyView(APIView):
    """POST {phone, code, name?} → توکن + اتصال پروفایل مشتری (ثبت‌نام خودکار)."""

    permission_classes = [AllowAny]

    def post(self, request):
        from django.contrib.auth import get_user_model
        from rest_framework.authtoken.models import Token

        from customers.models import Customer

        User = get_user_model()
        phone = normalize_phone(request.data.get("phone"))
        code = str(request.data.get("code") or "").strip()
        if not phone or not code:
            return Response({"detail": "موبایل و کد لازم است."}, status=400)
        otp = PhoneOTP.objects.filter(phone=phone, consumed=False).order_by("-created_at").first()
        if not otp:
            return Response({"detail": "کدی یافت نشد؛ ابتدا درخواست بدهید."}, status=400)
        if otp.expires_at < timezone.now():
            return Response({"detail": "کد منقضی شده است؛ دوباره درخواست بدهید."}, status=400)
        if otp.attempts >= OTP_MAX_ATTEMPTS:
            return Response({"detail": "تلاش‌ها تمام شد؛ کد جدید بگیرید."}, status=400)
        if otp.code_hash != hash_code(code):
            otp.attempts += 1
            otp.save(update_fields=["attempts"])
            return Response({"detail": "کد اشتباه است."}, status=400)
        otp.consumed = True
        otp.save(update_fields=["consumed"])
        user, created = User.objects.get_or_create(
            username=phone, defaults={"user_type": User.CUSTOMER, "phone": phone}
        )
        if not created and user.user_type != User.CUSTOMER and not user.is_superuser:
            return Response(
                {"detail": "این شماره متعلق به همکار است؛ با رمز عبور وارد شوید."},
                status=403,
            )
        if not user.phone:
            user.phone = phone
            user.save(update_fields=["phone"])
        # Self-register: نام اختیاری (۲ تا ۶۰ حرف). فقط برای ساخت یا تکمیل
        # نام پیش‌فرض استفاده می‌شود؛ نام واقعی موجود هرگز بازنویسی نمی‌شود.
        raw_name = str(request.data.get("name") or "").strip()
        name = " ".join(raw_name.split())[:120]
        if raw_name and len(name) < 2:
            return Response({"detail": "نام باید حداقل ۲ حرف باشد."}, status=400)
        if len(name) > 60:
            return Response({"detail": "نام حداکثر ۶۰ حرف است."}, status=400)
        customer = Customer.objects.filter(mobile=phone).order_by("id").first()
        if not customer:
            customer = Customer.objects.create(name=name or f"مشتری {phone}", mobile=phone)
        elif name and customer.name == f"مشتری {phone}":
            customer.name = name
            customer.save(update_fields=["name"])
        if customer.user_id is None:
            customer.user = user
            customer.save(update_fields=["user"])
        token, _ = Token.objects.get_or_create(user=user)
        return Response({"token": token.key})


def _clean_name(raw, required=False):
    name = " ".join(str(raw or "").split())[:120]
    if not name and required:
        return None, Response({"detail": "نام لازم است (حداقل ۲ حرف)."}, status=400)
    if name and len(name) < 2:
        return None, Response({"detail": "نام باید حداقل ۲ حرف باشد."}, status=400)
    if len(name) > 60:
        return None, Response({"detail": "نام حداکثر ۶۰ حرف است."}, status=400)
    return name, None


class RegisterView(APIView):
    """ثبت‌نام مشتری با رمز (بدون پیامک).

    فقط شماره‌های کاملاً جدید: اگر کاربری با این username یا مشتری‌ای با این
    موبایل وجود داشته باشد → 400 (باید با پیامک/رمز وارد شود). این شرط جلوی
    تصاحب حساب موجود (takeover) و ثبت‌نام روی شماره همکار را می‌گیرد.
    نقش همیشه CUSTOMER است و ورودی user_type نادیده گرفته می‌شود.
    """

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "register"

    def post(self, request):
        from django.contrib.auth import get_user_model
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError as DjangoValidationError
        from rest_framework.authtoken.models import Token

        from customers.models import Customer

        from .models import audit

        User = get_user_model()
        phone = normalize_phone(request.data.get("phone"))
        if not phone:
            return Response({"detail": "شماره موبایل معتبر نیست (مثل 09120000000)."}, status=400)
        password = str(request.data.get("password") or "")
        try:
            validate_password(password)
        except DjangoValidationError as e:
            return Response({"detail": " ".join(e.messages)}, status=400)
        name, err = _clean_name(request.data.get("name"), required=True)
        if err:
            return err
        if User.objects.filter(username=phone).exists():
            return Response(
                {"detail": "این شماره قبلاً ثبت شده است؛ وارد شوید (رمز یا پیامک)."},
                status=400,
            )
        if Customer.objects.filter(mobile=phone).exists():
            return Response(
                {"detail": "این شماره قبلاً در سیستم است؛ با پیامک وارد شوید."},
                status=400,
            )
        user = User(username=phone, phone=phone, user_type=User.CUSTOMER)
        user.set_password(password)
        user.save()
        customer = Customer.objects.create(name=name, mobile=phone, user=user)
        token, _ = Token.objects.get_or_create(user=user)
        audit(user, "customer.register", f"customer:{customer.pk}", f"self-register {phone}")
        return Response({"token": token.key}, status=201)


class SetPasswordView(APIView):
    """تعیین/تغییر رمز خودم (لاگین‌شده). مشتری‌های پیامکی بعد از یک ورود می‌توانند
    رمز بگذارند و بعد با رمز وارد شوند."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError as DjangoValidationError

        password = str(request.data.get("password") or "")
        try:
            validate_password(password, user=request.user)
        except DjangoValidationError as e:
            return Response({"detail": " ".join(e.messages)}, status=400)
        request.user.set_password(password)
        request.user.save(update_fields=["password"])
        return Response({"detail": "رمز ثبت شد ✓"})
