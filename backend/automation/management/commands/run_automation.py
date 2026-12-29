"""Scheduled automation runner (cron/systemd friendly).

Nightly digest (21:30 Tehran) — only the admin report, no customer SMS:
    30 21 * * * cd /srv/tamir/backend && ./venv/bin/python manage.py run_automation --digest-only

Advertising SMS lines may only send from 08:00 to 22:00, so 21:30 is the
last safe half-hour slot.

The full runner (reminders + rules) is still available with --digest, and
the digest is idempotent per day.

Also runs the idempotent service-due reminder generator first.
"""
from django.core.management.base import BaseCommand

from automation.models import AutomationRule, Reminder, run_rule, send_daily_digest


class Command(BaseCommand):
    help = "Generate due reminders + run active rules (+ daily digest with --digest or --digest-only)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--digest",
            action="store_true",
            help="Build today's admin digest notification + send to sms/telegram/bale.",
        )
        parser.add_argument(
            "--digest-only",
            action="store_true",
            help="Only build/send today's admin digest (no reminders, rules or customer SMS).",
        )

    def handle(self, *args, **options):
        if options["digest_only"]:
            self.stdout.write(f"digest: {send_daily_digest()}")
            return

        created = Reminder.generate_service_due()
        notified = Reminder.notify_due()
        self.stdout.write(f"reminders generated: {created} notified: {notified}")
        from automation.services import send_monthly_inspection

        self.stdout.write(f"inspection: {send_monthly_inspection()}")
        total_ran = total_skipped = 0
        for rule in AutomationRule.objects.filter(is_active=True):
            result = run_rule(rule)
            total_ran += result["ran"]
            total_skipped += result["skipped"]
            self.stdout.write(f"rule {rule.id} ({rule.name}): {result}")
        self.stdout.write(f"total ran={total_ran} skipped={total_skipped}")
        if options["digest"]:
            self.stdout.write(f"digest: {send_daily_digest()}")
