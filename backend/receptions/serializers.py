from rest_framework import serializers

from .models import Reception, ReceptionPhoto


class ReceptionSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(read_only=True)
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    vehicle_label = serializers.SerializerMethodField()
    repair_id = serializers.SerializerMethodField()
    repair_number = serializers.SerializerMethodField()

    class Meta:
        model = Reception
        fields = [
            "id", "number", "customer", "customer_name", "vehicle", "vehicle_label",
            "km", "problem", "priority", "visit_type", "status", "status_label",
            "repair_id", "repair_number", "created_by", "created_at",
        ]
        # وضعیت فقط از مسیر /status/ و /deliver/ عوض می‌شود.
        read_only_fields = [
            "number", "status", "created_by", "created_at",
            "customer_name", "vehicle_label", "repair_id", "repair_number",
        ]

    def get_vehicle_label(self, obj):
        return f"{obj.vehicle.brand} {obj.vehicle.model}".strip()

    def _repair(self, obj):
        return obj.repair_orders.order_by("id").first()

    def get_repair_id(self, obj):
        ro = self._repair(obj)
        return ro.id if ro else None

    def get_repair_number(self, obj):
        ro = self._repair(obj)
        return ro.number if ro else None


class ReceptionPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReceptionPhoto
        fields = ["id", "reception", "kind", "file", "caption", "taken_by", "created_at"]
        read_only_fields = ["taken_by", "created_at"]
