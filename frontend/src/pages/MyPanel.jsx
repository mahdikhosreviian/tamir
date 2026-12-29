import { useEffect, useMemo, useState } from "react";
import { motion } from "framer-motion";
import { Link } from "react-router-dom";

import api from "../services/api";
import { useAuth } from "../context/AuthContext";
import BookingFlow from "../components/landing/BookingFlow";
import StatusPill from "../components/data/StatusPill";
import { faDate, faDateTime, faMoney, faNum } from "../utils/format";
import { daysFromToday, faDigits, faJalali } from "../utils/jalali";

const TRADE_ORIGINS = [
  ["all", "همه"],
  ["iranian", "ایرانی"],
  ["chinese", "چینی"],
  ["foreign", "خارجی"],
];
const SERVICES = [
  ["periodic", "سرویس دوره‌ای"],
  ["diag", "دیاگ"],
  ["brake", "ترمز"],
  ["electrical", "برق"],
  ["ac", "کولر"],
  ["general", "تعمیر عمومی"],
  ["other", "سایر"],
];

const APPT_STATUS_FA = {
  pending: "در انتظار",
  accepted: "تأیید شده",
  rejected: "رد شده",
  done: "انجام شد",
};

const faService = (s) => (SERVICES.find(([v]) => v === s) || [s, s])[1];
const faStatus = (s) => APPT_STATUS_FA[s] || s;
const PHOTO_FA = { km: "کیلومتر", vehicle: "خودرو", damage: "آسیب قبلی", other: "سایر" };
const isVideo = (url) => /\.(mp4|mov)(\?|$)/i.test(url || "");

