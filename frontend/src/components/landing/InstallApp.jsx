import { useEffect, useState } from "react";
import { Download, X, Smartphone } from "lucide-react";

// دکمه شناور + پنجره نصب اپلیکیشن اندروید (TWA).
// فایل APK روی /download/tamir.apk سرو می‌شود.
const APK_URL = "/download/mobinmotor.apk";
const SEEN_KEY = "tamir-install-seen";

export default function InstallApp() {
  const [open, setOpen] = useState(false);

  const close = () => {
    setOpen(false);
    try {
      localStorage.setItem(SEEN_KEY, "1");
    } catch {
      /* ignore */
    }
  };

  // یک بار برای هر بازدیدکننده، خودکار باز شود.
  useEffect(() => {
    let seen = false;
    try {
      seen = !!localStorage.getItem(SEEN_KEY);
    } catch {
      seen = false;
    }
    if (seen) return undefined;
    const t = setTimeout(() => setOpen(true), 2500);
    return () => clearTimeout(t);
  }, []);

  useEffect(() => {
    if (!open) return undefined;
    const onKey = (e) => {
      if (e.key === "Escape") close();
    };
    document.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [open]);

  return (
    <>
      <button type="button" className="install-fab" onClick={() => setOpen(true)}>
        <Download size={16} />
        <span>نصب اپلیکیشن</span>
      </button>

      {open && (
        <div className="install-overlay" role="presentation" onClick={close}>
          <div
            className="install-card"
            role="dialog"
            aria-modal="true"
            aria-labelledby="install-title"
            onClick={(e) => e.stopPropagation()}
          >
            <button type="button" className="install-close" onClick={close} aria-label="بستن">
              <X size={18} />
            </button>
            <span className="install-icon" aria-hidden="true">
              <Smartphone size={26} />
            </span>
            <h3 id="install-title">اپلیکیشن MobinMotor</h3>
            <p>
              نسخه اندروید را نصب کنید تا برنامه بدون نوار آدرس مرورگر و با آیکن روی صفحه اصلی
              باز شود.
            </p>
            <a className="btn btn-primary install-dl" href={APK_URL} download onClick={close}>
              <Download size={18} />
              دانلود فایل APK
            </a>
            <small>
              بعد از دانلود، فایل را باز کنید و «نصب» را بزنید. اگر پیام «نصب از منابع ناشناس»
              آمد، اجازه دهید.
            </small>
          </div>
        </div>
      )}
    </>
  );
}
