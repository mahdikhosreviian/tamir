# Admin Sidebar Completion Report (adminprompet.txt)

## 1. علت محدود بودن منوی قبلی

- `AppLayout.jsx` فقط ۲ آیتم ثابت داشت (`/dashboard` + `/`)؛ صفحات دیگری در React وجود نداشت (فقط Landing/Login/Dashboard/MyPanel).
- علت ریشه‌ای: نه شرط اشتباه، نه مخفی‌سازی — صفحات ساخته نشده بودند و بیشتر APIها هیچ مصرف‌کننده فرانت‌اندی نداشتند.
- همزمان ۴ API لازم برای منو اصلاً وجود نداشت: کاربران (`users/`)، تنظیمات (`shops/`)، گردش موجودی (`transactions/`)، سوابق قیمت (`price-history/`).

## 2. دسته‌بندی‌های اضافه‌شده (۱۱ گروه، سمت راست، collapsible)

صفحه اصلی · مشتریان و خودروها · پذیرش و تعمیرگاه · قطعات و انبار · مالی ·
قیمت‌ها · باشگاه مشتریان · ارتباط با مشتری · هوش مصنوعی · مدیریت سیستم · وب‌سایت
(گروه «گزارش‌ها» با «مالی» ادغام شد تا آیتم تکراری `/reports` نباشد.)

- آیکون lucide هر گروه، باز/بسته‌شونده، active مشخص، auto-open دسته صفحه فعال،
  فقط ناحیه منو اسکرول، نام تعمیرگاه + کاربر + نقش در بالا، خروج در پایین،
  drawer موبایل + bottom-nav، تم فعلی حفظ.

## 3. Routeها (۴۳) و نقش‌ها

- Staff (owner/apprentice): dashboard, vehicles(+detail), receptions(+detail),
  inspections, repairs(+detail), delivery, appointments(+detail), parts,
  transactions, notifications, reminders, ai, qr.
- Owner-only: customers(+detail), categories, suppliers, purchases(+detail),
  price-history, invoices(+detail), payments, debts, expenses, reports,
  trade-lists(+detail), loyalty, referrals, segments(+detail), campaigns(+detail),
  messages, users, audit, settings.
- Customer جدا: `/my` (منوی مدیریت با پنل مشتری مخلوط نشد).
- نقش اشتباه → خانه نقش خودش (نه redirect ساکت)؛ customer از `/dashboard` به `/my` می‌رود.

## 4. صفحات جدید ساخته‌شده (۲۸)

- Infra: `components/data/CrudPage.jsx` (جست‌وجو/فیلتر/صفحه‌بندی واقعی، مودال ساخت/ویرایش، حذف با تأیید، empty/error/retry، ضد double-submit).
- Staff: Customers(+Detail), Vehicles(+Detail), Receptions(+Detail: advance/عکس/ساخت‌تعمیر),
  Findings(بازرسی+ایراد), Repairs(+Detail: advance/مصرف‌قطعه/تست), Appointments(+Detail: accept/reject/done),
  Parts(مخفی‌کردن قیمت برای شاگرد), Stock(Categories/Suppliers/Transactions/PriceHistory),
  Purchases(+Detail: قلم/تحویل‌جزئی/وضعیت), Invoices(+Detail: قلم/پرداخت/finalize/cancel, Debts),
  Finance(Payments/Expenses), Reports(مالی+عملکرد), TradeLists(+Detail), Engagement(Loyalty/Referrals),
  Segments(+Detail: evaluate), Campaigns(+Detail: audience/funnel), Comms(Notifications/Reminders/Messages+send/retry),
  AiConsole, System(Users/Audit/Shop), Shop(Qr/Delivery).
- همه به API واقعی وصل‌اند؛ پیام موفقیت فقط بعد از تأیید سرور؛ بدون mock.

## 5. APIهای اضافه/اصلاح‌شده (بک‌اند)

- جدید: `auth/shops/` (OwnerOnly) · `auth/users/` (OwnerOnly, نقش/فعال‌سازی) ·
  `inventory/transactions/` (read, staff) · `inventory/price-history/` (read, owner).
- هیچ‌کدام منطق قبلی را عوض نکردند. تست: shop-crud، users-manage، transactions/history.

## 6. ناقص/مسدود صادقانه (فعال جعلی نیست)

- مدیریت محتوای لندینگ استاتیک (متن/عکس): API ندارد — فقط یادداشت در صفحه تنظیمات + TODO.
- نظرات مشتریان: مدل Review وجود ندارد — آیتم ساخته نشد.
- SMS/Telegram/Bale واقعی، درگاه پرداخت، OBD زنده، استریم دوربین: مسدود خارجی (قبلاً مستند).
- بررسی مرورگر با دستگاه واقعی: ابزار اتوماسیون ندارم — معادل اجرایی: `check:nav` + build + smoke زنده.

## 7. نتیجه واقعی Build و تست‌ها

- `npm run check:nav` → NAV-OK (۴۳ route، ۳۴ لینک منو، ۴۵ import صفحه).
- `npm run build` → OK (~۱.۶s، چانک‌های جدا).
- Backend: 112/112 (۵۳ + ۵۹) سبز.
- Smoke زنده (runserver 8001): login 200 + shops/users/transactions/price-history/trade-lists/audit/qr/photos/reports/overview/accounts/providers — همه 200.
- نکته مهم: اول ۲ endpoint روی DB واقعی 500 دادند چون migrationهای جدید (`0003_phoneotp`, `0004_auditlog`, `0002_trade*`, `0002_receptionphoto`) روی `db.sqlite3` اجرا نشده بود (test-DB جدا migrate می‌شود). با `migrate` حل شد — یادآوری: بعد از pull حتماً `migrate`.
