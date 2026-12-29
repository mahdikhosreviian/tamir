from django.db import models

CATEGORY_CHOICES = [
    ("engine", "موتور"),
    ("brake", "ترمز"),
    ("suspension", "تعلیق"),
    ("electrical", "برق"),
    ("cooling", "خنک‌کننده"),
    ("ac", "کولر"),
    ("tires", "لاستیک"),
    ("lights", "چراغ‌ها"),
    ("transmission", "گیربکس"),
    ("body", "بدنه"),
    ("other", "سایر"),
]

ITEM_STATUS_CHOICES = [
    ("ok", "سالم"),
    ("attention", "نیاز به توجه"),
    ("repair_needed", "نیاز به تعمیر"),
    ("critical", "بحرانی"),
    ("unchecked", "بررسی نشده"),
    ("na", "شامل نمی‌شود"),
]

SEVERITY_CHOICES = [
    ("low", "کم"),
    ("medium", "متوسط"),
    ("high", "زیاد"),
    ("critical", "بحرانی"),
]

FINDING_STATUS_CHOICES = [
    ("open", "باز"),
    ("converted", "تبدیل به تعمیر پیشنهادی"),
    ("deferred", "به تعویق افتاده"),
    ("ignored", "نادیده گرفته شده"),
]


class Inspection(models.Model):
    vehicle = models.ForeignKey("vehicles.Vehicle", on_delete=models.PROTECT, related_name="inspections")
    reception = models.ForeignKey(
        "receptions.Reception", on_delete=models.SET_NULL, null=True, blank=True, related_name="inspections"
    )
    mechanic = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="inspections"
    )
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"inspection-{self.pk}"


class InspectionItem(models.Model):
    inspection = models.ForeignKey(Inspection, on_delete=models.CASCADE, related_name="items")
    category = models.CharField(max_length=16, choices=CATEGORY_CHOICES, default="other")
    title = models.CharField(max_length=160)
    status = models.CharField(max_length=16, choices=ITEM_STATUS_CHOICES, default="unchecked")
    measurement = models.CharField(max_length=80, blank=True)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.title} ({self.status})"


class Finding(models.Model):
    inspection = models.ForeignKey(Inspection, on_delete=models.CASCADE, related_name="findings")
    item = models.ForeignKey(
        InspectionItem, on_delete=models.SET_NULL, null=True, blank=True, related_name="findings"
    )
    title = models.CharField(max_length=200)
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default="medium")
    suggested_repair = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=FINDING_STATUS_CHOICES, default="open")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
