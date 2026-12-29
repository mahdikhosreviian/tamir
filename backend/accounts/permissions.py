from rest_framework.permissions import BasePermission


class IsStaffMember(BasePermission):
    """مالک و شاگرد (یا سوپریوزر). مشتری به عملیات کارگاه دسترسی ندارد."""

    message = "این عملیات فقط برای کارکنان تعمیرگاه مجاز است."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return user.is_superuser or getattr(user, "user_type", None) in ("owner", "apprentice")


class OwnerOnly(IsStaffMember):
    """فقط مالک (یا سوپریوزر). اطلاعات مالی حساس از شاگرد پنهان می‌ماند."""

    message = "این عملیات فقط برای مالک مجاز است."

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        user = request.user
        return user.is_superuser or getattr(user, "user_type", None) == "owner"
