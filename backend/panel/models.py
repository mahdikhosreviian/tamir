from django.db import models


class Estimate(models.Model):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    STATUS_CHOICES = [
        (PENDING, "در انتظار تایید"),
        (APPROVED, "تایید شده"),
        (REJECTED, "رد شده"),
        (EXPIRED, "منقضی"),
    ]

    reception = models.ForeignKey(
        "receptions.Reception", on_delete=models.PROTECT, related_name="estimates"
    )
    vehicle = models.ForeignKey("vehicles.Vehicle", on_delete=models.PROTECT, related_name="estimates")
    discount = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def total(self):
        return max(0, sum(i.qty * i.unit_price for i in self.lines.all()) - self.discount)


class EstimateLine(models.Model):
    KIND_CHOICES = [("part", "قطعه"), ("labor", "اجرت"), ("service", "خدمت")]

    estimate = models.ForeignKey(Estimate, on_delete=models.CASCADE, related_name="lines")
    kind = models.CharField(max_length=10, choices=KIND_CHOICES, default="service")
    title = models.CharField(max_length=160)
    qty = models.PositiveIntegerField(default=1)
    unit_price = models.PositiveIntegerField()
    trade_price = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["id"]


class Approval(models.Model):
    APPROVED = "approved"
    REJECTED = "rejected"
    DEFERRED = "deferred"
    DECISION_CHOICES = [
        (APPROVED, "تایید"),
        (REJECTED, "رد"),
        (DEFERRED, "فعلاً انجام نشود"),
    ]

    estimate = models.OneToOneField(Estimate, on_delete=models.PROTECT, related_name="approval")
    decision = models.CharField(max_length=10, choices=DECISION_CHOICES)
    note = models.TextField(blank=True)
    amount = models.PositiveIntegerField(default=0)
    decided_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, related_name="approvals"
    )
    decided_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.amount:
            self.amount = self.estimate.total
        super().save(*args, **kwargs)
        mapping = {self.APPROVED: Estimate.APPROVED, self.REJECTED: Estimate.REJECTED, self.DEFERRED: Estimate.PENDING}
        Estimate.objects.filter(pk=self.estimate_id).update(status=mapping[self.decision])


class Warranty(models.Model):
    ACTIVE = "active"
    EXPIRED = "expired"
    CLAIMED = "claimed"
    STATUS_CHOICES = [(ACTIVE, "فعال"), (EXPIRED, "منقضی"), (CLAIMED, "استفاده شده")]

    vehicle = models.ForeignKey("vehicles.Vehicle", on_delete=models.PROTECT, related_name="warranties")
    repair_order = models.ForeignKey(
        "repairs.RepairOrder", on_delete=models.SET_NULL, null=True, blank=True, related_name="warranties"
    )
    part_name = models.CharField(max_length=160, blank=True)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    mileage_limit = models.PositiveIntegerField(null=True, blank=True)
    conditions = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=ACTIVE)

    class Meta:
        ordering = ["-start_date"]

    def covers(self, on_date, km):
        if self.status != self.ACTIVE:
            return False
        if self.end_date and on_date > self.end_date:
            return False
        if self.mileage_limit and km and km > self.mileage_limit:
            return False
        return True
