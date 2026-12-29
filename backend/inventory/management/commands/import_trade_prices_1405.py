"""ورود نرخ‌نامه رسمی سال ۱۴۰۵ اتحادیه تعمیرکاران خودرو کرمان.

داده‌ها از ۱۳ فایل PDF رسمی استخراج شده‌اند و در
``inventory/data/trade_prices_1405.json`` نگهداری می‌شوند.

استفاده:
    python manage.py import_trade_prices_1405 --dry-run
    python manage.py import_trade_prices_1405

دستور idempotent است: لیست‌ها را با نام پیدا/می‌سازد و آیتم‌ها را با
کلید (لیست، عنوان) به‌روزرسانی می‌کند. هیچ آیتم یا نسخه‌ای حذف نمی‌شود.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from inventory.models import TradePriceItem, TradePriceList

DEFAULT_DATA = Path(__file__).resolve().parents[2] / "data" / "trade_prices_1405.json"


class Command(BaseCommand):
    help = "ورود/به‌روزرسانی نرخ‌نامه ۱۴۰۵؛ بدون حذف داده‌های قبلی."

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            default=str(DEFAULT_DATA),
            help="مسیر فایل JSON (پیش‌فرض: inventory/data/trade_prices_1405.json)",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="فقط اعتبارسنجی و گزارش؛ چیزی در دیتابیس نوشته نمی‌شود.",
        )
        parser.add_argument(
            "--update-meta",
            action="store_true",
            help="origin/effective_from/notes لیست‌های موجود هم به‌روزرسانی شود.",
        )

    def handle(self, *args, **options):
        path = Path(options["file"])
        if not path.exists():
            raise CommandError(f"فایل پیدا نشد: {path}")

        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise CommandError(f"JSON نامعتبر است: {exc}") from exc

        specs = payload.get("lists") or []
        items = payload.get("items") or []
        if not specs or not items:
            raise CommandError("فایل باید lists و items داشته باشد.")

        self._validate(specs, items)

        dry_run = options["dry_run"]
        stats = Counter()
        list_specs = {spec["name"]: spec for spec in specs}
        list_objs: dict[str, TradePriceList | None] = {}

        with transaction.atomic():
            for name, spec in list_specs.items():
                existing = (
                    TradePriceList.objects.filter(name=name)
                    .order_by("-version")
                    .first()
                )
                if existing is None:
                    stats["lists_created"] += 1
                    if dry_run:
                        list_objs[name] = None
                        continue
                    existing = TradePriceList.objects.create(
                        name=name,
                        origin=spec["origin"],
                        version=1,
                        effective_from=spec["effective_from"],
                        is_active=True,
                        notes=spec.get("notes", ""),
                    )
                    stats["lists_written"] += 1
                else:
                    stats["lists_existing"] += 1
                    if options["update_meta"]:
                        changed = []
                        for field in ("origin", "effective_from", "is_active", "notes"):
                            if field in spec and getattr(existing, field) != spec[field]:
                                setattr(existing, field, spec[field])
                                changed.append(field)
                        if changed:
                            stats["lists_updated"] += 1
                            if not dry_run:
                                existing.save(update_fields=changed)
                list_objs[name] = existing

            for item in items:
                price_list = list_objs[item["list"]]
                list_origin = (
                    price_list.origin
                    if price_list
                    else list_specs[item["list"]]["origin"]
                )
                defaults = {
                    "kind": item.get("kind") or "service",
                    "origin": item.get("origin") or list_origin,
                    "title": item["title"],
                    "vehicle_type": item.get("vehicle_type") or item["list"],
                    "unit": item.get("unit") or "سرویس",
                    "price": int(item["price"]),
                    "notes": item.get("notes") or "",
                }
                if price_list is None:
                    stats["items_created"] += 1
                    continue

                obj = (
                    TradePriceItem.objects.filter(
                        price_list=price_list, title=defaults["title"]
                    )
                    .order_by("id")
                    .first()
                )
                if obj is None:
                    stats["items_created"] += 1
                    if not dry_run:
                        TradePriceItem.objects.create(price_list=price_list, **defaults)
                    continue

                changed = [
                    field
                    for field, value in defaults.items()
                    if getattr(obj, field) != value
                ]
                if changed:
                    stats["items_updated"] += 1
                    if not dry_run:
                        for field in changed:
                            setattr(obj, field, defaults[field])
                        obj.save(update_fields=changed)
                else:
                    stats["items_unchanged"] += 1

        mode = "DRY-RUN" if dry_run else "DONE"
        self.stdout.write(
            f"{mode}: lists created={stats['lists_created']} "
            f"existing={stats['lists_existing']} updated={stats['lists_updated']} | "
            f"items created={stats['items_created']} updated={stats['items_updated']} "
            f"unchanged={stats['items_unchanged']}"
        )
        if dry_run:
            self.stdout.write("هیچ تغییری در دیتابیس ثبت نشد.")

    def _validate(self, specs, items):
        names = [spec.get("name") for spec in specs]
        if any(not name for name in names):
            raise CommandError("همه لیست‌ها باید name داشته باشند.")
        if len(names) != len(set(names)):
            raise CommandError("نام لیست‌ها تکراری است.")

        allowed_origins = {choice[0] for choice in TradePriceList.ORIGIN_CHOICES}
        spec_by_name = {}
        for spec in specs:
            if spec.get("origin") not in allowed_origins:
                raise CommandError(f"origin نامعتبر برای {spec.get('name')}: {spec.get('origin')}")
            if not spec.get("effective_from"):
                raise CommandError(f"effective_from برای {spec.get('name')} خالی است.")
            spec_by_name[spec["name"]] = spec

        seen = {}
        for item in items:
            list_name = item.get("list")
            if list_name not in spec_by_name:
                raise CommandError(f"آیتم به لیست ناشناخته اشاره می‌کند: {list_name}")
            title = str(item.get("title") or "").strip()
            if not title:
                raise CommandError(f"عنوان خالی در لیست {list_name}")
            if len(title) > 160:
                raise CommandError(f"عنوان بیش از ۱۶۰ کاراکتر در {list_name}: {title[:40]}...")
            try:
                price = int(item.get("price"))
            except (TypeError, ValueError):
                raise CommandError(f"قیمت نامعتبر در {list_name}: {item.get('price')!r}")
            if price <= 0:
                raise CommandError(f"قیمت باید مثبت باشد در {list_name}: {title}")
            key = (list_name, title)
            if key in seen and seen[key] != price:
                raise CommandError(
                    f"عنوان تکراری با قیمت متفاوت در {list_name}: {title} "
                    f"({seen[key]:,} vs {price:,})"
                )
            seen[key] = price
