from django.utils import timezone
from rest_framework import serializers

from customers.models import Customer

from .models import AutomationExecution, AutomationRule, Notification, NotificationPreference, Reminder


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "customer", "kind", "title", "body", "link", "is_read", "created_at"]
        read_only_fields = ["created_at"]


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPreference
        fields = ["id", "customer", "category", "sms", "telegram", "bale", "web"]


class ReminderSerializer(serializers.ModelSerializer):
    customer_name = serializers.SerializerMethodField()
    vehicle_label = serializers.SerializerMethodField()
    kind_label = serializers.CharField(source="get_kind_display", read_only=True)
    days_left = serializers.SerializerMethodField()
    total_days = serializers.SerializerMethodField()

    class Meta:
        model = Reminder
        fields = [
            "id", "vehicle", "customer", "customer_name", "vehicle_label",
            "kind", "kind_label", "title", "due_km", "due_date", "message",
            "is_done", "notified_at", "days_left", "total_days", "created_at",
        ]
        read_only_fields = ["created_at", "notified_at", "days_left", "total_days"]

    def get_customer_name(self, obj):
        return obj.customer.name if obj.customer else None

    def get_vehicle_label(self, obj):
        if not obj.vehicle:
            return None
        label = f"{obj.vehicle.brand} {obj.vehicle.model}".strip()
        return f"{label} ({obj.vehicle.plate})" if obj.vehicle.plate else label

    def get_days_left(self, obj):
        if obj.due_date is None:
            return None
        return (obj.due_date - timezone.localdate()).days

    def get_total_days(self, obj):
        if obj.due_date is None:
            return None
        created = timezone.localtime(obj.created_at).date() if obj.created_at else timezone.localdate()
        return max(1, (obj.due_date - created).days)

    def validate(self, attrs):
        # مشتری از خودرو استخراج می‌شود و باید با مالک خودرو یکی باشد.
        vehicle = attrs.get("vehicle", getattr(self.instance, "vehicle", None))
        customer = attrs.get("customer", getattr(self.instance, "customer", None))
        if vehicle is not None:
            if customer is not None and vehicle.customer_id != customer.pk:
                raise serializers.ValidationError({"customer": "خودرو متعلق به این مشتری نیست."})
            customer = vehicle.customer
        if customer is None:
            raise serializers.ValidationError({"customer": "مشتری را انتخاب کنید."})
        attrs["customer"] = customer
        return attrs


class BulkReminderSerializer(serializers.Serializer):
    """ثبت یک یادآوری برای چند مشتری یا همه مشتریان."""

    all = serializers.BooleanField(default=False)
    customers = serializers.PrimaryKeyRelatedField(
        queryset=Customer.objects.all(), many=True, required=False
    )
    kind = serializers.ChoiceField(choices=Reminder.KIND_CHOICES, default="service")
    due_km = serializers.IntegerField(required=False, allow_null=True, min_value=1)
    due_date = serializers.DateField(required=False, allow_null=True)
    message = serializers.CharField(max_length=200)

    def validate(self, attrs):
        if not attrs.get("all") and not attrs.get("customers"):
            raise serializers.ValidationError(
                {"customers": "حداقل یک مشتری انتخاب کنید یا «همه» را بزنید."}
            )
        due_date = attrs.get("due_date")
        if due_date is not None and due_date < timezone.localdate():
            raise serializers.ValidationError(
                {"due_date": "تاریخ یادآوری نمی‌تواند در گذشته باشد."}
            )
        return attrs


class AutomationRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = AutomationRule
        fields = ["id", "name", "trigger", "channel", "template", "is_active", "cooldown_days"]


class AutomationExecutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AutomationExecution
        fields = ["id", "rule", "customer", "action", "channel", "success", "error", "created_at"]
        read_only_fields = ["created_at"]
