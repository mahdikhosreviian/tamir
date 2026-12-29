from django.db import models
from django.utils import timezone


class Notification(models.Model):
    KIND_CHOICES = [
        ("reception", "پذیرش"),
        ("status", "وضعیت"),
        ("approval", "تایید"),
        ("invoice", "فاکتور"),
        ("payment", "پرداخت"),
        ("reminder", "یادآوری"),
        ("reward", "پاداش"),
        ("campaign", "کمپین"),
        ("referral", "معرفی"),
        ("appointment", "نوبت"),
        ("digest", "خلاصه روزانه"),
        ("custom", "سفارشی"),
    ]

    customer = models.ForeignKey(
        "customers.Customer", on_delete=models.CASCADE, null=True, blank=True, related_name="notifications"
    )
    kind = models.CharField(max_length=12, choices=KIND_CHOICES, default="custom")
    title = models.CharField(max_length=160)
    body = models.TextField(blank=True)
    link = models.CharField(max_length=200, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class NotificationPreference(models.Model):
    customer = models.ForeignKey("customers.Customer", on_delete=models.CASCADE, related_name="notif_prefs")
    category = models.CharField(max_length=20)
    sms = models.BooleanField(default=True)
    telegram = models.BooleanField(default=False)
    bale = models.BooleanField(default=False)
    web = models.BooleanField(default=True)

    class Meta:
        unique_together = [("customer", "category")]
        ordering = ["id"]


class Reminder(models.Model):
    KIND_CHOICES = [
        ("service", "سرویس"),
        ("deferred", "تعمیر عقب‌افتاده"),
        ("warranty", "ضمانت"),
        ("debt", "بدهی"),
        ("custom", "سفارشی"),
    ]

    vehicle = models.ForeignKey(
        "vehicles.Vehicle", on_delete=models.CASCADE, null=True, blank=True, related_name="reminders"
    )
    customer = models.ForeignKey(
        "customers.Customer", on_delete=models.CASCADE, null=True, blank=True, related_name="reminders"
    )
    kind = models.CharField(max_length=12, choices=KIND_CHOICES, default="custom")
    # نام سرویس (مثلاً «تعویض لنت») برای شمارش معکوس در پنل مشتری.
    title = models.CharField(max_length=120, blank=True)
    due_km = models.PositiveIntegerField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    message = models.CharField(max_length=200)
    is_done = models.BooleanField(default=False)
    # زمان واقعی اعلان/پیامک؛ برای یادآوری زمان‌دار هنگام رسیدن موعد پر می‌شود.
    notified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def is_due(self, today=None):
        """موعد یادآوری رسیده؟ تاریخ یا ۵۰۰ کیلومتر قبل از کیلومتر هدف."""
        today = today or timezone.localdate()
        if self.due_date is not None and self.due_date <= today:
            return True
        if self.due_km is not None:
            threshold = max(self.due_km - 500, 0)
            if self.vehicle_id is not None:
                return self.vehicle.current_km >= threshold
            if self.customer_id is not None:
                # یادآوری مشتری‌محور (مثلاً گروهی): هر کدام از خودروها به مرز رسیده باشد.
                from vehicles.models import Vehicle

                return Vehicle.objects.filter(
                    customer_id=self.customer_id, current_km__gte=threshold
                ).exists()
        return self.due_date is None and self.due_km is None

    @classmethod
    def schedule_after_delivery(cls, reception, due_date=None, due_km=None, message="", title=""):
        """یادآوری سرویس بعدی با تاریخی که مکانیک هنگام تحویل انتخاب می‌کند."""
        if not reception.vehicle_id or not reception.customer_id:
            return None
        if due_date is None and due_km is None:
            return None
        # یادآوری باز قبلی همین خودرو با برنامه جدید تحویل جایگزین می‌شود.
        cls.objects.filter(
            vehicle_id=reception.vehicle_id, kind="service", is_done=False
        ).update(is_done=True)
        clean_title = (title or "").strip()[:80]
        text = (message or "").strip()[:200]
        if not text:
            text = (
                f"سرویس دوره‌ای {clean_title} شما فرا رسیده است."
                if clean_title
                else "زمان سرویس دوره‌ای بعدی خودرو فرا رسیده است."
            )
        reminder = cls.objects.create(
            vehicle_id=reception.vehicle_id,
            customer_id=reception.customer_id,
            kind="service",
            title=clean_title,
            due_date=due_date,
            due_km=due_km,
            message=text[:200],
        )
        if reminder.is_due():
            cls._notify(reminder)
        return reminder

    @classmethod
    def notify_due(cls, today=None):
        """ارسال اعلان/پیامک یادآوری‌های زمان‌دار که موعدشان رسیده (یک‌بار)."""
        today = today or timezone.localdate()
        sent = 0
        query = (
            cls.objects.filter(is_done=False, notified_at__isnull=True)
            .select_related("vehicle", "customer")
        )
        for reminder in query:
            if reminder.due_date is None and reminder.due_km is None:
                continue
            if reminder.is_due(today):
                cls._notify(reminder)
                sent += 1
        return sent

    @classmethod
    def generate_service_due(cls, interval_km=5000, within_km=500):
        from vehicles.models import MileageEvent, Vehicle

        created = 0
        for vehicle in Vehicle.objects.select_related("customer").filter(customer__isnull=False):
            # مبنای سرویس: آخرین سرویس ثبت‌شده؛ اگر نبود، آخرین پذیرش.
            last = (
                MileageEvent.objects.filter(
                    vehicle=vehicle, source__in=["service", "reception"]
                )
                .order_by("-created_at")
                .first()
            )
            if last is None:
                continue
            base = last.km
            current = vehicle.current_km
            remaining = (base + interval_km) - current
            if remaining <= within_km:
                if cls.objects.filter(vehicle=vehicle, kind="service", is_done=False).exists():
                    continue
                if remaining >= 0:
                    message = f"حدود {remaining} کیلومتر تا سرویس پیشنهادی باقی مانده است."
                else:
                    message = f"{abs(remaining)} کیلومتر از سرویس پیشنهادی گذشته است."
                reminder = cls.objects.create(
                    vehicle=vehicle,
                    customer=vehicle.customer,
                    kind="service",
                    due_km=base + interval_km,
                    message=message,
                )
                cls._notify(reminder)
                created += 1
        return created

    @staticmethod
    def _notify(reminder):
        """اعلان در پنل مشتری + پیامک یادآوری (یک‌بار برای هر یادآوری)."""
        from integrations.services import after_commit_sms, reminder_sms

        if reminder.customer_id is None or reminder.notified_at is not None:
            return
        now = timezone.now()
        updated = Reminder.objects.filter(pk=reminder.pk, notified_at__isnull=True).update(
            notified_at=now
        )
        if not updated:
            return
        reminder.notified_at = now
        notif_title = f"یادآوری {reminder.get_kind_display()}"
        if reminder.title:
            notif_title = f"{notif_title}: {reminder.title}"
        Notification.objects.create(
            customer=reminder.customer,
            kind="reminder",
            title=notif_title,
            body=reminder.message,
            link="/my",
        )
        after_commit_sms(
            reminder.customer,
            f"reminder:{reminder.pk}:{reminder.kind}",
            reminder_sms(reminder),
        )


class AutomationRule(models.Model):
    TRIGGER_CHOICES = [
        ("service_due", "نزدیک سرویس"),
        ("deferred_open", "تعمیر عقب‌افتاده باز"),
        ("debt_open", "بدهی باز"),
        ("vehicle_ready", "خودرو آماده"),
        ("low_stock", "کمبود انبار"),
        ("inactive_customer", "مشتری غیرفعال"),
    ]

    name = models.CharField(max_length=120)
    trigger = models.CharField(max_length=20, choices=TRIGGER_CHOICES)
    channel = models.CharField(max_length=10, default="web")
    template = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True)
    cooldown_days = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["id"]

    def evaluate(self):
        from datetime import timedelta

        from customers.models import Customer
        from finance.models import Invoice
        from inspections.models import Finding
        from inventory.models import Part
        from receptions.models import Reception

        if self.trigger == "service_due":
            Reminder.generate_service_due()
            return list(
                Reminder.objects.filter(kind="service", is_done=False).values_list("customer_id", flat=True)
            )
        if self.trigger == "deferred_open":
            return list(
                Finding.objects.filter(status="deferred").values_list(
                    "inspection__vehicle__customer_id", flat=True
                )
            )
        if self.trigger == "debt_open":
            ids = set()
            for inv in Invoice.objects.exclude(status__in=["paid", "cancelled", "draft"]):
                if inv.balance > 0:
                    ids.add(inv.customer_id)
            return list(ids)
        if self.trigger == "vehicle_ready":
            return list(
                Reception.objects.filter(status="ready").values_list("customer_id", flat=True)
            )
        if self.trigger == "low_stock":
            return ["low_stock"] if any(p.is_low for p in Part.objects.all()) else []
        if self.trigger == "inactive_customer":
            cutoff = timezone.now() - timedelta(days=180)
            recent = set(
                Reception.objects.filter(created_at__gte=cutoff).values_list("customer_id", flat=True)
            )
            return list(Customer.objects.exclude(pk__in=recent).values_list("id", flat=True))
        return []


