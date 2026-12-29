from django.db import models


class OBDDevice(models.Model):
    BLUETOOTH = "bluetooth"
    WIFI = "wifi"
    USB = "usb"
    CONNECTION_CHOICES = [(BLUETOOTH, "بلوتوث"), (WIFI, "وای‌فای"), (USB, "USB")]

    name = models.CharField(max_length=80)
    connection = models.CharField(max_length=12, choices=CONNECTION_CHOICES, default=BLUETOOTH)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class DiagnosticSession(models.Model):
    vehicle = models.ForeignKey("vehicles.Vehicle", on_delete=models.PROTECT, related_name="diag_sessions")
    device = models.ForeignKey(OBDDevice, on_delete=models.SET_NULL, null=True, blank=True, related_name="sessions")
    protocol = models.CharField(max_length=30, blank=True)
    mileage = models.PositiveIntegerField(null=True, blank=True)
    note = models.TextField(blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.mileage:
            from vehicles.models import MileageEvent

            MileageEvent.objects.create(vehicle=self.vehicle, km=self.mileage, source="diagnosis")

    def __str__(self):
        return f"diag-{self.pk}"


class ECU(models.Model):
    session = models.ForeignKey(DiagnosticSession, on_delete=models.CASCADE, related_name="ecus")
    name = models.CharField(max_length=80)
    protocol = models.CharField(max_length=30, blank=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class DTC(models.Model):
    ACTIVE = "active"
    STORED = "stored"
    STATUS_CHOICES = [(ACTIVE, "فعال"), (STORED, "ذخیره‌شده")]

    ecu = models.ForeignKey(ECU, on_delete=models.CASCADE, related_name="dtcs")
    code = models.CharField(max_length=10, db_index=True)
    description = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=ACTIVE)
    freeze_frame = models.JSONField(default=dict, blank=True)
    mechanic_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.code
