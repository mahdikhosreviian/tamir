from rest_framework import serializers

from .models import RepairOperation, RepairOrder


class RepairOrderSerializer(serializers.ModelSerializer):
    status_label = serializers.SerializerMethodField()
    reception_status = serializers.CharField(source="reception.status", read_only=True)
    mechanic_name = serializers.CharField(source="mechanic.username", read_only=True, default=None)
    tested_by_name = serializers.CharField(source="tested_by.username", read_only=True, default=None)

    class Meta:
        model = RepairOrder
        fields = [
            "id", "number", "reception", "reception_status", "vehicle", "title",
            "description", "mechanic", "mechanic_name", "status", "status_label", "started_at", "ended_at",
            "test_result", "waiting_reason", "part_name", "part_eta", "waiting_since",
            "test_passed", "test_notes", "tested_by", "tested_by_name", "tested_at",
            "created_at", "updated_at",
        ]
        # وضعیت/نتیجه تست فقط از سرویس گردش‌کار تغییر می‌کنند.
        read_only_fields = [
            "number", "status", "status_label", "reception_status", "started_at", "ended_at",
            "test_result", "waiting_reason", "part_name", "part_eta", "waiting_since",
            "test_passed", "test_notes", "tested_by", "tested_at", "created_at", "updated_at",
        ]

    def get_status_label(self, obj):
        return dict(RepairOrder._meta.get_field("status").choices).get(obj.status, obj.status)


class RepairOperationSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.username", read_only=True, default=None)

    class Meta:
        model = RepairOperation
        fields = ["id", "repair_order", "kind", "text", "user", "user_name", "created_at"]
        read_only_fields = ["repair_order", "user", "created_at"]