class AutomationExecution(models.Model):
    rule = models.ForeignKey(AutomationRule, on_delete=models.CASCADE, related_name="executions")
    customer = models.ForeignKey(
        "customers.Customer", on_delete=models.SET_NULL, null=True, blank=True, related_name="auto_executions"
    )
    action = models.CharField(max_length=200)
    channel = models.CharField(max_length=10, default="web")
    success = models.BooleanField(default=True)
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


def run_rule(rule):
    from datetime import timedelta

    from customers.models import Customer

    if not rule.is_active:
        return {"ran": 0, "skipped": 0}
    targets = rule.evaluate()
    ran = skipped = 0
    since = timezone.now() - timedelta(days=rule.cooldown_days)
    for target in targets:
        customer = None
        if target != "low_stock":
            try:
                customer = Customer.objects.get(pk=target)
            except Customer.DoesNotExist:
                continue
        if customer and AutomationExecution.objects.filter(
            rule=rule, customer=customer, created_at__gte=since
        ).exists():
            skipped += 1
            continue
        message = rule.template
        Notification.objects.create(
            customer=customer, kind="reminder", title=rule.name, body=message
        )
        AutomationExecution.objects.create(
            rule=rule, customer=customer, action=message, channel=rule.channel, success=True
        )
        ran += 1
    return {"ran": ran, "skipped": skipped}


