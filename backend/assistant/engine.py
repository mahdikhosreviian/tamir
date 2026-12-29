"""موتور راهنمای محلی دستیار خودرو.

قانون ۱۲: تشخیص قطعی نمی‌دهد؛ فقط راهنمایی اولیه + سطح فوریت + پیشنهاد بررسی.
دستیار برای پرسش‌های عمومی (آدرس، قیمت، نوبت، سرویس، گارانتی و...) هم
پاسخ کوتاه و کاربردی می‌دهد و در پایان همه پاسخ‌ها یادآوری می‌کند که
جایگزین بررسی تخصصی نیست.
"""

DISCLAIMER = "این پاسخ راهنمایی اولیه است و جایگزین بررسی تخصصی خودرو نیست."

SAFETY_RULES = [
    (
        ("نشت بنزین", "بوی بنزین", "نشت سوخت", "fuel leak"),
        "critical",
        "نشت سوخت خطر جدی دارد. خودرو را در جای امن متوقف کنید، موتور را خاموش کنید و رانندگی نکنید. برای بررسی تخصصی تماس بگیرید.",
    ),
    (
        ("ترمز نمی‌گیرد", "ترمز خالی", "brake failure", "ترمز کار نمی"),
        "critical",
        "مشکل ترمز ایمنی است. رانندگی نکنید و برای بررسی تخصصی تماس بگیرید.",
    ),
    (
        ("جوش آورد", "overheat", "آمپر بالا", "دمای موتور بالا"),
        "high",
        "بالا رفتن دما می‌تواند به موتور آسیب بزند. خودرو را متوقف و پس از خنک شدن، سطح مایع خنک‌کننده را بررسی کنید؛ سپس برای بازدید مراجعه کنید.",
    ),
    (
        ("چراغ روغن", "oil pressure", "فشار روغن"),
        "high",
        "هشدار فشار روغن وضعیت فوری است. موتور را خاموش کنید و رانندگی نکنید تا بررسی شود.",
    ),
    (
        ("دود سفید", "دود سیاه", "دود آبی"),
        "high",
        "دود غیرعادی می‌تواند نشانه مشکل موتور یا سیستم خنک‌کننده باشد. رانندگی طولانی نکنید و برای بازدید بیایید.",
    ),
]

# (کلیدواژه‌ها، حوزه، توضیح کوتاه، سؤال تکمیلی)
SYMPTOM_AREAS = [
    (
        ("تق‌تق", "تق تق", "صدا", "نویز", "دق‌دق"),
        "سیستم استارت، باتری یا اتصالات الکتریکی",
        "اگر صدا هنگام استارت یا در دور پایین است، ابتدا باتری و اتصالات بررسی می‌شود.",
        "آیا صدا بعد از گرم شدن موتور کمتر می‌شود؟",
    ),
    (
        ("لرزش", "vibration", "می‌لرزه", "میلرزه"),
        "چرخ‌ها، ترمز یا سیستم تعلیق",
        "لرزش معمولاً با بالانس چرخ، لاستیک یا جلوبندی مرتبط است.",
        "لرزش در چه سرعتی بیشتر حس می‌شود؟",
    ),
    (
        ("کولر", "سرمایش", "ac", "باد گرم"),
        "گاز کولر، کمپرسور یا فن",
        "اگر باد خنک نیست، ابتدا شارژ گاز و سپس کمپرسور و فن بررسی می‌شود.",
        "آیا باد گرم می‌آید یا اصلاً باد نمی‌آید؟",
    ),
    (
        ("چراغ چک", "check engine", "چراغ هشدار"),
        "سنسورها یا سیستم سوخت‌رسانی",
        "برای چراغ چک، خواندن خطای ECU دقیق‌ترین راه است.",
        "آیا خودرو همراه آن ریپ می‌زند یا توان کم شده؟",
    ),
    (
        ("مصرف سوخت", "بنزین زیاد", "پرمصرف"),
        "فیلتر هوا، شمع‌ها یا سنسور اکسیژن",
        "مصرف بالا معمولاً با فیلتر هوا، شمع یا سنسور اکسیژن مرتبط است.",
        "آخرین سرویس دوره‌ای کی انجام شده است؟",
    ),
    (
        ("باتری", "استارت نمی‌خورد", "روشن نمی‌شود", "خاموش می‌شود"),
        "باتری، دینام یا استارت",
        "اگر خودرو استارت نمی‌خورد، ولتاژ باتری و شارژ دینام را بررسی کنید.",
        "وقتی استارت می‌زنید صدای کلیک می‌شنوید یا چراغ‌ها کم‌نور می‌شوند؟",
    ),
    (
        ("ترمز", "لنت", "دیسک"),
        "لنت، دیسک یا مایع ترمز",
        "صدای جیغ یا لرزش هنگام ترمز نشانه فرسودگی لنت است.",
        "صدا هنگام ترمز گرفتن است یا دائمی؟",
    ),
    (
        ("روغن", "سرویس", "تعویض روغن"),
        "روغن موتور و فیلترها",
        "روغن و فیلتر هوا معمولاً هر ۵٬۰۰۰ کیلومتر یا سالی یک بار بررسی می‌شوند.",
        "آخرین تعویض روغن چه کیلومتری بوده است؟",
    ),
    (
        ("کلاچ", "دنده", "گیربکس"),
        "کلاچ یا گیربکس",
        "سخت جا رفتن دنده یا سر خوردن کلاچ نیاز به بررسی دارد.",
        "مشکل در دنده‌های خاصی است یا همه دنده‌ها؟",
    ),
    (
        ("جلوبندی", "تعلیق", "کمک فنر", "چاله"),
        "جلوبندی و کمک‌فنر",
        "صدای تق‌تق روی دست‌انداز معمولاً از بوش و کمک‌فنر است.",
        "صدا از سمت چپ است یا راست؟",
    ),
    (
        ("فرمان", "غربیلک", "سنگین"),
        "فرمان، جعبه فرمان یا پمپ هیدرولیک",
        "سنگینی فرمان یا لرزش آن باید از نظر روغن هیدرولیک و جلوبندی بررسی شود.",
        "سنگینی دائمی است یا فقط در دور پایین؟",
    ),
    (
        ("آب رادیاتور", "کم شدن آب", "نشتی آب", "رادیاتور", "خنک‌کننده", "ضد یخ"),
        "سیستم خنک‌کننده",
        "کم شدن آب رادیاتور می‌تواند از نشتی واشر یا شلنگ باشد.",
        "سطح آب در چه فاصله‌ای کم می‌شود؟",
    ),
]