// پنل مشتری: فقط داده خودش (backend scope). خواندنی + تأیید برآورد + نوبت شخصی.
// + قیمت صنفی (trade-lists readable) + اعلان‌های خودش. مالی/باشگاه OwnerOnly hast — namayesh dade nemishe (sadeghane).
export default function MyPanel() {
  const { user } = useAuth();
  const [profile, setProfile] = useState(null);
  const [vehicles, setVehicles] = useState([]);
  const [appointments, setAppointments] = useState([]);
  const [cases, setCases] = useState([]);
  const [estimates, setEstimates] = useState([]);
  const [trades, setTrades] = useState([]);
  const [tradeOrigin, setTradeOrigin] = useState("iranian");
  const [tradeCarId, setTradeCarId] = useState(null);
  const [tradeCarQuery, setTradeCarQuery] = useState("");
  const [tradeQuery, setTradeQuery] = useState("");
  const [notifs, setNotifs] = useState([]);
  const [serviceReminders, setServiceReminders] = useState([]);
  const [selected, setSelected] = useState(null); // vehicle detail {passport, history}
  const [qrVehicle, setQrVehicle] = useState(null); // QR «مشتری همراه خودرو»
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(""); // which action is running (no double-submit)

  const faN = faNum;
  const faM = faMoney;
  const itemsOf = (d) => (Array.isArray(d) ? d : d?.results || []);

  const activeTradeCars = useMemo(
    () => trades.filter((t) => t.is_active !== false),
    [trades]
  );
  const tradeCounts = useMemo(() => {
    const counts = { iranian: 0, chinese: 0, foreign: 0 };
    for (const car of activeTradeCars) {
      if (counts[car.origin] !== undefined) counts[car.origin] += 1;
    }
    return counts;
  }, [activeTradeCars]);
  const tradeCars = useMemo(() => {
    const term = tradeCarQuery.trim().toLowerCase();
    const countOf = (car) => car.item_count ?? car.items?.length ?? 0;
    return activeTradeCars
      .filter((t) => t.origin === tradeOrigin)
      .filter((t) => !term || (t.name || "").toLowerCase().includes(term))
      .sort((a, b) => {
        // Khodro-hayi ke gheymat daran aval namayesh dade mishavand.
        if ((countOf(a) > 0) !== (countOf(b) > 0)) return countOf(a) > 0 ? -1 : 1;
        return (a.name || "").localeCompare(b.name || "", "fa");
      });
  }, [activeTradeCars, tradeOrigin, tradeCarQuery]);
  const selectedTradeCar = useMemo(() => {
    const picked = activeTradeCars.find(
      (t) => t.id === tradeCarId && t.origin === tradeOrigin
    );
    return picked || tradeCars[0] || null;
  }, [activeTradeCars, tradeCarId, tradeOrigin, tradeCars]);
  const tradeItems = useMemo(() => {
    const all = selectedTradeCar?.items || [];
    const term = tradeQuery.trim().toLowerCase();
    if (!term) return all;
    return all.filter((it) =>
      `${it.title || ""} ${it.notes || ""}`.toLowerCase().includes(term)
    );
  }, [selectedTradeCar, tradeQuery]);
  const activeServiceReminders = useMemo(
    () =>
      [...serviceReminders]
        .filter((r) => r.due_date && !r.is_done)
        .sort((a, b) => String(a.due_date).localeCompare(String(b.due_date))),
    [serviceReminders]
  );

  const chooseTradeOrigin = (value) => {
    setTradeOrigin(value);
    setTradeCarId(null);
    setTradeCarQuery("");
    setTradeQuery("");
  };

  const load = async () => {
    try {
      setLoading(true);
      setError("");
      const [cust, veh, appt, est, myCases] = await Promise.all([
        api.get("/customers/"),
        api.get("/vehicles/"),
        api.get("/appointments/"),
        api.get("/panel/estimates/"),
        api.get("/panel/my-cases/"),
      ]);
      setProfile(itemsOf(cust.data)[0] || null);
      setVehicles(itemsOf(veh.data));
      setAppointments(itemsOf(appt.data));
      setEstimates(itemsOf(est.data).filter((e) => e.status === "pending"));
      setCases(itemsOf(myCases.data));
      // Ekhtiari (customer-readable): gheymat senfi + elan haye khodam. 403 -> khali, na khata.
      try {
        const t = await api.get("/inventory/trade-lists/", { params: { page_size: 200 } });
        setTrades(itemsOf(t.data));
      } catch {
        setTrades([]);
      }
      try {
        const n = await api.get("/auto/notifications/", { params: { page_size: 50 } });
        setNotifs(itemsOf(n.data));
      } catch {
        setNotifs([]);
      }
      try {
        const sr = await api.get("/auto/reminders/", {
          params: { kind: "service", is_done: 0, page_size: 50 },
        });
        setServiceReminders(itemsOf(sr.data));
      } catch {
        setServiceReminders([]);
      }
    } catch {
      setError("دریافت اطلاعات پنل با خطا مواجه شد.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const openVehicle = async (v) => {
    if (busy) return;
    setBusy(`vehicle-${v.id}`);
    setMsg("");
    try {
      const [pp, hi] = await Promise.all([
        api.get(`/panel/passport/?vehicle=${v.id}`),
        api.get(`/vehicles/${v.id}/history/`),
      ]);
      setSelected({ vehicle: v, passport: pp.data, history: hi.data });
    } catch (err) {
      const s = err.response?.status;
      setMsg(
        s === 403 || s === 404
          ? "به این پرونده دسترسی ندارید."
          : err.response?.data?.detail || "دریافت پرونده ممکن نشد."
      );
    } finally {
      setBusy("");
    }
  };

  const decide = async (estimateId, decision) => {
    if (busy) return;
    setBusy(`decide-${estimateId}`);
    setMsg("");
    try {
      await api.post("/panel/approvals/", { estimate: estimateId, decision });
      setMsg(
        decision === "approved"
          ? "برآورد تأیید شد ✓"
          : decision === "deferred"
            ? "ثبت شد — این مورد بعداً دوباره یادآوری می‌شود."
            : "نظر شما ثبت شد."
      );
      load();
    } catch (err) {
      setMsg(err.response?.data?.detail || "ثبت نظر ممکن نشد.");
    } finally {
      setBusy("");
    }
  };

  const bookSelf = async (payload) => {
    const body = { ...payload };
    if (!body.vehicle) delete body.vehicle;
    await api.post("/appointments/", body);
    load();
    return "نوبت شما ثبت شد ✓ (در انتظار تأیید تعمیرگاه)";
  };

  if (loading) return <div className="loading">در حال دریافت اطلاعات...</div>;

  const hour = new Date().getHours();
  const greeting = hour < 12 ? "صبح بخیر" : hour < 17 ? "ظهر بخیر" : "عصر بخیر";

  return (
    <div className="page">
      <motion.div initial={{ opacity: 0, y: -15 }} animate={{ opacity: 1, y: 0 }}>
        <h1>{greeting}، {profile?.name || user?.username || ""} 👋</h1>
        <p>به پنل مشتری MobinMotor خوش آمدید — پرونده دیجیتال شما</p>
        <div className="my-actions">
          <Link className="btn btn-ghost" to="/chat">دستیار هوشمند</Link>
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => setMsg("نمایش آنلاین خودرو شما به‌زودی فعال می‌شود.")}
          >
            نمایش آنلاین خودرو شما
          </button>
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => setMsg("خطاهای خودروی شما به‌زودی در این بخش نمایش داده می‌شود.")}
          >
            خطاهای خودروی من
          </button>
          <a className="btn btn-ghost" href="#service-reminders">
            سرویس‌های دوره‌ای من
            {activeServiceReminders.length > 0 && (
              <span className="my-action-count">
                {faNum(activeServiceReminders.length)}
              </span>
            )}
          </a>
          <a className="btn btn-ghost" href="#book">رزرو نوبت</a>
          <a className="btn btn-ghost" href="#trade-prices">لیست قیمت صنفی</a>
        </div>
      </motion.div>

      {error && <div className="error-banner">{error}</div>}
      {msg && <div className="card">{msg}</div>}

      <h2>خودروهای من ({faN(vehicles.length)})</h2>
      <AddVehicleBox onAdded={load} busy={!!busy} />
      <div className="kpi-grid">
        {vehicles.map((v) => (
          <div className="vehicle-tile" key={v.id}>
            <button
              className="stat-card"
              onClick={() => openVehicle(v)}
              disabled={!!busy}
            >
              <strong>
                {v.brand} {v.model}
              </strong>
              <span>{v.plate || ""}</span>
              <span>{faN(v.current_km)} کیلومتر</span>
            </button>
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => setQrVehicle(v)}
            >
              QR مشتری و خودرو
            </button>
          </div>
        ))}
        {vehicles.length === 0 && <div className="empty">هنوز خودرویی ثبت نشده است.</div>}
      </div>

      {qrVehicle && (
        <VehicleQr vehicle={qrVehicle} onClose={() => setQrVehicle(null)} />
      )}

      {selected && (
        <div className="card">
          <h3>
            {selected.vehicle.brand} {selected.vehicle.model} • {selected.passport.current_km} کیلومتر
          </h3>
          <p>
            پذیرش‌ها: {faN(selected.passport.receptions)} • تعمیرات:{" "}
            {faN(selected.passport.repairs)}
          </p>
          {(selected.history.repeat_dtc || []).length > 0 && (
            <p>خطاهای تکراری: {(selected.history.repeat_dtc || []).join("، ")}</p>
          )}
          <h4>عکس‌های خودرو ({faN((selected.passport.photos || []).length)})</h4>
          {(selected.passport.photos || []).length > 0 ? (
            <div className="my-photo-grid">
              {(selected.passport.photos || []).map((p) => (
                <figure key={p.id} className="my-photo">
                  {isVideo(p.file) ? (
                    <video src={p.file} controls preload="metadata" />
                  ) : (
                    <a href={p.file} target="_blank" rel="noreferrer">
                      <img
                        src={p.file}
                        alt={p.caption || p.kind_label || "عکس خودرو"}
                        loading="lazy"
                      />
                    </a>
                  )}
                  <figcaption>
                    <span>{PHOTO_FA[p.kind] || p.kind_label}</span>
                    {(p.caption || p.reception_number) && (
                      <small>{p.caption || `پذیرش ${p.reception_number}`}</small>
                    )}
                  </figcaption>
                </figure>
              ))}
            </div>
          ) : (
            <p className="tiny">هنوز عکسی از خودرو ثبت نشده است.</p>
          )}
          <h4>تاریخچه</h4>
          {(selected.history.timeline || []).slice(0, 20).map((t, i) => (
            <div key={i}>
              <strong>{t.ref}</strong> • {t.title} {t.status ? `(${t.status})` : ""}
            </div>
          ))}
          <button onClick={() => setSelected(null)}>بستن</button>
        </div>
      )}

      <h2 id="service-reminders">سرویس‌های دوره‌ای من ({faN(activeServiceReminders.length)})</h2>
      <div className="card service-reminders-card">
        <p className="tiny" style={{ marginTop: 0 }}>
          تعمیرگاه بعد از تحویل خودرو، تاریخ سرویس بعدی را ثبت می‌کند. شمارش معکوس
          هر روز کم می‌شود و در روز موعد برای شما پیامک ارسال می‌شود.
        </p>
        {activeServiceReminders.length > 0 ? (
          <div className="service-countdown-grid">
            {activeServiceReminders.map((r) => (
              <ServiceCountdown key={r.id} reminder={r} />
            ))}
          </div>
        ) : (
          <div className="empty">
            هنوز سرویس دوره‌ای برای خودروهای شما تعیین نشده است.
          </div>
        )}
      </div>

      <h2>وضعیت خودروهای من ({faN(cases.length)})</h2>
      {cases.map((c) => (
        <div key={c.id} className="card">
          <div className="case-header">
            <div>
              <strong>
                {c.vehicle?.label || "خودرو"} {c.vehicle?.plate ? `• ${c.vehicle.plate}` : ""}
              </strong>{" "}
              <StatusPill status={c.status} label={c.status_label} />
            </div>
            <span className="tiny" style={{ margin: 0 }}>آخرین بروزرسانی: {faDateTime(c.updated_at)}</span>
          </div>
          <div>{c.problem}</div>
          <div className="case-meta">
            <span>شماره پذیرش: {c.number}</span>
            {c.repair_number && <span>پرونده تعمیر: {c.repair_number}</span>}
            <span>کیلومتر: {faN(c.km)}</span>
          </div>
          {c.waiting && (
            <div className="waiting-box">
              منتظر قطعه{c.waiting.part_name ? `: ${c.waiting.part_name}` : ""}
              {c.waiting.reason ? ` — ${c.waiting.reason}` : ""}
              {c.waiting.part_eta ? ` • تقریباً: ${faDate(c.waiting.part_eta)}` : ""}
            </div>
          )}
        </div>
      ))}
      {cases.length === 0 && <div className="empty">خودرویی در تعمیر فعال ندارید.</div>}

      <h2 id="sec-approval">برآوردهای در انتظار تأیید ({faN(estimates.length)})</h2>
      {estimates.map((e) => (
        <div key={e.id} className="card">
          <div>
            <strong>برآورد #{e.id}</strong> • مبلغ: <strong>{faM(e.total)}</strong>
          </div>
          {(e.lines || []).map((l) => (
            <div key={l.id}>
              {l.title} × {faN(l.qty)} — {faM(l.unit_price)}
            </div>
          ))}
          <div>
            <button disabled={!!busy} onClick={() => decide(e.id, "approved")}>
              {busy === `decide-${e.id}` ? "..." : "تأیید"}
            </button>
            <button disabled={!!busy} onClick={() => decide(e.id, "deferred")}>فعلاً انجام نشود</button>
            <button disabled={!!busy} onClick={() => decide(e.id, "rejected")}>رد</button>
          </div>
        </div>
      ))}
      {estimates.length === 0 && <div className="empty">موردی در انتظار تأیید نیست. 🎉</div>}

      <h2>نوبت‌های من ({faN(appointments.length)})</h2>
      <div className="card">
        {appointments.map((a) => (
          <div key={a.id}>
            {faDate(a.date)} • {a.time} • {faService(a.service)} • {faStatus(a.status)}
          </div>
        ))}
        {appointments.length === 0 && <div className="empty">نوبتی ثبت نشده است.</div>}
      </div>

      <h2 id="book">رزرو نوبت جدید</h2>
      <div className="card">
        <BookingFlow vehicles={vehicles} onSubmit={bookSelf} submitLabel="رزرو نوبت" />
      </div>

      <h2 id="trade-prices">لیست قیمت صنفی</h2>
      <div className="card">
        {activeTradeCars.length === 0 ? (
          <div className="empty">لیست قیمت صنفی منتشر نشده است.</div>
        ) : (
          <>
            <p className="tiny" style={{ marginTop: 0 }}>
              اول دسته خودرو (ایرانی/چینی) را انتخاب کنید، بعد خودروی خودتان را بزنید تا تعمیرات و قیمت‌های همان خودرو را ببینید.
            </p>
            <div className="row-actions" style={{ marginBottom: 8 }}>
              {TRADE_ORIGINS.filter(([value]) => value !== "all").map(([value, label]) => (
                <button
                  key={value}
                  type="button"
                  className={tradeOrigin === value ? "btn-primary" : "btn-ghost"}
                  onClick={() => chooseTradeOrigin(value)}
                >
                  {label} ({faNum(tradeCounts[value] || 0)})
                </button>
              ))}
            </div>
            <input
              type="search"
              value={tradeCarQuery}
              onChange={(e) => setTradeCarQuery(e.target.value)}
              placeholder="جست‌وجوی خودرو..."
              aria-label="جست‌وجوی خودرو"
            />
            <div className="trade-car-grid">
              {tradeCars.map((car) => (
                <button
                  key={car.id}
                  type="button"
                  className={`trade-car-chip${selectedTradeCar?.id === car.id ? " active" : ""}`}
                  onClick={() => {
                    setTradeCarId(car.id);
                    setTradeQuery("");
                  }}
                >
                  <strong>{car.name}</strong>
                  <span>{faNum(car.item_count ?? car.items?.length ?? 0)} تعمیر</span>
                </button>
              ))}
            </div>
            {tradeCars.length === 0 && (
              <div className="empty">خودرویی در این دسته پیدا نشد.</div>
            )}

            {selectedTradeCar ? (
              <div style={{ marginTop: 12 }}>
                <h3 style={{ margin: "8px 0" }}>{selectedTradeCar.name}</h3>
                <p className="tiny" style={{ marginTop: 0 }}>
                  {(TRADE_ORIGINS.find(([value]) => value === selectedTradeCar.origin) || [])[1] || ""}
                  {" • "}
                  {faNum(selectedTradeCar.item_count ?? selectedTradeCar.items?.length ?? 0)} تعمیر ثبت شده
                  {" • از "}
                  {faDate(selectedTradeCar.effective_from)}
                </p>
                <input
                  type="search"
                  value={tradeQuery}
                  onChange={(e) => setTradeQuery(e.target.value)}
                  placeholder="جست‌وجوی تعمیر..."
                  aria-label="جست‌وجوی تعمیر"
                />
                <div style={{ marginTop: 8 }}>
                  {tradeItems.map((it) => (
                    <div
                      key={it.id}
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        gap: 12,
                        padding: "8px 0",
                        borderBottom: "1px solid var(--card-border, #e2e8f0)",
                      }}
                    >
                      <div>
                        <strong>{it.title}</strong>
                      </div>
                      <strong style={{ whiteSpace: "nowrap" }}>{faMoney(it.price)}</strong>
                    </div>
                  ))}
                  {tradeItems.length === 0 && (
                    <div className="empty">برای این خودرو تعمیری با این عنوان ثبت نشده است.</div>
                  )}
                </div>
              </div>
            ) : (
              <div className="empty">برای این دسته خودرویی ثبت نشده است.</div>
            )}
          </>
        )}
      </div>

      <h2>اعلان‌ها و یادآوری‌ها ({faN(notifs.length)})</h2>
      <div className="card">
        {notifs.slice(0, 10).map((n) => (
          <div key={n.id} className="notif-row">
            <strong>{n.title}</strong>
            <div className="notif-body">{n.body || ""}</div>
          </div>
        ))}
        {notifs.length === 0 && <div className="empty">اعلان جدیدی نیست.</div>}
      </div>

      <p className="tiny">
        فاکتور/پرداخت و امتیاز باشگاه فقط در تعمیرگاه و با هماهنگی مالک قابل مشاهده است.
      </p>

      <h2>رمز ورود</h2>
      <SetPasswordBox />

      <h2>دستیار خودرو</h2>
      <div className="card">
        <p style={{ marginTop: 0 }}>
          سؤال درباره خودرو، قیمت، نوبت یا آدرس دارید؟ در صفحه گفت‌وگو بپرسید؛
          دستیار پاسخ می‌دهد و هر زمان خواستید به همین صفحه برمی‌گردید.
        </p>
        <Link className="btn btn-primary" to="/chat">باز کردن صفحه گفت‌وگو</Link>
      </div>
    </div>
  );
}

