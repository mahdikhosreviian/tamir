from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from accounts.permissions import OwnerOnly
from integrations.services import after_commit_sms, invoice_sms, payment_sms

from .models import Expense, Invoice, InvoiceItem, Payment
from .serializers import ExpenseSerializer, InvoiceItemSerializer, InvoiceSerializer, PaymentSerializer


class InvoiceViewSet(viewsets.ModelViewSet):
    queryset = Invoice.objects.select_related("customer", "vehicle").prefetch_related("items", "payments").all()
    serializer_class = InvoiceSerializer
    permission_classes = [OwnerOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        for key, field in (
            ("reception", "reception_id"),
            ("vehicle", "vehicle_id"),
            ("status", "status"),
        ):
            value = self.request.query_params.get(key)
            if value:
                qs = qs.filter(**{field: value})
        return qs

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def perform_update(self, serializer):
        if serializer.instance.status != Invoice.DRAFT:
            raise ValidationError("فاکتور نهایی قابل ویرایش نیست؛ باید لغو و جایگزین شود.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.status != Invoice.DRAFT:
            raise ValidationError("فقط پیش‌نویس قابل حذف است.")
        instance.delete()

    @action(detail=True, methods=["post"], url_path="finalize")
    def finalize(self, request, pk=None):
        invoice = self.get_object()
        if invoice.status != Invoice.DRAFT:
            return Response({"detail": "فقط پیش‌نویس نهایی می‌شود."}, status=status.HTTP_400_BAD_REQUEST)
        if invoice.subtotal == 0:
            return Response({"detail": "فاکتور خالی قابل نهایی شدن نیست."}, status=status.HTTP_400_BAD_REQUEST)
        invoice.status = Invoice.ISSUED
        invoice.save(update_fields=["status"])
        from accounts.models import audit

        audit(request.user, "invoice.finalize", f"invoice:{invoice.pk}", f"total={invoice.total}")
        after_commit_sms(
            invoice.customer,
            f"invoice:{invoice.pk}:finalized",
            invoice_sms(invoice, "finalized"),
        )
        return Response(InvoiceSerializer(invoice).data)

    @action(detail=True, methods=["post"], url_path="cancel")
    def cancel(self, request, pk=None):
        invoice = self.get_object()
        if invoice.status == Invoice.CANCELLED:
            return Response({"detail": "قبلاً لغو شده است."}, status=status.HTTP_400_BAD_REQUEST)
        if invoice.paid_amount > 0:
            return Response(
                {"detail": "فاکتور پرداخت دارد؛ لغو مجاز نیست (اصلاحیه/اعتبار در فاز مالی بعدی)."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        invoice.status = Invoice.CANCELLED
        invoice.save(update_fields=["status"])
        from accounts.models import audit

        audit(request.user, "invoice.cancel", f"invoice:{invoice.pk}", f"total={invoice.total}")
        after_commit_sms(
            invoice.customer,
            f"invoice:{invoice.pk}:cancelled",
            invoice_sms(invoice, "cancelled"),
        )
        return Response(InvoiceSerializer(invoice).data)


class InvoiceItemViewSet(viewsets.ModelViewSet):
    queryset = InvoiceItem.objects.select_related("invoice").all()
    serializer_class = InvoiceItemSerializer
    permission_classes = [OwnerOnly]

    def perform_create(self, serializer):
        # اعتبارسنجی قبل از ذخیره (وگرنه قلم نامعتبر روی فاکتور نهایی persist می‌شد).
        inst = InvoiceItem(**serializer.validated_data)
        try:
            inst.full_clean()
        except DjangoValidationError as e:
            raise ValidationError({"detail": e.messages})
        serializer.save()

    def perform_update(self, serializer):
        inst = serializer.instance
        for field, value in serializer.validated_data.items():
            setattr(inst, field, value)
        try:
            inst.full_clean()
        except DjangoValidationError as e:
            raise ValidationError({"detail": e.messages})
        serializer.save()


class PaymentViewSet(viewsets.ModelViewSet):
    queryset = Payment.objects.select_related("invoice").all()
    serializer_class = PaymentSerializer
    permission_classes = [OwnerOnly]
    http_method_names = ["get", "post", "head", "options"]

    def perform_create(self, serializer):
        import uuid

        key = (self.request.data.get("key") or "").strip()
        with transaction.atomic():
            if key:
                existing = Payment.objects.select_for_update().filter(key=key).first()
                if existing:
                    data = self.request.data
                    try:
                        same = (
                            int(data.get("amount", existing.amount)) == existing.amount
                            and int(data.get("invoice", existing.invoice_id)) == existing.invoice_id
                        )
                    except (TypeError, ValueError):
                        same = False
                    if not same:
                        raise ValidationError(
                            "این کلید قبلاً با مبلغ/فاکتور دیگری استفاده شده است."
                        )
                    serializer.instance = existing
                    return
                self._save_payment(serializer, key)
                return
            try:
                self._save_payment(serializer, uuid.uuid4().hex)
            except DjangoValidationError as e:
                raise ValidationError({"detail": e.messages})

    def _save_payment(self, serializer, key):
        invoice = serializer.validated_data["invoice"]
        invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)
        amount = serializer.validated_data["amount"]
        if amount <= 0:
            raise ValidationError("مبلغ باید مثبت باشد.")
        if amount > invoice.balance:
            raise ValidationError("مبلغ بیشتر از مانده فاکتور است.")
        payment = serializer.save(received_by=self.request.user, key=key)
        from accounts.models import audit

        audit(
            self.request.user, "payment.create",
            f"invoice:{invoice.pk}", f"amount={amount} method={serializer.validated_data.get('method')}",
        )
        after_commit_sms(
            invoice.customer,
            f"payment:{payment.pk}:received",
            payment_sms(payment),
        )
        return payment


class ExpenseViewSet(viewsets.ModelViewSet):
    queryset = Expense.objects.all()
    serializer_class = ExpenseSerializer
    permission_classes = [OwnerOnly]

    def perform_create(self, serializer):
        serializer.save(creator=self.request.user)


@api_view(["GET"])
@permission_classes([OwnerOnly])
def finance_summary(request):
    today = timezone.now().date()
    month_start = today.replace(day=1)
    paid_today = Payment.objects.filter(created_at__date=today).aggregate(s=Sum("amount"))["s"] or 0
    paid_month = Payment.objects.filter(created_at__date__gte=month_start).aggregate(s=Sum("amount"))["s"] or 0
    exp_today = Expense.objects.filter(date=today).aggregate(s=Sum("amount"))["s"] or 0
    exp_month = Expense.objects.filter(date__gte=month_start).aggregate(s=Sum("amount"))["s"] or 0
    open_invoices = Invoice.objects.exclude(status__in=[Invoice.PAID, Invoice.CANCELLED, Invoice.DRAFT])
    debt = sum(i.balance for i in open_invoices)
    return Response({
        "received_today": paid_today,
        "received_month": paid_month,
        "expense_today": exp_today,
        "expense_month": exp_month,
        "open_debt": debt,
        "profit_today": paid_today - exp_today,
    })
