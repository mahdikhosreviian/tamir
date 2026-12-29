import { useEffect, useRef } from "react";

// دیالوگ تأیید قابل‌استفاده‌مجدد (جایگزین window.confirm).
// پیش‌فرض امن: فوکوس روی «انصراف»، Escape = انصراف، کلیک بک‌دراپ = انصراف.
//
// فوکوس/Escape فقط هنگام باز/بسته شدن تنظیم می‌شود؛ onCancel و busy از طریق
// ref خوانده می‌شوند تا رندر مجدد والد (مثلاً تغییر busy) فوکوس را ندزدد.
export default function ConfirmDialog({
  open, title, body, confirmLabel = "تأیید", danger = false,
  busy = false, onConfirm, onCancel,
}) {
  const cancelRef = useRef(null);
  const openerRef = useRef(null);
  const onCancelRef = useRef(onCancel);
  const busyRef = useRef(busy);

  useEffect(() => {
    onCancelRef.current = onCancel;
  }, [onCancel]);

  useEffect(() => {
    busyRef.current = busy;
  }, [busy]);

  useEffect(() => {
    if (!open) return;
    openerRef.current = document.activeElement;
    cancelRef.current?.focus();
    const onKey = (e) => {
      if (e.key === "Escape" && !busyRef.current && onCancelRef.current) onCancelRef.current();
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      if (openerRef.current?.focus) openerRef.current.focus();
    };
  }, [open]);

  if (!open) return null;

  return (
    <div className="modal-backdrop" onClick={() => !busy && onCancel()}>
      <div
        className="modal modal-sm" role="alertdialog" aria-modal="true"
        aria-labelledby="confirm-title" onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-head">
          <h3 id="confirm-title">{title}</h3>
        </div>
        <div className="modal-body">
          <p style={{ margin: 0 }}>{body}</p>
        </div>
        <div className="modal-actions">
          <button
            type="button"
            className={danger ? "btn-danger" : "btn-primary"}
            disabled={busy}
            onClick={onConfirm}
          >
            {busy ? "..." : confirmLabel}
          </button>
          <button
            type="button" ref={cancelRef} className="btn-ghost"
            disabled={busy} onClick={onCancel}
          >
            انصراف
          </button>
        </div>
      </div>
    </div>
  );
}
