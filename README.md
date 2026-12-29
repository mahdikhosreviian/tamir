# MobinMotor (تعمیر) — سیستم‌عامل دیجیتال تعمیرگاه‌های خودرو

**Tamir / MobinMotor** یک پلتفرم کامل و فارسی (RTL-first) برای مدیریت تعمیرگاه‌های خودروست: از پذیرش خودرو و نوبت‌دهی تا تعمیر، انبار قطعات، مالی، پیامک و گزارش‌های مدیریتی. پروژه به‌صورت مونولیت ماژولار با معماری تمیز طراحی شده است.

## امکانات

- **پذیرش و نوبت‌دهی:** ثبت پذیرش خودرو، نوبت‌ها و تقویم مراجعات
- **تعمیرات و بازرسی:** مدیریت تعمیرات، بازرسی‌ها و وضعیت کار
- **مشتریان و خودروها:** پرونده مشتری، خودروها و سابقه مراجعات
- **انبار و قطعات:** مدیریت موجودی، قطعات و تأمین‌کنندگان
- **مالی و فاکتور:** فاکتورها، پرداخت‌ها و گزارش‌های مالی
- **ارتباطات:** پیامک، پیام‌رسان‌ها (تلگرام/بله) و اعلان‌ها
- **دستیار و اتوماسیون:** ماژول‌های دستیار هوشمند و اتوماسیون کارهای تکراری
- **گزارش‌ها و تحلیل‌ها:** گزارش‌های عملیاتی و مدیریتی
- **نقش‌ها و دسترسی‌ها:** کنترل دسترسی مبتنی بر نقش (RBAC)
- **پنل مدیریت و داشبورد:** داشبورد مالک، برد کانبان کارگاه و لندینگ معرفی
- **اپ اندروید:** بسته‌بندی TWA برای نصب روی اندروید

## معماری و تکنولوژی

| بخش | تکنولوژی |
|---|---|
| بک‌اند | Django + Django REST Framework، احراز هویت توکنی، API نسخه‌دار `/api/v1/` |
| دیتابیس | SQLite در توسعه / PostgreSQL در تولید |
| فرانت‌اند | React 19 + Vite (SPA) |
| اندروید | TWA (Trusted Web Activity) با Gradle |
| صفحات استاتیک | `landing/`، `dashboard/` و `board/` (HTML/CSS/JS) |
| دیپلوی | nginx + systemd در پوشه `deploy/` |

### ساختار پروژه

```
tamir/
├── backend/        بک‌اند جنگو (۱۶ اپ: accounts, appointments, customers,
│                   vehicles, repairs, inspections, inventory, finance,
│                   engagement, automation, assistant, reports, integrations, ...)
├── frontend/       فرانت‌اند React + Vite
├── android/        پروژه TWA اندروید (بدون APK و keystore در گیت)
├── landing/        صفحه فرود استاتیک
├── dashboard/      داشبورد نمایشی مالک
├── board/          برد کانبان کارگاه
├── deploy/         کانفیگ‌های nginx، systemd و اسکریپت‌های استقرار
└── docs/           مستندات کامل پروژه
```

## اجرا (محیط توسعه)

### بک‌اند

```powershell
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env   # مقادیر را برای محیط خود تنظیم کنید
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py test
.\venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001
```

آدرس API: `http://127.0.0.1:8001/api/v1/` — احراز هویت با توکن از `/api/v1/auth/token/`.

### فرانت‌اند

```powershell
cd frontend
npm install
npm run dev        # http://localhost:5174
npm run build      # خروجی در frontend/dist
```

### اندروید (TWA)

پروژه Gradle در `android/twa/` قرار دارد؛ راهنمای ساخت و امضا در `docs/APK.md` توضیح داده شده است. فایل‌های keystore، پسورد و APK در گیت نگهداری نمی‌شوند.

## متغیرهای محیطی

نمونه‌ها در `backend/.env.example`، `backend/.env.production.example`، `frontend/.env.example` و `frontend/.env.production.example` قرار دارند (فایل‌های `.env` واقعی هرگز کامیت نمی‌شوند). مهم‌ترین‌ها:

- `DJANGO_SECRET_KEY`، `DJANGO_DEBUG`، `DJANGO_ALLOWED_HOSTS`
- اتصال دیتابیس (`DB_ENGINE`، `DB_NAME`، `DB_USER`، `DB_PASSWORD`، ...)
- `FRONTEND_URL`، `BACKEND_PUBLIC_URL`، تنظیمات ایمیل و پیامک
- `VITE_API_URL` در فرانت‌اند

## مستندات

| مستند | محتوا |
|---|---|
| `docs/ARCHITECTURE.md` | معماری سیستم |
| `docs/API.md` | مستندات API |
| `docs/DATABASE.md` | ساختار داده |
| `docs/DEPLOYMENT.md` | استقرار و نکات سرور |
| `docs/SECURITY.md` و `docs/PERMISSIONS.md` | امنیت و دسترسی‌ها |
| `docs/TESTING.md` | استراتژی تست |
| `docs/ROADMAP.md`، `PROJECT_STATUS.md`، `CHANGELOG.md` | وضعیت و نقشه راه |

## نکات امنیتی

- فایل‌های `.env`، دیتابیس محلی، `venv`، `node_modules`، خروجی‌های build، APK و keystore در گیت نیستند.
- برای تولید، حتماً `DJANGO_DEBUG=False` و کلید مخفی قوی تنظیم شود.
- پروژه خصوصی است و مجوز متن‌بازی ندارد.