function ServiceCountdown({ reminder }) {
  const [, setTick] = useState(0);
  useEffect(() => {
    // شمارش روزانه: با تغییر روز تهران، عدد داخل دایره هم به‌روز می‌شود.
    const id = setInterval(() => setTick((x) => x + 1), 60000);
    return () => clearInterval(id);
  }, []);

  const left = daysFromToday(reminder.due_date);
  const total = Math.max(1, Number(reminder.total_days) || 90);
  const ratio = Math.max(0, Math.min(1, left / total));
  const radius = 34;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - ratio);
  const tone = left < 0 ? "overdue" : left <= 7 ? "soon" : left <= 30 ? "near" : "ok";
  const title = reminder.title || "سرویس دوره‌ای";
  const countText = left === 0 ? "امروز" : faDigits(Math.abs(left));
  const countUnit = left < 0 ? "روز گذشته" : "روز";

  return (
    <div className={`service-countdown ${tone}`}>
      <div
        className="service-ring"
        role="img"
        aria-label={`${title}: ${countText} ${countUnit} تا ${faJalali(reminder.due_date)}`}
      >
        <svg viewBox="0 0 84 84" aria-hidden="true">
          <circle className="service-ring-bg" cx="42" cy="42" r={radius} />
          <circle
            className="service-ring-progress"
            cx="42"
            cy="42"
            r={radius}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
          />
        </svg>
        <span className="service-ring-text">
          <strong>{countText}</strong>
          <small>{countUnit}</small>
        </span>
      </div>
      <strong className="service-countdown-title">{title}</strong>
      <span className="tiny">{reminder.vehicle_label || "خودرو"}</span>
      <span className="tiny service-countdown-date">
        {faJalali(reminder.due_date)}
      </span>
    </div>
  );
}

