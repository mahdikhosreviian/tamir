"""Telegram/Bale bot webhook handler (shared schema).

Flow (bar asase shomare moshteri):
  1. moshteri /start mizane → bot dokme «ارسال شماره موبایل» (request_contact) midahad
  2. moshteri shomare ra share/type mikonad → system ba mobile link mikonad:
     in chat_id male in shomare mishavad (telegram_chat_id / bale_chat_id)
  3. age shomare dar system nabashe → payam rahnama (avval dar site sabt-nam konid)

Amniat: URL webhook shamel webhook_secret ghire-hadsi ast (per-provider);
update haye bi‌rabt 200 ignore mishavand ta retry-storm nashavad.
"""

import hmac

START_TEXT = (
    "سلام! به ربات تعمیرگاه خوش آمدید.\n"
    "برای اتصال، لطفاً شماره موبایل خود را ارسال کنید (همان شماره‌ای که با آن ثبت‌نام کرده‌اید)."
)

CONTACT_KEYBOARD = {
    "keyboard": [[{"text": "ارسال شماره موبایل", "request_contact": True}]],
    "resize_keyboard": True,
    "one_time_keyboard": True,
}

NOT_FOUND_TEXT = (
    "این شماره در سیستم تعمیرگاه پیدا نشد.\n"
    "اول در سایت ثبت‌نام کنید، بعد دوباره شماره را همین‌جا بفرستید."
)


def normalize_chat_phone(raw):
    """+98912... / 0098912... / 98912... → 0912... (wage 09...)."""
    digits = "".join(ch for ch in str(raw or "") if ch.isdigit())
    if digits.startswith("0098") and len(digits) == 14:
        digits = "0" + digits[4:]
    elif digits.startswith("98") and len(digits) == 12:
        digits = "0" + digits[2:]
    if len(digits) == 11 and digits.startswith("09"):
        return digits
    return ""


def api_base(kind, token):
    if kind == "telegram":
        return f"https://api.telegram.org/bot{token}"
    if kind == "bale":
        return f"https://tapi.bale.ai/bot{token}"
    return ""


def handle_bot_update(kind, secret, update):
    """Update ra pardazesh + reply miferestad. Hamiشه dict {ok, ...} (200)."""
    from .models import MessageProvider, _http_post_json

    if kind not in ("telegram", "bale"):
        return {"ok": False, "error": "unknown channel"}
    try:
        provider = MessageProvider.objects.filter(
            kind=kind, is_active=True, config__bot_token__isnull=False
        ).first()
    except Exception:
        return {"ok": False, "error": "db"}
    if not provider:
        return {"ok": False, "error": "no provider"}
    cfg = provider.config or {}
    expected = str(cfg.get("webhook_secret") or "")
    if not expected or not hmac.compare_digest(str(secret), expected):
        return {"ok": False, "error": "bad secret"}
    token = str(cfg.get("bot_token") or "")
    if not token:
        return {"ok": False, "error": "no token"}

    def reply(chat_id, text, keyboard=None):
        payload = {"chat_id": chat_id, "text": text}
        if keyboard is not None:
            payload["reply_markup"] = keyboard
        try:
            status, data = _http_post_json(f"{api_base(kind, token)}/sendMessage", payload)
            return status == 200 and bool(data.get("ok"))
        except Exception:
            return False

    msg = (update or {}).get("message") or {}
    chat = msg.get("chat") or {}
    chat_id = str(chat.get("id") or "")
    if not chat_id:
        return {"ok": True, "ignored": True}
    text = str(msg.get("text") or "").strip()

    if text == "/start":
        reply(chat_id, START_TEXT, CONTACT_KEYBOARD)
        return {"ok": True, "action": "start"}

    phone = ""
    contact = msg.get("contact") or {}
    if contact.get("phone_number"):
        phone = normalize_chat_phone(contact["phone_number"])
    if not phone:
        phone = normalize_chat_phone(text)
    if not phone:
        reply(chat_id, START_TEXT, CONTACT_KEYBOARD)
        return {"ok": True, "action": "ask_phone"}

    from customers.models import Customer

    from django.db.models import Q

    customer = Customer.objects.filter(Q(mobile=phone) | Q(mobile2=phone)).order_by("id").first()
    if not customer:
        reply(chat_id, NOT_FOUND_TEXT)
        return {"ok": True, "action": "not_found"}
    field = "telegram_chat_id" if kind == "telegram" else "bale_chat_id"
    if getattr(customer, field) != chat_id:
        setattr(customer, field, chat_id)
        customer.save(update_fields=[field])
    reply(chat_id, f"متصل شد ✓ این گفتگو به پرونده «{customer.name}» وصل است. اعلان‌ها همین‌جا می‌آید.")
    return {"ok": True, "action": "linked", "customer": customer.id}
