from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter
from rest_framework.response import Response

from accounts.permissions import IsStaffMember

from .models import RepairOperation, RepairOrder
from .serializers import RepairOperationSerializer, RepairOrderSerializer
from .services import record_test


def _as_bool(value):
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("1", "true", "yes", "on")


class RepairOrderViewSet(viewsets.ModelViewSet):
    queryset = RepairOrder.objects.select_related(
        "reception", "vehicle", "mechanic", "tested_by"
    ).all()
    serializer_class = RepairOrderSerializer
    permission_classes = [IsStaffMember]
    filter_backends = [OrderingFilter]
    ordering_fields = ["created_at"]

    def get_queryset(self):
        qs = super().get_queryset()
        status = self.request.query_params.get("status")
        if status:
            qs = qs.filter(status=status)
        reception_id = self.request.query_params.get("reception")
        if reception_id:
            qs = qs.filter(reception_id=reception_id)
        return qs

    def perform_create(self, serializer):
        reception = serializer.validated_data.get("reception")
        existing = RepairOrder.objects.filter(reception=reception).first()
        if existing:
            raise ValidationError(
                {"detail": f"برای این پذیرش قبلاً پرونده {existing.number} ساخته شده است."}
            )
        try:
            with transaction.atomic():
                serializer.save()
        except IntegrityError:
            raise ValidationError({"detail": "برای این پذیرش قبلاً پرونده تعمیر ساخته شده است."})
        except DjangoValidationError as e:
            raise ValidationError({"detail": e.messages})

    def perform_update(self, serializer):
        try:
            serializer.save()
        except DjangoValidationError as e:
            raise ValidationError({"detail": e.messages})

    @action(detail=True, methods=["post"], url_path="test")
    def record_test_action(self, request, pk=None):
        ro = self.get_object()
        if "passed" not in request.data:
            raise ValidationError({"passed": "نتیجه تست (passed) را مشخص کنید."})
        try:
            ro = record_test(
                ro,
                passed=_as_bool(request.data.get("passed")),
                result=request.data.get("result", ""),
                notes=request.data.get("notes", ""),
                user=request.user,
            )
        except DjangoValidationError as e:
            raise ValidationError({"detail": e.messages})
        return Response(RepairOrderSerializer(ro).data)

    @action(detail=True, methods=["get", "post"], url_path="operations")
    def operations(self, request, pk=None):
        ro = self.get_object()
        if request.method == "GET":
            qs = ro.operations.select_related("user").all()
            return Response(RepairOperationSerializer(qs, many=True).data)
        text = (request.data.get("text") or "").strip()
        if not text:
            raise ValidationError({"text": "متن عملیات را وارد کنید."})
        kind = request.data.get("kind") or "note"
        if kind not in dict(RepairOperation.KIND_CHOICES):
            raise ValidationError({"kind": "نوع عملیات نامعتبر است."})
        op = RepairOperation.objects.create(
            repair_order=ro, kind=kind, text=text, user=request.user
        )
        return Response(RepairOperationSerializer(op).data, status=status.HTTP_201_CREATED)
