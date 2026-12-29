from rest_framework import serializers

from .models import Approval, Estimate, EstimateLine, Warranty


class EstimateLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = EstimateLine
        fields = ["id", "estimate", "kind", "title", "qty", "unit_price", "trade_price"]


class ApprovalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Approval
        fields = ["id", "estimate", "decision", "note", "amount", "decided_by", "decided_at"]
        read_only_fields = ["amount", "decided_by", "decided_at"]


class EstimateSerializer(serializers.ModelSerializer):
    lines = EstimateLineSerializer(many=True, read_only=True)
    total = serializers.ReadOnlyField()
    approval = ApprovalSerializer(read_only=True)

    class Meta:
        model = Estimate
        fields = ["id", "reception", "vehicle", "discount", "notes", "status", "total", "lines", "approval", "created_at"]
        read_only_fields = ["status", "created_at"]


class EstimateApprenticeSerializer(serializers.ModelSerializer):
    """شاگرد: وضعیت عملیاتی بدون هیچ قیمت (lines/total/takhfif مخفی)."""

    class Meta:
        model = Estimate
        fields = ["id", "reception", "vehicle", "notes", "status", "created_at"]
        read_only_fields = ["status", "created_at"]


class WarrantySerializer(serializers.ModelSerializer):
    class Meta:
        model = Warranty
        fields = [
            "id", "vehicle", "repair_order", "part_name", "start_date", "end_date",
            "mileage_limit", "conditions", "status",
        ]
