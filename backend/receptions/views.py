from datetime import date

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter
from rest_framework.response import Response

from accounts.permissions import IsStaffMember, OwnerOnly
from integrations.services import after_commit_sms, reception_created_sms
from repairs.services import change_status, deliver as deliver_reception, ensure_repair_order
from vehicles.models import Vehicle

from .casefile import active_queryset, active_row, casefile_payload
from .models import Reception, ReceptionPhoto
from .serializers import ReceptionPhotoSerializer, ReceptionSerializer


class ReceptionViewSet(viewsets.ModelViewSet):
    queryset = Reception.objects.select_related("customer", "vehicle").prefetch_related("repair_orders").all()
    serializer_class = ReceptionSerializer
    permission_classes = [IsStaffMember]
    filter_backends = [OrderingFilter]
    ordering_fields = ["created_at"]

    def get_permissions(self):
        if getattr(self, "action", None) == "deliver":
            return [OwnerOnly()]
        return super().get_permissions()

    def get_queryset(self):
        qs = super().get_queryset()
        status = self.request.query_params.get("status")
        if status:
            qs = qs.filter(status=status)
        vehicle_id = self.request.query_params.get("vehicle")
        if vehicle_id:
            qs = qs.filter(vehicle_id=vehicle_id)
        return qs

    def perform_create(self, serializer):
        vehicle = serializer.validated_data.get("vehicle")
        try:
            with transaction.atomic():
                if vehicle:
                    # قفل ردیف خودرو برای جلوگیری از دو پذیرش باز هم‌زمان (دابل‌کلیک).
                    Vehicle.objects.select_for_update().get(pk=vehicle.pk)
                    if Reception.objects.filter(vehicle=vehicle).exclude(status="delivered").exists():
                        raise DjangoValidationError("این خودرو یک پذیرش باز دارد.")
                reception = serializer.save(created_by=self.request.user)
                ensure_repair_order(reception, user=self.request.user)
        except IntegrityError:
            raise ValidationError(
                {"detail": "برای این خودرو یک پذیرش باز وجود دارد یا ثبت تکراری انجام شد."}
            )
        except DjangoValidationError as e:
            raise ValidationError({"detail": e.messages})
        after_commit_sms(
            reception.customer,
            f"reception:{reception.pk}:created",
            reception_created_sms(reception),
        )

    def perform_update(self, serializer):
        try:
            serializer.save()
        except DjangoValidationError as e:
            raise ValidationError({"detail": e.messages})

    def _parse_part_eta(self):
        raw = self.request.data.get("part_eta")
        if not raw:
            return None
        try:
            return date.fromisoformat(str(raw))
        except (TypeError, ValueError):
            raise ValidationError({"part_eta": "تاریخ را به شکل YYYY-MM-DD وارد کنید."})

    @action(detail=True, methods=["post"], url_path="status")
    def set_status(self, request, pk=None):
        reception = self.get_object()
        try:
            reception = change_status(
                reception,
                request.data.get("status"),
                user=request.user,
                reason=request.data.get("reason", ""),
                part_name=request.data.get("part_name", ""),
                part_eta=self._parse_part_eta(),
            )
        except DjangoValidationError as e:
            raise ValidationError({"detail": e.messages})
        return Response(ReceptionSerializer(reception).data)

    @action(detail=True, methods=["post"], url_path="deliver")
    def deliver(self, request, pk=None):
        reception = self.get_object()
        # درخواست تکراری/دابل‌کلیک نباید یادآوری جدید بسازد.
        if reception.status == "delivered":
            return Response(ReceptionSerializer(reception).data)
        # تاریخ/کیلومتر یادآوری سرویس بعدی را مکانیک هنگام تحویل انتخاب می‌کند.
        due_date = None
        raw_date = str(request.data.get("reminder_date") or "").strip()
        if raw_date:
            try:
                due_date = date.fromisoformat(raw_date)
            except ValueError:
                raise ValidationError({"detail": ["تاریخ یادآوری معتبر نیست."]})
            if due_date < timezone.localdate():
                raise ValidationError({"detail": ["تاریخ یادآوری نمی‌تواند در گذشته باشد."]})
        due_km = None
        raw_km = request.data.get("reminder_km")
        if raw_km not in (None, ""):
            try:
                due_km = int(raw_km)
            except (TypeError, ValueError):
                raise ValidationError({"detail": ["کیلومتر یادآوری معتبر نیست."]})
            if due_km <= 0:
                raise ValidationError({"detail": ["کیلومتر یادآوری باید بزرگ‌تر از صفر باشد."]})
            if reception.vehicle.current_km and due_km <= reception.vehicle.current_km:
                raise ValidationError(
                    {"detail": ["کیلومتر یادآوری باید بیشتر از کیلومتر فعلی خودرو باشد."]}
                )
        try:
            reception = deliver_reception(reception, user=request.user)
        except DjangoValidationError as e:
            raise ValidationError({"detail": e.messages})
        reminder = None
        if due_date is not None or due_km is not None:
            from automation.models import Reminder

            reminder = Reminder.schedule_after_delivery(
                reception,
                due_date=due_date,
                due_km=due_km,
                message=request.data.get("reminder_message", ""),
                title=request.data.get("reminder_title", ""),
            )
        data = ReceptionSerializer(reception).data
        data["reminder"] = (
            {
                "id": reminder.pk,
                "title": reminder.title,
                "message": reminder.message,
                "due_date": reminder.due_date.isoformat() if reminder.due_date else None,
                "due_km": reminder.due_km,
                "days_left": (
                    (reminder.due_date - timezone.localdate()).days
                    if reminder.due_date
                    else None
                ),
                "notified": reminder.notified_at is not None,
            }
            if reminder
            else None
        )
        return Response(data)

    @action(detail=False, methods=["get"], url_path="active")
    def active(self, request):
        qs = active_queryset()
        search = (request.query_params.get("search") or "").strip()
        if search:
            qs = qs.filter(
                Q(number__icontains=search)
                | Q(customer__name__icontains=search)
                | Q(customer__mobile__icontains=search)
                | Q(vehicle__brand__icontains=search)
                | Q(vehicle__model__icontains=search)
                | Q(vehicle__plate__icontains=search)
                | Q(problem__icontains=search)
            )
        status_param = (request.query_params.get("status") or "").strip()
        status_choices = dict(Reception._meta.get_field("status").choices)
        if status_param:
            wanted = [s for s in status_param.split(",") if s in status_choices]
            if wanted:
                qs = qs.filter(status__in=wanted)
        ordering = request.query_params.get("ordering") or "-updated_at"
        reversed_ = ordering.startswith("-")
        field = ordering.lstrip("-")
        if field not in ("updated_at", "created_at", "priority"):
            field = "updated_at"
        qs = qs.order_by(("-" if reversed_ else "") + field)
        rows = [active_row(reception, request.user) for reception in qs]
        return Response({"count": len(rows), "results": rows})

    @action(detail=True, methods=["get"], url_path="casefile")
    def casefile(self, request, pk=None):
        reception = self.get_object()
        return Response(casefile_payload(reception, request.user))


class ReceptionPhotoViewSet(viewsets.ModelViewSet):
    queryset = ReceptionPhoto.objects.select_related("reception").all()
    serializer_class = ReceptionPhotoSerializer
    permission_classes = [IsStaffMember]
    http_method_names = ["get", "post", "head", "options", "delete"]

    def perform_destroy(self, instance):
        # فایل هم از دیسک پاک شود، وگرنه media با فایل‌های یتیم پر می‌شود.
        instance.file.delete(save=False)
        instance.delete()

    def perform_create(self, serializer):
        inst = ReceptionPhoto(
            reception=serializer.validated_data["reception"],
            kind=serializer.validated_data.get("kind", "vehicle"),
            file=serializer.validated_data["file"],
            caption=serializer.validated_data.get("caption", ""),
        )
        try:
            inst.full_clean(exclude=["taken_by"])
        except DjangoValidationError as e:
            raise ValidationError({"detail": e.messages})
        inst.taken_by = self.request.user
        inst.save()
        # تا پاسخ POST همان رکورد واقعی (id/url فایل) را برگرداند، نه null.
        serializer.instance = inst
