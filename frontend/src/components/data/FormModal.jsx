import { useEffect, useId, useRef } from "react";

// قاب مودال استاندارد: هدر (عنوان + بستن) + بدنه + Escape + بازگشت فوکوس.
// رفتار onClose هنگام busy توسط والد کنترل می‌شود (prop allowClose).
//
// مهم: منطق فوکوس فقط یک‌بار هنگام باز شدن اجرا می‌شود. اگر این effect به
// busy/onClose وابسته باشد، هر تایپ در فرم (که والد را دوباره رندر می‌کند و
// onClose جدید می‌سازد) cleanup را اجرا می‌کند، فوکوس را به دکمه بازکننده
// برمی‌گرداند و بعد دکمه ✕ را فوکوس می‌کند — همان «پرش فوکوس» معروف.
export default function FormModal({ title, children, busy = false, onClose, size = "" }) {
  const titleId = useId();
  const closeRef = useRef(null);
  const bodyRef = useRef(null);
  const openerRef = useRef(null);
  const onCloseRef = useRef(onClose);
  const busyRef = useRef(busy);

  useEffect(() => {
    onCloseRef.current = onClose;
  }, [onClose]);

  useEffect(() => {
    busyRef.current = busy;
  }, [busy]);

  useEffect(() => {
    openerRef.current = document.activeElement;
    // فوکوس اول روی اولین فیلد قابل‌تایپ؛ اگر فرم فقط متن داشت، دکمه بستن.
    const first =
      bodyRef.current?.querySelector("input, select, textarea, button") || closeRef.current;
    first?.focus();
    const onKey = (e) => {
      if (e.key === "Escape" && !busyRef.current && onCloseRef.current) onCloseRef.current();
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      if (openerRef.current?.focus) openerRef.current.focus();
    };
  }, []);

  return (
    <div className="modal-backdrop" onClick={() => !busy && onClose()}>
      <div
        className={`modal ${size}`.trim()} role="dialog" aria-modal="true"
        aria-labelledby={titleId} onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-head">
          <h3 id={titleId}>{title}</h3>
          <button
            type="button" ref={closeRef} className="icon-btn" aria-label="بستن"
            disabled={busy} onClick={onClose}
          >
            ✕
          </button>
        </div>
        <div className="modal-body" ref={bodyRef}>{children}</div>
      </div>
    </div>
  );
}
