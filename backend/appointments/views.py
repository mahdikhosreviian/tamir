from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import OwnerOnly
from integrations.services import after_commit_sms, appointment_sms

from .models import Appointment
from .serializers import AppointmentSerializer


class AppointmentViewSet(viewsets.ModelViewSet):
    queryset = Appointment.objects.select_related("customer", "vehicle").all()
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        status = self.request.query_params.get("status")
        if status:
            qs = qs.filter(status=status)
        user = self.request.user
        if user.is_superuser or getattr(user, "user_type", None) in ("owner", "apprentice"):
            return qs
        customer = getattr(user, "customer_profile", None)
        if customer:
            return qs.filter(customer=customer)
        return qs.none()

    def perform_create(self, serializer):
        user = self.request.user
        customer = getattr(user, "customer_profile", None)
        if customer and not (
            user.is_superuser or getattr(user, "user_type", None) in ("owner", "apprentice")
        ):
            vehicle = serializer.validated_data.get("vehicle")
            if vehicle and vehicle.customer_id != customer.id:
                raise ValidationError("این خودرو متعلق به شما نیست.")
            try:
                serializer.save(customer=customer)
            except DjangoValidationError as e:
                raise ValidationError({"detail": e.messages})
        else:
            if not serializer.validated_data.get("customer"):
                raise ValidationError({"customer": "مشتری لازم است."})
            try:
                serializer.save()
            except DjangoValidationError as e:
                raise ValidationError({"detail": e.messages})
        appt = serializer.instance
        after_commit_sms(
            appt.customer,
            f"appointment:{appt.pk}:created",
            appointment_sms(appt, "created"),
        )

    def perform_update(self, serializer):
        user = self.request.user
        if not (
            user.is_superuser or getattr(user, "user_type", None) in ("owner", "apprentice")
        ):
            # مشتری: وضعیت/مکانیک/مشتری فقط خواندنی؛ جابه‌جایی رکورد ممنوع.
            for field in ("customer", "status", "mechanic"):
                if field in serializer.validated_data:
                    raise PermissionDenied(f"تغییر «{field}» مجاز نیست.")
            customer = getattr(user, "customer_profile", None)
            vehicle = serializer.validated_data.get("vehicle")
            if vehicle and (not customer or vehicle.customer_id != customer.id):
                raise ValidationError("این خودرو متعلق به شما نیست.")
        try:
            serializer.save()
        except DjangoValidationError as e:
            raise ValidationError({"detail": e.messages})

    @action(detail=True, methods=["post"], url_path="accept", permission_classes=[OwnerOnly])
    def accept(self, request, pk=None):
        appt = self.get_object()
        prev = appt.status
        appt.status = Appointment.ACCEPTED
        try:
            appt.save()
        except DjangoValidationError as e:
            raise ValidationError({"detail": e.messages})
        if prev != Appointment.ACCEPTED:
            self._notify_customer(
                appt, "نوبت تأیید شد",
                f"نوبت {appt.date} ساعت {appt.time} تأیید شد. منتظر شما هستیم.",
            )
            after_commit_sms(
                appt.customer,
                f"appointment:{appt.pk}:accepted",
                appointment_sms(appt, "accepted"),
            )
        return Response(AppointmentSerializer(appt).data)

    @action(detail=True, methods=["post"], url_path="reject", permission_classes=[OwnerOnly])
    def reject(self, request, pk=None):
        appt = self.get_object()
        prev = appt.status
        appt.status = Appointment.REJECTED
        try:
            appt.save()
        except DjangoValidationError as e:
            raise ValidationError({"detail": e.messages})
        if prev != Appointment.REJECTED:
            self._notify_customer(
                appt, "نوبت رد شد",
                f"نوبت {appt.date} ساعت {appt.time} رد شد. برای هماهنگی تماس بگیرید.",
            )
            after_commit_sms(
                appt.customer,
                f"appointment:{appt.pk}:rejected",
                appointment_sms(appt, "rejected"),
            )
        return Response(AppointmentSerializer(appt).data)

    @staticmethod
    def _notify_customer(appt, title, body):
        from automation.models import Notification

        Notification.objects.create(
            customer=appt.customer, kind="appointment", title=title, body=body
        )
