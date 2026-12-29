from django.core.exceptions import ValidationError
from django.db import models


class Appointment(models.Model):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    DONE = "done"
    STATUS_CHOICES = [
        (PENDING, "در انتظار"),
        (ACCEPTED, "تایید شده"),
        (REJECTED, "رد شده"),
        (DONE, "انجام شد"),
    ]
    SERVICE_CHOICES = [
        ("periodic", "سرویس دوره‌ای"),
        ("diag", "دیاگ"),
        ("brake", "ترمز"),
        ("electrical", "برق"),
        ("ac", "کولر"),
        ("general", "تعمیر عمومی"),
        ("other", "سایر"),
    ]

    customer = models.ForeignKey("customers.Customer", on_delete=models.PROTECT, related_name="appointments")
    vehicle = models.ForeignKey(
        "vehicles.Vehicle", on_delete=models.SET_NULL, null=True, blank=True, related_name="appointments"
    )
    service = models.CharField(max_length=12, choices=SERVICE_CHOICES, default="general")
    date = models.DateField()
    time = models.TimeField()
    note = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)
    mechanic = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="appointments"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date", "time"]

    def clean(self):
        from datetime import timedelta

        from django.utils import timezone

        today = timezone.localdate()
        if self.date < today:
            raise ValidationError("تاریخ نوبت نمی‌تواند گذشته باشد (میلادی وارد کنید).")
        if self.date > today + timedelta(days=365):
            raise ValidationError("تاریخ نوبت حداکثر تا یک سال آینده است.")
        clash = Appointment.objects.filter(date=self.date, time=self.time).exclude(
            status__in=[self.REJECTED, self.DONE]
        )
        if self.mechanic_id:
            clash = clash.filter(mechanic=self.mechanic)
        if self.pk:
            clash = clash.exclude(pk=self.pk)
        if clash.exists():
            raise ValidationError("این بازه زمانی قبلاً رزرو شده است.")

    def save(self, *args, **kwargs):
        if self._needs_validation():
            self.full_clean()
        super().save(*args, **kwargs)

    def _needs_validation(self):
        """اعتبارسنجی فقط برای نوبت جدید یا وقتی زمان/مکانیک عوض شده.

        تغییر وضعیت (تأیید/رد/انجام شد) نباید به‌خاطر گذشته بودن تاریخ بلاک شود؛
        وگرنه نوبت‌های قدیمی با خطای 500 قابل مدیریت نیستند.
        """
        if self._state.adding:
            return True
        old = (
            Appointment.objects.filter(pk=self.pk)
            .values("date", "time", "mechanic_id")
            .first()
        )
        if old is None:
            return True
        return (old["date"], old["time"], old["mechanic_id"]) != (
            self.date,
            self.time,
            self.mechanic_id,
        )
