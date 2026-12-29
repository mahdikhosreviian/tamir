"""بررسی وضعیت تحویل پیامک‌های اخیر در sms.ir.

استفاده:
    python manage.py sms_status --limit 20
"""

from datetime import datetime, timezone

from django.core.management.base import BaseCommand

from integrations.models import MessageLog, MessageProvider

STATE_LABELS = {
    1: "رسیده به گوشی",
    2: "نرسیده به گوشی",
    3: "پردازش در مخابرات",
    4: "نرسیده به مخابرات",
    5: "رسیده به مخابرات",
    6: "خطا",
    7: "لیست سیاه",
}


class Command(BaseCommand):
    help = "گزارش وضعیت تحویل پیامک‌های اخیر از sms.ir"

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=10)

    def handle(self, *args, **options):
        import json
        import urllib.error
        import urllib.request

        provider = MessageProvider.objects.filter(kind="sms", is_active=True).first()
        if not provider:
            self.stderr.write("ارائه‌دهنده پیامک فعالی وجود ندارد.")
            return
        cfg = provider.config or {}
        if str(cfg.get("api") or "").lower() not in ("smsir", "sms.ir", "sms-ir"):
            self.stderr.write("این دستور فقط برای sms.ir است.")
            return

        logs = (
            MessageLog.objects.filter(channel="sms")
            .exclude(provider_ref="")
            .order_by("-created_at")[: options["limit"]]
        )
        if not logs:
            self.stdout.write("پیامکی با شناسه ارائه‌دهنده ثبت نشده است.")
            return

        for log in logs:
            ref = log.provider_ref
            if "-" in ref:
                url = f"https://api.sms.ir/v1/send/pack/{ref}"
            else:
                url = f"https://api.sms.ir/v1/send/{ref}"
            req = urllib.request.Request(
                url,
                headers={"x-api-key": cfg.get("api_key", ""), "Accept": "application/json"},
            )
            try:
                with urllib.request.urlopen(req, timeout=15) as res:
                    data = json.loads(res.read().decode("utf-8")).get("data")
            except urllib.error.HTTPError as e:
                self.stdout.write(f"#{log.id} {log.to} خطای HTTP {e.code}")
                continue
            except Exception as e:
                self.stdout.write(f"#{log.id} {log.to} خطا: {type(e).__name__}")
                continue

            rows = data if isinstance(data, list) else [data] if isinstance(data, dict) else []
            for row in rows[:1]:
                state = row.get("deliveryState")
                sent = row.get("sendDateTime")
                delivered = row.get("deliveryDateTime")
                sent_at = datetime.fromtimestamp(sent, timezone.utc) if sent else None
                delivered_at = datetime.fromtimestamp(delivered, timezone.utc) if delivered else None
                delay = (
                    f"{(delivered_at - sent_at).total_seconds():.0f}s"
                    if sent_at and delivered_at
                    else "-"
                )
                self.stdout.write(
                    f"#{log.id} {log.to} وضعیت={STATE_LABELS.get(state, 'بدون گزارش تحویل')}"
                    f" ارسال={sent_at.isoformat() if sent_at else '-'}"
                    f" تحویل={delivered_at.isoformat() if delivered_at else '-'}"
                    f" تأخیر={delay}"
                )
