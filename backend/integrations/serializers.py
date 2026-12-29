from rest_framework import serializers

from .models import MessageLog, MessageProvider, PaymentIntent


class MessageProviderSerializer(serializers.ModelSerializer):
    # config فقط نوشتنی است (توکن‌ها هرگز خوانده نمی‌شوند)؛ configured نشان می‌دهد
    # آیا اتصال واقعی تنظیم شده یا حالت کنسول است.
    config = serializers.JSONField(write_only=True, required=False)
    configured = serializers.SerializerMethodField()
    webhook_url = serializers.SerializerMethodField()
    sms_service = serializers.SerializerMethodField()

    class Meta:
        model = MessageProvider
        fields = ["id", "name", "kind", "is_active", "config", "configured", "webhook_url", "sms_service"]

    def get_sms_service(self, obj):
        if obj.kind != "sms":
            return ""
        return str((obj.config or {}).get("api", "kavenegar")).lower()

    def get_configured(self, obj):
        cfg = obj.config or {}
        if not cfg or cfg.get("mode", "real") == "console":
            return False
        if obj.kind in ("telegram", "bale"):
            return bool(cfg.get("bot_token"))
        if obj.kind == "sms":
            return bool(cfg.get("api_key"))
        return True

    def get_webhook_url(self, obj):
        from django.conf import settings

        if obj.kind not in ("telegram", "bale"):
            return ""
        secret = (obj.config or {}).get("webhook_secret", "")
        base = str(getattr(settings, "BACKEND_PUBLIC_URL", "") or "").rstrip("/")
        if not secret or not base:
            return ""
        return f"{base}/api/v1/integrate/bots/{obj.kind}/{secret}/webhook/"

    def update(self, instance, validated_data):
        if "config" in validated_data:
            instance.config = validated_data.pop("config") or {}
        return super().update(instance, validated_data)

    def create(self, validated_data):
        validated_data["config"] = validated_data.get("config") or {}
        return super().create(validated_data)


class MessageLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = MessageLog
        fields = ["id", "provider", "customer", "channel", "to", "body", "status", "error", "created_at"]
        read_only_fields = ["created_at"]


class PaymentIntentSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentIntent
        fields = ["id", "invoice", "amount", "provider", "ref", "status", "created_at"]
        read_only_fields = ["status", "created_at"]
