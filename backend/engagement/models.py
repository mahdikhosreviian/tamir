import secrets

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Sum
from django.utils import timezone


class LoyaltyLevel(models.Model):
    name = models.CharField(max_length=40, unique=True)
    threshold = models.PositiveIntegerField(default=0)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return self.name


class LoyaltyAccount(models.Model):
    customer = models.OneToOneField("customers.Customer", on_delete=models.CASCADE, related_name="loyalty")

    class Meta:
        ordering = ["id"]

    @property
    def points(self):
        return self.entries.aggregate(s=Sum("delta"))["s"] or 0

    @property
    def level(self):
        pts = self.points
        level = LoyaltyLevel.objects.filter(threshold__lte=pts).order_by("-order").first()
        return level.name if level else "-"

    def __str__(self):
        return f"{self.customer_id}: {self.points}"


class LoyaltyTransaction(models.Model):
    account = models.ForeignKey(LoyaltyAccount, on_delete=models.CASCADE, related_name="entries")
    delta = models.IntegerField()
    reason = models.CharField(max_length=120)
    ref = models.CharField(max_length=60, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def clean(self):
        if self.delta < 0 and self.account.points + self.delta < 0:
            raise ValidationError("امتیاز کافی نیست.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
        # هم‌خوانی با فیلد نمایشی مشتری (لیست/پرونده مشتری).
        from customers.models import Customer

        Customer.objects.filter(pk=self.account.customer_id).update(
            loyalty_points=max(self.account.points, 0)
        )


class ReferralCode(models.Model):
    customer = models.OneToOneField("customers.Customer", on_delete=models.CASCADE, related_name="referral_code")
    code = models.CharField(max_length=12, unique=True, blank=True)

    class Meta:
        ordering = ["id"]

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = secrets.token_hex(4).upper()
        super().save(*args, **kwargs)


class ReferralEvent(models.Model):
    referrer = models.ForeignKey("customers.Customer", on_delete=models.PROTECT, related_name="referrals_made")
    referred = models.OneToOneField("customers.Customer", on_delete=models.PROTECT, related_name="referred_by")
    reward_points = models.PositiveIntegerField(default=0)
    rewarded = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def clean(self):
        if self.referrer_id == self.referred_id:
            raise ValidationError("معرفی خود مجاز نیست.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def qualify(self, points=100):
        if self.rewarded:
            return False
        account, _ = LoyaltyAccount.objects.get_or_create(customer=self.referrer)
        LoyaltyTransaction.objects.create(account=account, delta=points, reason="معرفی موفق", ref=f"referral-{self.pk}")
        self.rewarded = True
        self.reward_points = points
        self.save(update_fields=["rewarded", "reward_points"])
        return True


class Segment(models.Model):
    name = models.CharField(max_length=80)
    rule = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["id"]

    def evaluate(self):
        from customers.models import Customer

        qs = Customer.objects.filter(is_active=True)
        rule = self.rule or {}
        brand = rule.get("brand")
        if brand:
            qs = qs.filter(vehicles__brand=brand)
        min_visits = rule.get("min_visits")
        if min_visits:
            qs = qs.filter(receptions__isnull=False).distinct()
        no_visit_days = rule.get("no_visit_days")
        if no_visit_days:
            cutoff = timezone.now() - timezone.timedelta(days=no_visit_days)
            recent_ids = set(
                qs.filter(receptions__created_at__gte=cutoff).values_list("id", flat=True)
            )
            qs = qs.exclude(pk__in=recent_ids)
        return qs.distinct()


class Campaign(models.Model):
    DRAFT = "draft"
    ACTIVE = "active"
    ENDED = "ended"
    STATUS_CHOICES = [(DRAFT, "پیش‌نویس"), (ACTIVE, "فعال"), (ENDED, "پایان یافته")]
    CHANNEL_CHOICES = [("sms", "پیامک"), ("telegram", "تلگرام"), ("bale", "بله"), ("web", "وب")]

    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    segment = models.ForeignKey(Segment, on_delete=models.SET_NULL, null=True, blank=True, related_name="campaigns")
    channel = models.CharField(max_length=10, choices=CHANNEL_CHOICES, default="sms")
    offer = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def build_audience(self):
        customers = self.segment.evaluate() if self.segment else self.segment_none()
        created = 0
        for c in customers:
            _, was_created = CampaignRecipient.objects.get_or_create(campaign=self, customer=c)
            created += int(was_created)
        return created

    @staticmethod
    def segment_none():
        from customers.models import Customer

        return Customer.objects.none()

    def funnel(self):
        recs = self.recipients.all()
        return {
            "sent": recs.filter(sent=True).count(),
            "delivered": recs.filter(delivered=True).count(),
            "engaged": recs.filter(engaged=True).count(),
            "booked": recs.filter(booked=True).count(),
            "revenue": recs.aggregate(s=Sum("revenue"))["s"] or 0,
        }


class CampaignRecipient(models.Model):
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="recipients")
    customer = models.ForeignKey("customers.Customer", on_delete=models.CASCADE, related_name="campaign_entries")
    sent = models.BooleanField(default=False)
    delivered = models.BooleanField(default=False)
    engaged = models.BooleanField(default=False)
    booked = models.BooleanField(default=False)
    revenue = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = [("campaign", "customer")]
        ordering = ["id"]
