"""پیامک‌های مشتری در مراحل کار.

هر پیامک با یک کلید یکتا ثبت می‌شود تا رخداد تکراری/دابل‌کلیک باعث
پیامک دوم نشود. خطای پیامک هرگز گردش کار تعمیرگاه را نمی‌شکند؛
وضعیت واقعی در MessageLog ثبت می‌شود.
"""

from django.db import transaction

from config.jalali import jalali_date

from .models import send_message


def _mobile(customer):
    return (getattr(customer, "mobile", "") or "").strip()


def send_customer_sms(customer, key, body):
    """ارسال یک پیامک مرحله‌ای به مشتری؛ خروجی MessageLog یا None."""
    if customer is None or not _mobile(customer):
        return None
    try:
        return send_message(
            "sms",
            body,
            customer=customer,
            to=_mobile(customer),
            dedupe_key=key,
        )
    except Exception:
        # گردش کار نباید به‌خاطر خطای پیامک متوقف شود.
        return None


def after_commit_sms(customer, key, body):
    """ارسال پس از commit شدن تراکنش (rollback = بدون پیامک)."""
    transaction.on_commit(lambda: send_customer_sms(customer, key, body))


def vehicle_label(reception):
    vehicle = reception.vehicle
    label = f"{vehicle.brand} {vehicle.model}".strip()
    if vehicle.plate:
        label += f" ({vehicle.plate})"
    return label


def _status_label(reception, status):
    return dict(reception._meta.get_field("status").choices).get(status, status)


def reception_created_sms(reception):
    return "\n".join(
        [
            f"MobinMotor | پذیرش {reception.number}",
            f"خودرو: {vehicle_label(reception)}",
            "پذیرش ثبت شد.",
        ]
    )


def reception_status_sms(reception, status, part_name="", part_eta=None):
    lines = [
        f"MobinMotor | پذیرش {reception.number}",
        f"خودرو: {vehicle_label(reception)}",
        f"وضعیت: {_status_label(reception, status)}",
    ]
    if status == "waiting_part":
        if part_name:
            lines.append(f"قطعه: {part_name}")
        if part_eta:
            lines.append(f"زمان تقریبی آماده‌شدن: {jalali_date(part_eta)}")
    if status == "ready":
        lines.append("خودرو آماده تحویل است؛ به تعمیرگاه مراجعه کنید.")
    return "\n".join(lines)


def delivery_sms(reception):
    invoices = list(reception.invoices.exclude(status="cancelled"))
    total = sum(i.total for i in invoices)
    balance = sum(i.balance for i in invoices)
    lines = [
        f"MobinMotor | پذیرش {reception.number}",
        f"خودرو: {vehicle_label(reception)}",
        "خودرو تحویل شد.",
    ]
    if invoices:
        lines.append(f"جمع فاکتور: {total:,} تومان")
        lines.append(f"مانده: {balance:,} تومان")
    return "\n".join(lines)


def appointment_sms(appt, event):
    when = f"{jalali_date(appt.date)} ساعت {appt.time.strftime('%H:%M')}"
    if event == "created":
        text = "در انتظار تأیید تعمیرگاه است."
    elif event == "accepted":
        text = "تأیید شد؛ منتظر شما هستیم."
    else:
        text = "رد شد؛ برای هماهنگی با تعمیرگاه تماس بگیرید."
    return f"MobinMotor | نوبت {when}\n{text}"


def estimate_sms(estimate, decision=""):
    number = estimate.reception.number if estimate.reception_id else "-"
    if decision == "approved":
        return (
            f"MobinMotor | برآورد پذیرش {number}\n"
            f"برآورد تأیید شد. مبلغ: {estimate.total:,} تومان"
        )
    if decision == "rejected":
        return f"MobinMotor | برآورد پذیرش {number}\nبرآورد رد شد."
    if decision == "deferred":
        return f"MobinMotor | برآورد پذیرش {number}\nبرآورد به بعد موکول شد."
    return (
        f"MobinMotor | برآورد پذیرش {number}\n"
        f"برآورد آماده است. مبلغ: {estimate.total:,} تومان\n"
        "برای تأیید وارد پنل مشتری شوید."
    )


def invoice_sms(invoice, event):
    if event == "cancelled":
        return f"MobinMotor | فاکتور {invoice.number}\nفاکتور لغو شد."
    return (
        f"MobinMotor | فاکتور {invoice.number}\n"
        f"فاکتور صادر شد. مبلغ: {invoice.total:,} تومان"
    )


def payment_sms(payment):
    invoice = payment.invoice
    return (
        f"MobinMotor | فاکتور {invoice.number}\n"
        f"پرداخت {payment.amount:,} تومان ثبت شد.\n"
        f"مانده: {invoice.balance:,} تومان"
    )


def reminder_sms(reminder):
    """پیامک یادآوری (سرویس/ضمانت/بدهی/سفارشی) برای مشتری."""
    vehicle = reminder.vehicle
    title = (reminder.title or "").strip()
    # عنوان کوتاه و شناخته‌شده برای اپراتور؛ متن طولانی/تبلیغاتی ممکن است
    # به گوشی نرسد (گزارش تحویل sms.ir فقط «رسیده به مخابرات» می‌ماند).
    lines = [f"MobinMotor | یادآوری {reminder.get_kind_display()}"]
    if vehicle:
        label = f"{vehicle.brand} {vehicle.model}".strip()
        if vehicle.plate:
            label += f" ({vehicle.plate})"
        lines.append(f"خودرو: {label}")
    if title:
        lines.append(f"سرویس: {title}")
    if reminder.due_km:
        lines.append(f"کیلومتر سرویس پیشنهادی: {reminder.due_km:,}")
    if reminder.due_date:
        lines.append(f"تاریخ یادآوری: {jalali_date(reminder.due_date)}")
    # پیام خودکار سرویس با عنوان تکراری است؛ حذفش پیامک را کوتاه و قابل‌تحویل‌تر می‌کند.
    if not (reminder.kind == "service" and title):
        lines.append(reminder.message)
    return "\n".join(lines)