# پرسش‌های عمومی که دستیار باید پاسخ کوتاه و قابل اجرا بدهد.
GENERAL_RULES = [
    (
        ("آدرس", "کجا", "نشانی", "لوکیشن", "مسیر", "location", "address"),
        "address",
    ),
    (
        ("تلفن", "شماره تماس", "تماس", "phone", "زنگ"),
        "phone",
    ),
    (
        ("ساعت کاری", "ساعات کاری", "باز است", "تعطیل", "کی باز"),
        "hours",
    ),
    (
        ("نوبت", "رزرو", "وقت", "appointment", "بیام", "بیارم"),
        "appointment",
    ),
    (
        ("قیمت", "هزینه", "چند", "تعرفه", "نرخ", "price", "cost"),
        "price",
    ),
    (
        ("گارانتی", "ضمانت", "warranty"),
        "warranty",
    ),
    (
        ("فاکتور", "صورتحساب", "پرداخت", "بدهی", "قسط", "invoice", "payment"),
        "finance",
    ),
    (
        ("وضعیت", "ماشینم", "خودروم", "کجاست", "آماده", "تحویل", "منتظر قطعه", "status"),
        "status",
    ),
    (
        ("بیمه", "بدنه", "ثالث", "insurance"),
        "insurance",
    ),
    (
        ("یدک", "امداد", "جرثقیل", "towing", "خراب شدم"),
        "towing",
    ),
]

GREETINGS = ("سلام", "درود", "وقت بخیر", "روز بخیر", "hi", "hello", "hey")
THANKS = ("ممنون", "مرسی", "سپاس", "تشکر", "دستت درد نکنه", "لطف")


def _shop(context):
    shop = context.get("shop") or {}
    return shop if isinstance(shop, dict) else {}


def _shop_name(context):
    return _shop(context).get("name") or "MobinMotor"


def _contact_reply(context, want):
    shop = _shop(context)
    name = _shop_name(context)
    phone = shop.get("phone") or ""
    address = shop.get("address") or ""
    if want == "address":
        if address:
            return f"آدرس {name}: {address}"
        return f"آدرس {name} هنوز ثبت نشده است؛ برای گرفتن نشانی با تعمیرگاه تماس بگیرید."
    if want == "phone":
        if phone:
            return f"شماره تماس {name}: {phone}"
        return "شماره تماس تعمیرگاه هنوز ثبت نشده است؛ از بخش تماس صفحه اصلی پیگیری کنید."
    if want == "hours":
        base = "ساعات کاری در تنظیمات تعمیرگاه ثبت نشده است."
        if phone:
            base += f" برای هماهنگی دقیق با {phone} تماس بگیرید."
        return base
    return ""


def _status_reply(context):
    status = context.get("status")
    if status:
        return f"آخرین وضعیت ثبت‌شده خودرو: {status}. جزئیات دقیق‌تر در پنل مشتری و بخش «وضعیت خودروهای من» است."
    return "وضعیت فعالی برای این خودرو ثبت نشده است. اگر خودرو در تعمیرگاه است، شماره پذیرش را در پنل مشتری ببینید."


def _price_reply(context):
    return (
        "قیمت دقیق بعد از بازدید و تشخیص مشخص می‌شود. "
        "لیست قیمت صنفی (ایرانی/چینی/خارجی) در پنل مشتری و صفحه اصلی قابل مشاهده است."
    )