function VehicleQr({ vehicle, onClose }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    api
      .get("/panel/vehicle-qr/", { params: { vehicle: vehicle.id } })
      .then((r) => {
        if (alive) setData(r.data);
      })
      .catch((err) => {
        if (alive) setError(err.response?.data?.detail || "دریافت QR ممکن نشد.");
      });
    return () => {
      alive = false;
    };
  }, [vehicle.id]);

  return (
    <div className="card qr-card print-area">
      <div className="row-actions" style={{ justifyContent: "space-between", width: "100%" }}>
        <strong>QR مشتری و خودرو</strong>
        <button type="button" className="btn-ghost no-print" onClick={onClose}>بستن</button>
      </div>
      {error && <div className="error-banner">{error}</div>}
      {data ? (
        <>
          <div className="qr-meta">
            <strong>{data.customer?.name}</strong>
            <span dir="ltr">{data.customer?.mobile}</span>
            <span>
              {data.vehicle?.label}
              {data.vehicle?.plate ? ` • ${data.vehicle.plate}` : ""}
            </span>
            {data.vehicle?.vin && <span className="ltr">VIN: {data.vehicle.vin}</span>}
          </div>
          <div className="qr-svg" dangerouslySetInnerHTML={{ __html: data.svg }} />
          <p className="tiny" style={{ margin: "8px 0" }}>
            این QR اطلاعات شما همراه با مشخصات خودرو را نگه می‌دارد و داخل سایت قابل نمایش و چاپ است.
          </p>
          <button type="button" className="no-print" onClick={() => window.print()}>
            چاپ کارت QR
          </button>
        </>
      ) : (
        !error && <div className="loading">در حال ساخت QR...</div>
      )}
    </div>
  );
}

