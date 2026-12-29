import uuid

from django.core.exceptions import ValidationError
from django.db import models

FLOW = [
    "reception",
    "diagnosis",
    "repair",
    "waiting_part",
    "waiting_lathe",
    "testing",
    "ready",
    "delivered",
]

STATUS_CHOICES = [
    ("reception", "پذیرش"),
    ("diagnosis", "تشخیص"),
    ("repair", "در حال تعمیر"),
    ("waiting_part", "منتظر قطعه"),
    ("waiting_lathe", "در انتظار تراشکار"),
    ("lathe", "تراشکاری"),
    ("testing", "تست نهایی"),
    ("ready", "آماده تحویل"),
    ("delivered", "تحویل شده"),
]

PRIORITY_CHOICES = [
    ("low", "کم"),
    ("normal", "عادی"),
    ("high", "زیاد"),
    ("urgent", "فوری"),
]

VISIT_CHOICES = [
    ("first", "مراجعه اول"),
    ("followup", "پیگیری"),
    ("periodic", "سرویس دوره‌ای"),
    ("other", "سایر"),
]


class Reception(models.Model):
    number = models.CharField(max_length=20, unique=True, blank=True)
    customer = models.ForeignKey("customers.Customer", on_delete=models.PROTECT, related_name="receptions")
    vehicle = models.ForeignKey("vehicles.Vehicle", on_delete=models.PROTECT, related_name="receptions")
    km = models.PositiveIntegerField()
    problem = models.TextField()
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default="normal")
    visit_type = models.CharField(max_length=10, choices=VISIT_CHOICES, default="first")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="reception")
    created_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="receptions"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def clean(self):
        if self.vehicle_id and self.customer_id and self.vehicle.customer_id != self.customer_id:
            raise ValidationError("خودرو باید متعلق به همین مشتری باشد.")
        # وضعیت فقط از مسیر سرویس گردش‌کار (تغییر وضعیت/تست/تحویل) عوض می‌شود؛
        # PATCH مستقیم وضعیت در API غیرفعال است. اینجا فقط یکتایی پذیرش باز چک می‌شود.
        if self.pk is None:
            if Reception.objects.filter(vehicle_id=self.vehicle_id).exclude(status="delivered").exists():
                raise ValidationError("این خودرو یک پذیرش باز دارد.")

    @property
    def status_label(self):
        return dict(STATUS_CHOICES).get(self.status, self.status)

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        self.full_clean()
        super().save(*args, **kwargs)
        if not self.number:
            Reception.objects.filter(pk=self.pk).update(number=f"REC-{self.created_at.year}-{self.pk:05d}")
            self.number = Reception.objects.filter(pk=self.pk).values_list("number", flat=True).first()
        if is_new:
            from automation.models import Reminder
            from vehicles.models import MileageEvent, Vehicle

            MileageEvent.objects.create(vehicle=self.vehicle, km=self.km, source="reception")
            Vehicle.objects.filter(pk=self.vehicle_id).update(status=Vehicle.IN_SHOP)
            # خودرو به تعمیرگاه آمد؛ یادآوری سرویس قبلی دیگر لازم نیست.
            Reminder.objects.filter(
                vehicle_id=self.vehicle_id, kind="service", is_done=False
            ).update(is_done=True)
        if self.status == "delivered":
            from vehicles.models import Vehicle

            Vehicle.objects.filter(pk=self.vehicle_id).update(status=Vehicle.DELIVERED)

    def __str__(self):
        return self.number or f"reception-{self.pk}"


def photo_upload_to(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "bin"
    # نام یکتا تا دو عکس هم‌زمان روی هم نیفتند (قبلاً همه «new.jpg» می‌شدند).
    return f"reception_photos/{instance.reception_id}/{uuid.uuid4().hex}.{ext}"


class ReceptionPhoto(models.Model):
    """عکس/ویدیوی پذیرش (کیلومتر، خودرو، آسیب قبلی). اعتبارسنجی پسوند/حجم/نوع."""

    KIND_CHOICES = [
        ("km", "کیلومتر"),
        ("vehicle", "خودرو"),
        ("damage", "آسیب قبلی"),
        ("other", "سایر"),
    ]
    ALLOWED_EXTS = {"jpg", "jpeg", "png", "webp", "mp4", "mov"}
    MAX_BYTES = 10 * 1024 * 1024

    reception = models.ForeignKey(Reception, on_delete=models.CASCADE, related_name="photos")
    kind = models.CharField(max_length=10, choices=KIND_CHOICES, default="vehicle")
    file = models.FileField(upload_to=photo_upload_to)
    caption = models.CharField(max_length=200, blank=True)
    taken_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="reception_photos"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def clean(self):
        name = getattr(self.file, "name", "") or ""
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if ext not in self.ALLOWED_EXTS:
            raise ValidationError(f"پسوند مجاز نیست: {ext or '؟'}")
        size = getattr(self.file, "size", 0) or 0
        if size > self.MAX_BYTES:
            raise ValidationError("حجم فایل بیشتر از ۱۰ مگابایت است.")
