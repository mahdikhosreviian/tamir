from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsStaffMember, OwnerOnly
from integrations.models import MessageProvider

from .models import (
    AutomationExecution,
    AutomationRule,
    Notification,
    NotificationPreference,
    Reminder,
    run_rule,
)
from .serializers import (
    AutomationExecutionSerializer,
    AutomationRuleSerializer,
    BulkReminderSerializer,
    NotificationPreferenceSerializer,
    NotificationSerializer,
    ReminderSerializer,
)


class NotificationViewSet(viewsets.ModelViewSet):
    queryset = Notification.objects.select_related("customer").all()
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        qs = super().get_queryset()
        kind = self.request.query_params.get("kind")
        if kind:
            qs = qs.filter(kind=kind)
        user = self.request.user
        if user.is_superuser or getattr(user, "user_type", None) in ("owner", "apprentice"):
            return qs
        customer = getattr(user, "customer_profile", None)
        if customer:
            return qs.filter(customer=customer)
        return qs.none()

    def perform_create(self, serializer):
        # مشتری فقط برای خودش؛ staff آزاد (بدون جعل customer دیگران).
        user = self.request.user
        if not (user.is_superuser or getattr(user, "user_type", None) in ("owner", "apprentice")):
            customer = getattr(user, "customer_profile", None)
            if not customer:
                from rest_framework.exceptions import PermissionDenied

                raise PermissionDenied("پروفایل مشتری یافت نشد.")
            serializer.save(customer=customer)
        else:
            serializer.save()

    def perform_update(self, serializer):
        user = self.request.user
        if not (user.is_superuser or getattr(user, "user_type", None) in ("owner", "apprentice")):
            # مشتری فقط خوانده‌شدن اعلان خودش را تغییر می‌دهد؛ بقیه فیلدها دور ریخته می‌شود.
            for field in ("customer", "kind", "title", "body", "link"):
                serializer.validated_data.pop(field, None)
        serializer.save()


class NotificationPreferenceViewSet(viewsets.ModelViewSet):
    queryset = NotificationPreference.objects.select_related("customer").all()
    serializer_class = NotificationPreferenceSerializer
    permission_classes = [OwnerOnly]


class ReminderViewSet(viewsets.ModelViewSet):
    queryset = Reminder.objects.select_related("vehicle", "customer").all()
    serializer_class = ReminderSerializer
    permission_classes = [IsStaffMember]

    def get_permissions(self):
        # مشتری فقط یادآوری‌های خودش را می‌خواند؛ ساخت/ویرایش فقط پرسنل.
        if self.action in ("list", "retrieve"):
            return [IsAuthenticated()]
        return [IsStaffMember()]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        is_staff = user.is_superuser or getattr(user, "user_type", None) in ("owner", "apprentice")
        if not is_staff:
            customer = getattr(user, "customer_profile", None)
            if customer is None:
                return qs.none()
            qs = qs.filter(customer=customer)
        kind = self.request.query_params.get("kind")
        if kind:
            qs = qs.filter(kind=kind)
        done = self.request.query_params.get("is_done")
        if done in ("0", "1"):
            qs = qs.filter(is_done=done == "1")
        vehicle = self.request.query_params.get("vehicle")
        if vehicle:
            qs = qs.filter(vehicle_id=vehicle)
        return qs

    def perform_create(self, serializer):
        # یادآوری دستی: اگر همین حالا موعدش رسیده باشد اعلان/پیامک می‌رود؛
        # یادآوری تاریخ‌دار توسط cron روزانه در موعدش ارسال می‌شود.
        reminder = serializer.save()
        if reminder.is_due():
            Reminder._notify(reminder)

    @action(detail=False, methods=["post"], url_path="generate-service")
    def generate_service(self, request):
        return Response({"created": Reminder.generate_service_due()})

    @action(detail=False, methods=["post"], url_path="bulk")
    def bulk(self, request):
        """یادآوری برای چند مشتری انتخاب‌شده یا همه مشتریان (یک یادآوری برای هر مشتری)."""
        from customers.models import Customer

        serializer = BulkReminderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        queryset = Customer.objects.prefetch_related("vehicles").order_by("id")
        if not data.get("all"):
            ids = [customer.pk for customer in data.get("customers", [])]
            queryset = queryset.filter(pk__in=ids)
        customers = list(queryset)

        kind = data["kind"]
        due_km = data.get("due_km")
        due_date = data.get("due_date")
        message = data["message"].strip()

        created = skipped = notified = without_mobile = 0
        for customer in customers:
            if not (customer.mobile or "").strip():
                without_mobile += 1
            duplicate = Reminder.objects.filter(
                customer=customer,
                kind=kind,
                due_km=due_km,
                due_date=due_date,
                message=message,
                is_done=False,
            ).exists()
            if duplicate:
                skipped += 1
                continue
            vehicles = list(customer.vehicles.all())
            # فقط اگر مشتری یک خودرو دارد، خودرو هم به یادآوری وصل می‌شود.
            reminder = Reminder.objects.create(
                customer=customer,
                vehicle=vehicles[0] if len(vehicles) == 1 else None,
                kind=kind,
                due_km=due_km,
                due_date=due_date,
                message=message,
            )
            created += 1
            if reminder.is_due():
                Reminder._notify(reminder)
                notified += 1
        return Response(
            {
                "created": created,
                "skipped": skipped,
                "notified": notified,
                "without_mobile": without_mobile,
                "targeted": len(customers),
            }
        )


class AutomationRuleViewSet(viewsets.ModelViewSet):
    queryset = AutomationRule.objects.all()
    serializer_class = AutomationRuleSerializer
    permission_classes = [OwnerOnly]

    @action(detail=True, methods=["post"], url_path="run")
    def run(self, request, pk=None):
        return Response(run_rule(self.get_object()))


class AutomationExecutionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AutomationExecution.objects.select_related("rule", "customer").all()
    serializer_class = AutomationExecutionSerializer
    permission_classes = [OwnerOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.query_params.get("failed") == "1":
            return qs.filter(success=False)
        return qs


class DigestView(APIView):
    """خلاصه روزانه (ساعت ۱۲ شب): اعلان ادمین + ارسال ۳ کاناله. فقط مالک.

    Idempotent: روزی یک‌بار. برای تست دستی همین endpoint صدا زده می‌شود."""

    permission_classes = [OwnerOnly]

    def post(self, request):
        from .models import send_daily_digest

        return Response(send_daily_digest())


class MonthlyInspectionView(APIView):
    """بازدید رایگان ماهانه: ارسال دستی/آزمایشی توسط مالک.

    - {"test": true}: یک پیام نمونه به شماره ادمین.
    - {"force": true}: ارسال فوری به همه (بدون منتظر ماندن روز ماه).
    """

    permission_classes = [OwnerOnly]

    def post(self, request):
        from .services import send_monthly_inspection

        def flag(name):
            return str(request.data.get(name) or "").lower() in ("1", "true", "yes", "on")

        test = flag("test")
        force = flag("force")
        test_to = (request.data.get("test_to") or "").strip()
        if test and not test_to:
            provider = MessageProvider.objects.filter(kind="sms", is_active=True).first()
            config = (provider.config or {}) if provider else {}
            admin_to = config.get("admin_to") or ""
            if isinstance(admin_to, (list, tuple)):
                test_to = str(admin_to[0]).strip() if admin_to else ""
            else:
                test_to = str(admin_to).split(",")[0].strip()
        if test and not test_to:
            return Response({"detail": "شماره تست تنظیم نشده است."}, status=400)
        return Response(send_monthly_inspection(force=force, test_to=test_to or None))