function AddVehicleBox({ onAdded, busy }) {
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ brand: "", model: "", plate: "", vin: "", year: "", color: "", current_km: "" });
  const [msg, setMsg] = useState("");
  const [saving, setSaving] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const save = async (e) => {
    e.preventDefault();
    if (saving || busy) return;
    setMsg("");
    if (!form.brand.trim() || !form.model.trim()) {
      setMsg("برند و مدل لازم است.");
      return;
    }
    setSaving(true);
    try {
      const body = { brand: form.brand.trim(), model: form.model.trim() };
      if (form.plate.trim()) body.plate = form.plate.trim();
      if (form.vin.trim()) body.vin = form.vin.trim();
      if (form.color.trim()) body.color = form.color.trim();
      if (form.year.trim()) body.year = Number(form.year);
      if (form.current_km.trim()) body.current_km = Number(form.current_km);
      await api.post("/vehicles/", body);
      setMsg("خودرو ثبت شد ✓");
      setForm({ brand: "", model: "", plate: "", vin: "", year: "", color: "", current_km: "" });
      setOpen(false);
      onAdded();
    } catch (err) {
      const d = err.response?.data;
      setMsg(typeof d?.detail === "string" ? d.detail : (d ? JSON.stringify(d) : "ثبت خودرو ممکن نشد."));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="card">
      <button type="button" onClick={() => { setOpen(!open); setMsg(""); }} disabled={busy}>
        {open ? "بستن فرم" : "+ افزودن خودرو"}
      </button>
      {msg && <p>{msg}</p>}
      {open && (
        <form onSubmit={save}>
          <label>
            برند *
            <input value={form.brand} onChange={set("brand")} required placeholder="مثلاً پژو" />
          </label>
          <label>
            مدل *
            <input value={form.model} onChange={set("model")} required placeholder="مثلاً 206" />
          </label>
          <label>
            پلاک
            <input className="ltr" dir="ltr" value={form.plate} onChange={set("plate")} placeholder="پلاک" />
          </label>
          <label>
            VIN (اختیاری)
            <input className="ltr" dir="ltr" value={form.vin} onChange={set("vin")} placeholder="VIN" />
          </label>
          <label>
            سال
            <input type="number" value={form.year} onChange={set("year")} placeholder="مثلاً 1398" />
          </label>
          <label>
            رنگ
            <input value={form.color} onChange={set("color")} placeholder="رنگ" />
          </label>
          <label>
            کیلومتر فعلی
            <input type="number" min="0" value={form.current_km} onChange={set("current_km")} placeholder="کیلومتر" />
          </label>
          <button type="submit" disabled={saving || busy}>{saving ? "در حال ثبت..." : "ثبت خودرو"}</button>
        </form>
      )}
    </div>
  );
}

