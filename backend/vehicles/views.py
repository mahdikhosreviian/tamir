from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import MileageEvent, Vehicle
from .serializers import MileageEventSerializer, VehicleSerializer


def _is_staff(user):
    return user.is_superuser or getattr(user, "user_type", None) in ("owner", "apprentice")


def _own_customer(user):
    return getattr(user, "customer_profile", None)


class VehicleViewSet(viewsets.ModelViewSet):
    queryset = Vehicle.objects.select_related("customer").all()
    serializer_class = VehicleSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["brand", "model", "plate", "vin"]
    ordering_fields = ["created_at"]

    def get_serializer(self, *args, **kwargs):
        s = super().get_serializer(*args, **kwargs)
        if not _is_staff(self.request.user) and hasattr(s, "fields"):
            # مشتری customer/status نمی‌فرستد؛ سرور مقدار امن می‌گذارد.
            # (ListSerializer فیلد ندارد — فقط تک‌آبجکت.)
            s.fields["customer"].required = False
            s.fields["status"].required = False
        return s

    def get_queryset(self):
        qs = super().get_queryset()
        if _is_staff(self.request.user):
            customer_id = self.request.query_params.get("customer")
            if customer_id:
                qs = qs.filter(customer_id=customer_id)
            return qs
        customer = _own_customer(self.request.user)
        if customer:
            return qs.filter(customer=customer)
        return qs.none()

    def perform_create(self, serializer):
        if not _is_staff(self.request.user):
            # مشتری: فقط خودرو برای خودش؛ فیلد customer/status ورودی نادیده گرفته
            # می‌شود (anti-IDOR: اتصال به پرونده دیگران غیرممکن).
            customer = _own_customer(self.request.user)
            if not customer:
                raise PermissionDenied("پروفایل مشتری یافت نشد.")
            vehicle = serializer.save(customer=customer, status=Vehicle.HEALTHY)
            km = vehicle.current_km or 0
            if km > 0:
                MileageEvent.objects.create(vehicle=vehicle, km=km, source="manual")
            return
        serializer.save()

    def perform_update(self, serializer):
        if not _is_staff(self.request.user):
            raise PermissionDenied("فقط کارکنان خودرو را ویرایش می‌کنند.")
        serializer.save()

    def perform_destroy(self, instance):
        if not _is_staff(self.request.user):
            raise PermissionDenied("فقط کارکنان خودرو را حذف می‌کنند.")
        instance.delete()

    @action(detail=True, methods=["get"], url_path="history")
    def history(self, request, pk=None):
        vehicle = self.get_object()
        timeline = []
        for r in vehicle.receptions.all().order_by("-created_at"):
            timeline.append({
                "kind": "reception", "at": r.created_at, "ref": r.number,
                "title": r.problem[:80], "status": r.status,
            })
        for i in vehicle.inspections.all().order_by("-created_at"):
            timeline.append({
                "kind": "inspection", "at": i.created_at, "ref": f"inspection-{i.pk}",
                "title": i.note[:80] if i.note else "بازرسی", "status": "",
            })
        for ro in vehicle.repair_orders.all().order_by("-created_at"):
            timeline.append({
                "kind": "repair", "at": ro.created_at, "ref": ro.number or f"repair-{ro.pk}",
                "title": ro.title, "status": ro.status,
            })
        for m in vehicle.mileage_events.all().order_by("-created_at"):
            timeline.append({
                "kind": "mileage", "at": m.created_at, "ref": f"mileage-{m.pk}",
                "title": f"{m.km} km ({m.get_source_display()})", "status": "",
            })
        for s in vehicle.diag_sessions.all().order_by("-started_at"):
            for ecu in s.ecus.all():
                for d in ecu.dtcs.all():
                    timeline.append({
                        "kind": "dtc", "at": d.created_at, "ref": d.code,
                        "title": d.description or d.code, "status": d.status,
                    })
        timeline.sort(key=lambda e: e["at"], reverse=True)
        codes = [e["ref"] for e in timeline if e["kind"] == "dtc"]
        repeats = sorted({c for c in codes if codes.count(c) > 1})
        return Response({
            "vehicle": vehicle.pk,
            "current_km": vehicle.current_km,
            "status": vehicle.status,
            "repeat_dtc": repeats,
            "timeline": timeline,
        })


class MileageEventViewSet(viewsets.ModelViewSet):
    queryset = MileageEvent.objects.select_related("vehicle").all()
    serializer_class = MileageEventSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        qs = super().get_queryset()
        if _is_staff(self.request.user):
            vehicle_id = self.request.query_params.get("vehicle")
            if vehicle_id:
                qs = qs.filter(vehicle_id=vehicle_id)
            return qs
        customer = _own_customer(self.request.user)
        if customer:
            return qs.filter(vehicle__customer=customer)
        return qs.none()

    def perform_create(self, serializer):
        if not _is_staff(self.request.user):
            raise PermissionDenied("فقط کارکنان کیلومتر ثبت می‌کنند.")
        try:
            serializer.save()
        except DjangoValidationError as e:
            raise ValidationError({"km": e.messages})
