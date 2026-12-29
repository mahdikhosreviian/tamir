from django.core.exceptions import ValidationError
from django.db import models


class RepairOrder(models.Model):
    """پرونده تعمیر — برای هر پذیرش دقیقاً یکی (یکتایی در Meta)."""

    number = models.CharField(max_length=20, unique=True, blank=True)
    reception = models.ForeignKey(
        "receptions.Reception", on_delete=models.PROTECT, related_name="repair_orders"
    )
    vehicle = models.ForeignKey("vehicles.Vehicle", on_delete=models.PROTECT, related_name="repair_orders")
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    mechanic = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="repair_orders"
    )
    status = models.CharField(max_length=16, choices=[
        ("waiting", "منتظر شروع"),
        ("in_progress", "در حال انجام"),
        ("waiting_part", "منتظر قطعه"),
        ("waiting_lathe", "در انتظار تراشکار"),
        ("done", "تعمیر انجام شد"),
        ("testing", "در حال تست"),
        ("ready", "آماده تحویل"),
        ("delivered", "تحویل شد"),
    ], default="waiting")
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    test_result = models.TextField(blank=True)
    waiting_reason = models.CharField(max_length=200, blank=True)
    part_name = models.CharField(max_length=160, blank=True)
    part_eta = models.DateField(null=True, blank=True)
    waiting_since = models.DateTimeField(null=True, blank=True)
    test_passed = models.BooleanField(null=True, blank=True)
    test_notes = models.TextField(blank=True)
    tested_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="tested_repair_orders"
    )
    tested_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["reception"], name="uniq_repairorder_reception"),
        ]

    def clean(self):
        if self.vehicle_id and self.reception_id and self.vehicle_id != self.reception.vehicle_id:
            raise ValidationError("خودرو باید همان خودروی پذیرش باشد.")

    def save(self, *args, **kwargs):
        if self.vehicle_id and self.reception_id and self.vehicle_id != self.reception.vehicle_id:
            raise ValidationError("خودرو باید همان خودروی پذیرش باشد.")
        super().save(*args, **kwargs)
        if not self.number:
            RepairOrder.objects.filter(pk=self.pk).update(number=f"RO-{self.pk:06d}")
            self.number = RepairOrder.objects.filter(pk=self.pk).values_list("number", flat=True).first()

    def __str__(self):
        return self.number or f"repair-{self.pk}"


class RepairStatusEvent(models.Model):
    """تاریخچه تغییر وضعیت پرونده (چه کسی، کِی، چرا)."""

    repair_order = models.ForeignKey(RepairOrder, on_delete=models.CASCADE, related_name="status_events")
    from_status = models.CharField(max_length=16, blank=True)
    to_status = models.CharField(max_length=16)
    reason = models.TextField(blank=True)
    part_name = models.CharField(max_length=160, blank=True)
    part_eta = models.DateField(null=True, blank=True)
    user = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="repair_status_events"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class RepairOperation(models.Model):
    """سوابق کار روی پرونده: عیب‌یابی، کار انجام‌شده، یادداشت."""

    KIND_CHOICES = [
        ("diagnosis", "عیب‌یابی"),
        ("work", "کار انجام‌شده"),
        ("note", "یادداشت"),
    ]

    repair_order = models.ForeignKey(RepairOrder, on_delete=models.CASCADE, related_name="operations")
    kind = models.CharField(max_length=12, choices=KIND_CHOICES, default="work")
    text = models.TextField()
    user = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="repair_operations"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