def _appointment_reply(context):
    phone = _shop(context).get("phone") or ""
    text = "برای رزرو نوبت، از بخش «رزرو نوبت» در پنل مشتری یا صفحه اصلی استفاده کنید."
    if phone:
        text += f" اگر فوری است با {phone} تماس بگیرید."
    return text


def _finance_reply(context):
    return (
        "فاکتور، پرداخت و مانده بدهی در پنل مشتری و بخش مالی نمایش داده می‌شود. "
        "برای پیگیری حضوری، شماره پذیرش یا فاکتور را همراه داشته باشید."
    )


def _warranty_reply(context):
    return (
        "ضمانت برای خدمات واجد شرایط و با ثبت در پرونده خودرو قابل پیگیری است. "
        "شرایط دقیق را هنگام تحویل از تعمیرگاه بپرسید."
    )


def _insurance_reply(context):
    return (
        "برای کارهای بیمه‌ای (بدنه/ثالث) مدارک و تأیید بیمه لازم است. "
        "قبل از مراجعه، موضوع را با تعمیرگاه هماهنگ کنید تا زمان شما تلف نشود."
    )


def _towing_reply(context):
    phone = _shop(context).get("phone") or ""
    text = "اگر خودرو در جاده مانده یا رانندگی با آن ایمن نیست، ابتدا در محل امن توقف کنید."
    if phone:
        text += f" برای امداد و هماهنگی با {phone} تماس بگیرید."
    else:
        text += " برای امداد با تعمیرگاه تماس بگیرید."
    return text


def _general_reply(context, key):
    if key in ("address", "phone", "hours"):
        return _contact_reply(context, key)
    if key == "status":
        return _status_reply(context)
    if key == "price":
        return _price_reply(context)
    if key == "appointment":
        return _appointment_reply(context)
    if key == "finance":
        return _finance_reply(context)
    if key == "warranty":
        return _warranty_reply(context)
    if key == "insurance":
        return _insurance_reply(context)
    if key == "towing":
        return _towing_reply(context)
    return ""


def _match(text, keywords):
    low = text.lower()
    return any(k.lower() in low for k in keywords)


def analyze(text, context=None):
    text = (text or "").strip()
    context = context or {}
    if not text:
        return {
            "urgency": "low",
            "reply": "لطفاً سؤال یا مشکل خودرو را کوتاه بنویسید تا راهنمایی اولیه بدهم. " + DISCLAIMER,
            "safety": False,
        }

    for keywords, urgency, advice in SAFETY_RULES:
        if _match(text, keywords):
            return {"urgency": urgency, "reply": advice + " " + DISCLAIMER, "safety": True}

    # پرسش‌های عمومی قبل از علائم بررسی می‌شوند تا «قیمت سرویس» یا «آدرس»
    # به‌جای تشخیص علت، پاسخ درست بگیرد.
    for keywords, key in GENERAL_RULES:
        if _match(text, keywords):
            reply = _general_reply(context, key)
            if reply:
                return {"urgency": "normal", "reply": reply + " " + DISCLAIMER, "safety": False}

    if _match(text, GREETINGS) and len(text) <= 20:
        name = _shop_name(context)
        return {
            "urgency": "low",
            "reply": f"سلام! به دستیار {name} خوش آمدید. مشکل خودرو، قیمت، نوبت یا آدرس را بپرسید. " + DISCLAIMER,
            "safety": False,
        }
    if _match(text, THANKS) and len(text) <= 20:
        return {
            "urgency": "low",
            "reply": "خواهش می‌کنم. اگر سؤال دیگری دارید در خدمتم. " + DISCLAIMER,
            "safety": False,
        }

    for keywords, area, advice, question in SYMPTOM_AREAS:
        if _match(text, keywords):
            vehicle = context.get("vehicle", "")
            reply = f"این علامت می‌تواند با {area} مرتبط باشد. {advice} {question}"
            if vehicle:
                reply = f"برای {vehicle}: " + reply
            return {"urgency": "normal", "reply": reply + " " + DISCLAIMER, "safety": False, "area": area}

    return {
        "urgency": "normal",
        "reply": (
            "سؤال شما را متوجه شدم. برای پاسخ دقیق‌تر یکی از این موارد را بگویید: "
            "مشکل خودرو، هزینه/قیمت، رزرو نوبت، آدرس و تماس، یا وضعیت خودرو. "
            "همچنین می‌توانید سؤال را کامل‌تر بنویسید تا راهنمایی بهتری بدهم. " + DISCLAIMER
        ),
        "safety": False,
    }


def mechanic_summary(text, vehicle=None, history=None):
    history = history or {}
    symptoms = [area for keywords, area, _, _ in SYMPTOM_AREAS if any(k in (text or "") for k in keywords)]
    result = analyze(text)
    return {
        "complaint": (text or "")[:200],
        "symptoms": symptoms,
        "vehicle": vehicle,
        "history": history,
        "suggested_checks": symptoms,
        "urgency": result["urgency"],
        "safety": result["safety"],
        "note": "خلاصه خودکار برای کمک به پذیرش؛ تصمیم نهایی با مکانیک است.",
    }
