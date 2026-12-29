from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Sum


class PartCategory(models.Model):
    name = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class Part(models.Model):
    name = models.CharField(max_length=120)
    category = models.ForeignKey(PartCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name="parts")
    brand = models.CharField(max_length=60, blank=True)
    part_number = models.CharField(max_length=60, blank=True, db_index=True)
    unit = models.CharField(max_length=20, default="عدد")
    purchase_price = models.PositiveIntegerField(default=0)
    sale_price = models.PositiveIntegerField(default=0)
    trade_price = models.PositiveIntegerField(default=0)
    min_stock = models.PositiveIntegerField(default=0)
    location = models.CharField(max_length=60, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    @property
    def stock(self):
        return self.transactions.aggregate(s=Sum("qty"))["s"] or 0

    @property
    def is_low(self):
        return self.stock <= self.min_stock

    def save(self, *args, **kwargs):
        changed_by = kwargs.pop("changed_by", None)
        if self.pk:
            old = Part.objects.filter(pk=self.pk).values("purchase_price", "sale_price", "trade_price").first()
            if old and (
                old["purchase_price"] != self.purchase_price
                or old["sale_price"] != self.sale_price
                or old["trade_price"] != self.trade_price
            ):
                super().save(*args, **kwargs)
                PartPriceHistory.objects.create(
                    part=self,
                    purchase_price=self.purchase_price,
                    sale_price=self.sale_price,
                    trade_price=self.trade_price,
                    changed_by=changed_by,
                )
                return
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class PartPriceHistory(models.Model):
    part = models.ForeignKey(Part, on_delete=models.CASCADE, related_name="price_history")
    purchase_price = models.PositiveIntegerField()
    sale_price = models.PositiveIntegerField()
    trade_price = models.PositiveIntegerField()
    changed_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class Supplier(models.Model):
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class PurchaseOrder(models.Model):
    DRAFT = "draft"
    ORDERED = "ordered"
    PARTIAL = "partial"
    RECEIVED = "received"
    CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (DRAFT, "پیش‌نویس"),
        (ORDERED, "سفارش شد"),
        (PARTIAL, "تحویل جزئی"),
        (RECEIVED, "تحویل کامل"),
        (CANCELLED, "لغو شده"),
    ]

    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="orders")
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=DRAFT)
    expected_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def refresh_status(self):
        items = list(PurchaseItem.objects.filter(order=self))
        if not items:
            return
        if all(i.received_qty >= i.qty for i in items):
            self.status = self.RECEIVED
        elif any(i.received_qty > 0 for i in items):
            self.status = self.PARTIAL
        self.save(update_fields=["status"])


class PurchaseItem(models.Model):
    order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="items")
    part = models.ForeignKey(Part, on_delete=models.PROTECT, related_name="purchase_items")
    qty = models.PositiveIntegerField()
    purchase_price = models.PositiveIntegerField()
    received_qty = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["id"]


class TradePriceList(models.Model):
    """فهرست قیمت صنفی هر خودرو؛ نسخه قبلی هرگز حذف نمی‌شود."""

    ORIGIN_CHOICES = [
        ("iranian", "ایرانی"),
        ("chinese", "چینی"),
        ("foreign", "خارجی"),
    ]

    name = models.CharField(max_length=120)
    origin = models.CharField(
        max_length=10, choices=ORIGIN_CHOICES, default="iranian", db_index=True
    )
    version = models.PositiveIntegerField(default=1)
    effective_from = models.DateField()
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-effective_from", "-version"]
        constraints = [
            models.UniqueConstraint(fields=["name", "version"], name="uniq_tradelist_version")
        ]

    def __str__(self):
        return f"{self.name} v{self.version}"


class TradePriceItem(models.Model):
    KIND_CHOICES = [("service", "خدمت"), ("part", "قطعه")]
    ORIGIN_CHOICES = [
        ("iranian", "ایرانی"),
        ("chinese", "چینی"),
        ("foreign", "خارجی"),
    ]

    price_list = models.ForeignKey(TradePriceList, on_delete=models.CASCADE, related_name="items")
    kind = models.CharField(max_length=10, choices=KIND_CHOICES, default="service")
    origin = models.CharField(
        max_length=10, choices=ORIGIN_CHOICES, default="iranian", db_index=True
    )
    title = models.CharField(max_length=160)
    vehicle_type = models.CharField(max_length=60, blank=True)
    unit = models.CharField(max_length=20, default="عدد")
    price = models.PositiveIntegerField()
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return f"{self.title}: {self.price}"


class InventoryTransaction(models.Model):
    KIND_CHOICES = [
        ("purchase_in", "خرید"),
        ("use_out", "مصرف در تعمیر"),
        ("damage_out", "خرابی/ضایعات"),
        ("return_in", "برگشت"),
        ("adjust_in", "اصلاح افزایشی"),
        ("adjust_out", "اصلاح کاهشی"),
    ]

    part = models.ForeignKey(Part, on_delete=models.PROTECT, related_name="transactions")
    kind = models.CharField(max_length=12, choices=KIND_CHOICES)
    qty = models.IntegerField()
    before = models.IntegerField(default=0)
    after = models.IntegerField(default=0)
    user = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="inventory_txns"
    )
    reason = models.CharField(max_length=200, blank=True)
    ref = models.CharField(max_length=60, blank=True)
    override = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @classmethod
    def apply(cls, part, kind, qty, user=None, reason="", ref="", override=False):
        from django.db import transaction

        # اتمیک + قفل ردیف قطعه: مصرف هم‌زمان به منفی کاذب نمی‌رسد.
        # (روی SQLite قفل no-op است؛ روی Postgres قفل واقعی.)
        with transaction.atomic():
            locked = Part.objects.select_for_update().get(pk=part.pk)
            before = locked.stock
            after = before + qty
            if after < 0 and not override:
                raise ValidationError("موجودی کافی نیست.")
            if override and not reason:
                raise ValidationError("برای Override باید دلیل ثبت شود.")
            return cls.objects.create(
                part=locked, kind=kind, qty=qty, before=before, after=after,
                user=user, reason=reason, ref=ref, override=override,
            )
