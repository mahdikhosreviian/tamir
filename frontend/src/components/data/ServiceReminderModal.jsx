import { useMemo, useState } from "react";

import {
  JALALI_WEEKDAYS,
  addJalaliMonths,
  daysFromToday,
  faDigits,
  faJalali,
  isoToJalali,
  jalaliMonthCells,
  jalaliMonthLabel,
  monthIndex,
  todayIsoTehran,
} from "../../utils/jalali";
import FormModal from "./FormModal";

const SERVICE_OPTIONS = [
  "بازدید دوره‌ای",
  "تعویض روغن",
  "تعویض لنت",
  "تعویض فیلتر هوا",
  "تعویض فیلتر روغن",
  "تعویض تسمه تایم",
  "تعویض شمع",
  "تعویض باتری",
  "تعویض لاستیک",
  "سرویس گیربکس",
];

const QUICK_MONTHS = [1, 3, 6, 12];

// مودال تحویل + تقویم شمسی یادآوری سرویس بعدی.
// onSubmit(payload) باید Promise برگرداند؛ در موفقیت والد مودال را می‌بندد.
export default function ServiceReminderModal({
  vehicleLabel = "",
  currentKm = null,
  onClose,
  onSubmit,
}) {
  const today = useMemo(todayIsoTehran, []);
  const todayJ = isoToJalali(today);
  const [selected, setSelected] = useState(() => addJalaliMonths(today, 3));
  const [view, setView] = useState(() => ({ jy: todayJ.jy, jm: todayJ.jm }));
  const [service, setService] = useState(SERVICE_OPTIONS[0]);
  const [customService, setCustomService] = useState("");
  const [km, setKm] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const title = (customService.trim() || service).trim();
  const selectedJ = selected ? isoToJalali(selected) : null;
  const left = selected ? daysFromToday(selected, today) : null;
  const minMonth = monthIndex(todayJ.jy, todayJ.jm);
  const maxMonth = monthIndex(
    isoToJalali(addJalaliMonths(today, 24)).jy,
    isoToJalali(addJalaliMonths(today, 24)).jm
  );
  const viewMonth = monthIndex(view.jy, view.jm);
  const cells = useMemo(() => jalaliMonthCells(view.jy, view.jm), [view]);

  const move = (dir) => {
    const next = viewMonth + dir;
    if (next < minMonth || next > maxMonth) return;
    const jy = Math.floor(next / 12);
    const jm = (next % 12) + 1;
    setView({ jy, jm });
  };

  const pickMonths = (months) => {
    const iso = addJalaliMonths(today, months);
    const j = isoToJalali(iso);
    setSelected(iso);
    setView({ jy: j.jy, jm: j.jm });
  };

  const clearDate = () => {
    setSelected("");
  };

  const submit = async (withoutReminder = false) => {
    if (busy) return;
    setError("");
    const payload = {};
    if (!withoutReminder) {
      if (!selected && !km) {
        setError("تاریخ شمسی یا کیلومتر یادآوری را انتخاب کنید.");
        return;
      }
      if (!title) {
        setError("نام سرویس را وارد کنید.");
        return;
      }
      if (selected) payload.reminder_date = selected;
      if (km) payload.reminder_km = Number(km);
      payload.reminder_title = title;
    }
    setBusy(true);
    try {
      await onSubmit(payload);
    } catch (err) {
      setError(err?.message || "ثبت تحویل ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <FormModal
      title="تحویل خودرو و یادآوری سرویس بعدی"
      size="modal-lg"
      busy={busy}
      onClose={onClose}
    >
      <div className="service-modal">
        <div className="service-modal-summary">
          <strong>{vehicleLabel || "خودرو"}</strong>
          {currentKm ? (
            <span className="tiny">کیلومتر فعلی: {faDigits(currentKm)}</span>
          ) : null}
          <p className="tiny" style={{ margin: 0 }}>
            تاریخ سرویس بعدی را انتخاب کنید. در آن تاریخ برای مشتری پیامک
            «سرویس دوره‌ای ... شما فرا رسیده است» ارسال می‌شود و شمارش معکوس
            در پنل مشتری نمایش داده می‌شود.
          </p>
        </div>

        <div className="service-quick" role="group" aria-label="میان‌بر چند ماه بعد">
          {QUICK_MONTHS.map((m) => {
            const iso = addJalaliMonths(today, m);
            return (
              <button
                key={m}
                type="button"
                className={selected === iso ? "chip active" : "chip"}
                aria-pressed={selected === iso}
                onClick={() => pickMonths(m)}
              >
                {faDigits(m)} ماه بعد
              </button>
            );
          })}
          <button
            type="button"
            className={selected ? "chip" : "chip active"}
            aria-pressed={!selected}
            onClick={clearDate}
          >
            بدون تاریخ
          </button>
        </div>

        <div className="jalali-cal">
          <div className="jalali-cal-head">
            <button
              type="button"
              className="icon-btn"
              aria-label="ماه قبل"
              disabled={viewMonth <= minMonth}
              onClick={() => move(-1)}
            >
              ‹
            </button>
            <strong>{jalaliMonthLabel(view.jy, view.jm)}</strong>
            <button
              type="button"
              className="icon-btn"
              aria-label="ماه بعد"
              disabled={viewMonth >= maxMonth}
              onClick={() => move(1)}
            >
              ›
            </button>
          </div>
          <div className="jalali-cal-grid" role="grid" aria-label="تقویم شمسی">
            {JALALI_WEEKDAYS.map((w) => (
              <span key={w} className="jalali-cal-wd">
                {w}
              </span>
            ))}
            {cells.map((cell, i) => {
              if (!cell) return <span key={`empty-${i}`} />;
              const disabled = cell.iso < today;
              const isSelected = cell.iso === selected;
              const isToday = cell.iso === today;
              return (
                <button
                  key={cell.iso}
                  type="button"
                  role="gridcell"
                  className={`jalali-cal-day${isSelected ? " selected" : ""}${
                    isToday ? " today" : ""
                  }`}
                  disabled={disabled}
                  aria-pressed={isSelected}
                  aria-label={faJalali(cell.iso)}
                  onClick={() => setSelected(cell.iso)}
                >
                  {faDigits(cell.day)}
                </button>
              );
            })}
          </div>
        </div>

        <div className="service-selected-date" aria-live="polite">
          {selected ? (
            <>
              <strong>{faJalali(selected)}</strong>
              <span className={left <= 7 ? "tiny text-warn" : "tiny"}>
                {left === 0
                  ? "همین امروز — پیامک همان لحظه ارسال می‌شود"
                  : `${faDigits(left)} روز دیگر`}
              </span>
            </>
          ) : (
            <span className="tiny">تاریخ یادآوری پاک شد (فقط کیلومتر یا بدون یادآوری).</span>
          )}
        </div>

        <h4>سرویس مربوط به این یادآوری</h4>
        <div className="service-chips" role="group" aria-label="نوع سرویس">
          {SERVICE_OPTIONS.map((item) => (
            <button
              key={item}
              type="button"
              className={
                !customService && service === item ? "chip active" : "chip"
              }
              aria-pressed={!customService && service === item}
              onClick={() => {
                setService(item);
                setCustomService("");
              }}
            >
              {item}
            </button>
          ))}
        </div>
        <label>
          یا نام سرویس دلخواه
          <input
            value={customService}
            maxLength={80}
            onChange={(e) => setCustomService(e.target.value)}
            placeholder="مثلاً تنظیم موتور"
          />
        </label>

        <div className="reminder-preview">
          <span className="tiny">متن پیامک در روز موعد</span>
          <strong>سرویس دوره‌ای {title || "..."} شما فرا رسیده است.</strong>
        </div>

        <details className="reminder-km">
          <summary>یادآوری بر اساس کیلومتر (اختیاری)</summary>
          <label>
            کیلومتر سرویس بعدی
            <input
              type="number"
              min={currentKm ? Number(currentKm) + 1 : 1}
              value={km}
              onChange={(e) => setKm(e.target.value)}
              placeholder="مثلاً 105000"
            />
          </label>
          <p className="tiny" style={{ marginBottom: 0 }}>
            اگر کیلومتر هم وارد شود، هرکدام اول برسد (تاریخ یا کیلومتر) یادآوری
            ارسال می‌شود. شمارش معکوس پنل مشتری بر اساس تاریخ است.
          </p>
        </details>

        {error && <div className="error-banner" role="alert">{error}</div>}
      </div>

      <div className="modal-actions">
        <button
          type="button"
          className="btn btn-ghost"
          disabled={busy}
          onClick={() => submit(true)}
        >
          {busy ? "..." : "تحویل بدون یادآوری"}
        </button>
        <button
          type="button"
          className="btn btn-primary"
          disabled={busy || (!selected && !km)}
          onClick={() => submit(false)}
        >
          {busy ? "در حال ثبت..." : "ثبت تحویل + یادآوری سرویس"}
        </button>
      </div>
    </FormModal>
  );
}
