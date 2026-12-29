from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    OWNER = "owner"
    APPRENTICE = "apprentice"
    CUSTOMER = "customer"
    USER_TYPE_CHOICES = [
        (OWNER, "مالک / مکانیک اصلی"),
        (APPRENTICE, "شاگرد"),
        (CUSTOMER, "مشتری"),
    ]

    user_type = models.CharField(max_length=16, choices=USER_TYPE_CHOICES, default=OWNER)
    phone = models.CharField(max_length=20, blank=True, db_index=True)
    shops = models.ManyToManyField("Shop", blank=True, related_name="staff")

    def is_staff_member(self):
        return self.user_type in (self.OWNER, self.APPRENTICE) or self.is_superuser

    def __str__(self):
        return f"{self.username} ({self.user_type})"


class Shop(models.Model):
    """آمادگی چندشعبه‌ای: فعلاً تک‌شعبه فعال؛ Customer.shop برای آینده nullable است."""

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=60, unique=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    # بازدید رایگان ماهانه: فقط مالک فعال می‌کند (پیش‌فرض خاموش تا پیامک ناخواسته نرود).
    inspection_enabled = models.BooleanField(default=False)
    inspection_start_date = models.DateField(null=True, blank=True)
    inspection_repeat_monthly = models.BooleanField(default=True)
    inspection_message = models.TextField(
        blank=True, help_text="متن قابل ویرایش پیامک بازدید رایگان"
    )

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class AuditLog(models.Model):
    """ردپای عملیات حساس (مالی، override، تأیید). فقط خواندنی؛ مالک می‌بیند."""

    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="audit_logs"
    )
    action = models.CharField(max_length=60, db_index=True)
    object_ref = models.CharField(max_length=60, blank=True)
    detail = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} {self.object_ref}"


def audit(user, action, object_ref="", detail=""):
    return AuditLog.objects.create(user=user, action=action, object_ref=object_ref, detail=detail)


class PhoneOTP(models.Model):
    """کد یک‌بارمصرف ورود مشتری با موبایل. کد فقط هش‌شده نگه‌داری می‌شود."""

    phone = models.CharField(max_length=20, db_index=True)
    code_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    attempts = models.PositiveIntegerField(default=0)
    consumed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"OTP {self.phone} ({'مصرف‌شده' if self.consumed else 'فعال'})"
