from django.db import IntegrityError, models
from django.utils import timezone


class MessageProvider(models.Model):
    KIND_CHOICES = [("sms", "پیامک"), ("telegram", "تلگرام"), ("bale", "بله")]

    name = models.CharField(max_length=80)
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    is_active = models.BooleanField(default=True)
    config = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.kind})"


class MessageLog(models.Model):
    STATUS_CHOICES = [("queued", "در صف"), ("sent", "ارسال شد"), ("failed", "ناموفق")]

    provider = models.ForeignKey(MessageProvider, on_delete=models.SET_NULL, null=True, blank=True, related_name="logs")
    customer = models.ForeignKey(
        "customers.Customer", on_delete=models.SET_NULL, null=True, blank=True, related_name="message_logs"
    )
    channel = models.CharField(max_length=10)
    to = models.CharField(max_length=40, blank=True)
    body = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="queued")
    error = models.TextField(blank=True)
    # کلید یکتاسازی ارسال‌های مرحله‌ای: هر رخداد کار فقط یک پیامک می‌فرستد.
    dedupe_key = models.CharField(max_length=150, unique=True, null=True, blank=True, db_index=True)
    # شناسه بسته/پیام ارائه‌دهنده برای پیگیری وضعیت تحویل.
    provider_ref = models.CharField(max_length=80, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


def send_message(channel, body, customer=None, to="", dedupe_key=None):
    dedupe_key = (dedupe_key or "").strip()[:150] or None
    if dedupe_key:
        existing = MessageLog.objects.filter(dedupe_key=dedupe_key).first()
        if existing:
            return existing
    provider = MessageProvider.objects.filter(kind=channel, is_active=True).first()
    if not to and customer is not None:
        # گیرنده خودکار از پرونده لینک‌شده (bot): chat_id وگرنه موبایل برای پیامک.
        to = (
            getattr(customer, "telegram_chat_id", "") if channel == "telegram"
            else getattr(customer, "bale_chat_id", "") if channel == "bale"
            else getattr(customer, "mobile", "")
        ) or ""
    try:
        log = MessageLog.objects.create(
            provider=provider,
            customer=customer,
            channel=channel,
            to=to,
            body=body,
            dedupe_key=dedupe_key,
        )
    except IntegrityError:
        # دو درخواست هم‌زمان با یک کلید: همان لاگ اول برگردانده می‌شود.
        existing = MessageLog.objects.filter(dedupe_key=dedupe_key).first()
        if existing:
            return existing
        raise
    if not provider:
        log.status = "failed"
        log.error = "ارائه‌دهنده فعالی برای این کانال تنظیم نشده است."
        log.save(update_fields=["status", "error"])
        return log
    if not to:
        log.status = "failed"
        log.error = "گیرنده ندارد (چت لینک نشده؛ مشتری باید در ربات شماره بدهد)."
        log.save(update_fields=["status", "error"])
        return log
    _deliver(log, provider)
    return log


def _deliver(log, provider):
    """تلاش واقعی ارسال برای یک لاگ؛ وضعیت صادقانه ثبت می‌شود (بدون موفق جعلی)."""
    cfg = provider.config or {}
    if not cfg or cfg.get("mode", "real") == "console":
        import sys

        sys.stdout.buffer.write(
            f"[{log.channel}] -> {log.to or log.customer}: {log.body}\n".encode("utf-8", "replace")
        )
        sys.stdout.buffer.flush()
        log.status = "sent"
        log.error = ""
        log.provider_ref = ""
        log.sent_at = timezone.now()
        log.save(update_fields=["status", "error", "provider_ref", "sent_at"])
        return log
    ok, error, ref = _send_via_provider(provider.kind, cfg, log.to, log.body)
    log.status = "sent" if ok else "failed"
    log.error = "" if ok else error
    log.provider_ref = ref if ok else ""
    log.sent_at = timezone.now() if ok else None
    log.save(update_fields=["status", "error", "provider_ref", "sent_at"])
    return log


def _redact(text, secrets):
    out = str(text or "")
    for s in secrets:
        if s and len(str(s)) > 3:
            out = out.replace(str(s), "***")
    return out[:500]


def _http_post_json(url, payload, timeout=10, headers=None):
    import json
    import urllib.error
    import urllib.request

    hdrs = {"Content-Type": "application/json"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=hdrs,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return res.status, json.loads(res.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw or "{}")
        except ValueError:
            return e.code, {"_raw": raw[:200]}


def _http_post_form(url, fields, timeout=10):
    import json
    import urllib.parse
    import urllib.request

    req = urllib.request.Request(
        url,
        data=urllib.parse.urlencode(fields).encode("utf-8"),
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as res:
        raw = res.read().decode("utf-8")
        try:
            return res.status, json.loads(raw or "{}")
        except ValueError:
            return res.status, {"_raw": raw[:200]}


def _send_via_provider(kind, cfg, to, body):
    """ارسال واقعی. برمی‌گرداند (ok, error, provider_ref). توکن هرگز در error نمی‌آید."""
    try:
        if kind == "telegram":
            token = cfg.get("bot_token", "")
            if not token or not to:
                return False, "توکن ربات یا chat_id تنظیم نشده است.", ""
            status, data = _http_post_json(
                f"https://api.telegram.org/bot{token}/sendMessage",
                {"chat_id": to, "text": body},
            )
            if status == 200 and data.get("ok"):
                return True, "", str((data.get("result") or {}).get("message_id") or "")
            return False, f"تلگرام خطا داد ({status}).", ""
        if kind == "bale":
            token = cfg.get("bot_token", "")
            if not token or not to:
                return False, "توکن ربات یا chat_id تنظیم نشده است.", ""
            status, data = _http_post_json(
                f"https://tapi.bale.ai/bot{token}/sendMessage",
                {"chat_id": to, "text": body},
            )
            if status == 200 and data.get("ok"):
                return True, "", str((data.get("result") or {}).get("message_id") or "")
            return False, f"بله خطا داد ({status}).", ""
        if kind == "sms":
            api_key = cfg.get("api_key", "")
            sender = cfg.get("sender", "")
            if not api_key or not to:
                return False, "کلید پیامک یا شماره گیرنده تنظیم نشده است.", ""
            service = str(cfg.get("api") or cfg.get("service") or "kavenegar").lower()
            # تایم‌اوت کوتاه‌تر تا در قطعی/کندی sms.ir، کاربر پشت فرم گیر نکند.
            # با کلید timeout در تنظیمات ارائه‌دهنده قابل تغییر است.
            timeout = int(cfg.get("timeout") or 8)
            if service in ("smsir", "sms.ir", "sms-ir"):
                line = str(cfg.get("line_number") or sender or "").strip()
                if not line:
                    return False, "شماره خط sms.ir (lineNumber) تنظیم نشده است.", ""
                status, data = _http_post_json(
                    "https://api.sms.ir/v1/send/bulk",
                    {
                        "lineNumber": int(line) if line.isdigit() else line,
                        "messageText": body,
                        "mobiles": [to],
                        "sendDateTime": None,
                    },
                    timeout=timeout,
                    headers={"x-api-key": api_key, "Accept": "application/json"},
                )
                ok = status == 200 and isinstance(data, dict) and data.get("status") == 1
                if ok:
                    payload = data.get("data") or {}
                    ref = ""
                    if isinstance(payload, dict):
                        ids = payload.get("messageIds")
                        first = ids[0] if isinstance(ids, list) and ids else None
                        if first in (0, "0"):
                            # sms.ir برای شماره‌های لیست سیاه، messageId=0 برمی‌گرداند.
                            return False, "شماره در لیست سیاه sms.ir است.", ""
                        if first is None and isinstance(ids, list) and ids:
                            return False, "شماره موبایل نامعتبر است یا متن پیامک برای آن مجاز نیست.", ""
                        ref = str(first or payload.get("messageId") or payload.get("packId") or "")
                    return True, "", ref
                msg = data.get("message") if isinstance(data, dict) else ""
                return False, _redact(
                    f"پیامک sms.ir خطا داد ({status}){': ' + str(msg) if msg else ''}",
                    [api_key],
                ), ""
            status, data = _http_post_form(
                f"https://api.kavenegar.com/v1/{api_key}/sms/send.json",
                {"receptor": to, "sender": sender, "message": body},
            )
            ret = (data.get("return") or {}) if isinstance(data, dict) else {}
            if status == 200 and ret.get("status") == 200:
                entries = ret.get("entries") or []
                ref = str((entries[0] or {}).get("messageid") or "") if entries else ""
                return True, "", ref
            return False, f"پیامک خطا داد ({status}).", ""
        return False, f"کانال ناشناخته: {kind}.", ""
    except Exception as e:  # قطع شبکه/تایم‌اوت/پاسخ خراب — صادقانه failed
        return False, _redact(f"خطای اتصال: {e}", [cfg.get("bot_token"), cfg.get("api_key")]), ""


OTP_TEXT = "کد ورود شما: {code} (۵ دقیقه معتبر است.)"


def send_otp(phone, code):
    """ارسال کد ورود؛ با تنظیم `otp_template_id` از API verify sms.ir استفاده می‌کند.

    قالب تأییدشده (خدماتی) سریع‌تر و مطمئن‌تر از پیامک تبلیغاتی تحویل می‌شود.
    اگر قالب تنظیم نشده باشد، همان مسیر bulk قبلی حفظ می‌شود.
    """
    provider = MessageProvider.objects.filter(kind="sms", is_active=True).first()
    body = OTP_TEXT.format(code=code)
    cfg = (provider.config or {}) if provider else {}
    service = str(cfg.get("api") or cfg.get("service") or "").lower()
    template_id = cfg.get("otp_template_id")
    use_verify = bool(
        provider
        and template_id
        and service in ("smsir", "sms.ir", "sms-ir")
        and cfg.get("mode", "real") != "console"
    )
    if not use_verify:
        return send_message("sms", body, to=phone)

    log = MessageLog.objects.create(provider=provider, channel="sms", to=phone, body=body)
    try:
        api_key = cfg.get("api_key", "")
        param_name = str(cfg.get("otp_param_name") or "CODE")
        timeout = int(cfg.get("timeout") or 8)
        status_code, data = _http_post_json(
            "https://api.sms.ir/v1/send/verify",
            {
                "mobile": phone,
                "templateId": int(template_id) if str(template_id).isdigit() else template_id,
                "parameters": [{"name": param_name, "value": str(code)}],
            },
            timeout=timeout,
            headers={"x-api-key": api_key, "Accept": "application/json"},
        )
        ok = status_code == 200 and isinstance(data, dict) and data.get("status") == 1
        payload = (data.get("data") or {}) if isinstance(data, dict) else {}
        log.status = "sent" if ok else "failed"
        log.error = "" if ok else _redact(
            "پیامک (verify) sms.ir خطا داد"
            f" ({status_code})"
            + (": " + str(data.get("message")) if isinstance(data, dict) and data.get("message") else ""),
            [api_key],
        )
        log.provider_ref = str(payload.get("messageId") or "") if isinstance(payload, dict) and ok else ""
        log.sent_at = timezone.now() if ok else None
        log.save(update_fields=["status", "error", "provider_ref", "sent_at"])
    except Exception as e:  # قطع شبکه/تایم‌اوت/پاسخ خراب — صادقانه failed
        log.status = "failed"
        log.error = _redact(f"خطای اتصال: {e}", [cfg.get("api_key")])
        log.save(update_fields=["status", "error"])
    return log


class PaymentIntent(models.Model):
    STATUS_CHOICES = [
        ("pending", "در انتظار"),
        ("paid", "پرداخت شد"),
        ("failed", "ناموفق"),
        ("expired", "منقضی"),
    ]

    invoice = models.ForeignKey("finance.Invoice", on_delete=models.PROTECT, related_name="intents")
    amount = models.PositiveIntegerField()
    provider = models.CharField(max_length=40, blank=True)
    ref = models.CharField(max_length=64, unique=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def confirm(self, user=None):
        from django.db import transaction

        from finance.models import Payment

        with transaction.atomic():
            intent = PaymentIntent.objects.select_for_update().get(pk=self.pk)
            if intent.status == "paid":
                return Payment.objects.filter(key=intent.ref).first()
            if intent.status != "pending":
                return None
            from finance.models import Invoice

            invoice = Invoice.objects.select_for_update().get(pk=intent.invoice_id)
            if intent.amount <= 0 or intent.amount > invoice.balance:
                return None
            payment, _ = Payment.objects.get_or_create(
                key=intent.ref,
                defaults={"invoice": invoice, "amount": intent.amount, "method": "online", "received_by": user},
            )
            intent.status = "paid"
            intent.save(update_fields=["status"])
            return payment
