from django.db import models


class Customer(models.Model):
    """مشتری تعمیرگاه. موبایل کلید اصلی نیست؛ کد داخلی CUS-xxxx شناسه نمایشی است."""

    user = models.OneToOneField(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="customer_profile"
    )
    shop = models.ForeignKey(
        "accounts.Shop", on_delete=models.SET_NULL, null=True, blank=True, related_name="customers"
    )
    name = models.CharField(max_length=120)
    mobile = models.CharField(max_length=20, db_index=True)
    mobile2 = models.CharField(max_length=20, blank=True)
    telegram_chat_id = models.CharField(max_length=40, blank=True, db_index=True)
    bale_chat_id = models.CharField(max_length=40, blank=True, db_index=True)
    address = models.TextField(blank=True)
    note = models.TextField(blank=True)
    internal_note = models.TextField(blank=True)
    loyalty_points = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def code(self):
        return f"CUS-{self.id:06d}"

    def __str__(self):
        return f"{self.name} ({self.mobile})"