def _today_workshop_stats():
    """آمار عملیاتی امروز (بدون مبلغ مالی — برای دید شاگرد امن است)."""
    from datetime import timedelta

    from appointments.models import Appointment
    from inventory.models import Part
    from panel.models import Estimate
    from receptions.models import Reception
    from repairs.models import RepairOrder

    today = timezone.localdate()
    return {
        "date": str(today),
        "receptions_today": Reception.objects.filter(created_at__date=today).count(),
        "pending_approval": Estimate.objects.filter(status="pending").count(),
        "waiting_part": RepairOrder.objects.filter(status="waiting_part").count(),
        "active_repairs": RepairOrder.objects.filter(
            status__in=["waiting", "in_progress", "waiting_part", "waiting_lathe", "done", "testing"]
        ).count(),
        "ready": Reception.objects.filter(status="ready").count(),
        "appointments_today": Appointment.objects.filter(date=today).exclude(
            status__in=["rejected", "done"]
        ).count(),
        "low_stock": sum(1 for p in Part.objects.all() if p.is_low),
        "week_ahead": Appointment.objects.filter(
            date__gt=today, date__lte=today + timedelta(days=7)
        ).exclude(status__in=["rejected", "done"]).count(),
    }


def build_digest_text(s):
    return (
        f"خلاصه روزانه تعمیرگاه ({s['date']}):\n"
        f"پذیرش امروز: {s['receptions_today']}\n"
        f"در انتظار تأیید مشتری: {s['pending_approval']}\n"
        f"تعمیرات فعال: {s['active_repairs']} (منتظر قطعه: {s['waiting_part']})\n"
        f"آماده تحویل: {s['ready']}\n"
        f"نوبت امروز: {s['appointments_today']} (۷ روز آینده: {s['week_ahead']})\n"
        f"هشدار انبار: {s['low_stock']}"
    )


def _admin_recipients(value):
    """گیرندگان اعلان ادمین: رشته با کاما/ویرگول یا لیست."""
    if isinstance(value, (list, tuple, set)):
        items = value
    else:
        items = str(value or "").replace("،", ",").replace("؛", ",").split(",")
    return [str(item).strip() for item in items if str(item).strip()]


def send_daily_digest():
    """خلاصه روزانه ساعت ۱۲ شب: اعلان ادمین + ارسال به ۳ کانال.

    روزی یک‌بار (idempotent): اگر خلاصه امروز ساخته شده، همان برمی‌گردد.
    گیرنده هر کانال از config ارائه‌دهنده (`admin_to`) خوانده می‌شود؛
    کانال بدون ارائه‌دهنده/گیرنده صادقانه skipped می‌شود (نه موفق جعلی).
    `admin_to` می‌تواند چند شماره/آیدی باشد (با کاما جدا شده یا لیست).
    """
    from integrations.models import MessageProvider, send_message

    today = timezone.localdate()
    existing = Notification.objects.filter(kind="digest", created_at__date=today).first()
    if existing:
        return {"created": False, "notification": existing.id, "channels": {}}
    stats = _today_workshop_stats()
    text = build_digest_text(stats)
    notif = Notification.objects.create(
        customer=None, kind="digest", title=f"خلاصه روزانه {stats['date']}", body=text
    )
    channels = {}
    for channel in ("sms", "telegram", "bale"):
        provider = MessageProvider.objects.filter(kind=channel, is_active=True).first()
        if not provider:
            channels[channel] = "skipped (no provider)"
            continue
        cfg = provider.config or {}
        if not cfg or cfg.get("mode", "real") == "console":
            channels[channel] = "skipped (console mode)"
            continue
        to = cfg.get("admin_to", "")
        recipients = _admin_recipients(to)
        if not recipients:
            channels[channel] = "skipped (no admin_to)"
            continue
        statuses = [
            send_message(channel, text, customer=None, to=recipient).status
            for recipient in recipients
        ]
        channels[channel] = statuses[0] if len(statuses) == 1 else statuses
    return {"created": True, "notification": notif.id, "channels": channels, "stats": stats}
