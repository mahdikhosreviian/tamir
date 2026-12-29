from datetime import date

from django.db import migrations

# خودروهای پرکاربرد بازار ایران — مالک می‌تواند بعداً خودروی جدید هم اضافه کند.
IRANIAN_CARS = [
    "پراید 111",
    "پراید 131",
    "پراید 141",
    "پراید 151",
    "پژو ۲۰۶ تیپ ۱",
    "پژو ۲۰۶ تیپ ۲",
    "پژو ۲۰۶ تیپ ۳",
    "پژو ۲۰۶ تیپ ۴",
    "پژو ۲۰۶ تیپ ۵",
    "پژو ۲۰۶ SD",
    "پژو ۲۰۷",
    "پژو ۲۰۷ اتوماتیک",
    "پژو ۴۰۵ GLX",
    "پژو ۴۰۵ GLi",
    "پژو ۴۰۵ دوگانه‌سوز",
    "پژو پارس",
    "پژو پارس ELX",
    "پژو پارس TU5",
    "پژو پارس دوگانه‌سوز",
    "سمند LX",
    "سمند EF7",
    "سمند سورن",
    "سمند سورن پلاس",
    "دنا",
    "دنا پلاس",
    "دنا پلاس توربو",
    "رانا",
    "رانا پلاس",
    "تارا",
    "تارا اتوماتیک",
    "کوییک",
    "کوییک R",
    "کوییک S",
    "کوییک اتوماتیک",
    "ساینا",
    "ساینا S",
    "ساینا اتوماتیک",
    "تیبا",
    "تیبا هاچبک",
    "شاهین",
    "شاهین اتوماتیک",
    "آریسان",
    "پیکان",
    "وانت پیکان",
    "رنو تندر ۹۰",
    "رنو پارس تندر",
    "رنو ساندرو",
    "رنو ساندرو استپ‌وی",
    "فیدلیتی",
    "دیگنیتی",
    "کاپرا ۲",
    "ریسپکت",
    "وانت نیسان زامیاد",
]

CHINESE_CARS = [
    "MVM315",
    "MVM 530",
    "MVM 550",
    "MVM X33",
    "MVM X55",
    "چری آریزو ۵",
    "چری آریزو ۶",
    "چری آریزو ۸",
    "چری تیگو ۲",
    "چری تیگو ۴",
    "چری تیگو ۵",
    "چری تیگو ۷",
    "چری تیگو ۷ پرو",
    "چری تیگو ۸",
    "چری تیگو ۸ پرو",
    "چری تیگو ۸ پرومکس",
    "فونیکس FX",
    "فونیکس تیگو ۸ پرو",
    "فونیکس آریزو ۶",
    "هایما S5",
    "هایما S7",
    "هایما 7X",
    "هایما 8S",
    "جک S3",
    "جک S5",
    "جک J4",
    "جک T8",
    "لیفان X60",
    "لیفان X70",
    "لیفان 620",
    "لیفان 820",
    "دانگ‌فنگ H30 Cross",
    "دانگ‌فنگ S30",
    "دانگ‌فنگ AX7",
    "بسترن B30",
    "بسترن B50",
    "چانگان CS15",
    "چانگان CS35",
    "چانگان CS55",
    "چانگان Eado",
    "ام‌جی ۳۶۰",
    "ام‌جی ۵۵۰",
    "ام‌جی ۶",
    "جیلی امگرند 7",
    "جیلی GC6",
    "جیلی X7",
    "برلیانس H230",
    "برلیانس H320",
    "برلیانس H330",
    "وولینگ 630",
    "وولینگ 730",
    "جتور X70",
    "جتور X90",
    "اومودا ۵",
    "اومودا ۷",
    "فیدلیتی پرایم",
    "دیگنیتی پرایم",
]


def seed_cars(apps, schema_editor):
    TradePriceList = apps.get_model("inventory", "TradePriceList")

    for origin, names in (("iranian", IRANIAN_CARS), ("chinese", CHINESE_CARS)):
        for name in names:
            obj, created = TradePriceList.objects.get_or_create(
                name=name,
                version=1,
                defaults={
                    "origin": origin,
                    "effective_from": date(2026, 1, 1),
                    "is_active": True,
                },
            )
            if not created and obj.origin != origin:
                # Liste-haye ghadimi (ghabl az field-e origin) pishfarz iranian shode budand.
                obj.origin = origin
                obj.save(update_fields=["origin"])


class Migration(migrations.Migration):
    dependencies = [
        ("inventory", "0005_tradepricelist_origin"),
    ]

    operations = [
        migrations.RunPython(seed_cars, migrations.RunPython.noop),
    ]
