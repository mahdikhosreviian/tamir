from datetime import date

from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsStaffMember, OwnerOnly
from integrations.services import after_commit_sms, estimate_sms, send_customer_sms

from .models import Approval, Estimate, EstimateLine, Warranty
from .serializers import (
    ApprovalSerializer,
    EstimateApprenticeSerializer,
    EstimateLineSerializer,
    EstimateSerializer,
    WarrantySerializer,
)


def _qr_svg(payload, box_size=10):
    """متن/آدرس را به SVG برداری تبدیل می‌کند (بدون وابستگی به فایل تصویری)."""
    import io

    import qrcode
    from qrcode.image.svg import SvgImage

    img = qrcode.make(payload, image_factory=SvgImage, box_size=box_size, border=2)
    buf = io.BytesIO()
    img.save(buf)
    return buf.getvalue().decode("utf-8")


@api_view(["GET"])
@permission_classes([AllowAny])
def entry_qr(request):
    """QR واقعی ورود مشتری: SVG قابل چاپ در تعمیرگاه → صفحه ورود پنل."""
    from django.conf import settings

    url = f"{settings.FRONTEND_URL}/login"
    return Response({"url": url, "svg": _qr_svg(url)})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def vehicle_qr(request):
    """QR «مشتری همراه با ماشین» — قابل نمایش/چاپ داخل سایت.

    مشتری فقط خودروی خودش را می‌بیند؛ کارکنان هر خودرویی را.
    محتوای QR متن کامل مشتری + خودروست تا با هر اسکنری خوانده شود.
    """
    from vehicles.models import Vehicle

    qs = Vehicle.objects.select_related("customer")
    vehicle_id = request.query_params.get("vehicle")

    if is_staff(request.user):
        if not vehicle_id:
            return Response(
                {"detail": "شناسه خودرو (vehicle) لازم است."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        vehicle = get_object_or_404(qs, pk=vehicle_id)
    else:
        customer = own_customer(request.user)
        if not customer:
            return Response(
                {"detail": "پروفایل مشتری برای این کاربر ثبت نشده است."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if vehicle_id:
            vehicle = get_object_or_404(qs, pk=vehicle_id, customer=customer)
        else:
            vehicle = qs.filter(customer=customer).order_by("-created_at").first()
            if not vehicle:
                return Response(
                    {"detail": "خودرویی برای این مشتری ثبت نشده است."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

    customer = vehicle.customer
    label = f"{vehicle.brand} {vehicle.model}".strip()
    lines = [
        "MobinMotor",
        f"مشتری: {customer.name}",
        f"موبایل: {customer.mobile}",
        f"خودرو: {label}",
    ]
    if vehicle.year:
        lines.append(f"سال: {vehicle.year}")
    if vehicle.color:
        lines.append(f"رنگ: {vehicle.color}")
    if vehicle.plate:
        lines.append(f"پلاک: {vehicle.plate}")
    if vehicle.vin:
        lines.append(f"VIN: {vehicle.vin}")
    lines.append(f"کیلومتر: {vehicle.current_km}")
    payload = "\n".join(lines)

    return Response(
        {
            "payload": payload,
            "svg": _qr_svg(payload),
            "customer": {
                "id": customer.id,
                "name": customer.name,
                "mobile": customer.mobile,
                "code": customer.code,
            },
            "vehicle": {
                "id": vehicle.id,
                "label": label,
                "plate": vehicle.plate,
                "vin": vehicle.vin,
                "year": vehicle.year,
                "color": vehicle.color,
                "current_km": vehicle.current_km,
                "status": vehicle.status,
            },
        }
    )


def own_customer(user):
    return getattr(user, "customer_profile", None)


def is_staff(user):
    return user.is_superuser or getattr(user, "user_type", None) in ("owner", "apprentice")


class EstimateViewSet(viewsets.ModelViewSet):
    queryset = Estimate.objects.select_related("reception", "vehicle").prefetch_related("lines", "approval").all()
    serializer_class = EstimateSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def get_serializer_class(self):
        user = self.request.user
        if getattr(user, "user_type", None) == "apprentice" and not user.is_superuser:
            return EstimateApprenticeSerializer
        return super().get_serializer_class()

    def get_queryset(self):
        qs = super().get_queryset()
        if is_staff(self.request.user):
            base = qs
        else:
            customer = own_customer(self.request.user)
            base = qs.filter(vehicle__customer=customer) if customer else qs.none()
        for key, field in (("reception", "reception_id"), ("vehicle", "vehicle_id"), ("status", "status")):
            v = self.request.query_params.get(key)
            if v:
                base = base.filter(**{field: v})
        return base

    def perform_create(self, serializer):
        if not is_staff(self.request.user):
            raise PermissionDenied("فقط کارکنان برآورد ثبت می‌کنند.")
        serializer.save()

    @action(detail=True, methods=["post"], url_path="notify")
    def notify_customer(self, request, pk=None):
        """ارسال برآورد نهایی به مشتری با پیامک (دستی، بعد از ثبت اقلام)."""
        if not is_staff(request.user):
            raise PermissionDenied("فقط کارکنان برآورد را ارسال می‌کنند.")
        estimate = self.get_object()
        if estimate.status != Estimate.PENDING:
            return Response(
                {"detail": "فقط برآورد در انتظار تأیید قابل ارسال است."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if estimate.lines.count() == 0:
            return Response(
                {"detail": "برآورد خالی است؛ اول اقلام را ثبت کنید."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        key = f"estimate:{estimate.pk}:ready:{estimate.total}:{estimate.lines.count()}"
        log = send_customer_sms(estimate.vehicle.customer, key, estimate_sms(estimate))
        return Response(
            {
                "sent": bool(log and log.status == "sent"),
                "status": log.status if log else "skipped",
                "log": log.id if log else None,
            }
        )


class EstimateLineViewSet(viewsets.ModelViewSet):
    queryset = EstimateLine.objects.select_related("estimate").all()
    serializer_class = EstimateLineSerializer
    # قیمت صنفی/فروش فقط مالک (شاگرد نه مشاهده، نه تغییر).
    permission_classes = [OwnerOnly]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        qs = super().get_queryset()
        estimate_id = self.request.query_params.get("estimate")
        if estimate_id:
            qs = qs.filter(estimate_id=estimate_id)
        return qs

    def perform_create(self, serializer):
        estimate = serializer.validated_data["estimate"]
        if estimate.status != Estimate.PENDING:
            from rest_framework.exceptions import ValidationError

            raise ValidationError("فقط برآورد در انتظار تأیید قابل ویرایش است.")
        serializer.save()


class ApprovalViewSet(viewsets.ModelViewSet):
    queryset = Approval.objects.select_related("estimate", "decided_by").all()
    serializer_class = ApprovalSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        qs = super().get_queryset()
        if is_staff(self.request.user):
            return qs
        customer = own_customer(self.request.user)
        if customer:
            return qs.filter(estimate__vehicle__customer=customer)
        return qs.none()

    def perform_create(self, serializer):
        estimate = serializer.validated_data["estimate"]
        if hasattr(estimate, "approval"):
            from rest_framework.exceptions import ValidationError

            raise ValidationError("این برآورد قبلاً تعیین‌تکلیف شده است.")
        if not is_staff(self.request.user):
            customer = own_customer(self.request.user)
            if not customer or estimate.vehicle.customer_id != customer.id:
                raise PermissionDenied("فقط برآورد خودتان را تأیید کنید.")
        approval = serializer.save(decided_by=self.request.user)
        from accounts.models import audit

        audit(
            self.request.user, "approval.decide",
            f"estimate:{estimate.pk}", f"decision={approval.decision} amount={approval.amount}",
        )
        after_commit_sms(
            estimate.vehicle.customer,
            f"estimate:{estimate.pk}:approval:{approval.pk}",
            estimate_sms(estimate, approval.decision),
        )


class WarrantyViewSet(viewsets.ModelViewSet):
    queryset = Warranty.objects.select_related("vehicle").all()
    serializer_class = WarrantySerializer
    permission_classes = [IsStaffMember]

    @action(detail=False, methods=["get"], url_path="check")
    def check(self, request):
        try:
            from datetime import datetime

            from vehicles.models import Vehicle

            vehicle = Vehicle.objects.get(pk=request.query_params.get("vehicle"))
            on_date = datetime.strptime(request.query_params.get("date", str(date.today())), "%Y-%m-%d").date()
            km = int(request.query_params.get("km", 0) or 0)
        except Exception:
            return Response({"detail": "پارامتر نامعتبر است."}, status=status.HTTP_400_BAD_REQUEST)
        covering = [w for w in vehicle.warranties.all() if w.covers(on_date, km)]
        return Response({
            "covered": bool(covering),
            "warranties": WarrantySerializer(covering, many=True).data,
        })


def _customer_vehicle_or_404(user, vehicle_id):
    from vehicles.models import Vehicle

    try:
        vehicle = Vehicle.objects.select_related("customer").get(pk=vehicle_id)
    except Vehicle.DoesNotExist:
        return None, Response({"detail": "یافت نشد."}, status=status.HTTP_404_NOT_FOUND)
    if not is_staff(user):
        customer = own_customer(user)
        if not customer or vehicle.customer_id != customer.id:
            return None, Response({"detail": "دسترسی ندارید."}, status=status.HTTP_403_FORBIDDEN)
    return vehicle, None


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def passport(request):
    vehicle, err = _customer_vehicle_or_404(request.user, request.query_params.get("vehicle"))
    if err:
        return err
    from receptions.models import ReceptionPhoto

    services = vehicle.mileage_events.filter(source="service").order_by("-created_at")
    last_service = services.first()
    deferred = []
    for insp in vehicle.inspections.prefetch_related("findings").all():
        for f in insp.findings.filter(status="deferred"):
            deferred.append({"title": f.title, "suggested": f.suggested_repair})
    photos = (
        ReceptionPhoto.objects.filter(reception__vehicle=vehicle)
        .select_related("reception")
        .order_by("-created_at")[:60]
    )
    photo_rows = [
        {
            "id": p.id,
            "kind": p.kind,
            "kind_label": dict(ReceptionPhoto.KIND_CHOICES).get(p.kind, p.kind),
            "file": request.build_absolute_uri(p.file.url) if p.file else "",
            "caption": p.caption,
            "created_at": p.created_at.isoformat() if p.created_at else None,
            "reception": p.reception_id,
            "reception_number": p.reception.number,
        }
        for p in photos
    ]
    return Response({
        "vehicle": vehicle.pk,
        "plate": vehicle.plate,
        "current_km": vehicle.current_km,
        "status": vehicle.status,
        "receptions": vehicle.receptions.count(),
        "repairs": vehicle.repair_orders.count(),
        "last_service_km": last_service.km if last_service else None,
        "warranties": WarrantySerializer(vehicle.warranties.filter(status="active"), many=True).data,
        "deferred_repairs": deferred,
        "open_estimates": EstimateSerializer(
            vehicle.estimates.filter(status="pending"), many=True
        ).data,
        "photos": photo_rows,
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def my_cases(request):
    """پرونده‌های باز مشتری با وضعیت لحظه‌ای (بدون هیچ قیمتی)."""
    customer = own_customer(request.user)
    if not customer:
        return Response({"count": 0, "results": []})
    from receptions.models import Reception

    receptions = (
        Reception.objects.filter(customer=customer)
        .exclude(status="delivered")
        .select_related("vehicle")
        .prefetch_related("repair_orders")
        .order_by("-created_at")
    )
    rows = []
    for reception in receptions:
        repair = reception.repair_orders.order_by("id").first()
        waiting = None
        if reception.status == "waiting_part":
            waiting = {
                "reason": repair.waiting_reason if repair else "",
                "part_name": repair.part_name if repair else "",
                "part_eta": repair.part_eta.isoformat() if repair and repair.part_eta else None,
            }
        vehicle = reception.vehicle
        rows.append({
            "id": reception.pk,
            "number": reception.number,
            "status": reception.status,
            "status_label": reception.status_label,
            "problem": reception.problem,
            "km": reception.km,
            "visit_type": reception.visit_type,
            "vehicle": {
                "id": vehicle.pk,
                "label": f"{vehicle.brand} {vehicle.model}".strip(),
                "plate": vehicle.plate,
                "current_km": vehicle.current_km,
            },
            "repair_number": repair.number if repair else None,
            "waiting": waiting,
            "updated_at": reception.updated_at.isoformat(),
        })
    return Response({"count": len(rows), "results": rows})


@api_view(["GET"])
@permission_classes([OwnerOnly])
def delivery(request):
    from receptions.models import Reception

    try:
        reception = Reception.objects.select_related("vehicle", "customer").get(
            pk=request.query_params.get("reception")
        )
    except Reception.DoesNotExist:
        return Response({"detail": "یافت نشد."}, status=status.HTTP_404_NOT_FOUND)
    repairs = [
        {
            "number": ro.number,
            "title": ro.title,
            "status": ro.status,
            "test": ro.test_result,
            "test_passed": ro.test_passed,
        }
        for ro in reception.repair_orders.all()
    ]
    repair = reception.repair_orders.order_by("id").first()
    invoices = [
        {"number": i.number, "total": i.total, "paid": i.paid_amount, "balance": i.balance, "status": i.status}
        for i in reception.invoices.exclude(status="cancelled")
    ]
    # فاکتورهای باز همین خودرو که به این پذیرش لینک نیستند (جا نمانند هنگام تحویل).
    other_invoices = [
        {"number": i.number, "total": i.total, "paid": i.paid_amount, "balance": i.balance, "status": i.status}
        for i in reception.vehicle.invoices.exclude(status="cancelled")
        .exclude(pk__in=[i.pk for i in reception.invoices.all()])
        if i.balance > 0
    ]
    return Response({
        "reception_id": reception.pk,
        "reception": reception.number,
        "vehicle_id": reception.vehicle_id,
        "vehicle": f"{reception.vehicle.brand} {reception.vehicle.model}",
        "vehicle_plate": reception.vehicle.plate,
        "current_km": reception.vehicle.current_km,
        "customer_id": reception.customer_id,
        "customer_name": reception.customer.name,
        "status": reception.status,
        "status_label": reception.status_label,
        "test_passed": repair.test_passed if repair else None,
        "can_deliver": reception.status == "ready" and bool(repair and repair.test_passed),
        "repairs": repairs,
        "invoices": invoices,
        "other_invoices": other_invoices,
        "warranties": WarrantySerializer(reception.vehicle.warranties.filter(status="active"), many=True).data,
    })


@api_view(["POST"])
@permission_classes([OwnerOnly])
def delivery_send(request):
    """ارسال گزارش تحویل به مشتری (اعلان درون‌برنامه‌ای).

    customer az reception khande mishavad (be id ersali etemad nist)."""
    from automation.services import notify_delivery
    from receptions.models import Reception

    try:
        reception = Reception.objects.select_related("vehicle", "customer").get(
            pk=request.data.get("reception")
        )
    except (Reception.DoesNotExist, TypeError, ValueError):
        return Response({"detail": "پذیرش یافت نشد."}, status=404)
    notif = notify_delivery(reception)
    return Response({"notification": notif.id, "customer": reception.customer.name}, status=201)
