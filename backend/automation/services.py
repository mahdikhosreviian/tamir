"""سرویس‌های اعلان خودکار (گزارش تحویل، بازدید رایگان ماهانه و ...)."""

from django.utils import timezone


def delivery_report_lines(reception):
    """متن گزارش تحویل: تعمیرات انجام‌شده + فاکتورهای لینک‌شده."""
    repairs = list(reception.repair_orders.all().order_by("id"))
    invoices = list(
        reception.invoices.exclude(status="cancelled").prefetch_related("items").order_by("id")
    )
    total = sum(i.total for i in invoices)
    paid = sum(i.paid_amount for i in invoices)
    balance = sum(i.balance for i in invoices)

    lines = [
        f"خودرو: {reception.vehicle.brand} {reception.vehicle.model} ({reception.vehicle.plate or 'بدون پلاک'})",
        f"پذیرش: {reception.number}",
        f"وضعیت: {reception.status_label}",
        "",
        "تعمیرات انجام‌شده:",
    ]
    if repairs:
        for ro in repairs:
            line = f"- {ro.number} • {ro.title} • {ro.get_status_display()}"
            if ro.test_result:
                test = "موفق" if ro.test_passed else "ناموفق" if ro.test_passed is False else "ثبت‌شده"
                line += f" • تست: {ro.test_result} ({test})"
            lines.append(line)
    else:
        lines.append("- موردی ثبت نشده است.")

    lines.extend(["", "فاکتورها:"])
    if invoices:
        for inv in invoices:
            lines.append(
                f"- {inv.number} • {inv.get_status_display()} • جمع: {inv.total:,} تومان"
                f" • پرداخت‌شده: {inv.paid_amount:,} تومان • مانده: {inv.balance:,} تومان"
            )
            for item in inv.items.all():
                lines.append(
                    f"  - {item.title} × {item.qty} • {item.unit_price:,} تومان"
                )
    else:
        lines.append("- فاکتوری برای این پذیرش ثبت نشده است.")

    lines.extend([
        "",
        f"جمع فاکتورها: {total:,} تومان | پرداخت‌شده: {paid:,} تومان | مانده: {balance:,} تومان",
    ])
    return lines


def notify_delivery(reception):
    """ثبت اعلان گزارش تحویل در پنل مشتری + پیامک کوتاه تحویل (یک‌بار)."""
    from integrations.services import after_commit_sms, delivery_sms

    from .models import Notification

    notif = Notification.objects.create(
        customer=reception.customer,
        kind="status",
        title="گزارش تحویل خودرو",
        body="\n".join(delivery_report_lines(reception)),
        link="/my",
    )
    after_commit_sms(
        reception.customer,
        f"reception:{reception.pk}:delivery-report",
        delivery_sms(reception),
    )
    return notif


def inspection_message(shop, customer=None):
    """متن پیامک بازدید رایگان برای یک مشتری (خودروهای ثبت‌شده‌اش)."""
    vehicles = list(customer.vehicles.all()[:4]) if customer is not None else []
    labels = " • ".join(
        f"{v.brand} {v.model}".strip() + (f" ({v.plate})" if v.plate else "")
        for v in vehicles
    )
    lines = ["MobinMotor | بازدید رایگان ماهانه"]
    if labels:
        lines.append(f"خودروهای شما: {labels}")
    text = (getattr(shop, "inspection_message", "") or "").strip()
    lines.append(text or "این ماه بازدید رایگان برای عیب‌یابی خودروها فعال است.")
    lines.append("برای رزرو نوبت با تعمیرگاه تماس بگیرید.")
    return "\n".join(lines)


def send_monthly_inspection(today=None, force=False, test_to=None):
    """ارسال بازدید رایگان ماهانه به همه مشتریان دارای خودرو.

    - فقط وقتی shop.inspection_enabled روشن باشد.
    - از تاریخ شروع به بعد، اولین اجرای روزانه ارسال می‌کند؛ بعد از آن هر ماه یک‌بار.
    - idempotent: برای هر مشتری در هر ماه فقط یک اعلان/پیامک.
    - test_to: فقط یک پیام نمونه به همان شماره (برای تست، بدون دست‌زدن به مشتری‌ها).
    """
    from accounts.models import Shop
    from customers.models import Customer
    from integrations.models import send_message
    from integrations.services import send_customer_sms

    from .models import Notification

    today = today or timezone.localdate()

    if test_to:
        shop = Shop.objects.filter(is_active=True).order_by("id").first()
        # متن تست همان متن واقعی است تا فیلتر پیامکی/خطاهای محتوایی هم مشخص شود.
        body = inspection_message(shop, None)
        log = send_message("sms", body, to=test_to)
        return {
            "sent": 1 if log and log.status == "sent" else 0,
            "status": log.status if log else "failed",
            "test": True,
        }

    shop = Shop.objects.filter(is_active=True).order_by("id").first()
    if shop is None or not shop.inspection_enabled or not shop.inspection_start_date:
        return {"sent": 0, "enabled": False}

    start = shop.inspection_start_date
    if not force and today < start:
        return {"sent": 0, "enabled": True, "reason": "not-started"}

    ym = today.strftime("%Y-%m")
    customers = (
        Customer.objects.filter(vehicles__isnull=False)
        .distinct()
        .prefetch_related("vehicles")
        .order_by("id")
    )
    total = customers.count()
    sent = 0
    skipped = 0
    for customer in customers:
        link = f"/my?inspection={ym}"
        already = Notification.objects.filter(customer=customer, kind="campaign")
        if shop.inspection_repeat_monthly:
            # ماهی یک‌بار؛ اولین اجرای cron بعد از تاریخ شروع هم همان ماه ارسال می‌شود.
            already = already.filter(link=link)
        else:
            # فقط یک‌بار (بدون تکرار ماهانه).
            already = already.filter(link__startswith="/my?inspection=")
        if already.exists():
            skipped += 1
            continue
        body = inspection_message(shop, customer)
        Notification.objects.create(
            customer=customer,
            kind="campaign",
            title="بازدید رایگان ماهانه",
            body=body,
            link=link,
        )
        log = send_customer_sms(customer, f"inspection:{ym}:{customer.pk}", body)
        if log and log.status == "sent":
            sent += 1
    return {
        "sent": sent,
        "skipped": skipped,
        "targeted": total,
        "enabled": True,
        "month": ym,
    }
