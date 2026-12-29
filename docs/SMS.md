# پیامک (SMS)

## مرحله‌های ارسال خودکار به مشتری

| مرحله | کجا | کلید یکتاسازی |
|---|---|---|
| ثبت پذیرش | `receptions/views.py` | `reception:{id}:created` |
| هر تغییر وضعیت | `repairs/services.py` | `reception:{id}:status-event:{event_id}` |
| تحویل خودرو | `automation/services.py` | `reception:{id}:delivery-report` |
| ثبت نوبت | `appointments/views.py` | `appointment:{id}:created` |
| تأیید/رد نوبت | `appointments/views.py` | `appointment:{id}:accepted` / `rejected` |
| ارسال برآورد | `panel/views.py` (اکشن `estimates/{id}/notify/`) | `estimate:{id}:ready:{total}:{lines}` |
| تأیید/رد برآورد | `panel/views.py` | `estimate:{id}:approval:{approval_id}` |
| صدور/لغو فاکتور | `finance/views.py` | `invoice:{id}:finalized` / `cancelled` |
| ثبت پرداخت | `finance/views.py` | `payment:{id}:received` |

همه ارسال‌ها از `integrations.services.send_customer_sms` عبور می‌کنند:
- اگر مشتری موبایل نداشته باشد، ارسال نمی‌شود.
- خطای ارسال، گردش کار را متوقف نمی‌کند.
- با کلید یکتا، ارسال تکراری (دابل‌کلیک) پیامک دوم نمی‌فرستد.
- وضعیت واقعی در `MessageLog` ثبت می‌شود (`status`, `error`, `provider_ref`, `sent_at`).

## یادآوری سرویس

- مبنای کیلومتر: آخرین رویداد `service`؛ اگر نبود، آخرین پذیرش (`reception`).
- هر **۵٬۰۰۰ کیلومتر**؛ از **۵۰۰ کیلومتر آخر** یک یادآوری ساخته می‌شود و
  اگر خودرو از موعد گذشته باشد هم یادآوری «گذشته» ثبت می‌شود.
- هر یادآوری: اعلان در پنل مشتری + یک پیامک
  (کلید یکتا: `reminder:{id}:{kind}`).
- با ثبت پذیرش جدید، یادآوری باز همان خودرو خودکار بسته می‌شود.
- اجرای روزانه (cron، ساعت ۰۸:۰۰ تهران / ۰۴:۳۰ UTC):

```bash
30 4 * * * cd /srv/tamir/backend && ./venv/bin/python manage.py run_automation >> /var/log/tamir-automation.log 2>&1
```

- ساخت دستی در «ارتباط با مشتری → یادآوری سرویس» با دکمه «+ جدید»:
  مشتری/خودرو/نوع/کیلومتر/تاریخ/متن را انتخاب کنید؛ با ثبت، همان لحظه
  اعلان پنل + پیامک یادآوری برای مشتری ارسال می‌شود.
  (`POST /api/v1/auto/reminders/`؛ مشتری از خودرو استخراج می‌شود و باید
  مالک همان خودرو باشد.)
- ساخت خودکار: دکمه «ساخت خودکار یادآوری‌های سرویس» یا
  `POST /api/v1/auto/reminders/generate-service/`.

## تنظیم sms.ir

در `MessageProvider.config` (پنل ادمین):

```json
{
  "api": "smsir",
  "api_key": "...",
  "line_number": "500032565562514",
  "mode": "real",
  "admin_to": ["09130243779", "09923722212"],
  "otp_template_id": 12345,
  "otp_param_name": "CODE"
}
```

- `admin_to` گیرنده(های) اعلان مدیر است؛ می‌تواند یک شماره، چند شماره با کاما،
  یا لیست باشد. خلاصه روزانه به همه این گیرنده‌ها ارسال می‌شود.
- بدون `otp_template_id`: کد ورود با همان `/v1/send/bulk` ارسال می‌شود.
- با `otp_template_id`: از `/v1/send/verify` و قالب تأییدشده استفاده می‌شود
  (سریع‌تر و مناسب OTP). قالب باید در پنل sms.ir ساخته و تأیید شده باشد و
  پارامتر آن با `otp_param_name` یکی باشد.

## خط تبلیغاتی و تأخیر

خط `500032565562514` طبق اعلام پشتیبانی sms.ir **تبلیغاتی** است. خط تبلیغاتی
برای OTP اولویت و SLA ندارد و ممکن است پیامک با تأخیر یا بدون گزارش تحویل بماند.
همچنین در بازه **۲۲ شب تا ۷ صبح** ارسال نمی‌شود؛ پیامک‌های این بازه در صف
می‌مانند و بعد از ۷ صبح ارسال می‌شوند.
برای رفع قطعی تأخیر:

1. از sms.ir بخواهید خط **خدماتی** برای همین حساب فعال کند.
2. یک **قالب OTP** تأییدشده بسازید و `otp_template_id` را تنظیم کنید.
3. شماره‌های لیست سیاه را از پنل sms.ir خارج کنید.

نکته: پاسخ `send/bulk` اگر `messageIds[0] == 0` باشد یعنی شماره در **لیست سیاه**
است؛ کد از این به بعد این حالت را `failed` ثبت می‌کند (نه موفق جعلی).

## بررسی تأخیر

```bash
cd /srv/tamir/backend
./venv/bin/python manage.py sms_status --limit 20
```

خروجی: شناسه، شماره، وضعیت تحویل، زمان ارسال/تحویل و تأخیر ثانیه‌ای.
