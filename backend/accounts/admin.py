from django.contrib import admin

from .models import AuditLog, PhoneOTP, Shop, User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("id", "username", "user_type", "is_active")
    list_filter = ("user_type", "is_active")
    search_fields = ("username",)


@admin.register(Shop)
class ShopAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(PhoneOTP)
class PhoneOTPAdmin(admin.ModelAdmin):
    list_display = ("id", "phone", "consumed", "attempts", "expires_at", "created_at")
    list_filter = ("consumed",)
    search_fields = ("phone",)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "action", "object_ref", "created_at")
    list_filter = ("action",)
    search_fields = ("object_ref",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
