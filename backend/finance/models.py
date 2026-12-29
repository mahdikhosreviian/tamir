from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Sum


class Invoice(models.Model):
    DRAFT = "draft"
    ISSUED = "issued"
    PARTIAL = "partially_paid"
    PAID = "paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (DRAFT, "پیش‌نویس"),
        (ISSUED, "صادر شده"),
        (PARTIAL, "جزئی پرداخت"),
        (PAID, "پرداخت شده"),
        (OVERDUE, "سررسید گذشته"),
        (CANCELLED, "لغو شده"),
    ]

    number = models.CharField(max_length=20, unique=True, blank=True)
    customer = models.ForeignKey("customers.Customer", on_delete=models.PROTECT, related_name="invoices")
    vehicle = models.ForeignKey(
        "vehicles.Vehicle", on_delete=models.PROTECT, null=True, blank=True, related_name="invoices"
    )
    reception = models.ForeignKey(
        "receptions.Reception", on_delete=models.SET_NULL, null=True, blank=True, related_name="invoices"
    )
    discount = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=14, choices=STATUS_CHOICES, default=DRAFT)
    created_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="invoices"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def subtotal(self):
        return sum(i.qty * i.unit_price for i in self.items.all())

    @property
    def total(self):
        return max(0, self.subtotal - self.discount)

    @property
    def paid_amount(self):
        return self.payments.aggregate(s=Sum("amount"))["s"] or 0

    @property
    def balance(self):
        return self.total - self.paid_amount

    def refresh_status(self):
        if self.status in (self.DRAFT, self.CANCELLED):
            return
        paid = self.paid_amount
        if paid >= self.total and self.total > 0:
            self.status = self.PAID
        elif paid > 0:
            self.status = self.PARTIAL
        elif self.status != self.ISSUED:
            self.status = self.ISSUED
        self.save(update_fields=["status"])

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.number:
            Invoice.objects.filter(pk=self.pk).update(number=f"INV-{self.pk:06d}")
            self.number = Invoice.objects.filter(pk=self.pk).values_list("number", flat=True).first()

    def __str__(self):
        return self.number or f"invoice-{self.pk}"


class InvoiceItem(models.Model):
    KIND_CHOICES = [("part", "قطعه"), ("labor", "اجرت"), ("service", "خدمت")]

    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="items")
    kind = models.CharField(max_length=10, choices=KIND_CHOICES, default="service")
    title = models.CharField(max_length=160)
    qty = models.PositiveIntegerField(default=1)
    unit_price = models.PositiveIntegerField()

    class Meta:
        ordering = ["id"]

    def clean(self):
        if self.invoice.status != Invoice.DRAFT:
            raise ValidationError("فاکتور نهایی قابل ویرایش نیست؛ باید لغو و جایگزین شود.")


class Payment(models.Model):
    METHOD_CHOICES = [
        ("cash", "نقد"),
        ("card", "کارت"),
        ("transfer", "انتقال بانکی"),
        ("online", "آنلاین"),
        ("other", "سایر"),
    ]

    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="payments")
    amount = models.PositiveIntegerField()
    method = models.CharField(max_length=10, choices=METHOD_CHOICES, default="card")
    key = models.CharField(max_length=64, unique=True, blank=True)
    received_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="payments"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if self.invoice.status == Invoice.CANCELLED:
            raise ValidationError("فاکتور لغو شده؛ پرداخت جدید مجاز نیست.")
        super().save(*args, **kwargs)
        self.invoice.refresh_status()

    def __str__(self):
        return f"{self.amount} -> {self.invoice_id}"


class Expense(models.Model):
    CATEGORY_CHOICES = [
        ("rent", "اجاره"),
        ("utilities", "آب/برق/اینترنت"),
        ("tools", "ابزار"),
        ("salary", "حقوق"),
        ("parts", "قطعات"),
        ("transport", "حمل‌ونقل"),
        ("maintenance", "تعمیرات"),
        ("other", "سایر"),
    ]
    METHOD_CHOICES = Payment.METHOD_CHOICES

    category = models.CharField(max_length=14, choices=CATEGORY_CHOICES, default="other")
    amount = models.PositiveIntegerField()
    date = models.DateField()
    description = models.TextField(blank=True)
    method = models.CharField(max_length=10, choices=METHOD_CHOICES, default="cash")
    creator = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="expenses"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date"]