function SetPasswordBox() {
  const [pw, setPw] = useState("");
  const [pw2, setPw2] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);

  const save = async (e) => {
    e.preventDefault();
    if (busy) return;
    setMsg("");
    if (pw.length < 8) {
      setMsg("رمز باید حداقل ۸ حرف باشد.");
      return;
    }
    if (pw !== pw2) {
      setMsg("تکرار رمز یکی نیست.");
      return;
    }
    setBusy(true);
    try {
      const r = await api.post("/auth/password/", { password: pw });
      setMsg(r.data.detail || "رمز ثبت شد ✓");
      setPw("");
      setPw2("");
    } catch (err) {
      const d = err.response?.data?.detail;
      setMsg(typeof d === "string" ? d : "ثبت رمز ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="card">
      <p className="tiny">با رمز می‌توانید دفعات بعد بدون پیامک وارد شوید.</p>
      <form onSubmit={save}>
        <label>
          رمز جدید (حداقل ۸ حرف)
          <input type="password" value={pw} onChange={(e) => setPw(e.target.value)} required minLength={8} autoComplete="new-password" />
        </label>
        <label>
          تکرار رمز
          <input type="password" value={pw2} onChange={(e) => setPw2(e.target.value)} required autoComplete="new-password" />
        </label>
        <button type="submit" disabled={busy}>{busy ? "..." : "ثبت رمز"}</button>
      </form>
      {msg && <p>{msg}</p>}
    </div>
  );
}
