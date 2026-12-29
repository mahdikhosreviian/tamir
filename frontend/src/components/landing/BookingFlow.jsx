import { useMemo, useState } from "react";

const SERVICES = [
  ["periodic", "سرویس دوره‌ای"],
  ["diag", "دیاگ"],
  ["brake", "ترمز"],
  ["electrical", "برق"],
  ["ac", "کولر"],
  ["general", "تعمیر عمومی"],
  ["other", "سایر"],
];

const SLOTS = ["08:00", "09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00", "17:00"];
const WEEKDAYS = ["ش", "ی", "د", "س", "چ", "پ", "ج"]; // شنبه اول
const WD_MAP = { Sat: 0, Sun: 1, Mon: 2, Tue: 3, Wed: 4, Thu: 5, Fri: 6 };

const tehranToday = () => new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Tehran" }).format(new Date());
const pad = (n) => String(n).padStart(2, "0");
const isoOf = (y, m, d) => `${y}-${pad(m + 1)}-${pad(d)}`;
const faDate = (iso) => {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString("fa-IR", { timeZone: "Asia/Tehran" });
};

function monthMatrix(y, m) {
  const dim = new Date(Date.UTC(y, m + 1, 0)).getUTCDate();
  const first = new Intl.DateTimeFormat("en-US", {
    timeZone: "Asia/Tehran", weekday: "short", year: "numeric", month: "numeric", day: "numeric",
  }).format(new Date(Date.UTC(y, m, 1, 12)));
  const startCol = WD_MAP[first] ?? 0;
  const cells = [];
  for (let i = 0; i < startCol; i++) cells.push(null);
  for (let d = 1; d <= dim; d++) cells.push(d);
  return cells;
}

// فرم رزرو ۳ مرحله‌ای (mockup 5): خدمت → تقویم روز → ساعت → تأیید.
// onSubmit({service, date, time, vehicle?}) → پیام موفقیت؛ خطا throw شود.
export default function BookingFlow({ vehicles = [], onSubmit, submitLabel = "رزرو نوبت" }) {
  const today = useMemo(tehranToday, []);
  const [ty, tm] = today.split("-").map(Number);
  const [service, setService] = useState("general");
  const [vehicle, setVehicle] = useState("");
  const [cal, setCal] = useState({ y: ty, m: tm - 1 });
  const [date, setDate] = useState("");
  const [time, setTime] = useState("");
  const [msg, setMsg] = useState("");
  const [ok, setOk] = useState(false);
  const [busy, setBusy] = useState(false);

  const move = (dir) => {
    let { y, m } = cal;
    m += dir;
    if (m < 0) { m = 11; y -= 1; }
    if (m > 11) { m = 0; y += 1; }
    // محدوده: ماه جاری تا ۶ ماه آینده
    const cur = `${ty}-${pad(tm)}`;
    const tgt = `${y}-${pad(m + 1)}`;
    const d = new Date(Date.UTC(ty, tm - 1, 1));
    d.setUTCMonth(d.getUTCMonth() + 6);
    const max = `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}`;
    if (tgt < cur || tgt > max) return;
    setCal({ y, m });
  };

  const cells = useMemo(() => monthMatrix(cal.y, cal.m), [cal]);
  const monthLabel = new Date(Date.UTC(cal.y, cal.m, 1)).toLocaleDateString("fa-IR", {
    timeZone: "Asia/Tehran", year: "numeric", month: "long",
  });

  const submit = async (e) => {
    e.preventDefault();
    if (busy || !date || !time) return;
    setBusy(true);
    setMsg("");
    setOk(false);
    try {
      const payload = { service, date, time };
      if (vehicle) payload.vehicle = Number(vehicle);
      const message = await onSubmit(payload);
      setMsg(message || "نوبت شما ثبت شد ✓");
      setOk(true);
      setDate("");
      setTime("");
    } catch (err) {
      const d = err.response?.data?.detail;
      setMsg(typeof d === "string" ? d : "ثبت نوبت ممکن نشد (این ساعت پر است؟).");
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="booking-flow" onSubmit={submit}>
      <div className="bk-step">
        <strong>۱. خدمت</strong>
        <select value={service} onChange={(e) => setService(e.target.value)} aria-label="خدمت">
          {SERVICES.map(([v, t]) => (
            <option key={v} value={v}>{t}</option>
          ))}
        </select>
        {vehicles.length > 0 && (
          <select value={vehicle} onChange={(e) => setVehicle(e.target.value)} aria-label="خودرو (اختیاری)">
            <option value="">خودرو (اختیاری)</option>
            {vehicles.map((v) => (
              <option key={v.id} value={v.id}>
                {v.brand} {v.model} {v.plate ? `• ${v.plate}` : ""}
              </option>
            ))}
          </select>
        )}
      </div>

      <div className="bk-step">
        <strong>۲. روز</strong>
        <div className="bk-cal-head">
          <button type="button" aria-label="ماه قبل" onClick={() => move(-1)}>‹</button>
          <span>{monthLabel}</span>
          <button type="button" aria-label="ماه بعد" onClick={() => move(1)}>›</button>
        </div>
        <div className="bk-grid" role="grid" aria-label="تقویم">
          {WEEKDAYS.map((w) => (
            <span key={w} className="bk-wd">{w}</span>
          ))}
          {cells.map((d, i) => {
            if (!d) return <span key={`x${i}`} />;
            const iso = isoOf(cal.y, cal.m, d);
            const dis = iso < today;
            return (
              <button
                key={iso} type="button" role="gridcell"
                disabled={dis} aria-pressed={date === iso} aria-label={faDate(iso)}
                className={date === iso ? "bk-day sel" : "bk-day"}
                onClick={() => setDate(iso)}
              >
                {new Date(Date.UTC(cal.y, cal.m, d)).toLocaleDateString("fa-IR", { timeZone: "Asia/Tehran", day: "numeric" })}
              </button>
            );
          })}
        </div>
      </div>

      <div className="bk-step">
        <strong>۳. ساعت</strong>
        <div className="bk-slots">
          {SLOTS.map((s) => (
            <button
              key={s} type="button" aria-pressed={time === s}
              className={time === s ? "bk-slot sel" : "bk-slot"}
              onClick={() => setTime(s)}
            >
              <span className="ltr" dir="ltr">{s}</span>
            </button>
          ))}
        </div>
      </div>

      {msg && <div className={ok ? "msg-success" : "error-banner"} role={ok ? "status" : "alert"}>{msg}</div>}
      <button type="submit" className="btn-primary btn-lg" disabled={busy || !date || !time}>
        {busy ? "در حال ثبت..." : date && time ? `${submitLabel} • ${faDate(date)} ${time}` : submitLabel}
      </button>
    </form>
  );
}

export { SERVICES };
