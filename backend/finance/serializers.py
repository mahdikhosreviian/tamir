from rest_framework import serializers

from .models import Expense, Invoice, InvoiceItem, Payment


class InvoiceItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvoiceItem
        fields = ["id", "invoice", "kind", "title", "qty", "unit_price"]


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ["id", "invoice", "amount", "method", "key", "received_by", "created_at"]
        read_only_fields = ["received_by", "created_at"]
        extra_kwargs = {"key": {"validators": []}}


class InvoiceSerializer(serializers.ModelSerializer):
    items = InvoiceItemSerializer(many=True, read_only=True)
    subtotal = serializers.ReadOnlyField()
    total = serializers.ReadOnlyField()
    paid_amount = serializers.ReadOnlyField()
    balance = serializers.ReadOnlyField()

    class Meta:
        model = Invoice
        fields = [
            "id", "number", "customer", "vehicle", "reception", "discount", "notes",
            "status", "items", "subtotal", "total", "paid_amount", "balance", "created_at",
        ]
        # status فقط از مسیر finalize/cancel عوض می‌شود (audit + قفل نهایی).
        read_only_fields = ["number", "status", "created_at"]


class ExpenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expense
        fields = ["id", "category", "amount", "date", "description", "method", "created_at"]
        read_only_fields = ["created_at"]
