from rest_framework import serializers

from .models import AuditLog, Shop, User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "user_type", "phone", "is_active"]
        read_only_fields = ["is_active"]


class AuditLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True, default="")

    class Meta:
        model = AuditLog
        fields = ["id", "username", "action", "object_ref", "detail", "created_at"]
        read_only_fields = ["id", "username", "action", "object_ref", "detail", "created_at"]


class ShopSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shop
        fields = [
            "id",
            "name",
            "slug",
            "phone",
            "address",
            "is_active",
            "inspection_enabled",
            "inspection_start_date",
            "inspection_repeat_monthly",
            "inspection_message",
        ]


class UserManageSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "user_type", "phone", "is_active", "date_joined"]
        read_only_fields = ["id", "username", "date_joined"]
