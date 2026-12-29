from django.core.exceptions import ValidationError
from django.db import models


class Vehicle(models.Model):
    HEALTHY = "healthy"
    NEEDS_SERVICE = "needs_service"
    IN_SHOP = "in_shop"
    WAITING_PART = "waiting_part"
    SERIOUS = "serious"
    READY = "ready"
    DELIVERED = "delivered"
    STATUS_CHOICES = [
        (HEALTHY, "سالم"),
        (NEEDS_SERVICE, "نیازمند سرویس"),
        (IN_SHOP, "داخل تعمیرگاه"),
        (WAITING_PART, "منتظر قطعه"),
        (SERIOUS, "مشکل جدی"),
        (READY, "آماده تحویل"),
        (DELIVERED, "تحویل شده"),
    ]

    customer = models.ForeignKey("customers.Customer", on_delete=models.CASCADE, related_name="vehicles")
    brand = models.CharField(max_length=60)
    model = models.CharField(max_length=60)
    year = models.PositiveIntegerField(null=True, blank=True)
    color = models.CharField(max_length=30, blank=True)
    plate = models.CharField(max_length=20, blank=True, db_index=True)
    vin = models.CharField(max_length=30, blank=True, null=True, unique=True)
    current_km = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=HEALTHY)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.brand} {self.model} ({self.plate})"


class MileageEvent(models.Model):
    """تاریخچه کیلومتر؛ فقط عدد جاری نگه داشته نمی‌شود."""

    SOURCE_CHOICES = [
        ("reception", "پذیرش"),
        ("inspection", "بازرسی"),
        ("repair", "تعمیر"),
        ("service", "سرویس"),
        ("diagnosis", "تشخیص"),
        ("manual", "دستی"),
    ]

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="mileage_events")
    km = models.PositiveIntegerField()
    source = models.CharField(max_length=16, choices=SOURCE_CHOICES, default="manual")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def clean(self):
        last = self.vehicle.mileage_events.exclude(pk=self.pk).order_by("-created_at").first()
        if last and self.km < last.km:
            raise ValidationError("کیلومتر جدید از آخرین کیلومتر ثبت‌شده کمتر است.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
        if self.km > self.vehicle.current_km:
            Vehicle.objects.filter(pk=self.vehicle_id).update(current_km=self.km)
