from datetime import date

from django.db import migrations

# خودروهای خارجی پرکاربرد بازار ایران — قابل ویرایش از پنل مدیریت.
FOREIGN_CARS = {
    "کیا": [
        "سراتو",
        "سراتو کوپه",
        "اسپورتیج",
        "سورنتو",
        "ریو",
        "اپتیما",
        "پیکانتو",
        "استونیک",
        "K5",
        "کارناوال",
    ],
    "هیوندا": [
        "الانترا",
        "سوناتا",
        "توسان",
        "اکسنت",
        "i20",
        "i30",
        "کونا",
        "سانتافه",
        "ورنا",
        "آزرا",
    ],
    "تویوتا": [
        "کرولا",
        "کمری",
        "یاریس",
        "راو۴",
        "لندکروزر",
        "پریوس",
        "هایلوکس",
        "C-HR",
        "آوریس",
        "سوپرا",
    ],
    "نیسان": [
        "قشقایی",
        "جوک",
        "ایکس‌تریل",
        "مورانو",
        "ماکسیما",
        "پاترول",
        "تیدا",
        "ورسا",
        "ناوارا",
        "لیف",
    ],
    "مزدا": [
        "مزدا ۳",
        "مزدا ۶",
        "مزدا ۲",
        "CX-5",
        "CX-3",
        "CX-9",
        "MX-5",
        "BT-50",
        "مزدا ۳۲۳",
        "مزدا ۶۲۶",
    ],
    "میتسوبیشی": [
        "لنسر",
        "اوتلندر",
        "ASX",
        "پاجرو",
        "میراژ",
        "L200",
        "اوتلندر PHEV",
        "اکلیپس کراس",
        "گالانت",
        "مونترو",
    ],
}


def seed_foreign_cars(apps, schema_editor):
    TradePriceList = apps.get_model("inventory", "TradePriceList")

    for brand, models in FOREIGN_CARS.items():
        for model in models:
            name = f"{brand} {model}"
            obj, created = TradePriceList.objects.get_or_create(
                name=name,
                version=1,
                defaults={
                    "origin": "foreign",
                    "effective_from": date(2026, 1, 1),
                    "is_active": True,
                },
            )
            if not created and obj.origin != "foreign":
                obj.origin = "foreign"
                obj.save(update_fields=["origin"])


class Migration(migrations.Migration):
    dependencies = [
        ("inventory", "0006_seed_trade_cars"),
    ]

    operations = [
        migrations.RunPython(seed_foreign_cars, migrations.RunPython.noop),
    ]
