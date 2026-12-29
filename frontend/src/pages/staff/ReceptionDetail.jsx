import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import api from "../../services/api";
import { useAuth } from "../../context/AuthContext";
import ModelSelect from "../../components/data/ModelSelect";
import ServiceReminderModal from "../../components/data/ServiceReminderModal";
import StatusPill, { RECEPTION_STATUS_FA, REPAIR_STATUS_FA } from "../../components/data/StatusPill";

const PRIORITY_FA = { low: "کم", normal: "عادی", high: "زیاد", urgent: "فوری" };
const VISIT_FA = { first: "مراجعه اول", followup: "پیگیری", periodic: "سرویس دوره‌ای", other: "سایر" };
const OP_FA = { diagnosis: "عیب‌یابی", work: "کار انجام‌شده", note: "یادداشت" };
const KIND_FA = { part: "قطعه", labor: "اجرت", service: "خدمت" };
const PHOTO_FA = { km: "کیلومتر", vehicle: "خودرو", damage: "آسیب قبلی", other: "سایر" };

const faN = (v) => Number(v || 0).toLocaleString("fa-IR");
const faM = (v) => `${faN(v)} تومان`;
const faDateTime = (iso) => {
  if (!iso) return "-";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString("fa-IR", { dateStyle: "short", timeStyle: "short" });
};
const faDate = (iso) => {
  if (!iso) return "-";
  const d = new Date(`${iso}T00:00:00`);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("fa-IR");
};

// پرونده واحد خودرو: vaziat, entezar-e ghat'e, test-e nahayi, ojrat/factor,
// ghat'e, aks, tarikhche. Hame-e taghir-e vaziat az backend-e vahed.
export default function ReceptionDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { userType } = useAuth();
  const isOwner = userType === "owner";

  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState("");
  const [waitingOpen, setWaitingOpen] = useState(false);
  const [wait, setWait] = useState({ reason: "", part_name: "", part_eta: "" });
  const [test, setTest] = useState({ passed: "true", result: "", notes: "" });
  const [op, setOp] = useState({ kind: "work", text: "" });
  const [part, setPart] = useState({ part: "", qty: 1, reason: "" });
  const [photo, setPhoto] = useState({ file: null, kind: "vehicle" });
  const [reminderOpen, setReminderOpen] = useState(false);

  const load = async () => {
    try {
      const res = await api.get(`/receptions/${id}/casefile/`);
      setData(res.data);
      setError("");
      setTest((t) => ({ ...t, result: "", notes: "" }));
    } catch (err) {
      const s = err.response?.status;
      setError(
        s === 403 || s === 404
          ? "به این پرونده دسترسی ندارید."
          : err.response?.data?.detail || "دریافت پرونده ممکن نشد."
      );
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const run = async (key, fn, success) => {
    if (busy) return;
    setBusy(key);
    setMsg("");
    try {
      const out = await fn();
      setMsg(typeof success === "function" ? success(out) : success);
      await load();
      return out;
    } catch (err) {
      setMsg(err.response?.data?.detail || "عملیات ممکن نشد.");
      return null;
    } finally {
      setBusy("");
    }
  };

  if (error && !data) return <div className="page"><div className="error-banner">{error}</div></div>;
  if (!data) return <div className="loading">در حال دریافت...</div>;

  const { reception: rec, customer, vehicle, repair, estimate, invoices, parts, operations, status_events, photos } = data;

  const move = (status) => run(`status-${status}`, () => api.post(`/receptions/${id}/status/`, { status }), `وضعیت: ${RECEPTION_STATUS_FA[status]}`);

  const submitWaiting = (e) => {
    e.preventDefault();
    run(
      "waiting",
      () =>
        api.post(`/receptions/${id}/status/`, {
          status: "waiting_part",
          reason: wait.reason.trim(),
          part_name: wait.part_name.trim(),
          part_eta: wait.part_eta || null,
        }),
      "پرونده «منتظر قطعه» شد ✓"
    ).then((out) => {
      if (!out) return;
      setWaitingOpen(false);
      setWait({ reason: "", part_name: "", part_eta: "" });
    });
  };

  const submitTest = (e) => {
    e.preventDefault();
    run(
      "test",
      () =>
        api.post(`/repair-orders/${repair.id}/test/`, {
          passed: test.passed === "true",
          result: test.result.trim(),
          notes: test.notes.trim(),
        }),
      test.passed === "true" ? "تست موفق ثبت شد؛ پرونده آماده تحویل است ✓" : "تست ناموفق ثبت شد؛ پرونده به تعمیر برگشت."
    );
  };

  const deliver = async (payload) => {
    if (busy) throw new Error("عملیات قبلی در حال انجام است.");
    setBusy("deliver");
    setMsg("");
    try {
      const res = await api.post(`/receptions/${id}/deliver/`, payload);
      const rem = res.data?.reminder;
      setMsg(
        rem
          ? `خودرو تحویل شد ✓ یادآوری «${rem.title || "سرویس"}» برای ${
              rem.due_date ? faDate(rem.due_date) : "کیلومتر تعیین‌شده"
            } ذخیره شد.`
          : "خودرو تحویل شد و گزارش تعمیرات/فاکتور در پنل مشتری ارسال شد ✓"
      );
      setReminderOpen(false);
      await load();
      return res;
    } catch (err) {
      const detail = err.response?.data?.detail;
      const text = Array.isArray(detail)
        ? detail.join(" • ")
        : detail || "تحویل خودرو ممکن نشد.";
      setMsg(text);
      throw new Error(text);
    } finally {
      setBusy("");
    }
  };

  const addOperation = (e) => {
    e.preventDefault();
    run(
      "op",
      () => api.post(`/repair-orders/${repair.id}/operations/`, { kind: op.kind, text: op.text.trim() }),
      "ثبت شد ✓"
    ).then((out) => out && setOp({ kind: "work", text: "" }));
  };

  const consumePart = (e) => {
    e.preventDefault();
    run(
      "part",
      () =>
        api.post("/inventory/consume/", {
          part: Number(part.part),
          qty: Number(part.qty),
          reason: part.reason.trim() || `مصرف در ${repair?.number || rec.number}`,
          ref: repair?.number || rec.number,
        }),
      (out) => `قطعه مصرف شد ✓ موجودی: ${faN(out.data.stock)}`
    ).then((out) => out && setPart({ part: "", qty: 1, reason: "" }));
  };

  const uploadPhoto = (e) => {
    e.preventDefault();
    if (!photo.file) return;
    const fd = new FormData();
    fd.append("reception", id);
    fd.append("kind", photo.kind);
    fd.append("file", photo.file);
    run(
      "photo",
      () => api.post("/receptions/photos/", fd),
      "عکس ثبت شد ✓"
    ).then((out) => {
      if (!out) return;
      setPhoto({ file: null, kind: "vehicle" });
      e.target.reset();
    });
  };

  const createEstimate = () =>
    run(
      "estimate",
      () => api.post("/panel/estimates/", { reception: rec.id, vehicle: vehicle.id }),
      "برآورد ساخته شد ✓"
    );

  const createInvoice = () =>
    run(
      "invoice",
      () => api.post("/finance/invoices/", { customer: customer.id, vehicle: vehicle.id, reception: rec.id }),
      "فاکتور ساخته شد ✓"
    ).then((out) => {
      if (out?.data?.id) navigate(`/invoices/${out.data.id}`);
    });

  const sendDeliveryReport = () =>
    run(
      "send-report",
      () => api.post("/panel/delivery/send/", { reception: rec.id }),
      (out) => `گزارش تعمیرات و فاکتور در پنل ${out.data.customer || "مشتری"} ارسال شد ✓`
    );

  const canWait = ["diagnosis", "repair", "waiting_part", "waiting_lathe", "lathe"].includes(rec.status);
  const isClosed = rec.status === "delivered";

  return (
    <div className="page">
      <div className="case-header">
        <div>
          <h1>
            {rec.number} <StatusPill status={rec.status} label={rec.status_label} />
          </h1>
          <p>
            {customer.name} • {vehicle.label} • {vehicle.plate || "بدون پلاک"} • {faN(rec.km)} کیلومتر
          </p>
        </div>
        <div className="row-actions">
          <Link className="btn btn-ghost" to="/repairs">تعمیرهای فعال</Link>
          <Link className="btn btn-ghost" to={`/vehicles/${vehicle.id}`}>خودرو</Link>
          {isOwner && <Link className="btn btn-ghost" to={`/customers/${customer.id}`}>مشتری</Link>}
        </div>
      </div>

      {msg && <div className="card">{msg}</div>}
      {error && <div className="error-banner">{error}</div>}

      <div className="case-grid">
        <div className="card">
          <h3>خلاصه پرونده</h3>
          <div className="case-meta">
            <span>وضعیت: <StatusPill status={rec.status} label={rec.status_label} /></span>
            <span>اولویت: {PRIORITY_FA[rec.priority] || rec.priority}</span>
            <span>نوع مراجعه: {VISIT_FA[rec.visit_type] || rec.visit_type}</span>
            <span>پذیرش: {faDateTime(rec.created_at)}</span>
            <span>وضعیت خودرو: {vehicle.status_label}</span>
          </div>
          <div><strong>شرح مشکل:</strong> {rec.problem}</div>
          {customer.mobile && <div className="tiny">تماس مشتری: {customer.mobile}</div>}

          <h4>اقدام بعدی</h4>
          {!isClosed ? (
            <div className="row-actions">
              {rec.status === "reception" && (
                <>
                  <button type="button" className="btn-ghost" disabled={!!busy} onClick={() => move("diagnosis")}>
                    شروع تشخیص
                  </button>
                  <button type="button" disabled={!!busy} onClick={() => move("repair")}>
                    شروع تعمیر
                  </button>
                </>
              )}
              {rec.status === "diagnosis" && (
                <>
                  <button type="button" disabled={!!busy} onClick={() => move("repair")}>
                    شروع تعمیر
                  </button>
                  <button type="button" className="btn-ghost" disabled={!!busy} onClick={() => move("waiting_lathe")}>
                    در انتظار تراشکار
                  </button>
                  <button type="button" className="btn-ghost" disabled={!!busy} onClick={() => move("lathe")}>
                    ارسال به تراشکاری
                  </button>
                </>
              )}
              {rec.status === "repair" && (
                <>
                  <button type="button" disabled={!!busy} onClick={() => move("testing")}>
                    شروع تست نهایی
                  </button>
                  <button type="button" className="btn-ghost" disabled={!!busy} onClick={() => move("waiting_lathe")}>
                    در انتظار تراشکار
                  </button>
                  <button type="button" className="btn-ghost" disabled={!!busy} onClick={() => move("lathe")}>
                    ارسال به تراشکاری
                  </button>
                </>
              )}
              {rec.status === "waiting_part" && (
                <>
                  <button type="button" disabled={!!busy} onClick={() => move("repair")}>
                    قطعه رسید — بازگشت به تعمیر
                  </button>
                  <button type="button" className="btn-ghost" disabled={!!busy} onClick={() => move("waiting_lathe")}>
                    در انتظار تراشکار
                  </button>
                  <button type="button" className="btn-ghost" disabled={!!busy} onClick={() => move("lathe")}>
                    ارسال به تراشکاری
                  </button>
                </>
              )}
              {rec.status === "waiting_lathe" && (
                <>
                  <button type="button" disabled={!!busy} onClick={() => move("lathe")}>
                    شروع تراشکاری
                  </button>
                  <button type="button" className="btn-ghost" disabled={!!busy} onClick={() => move("repair")}>
                    بازگشت به تعمیر
                  </button>
                </>
              )}
              {rec.status === "lathe" && (
                <button type="button" disabled={!!busy} onClick={() => move("repair")}>
                  بازگشت از تراشکاری
                </button>
              )}
              {rec.status === "ready" && repair?.test_passed !== true && (
                <button type="button" className="btn-ghost" disabled={!!busy} onClick={() => move("testing")}>
                  تست مجدد (نتیجه تست ثبت نشده)
                </button>
              )}
              {canWait && (
                <button type="button" className="btn-ghost" disabled={!!busy} onClick={() => setWaitingOpen(!waitingOpen)}>
                  {waitingOpen ? "بستن فرم قطعه" : "منتظر قطعه..."}
                </button>
              )}
              {rec.status === "ready" && isOwner && repair?.test_passed === true && (
                <button type="button" disabled={!!busy} onClick={() => setReminderOpen(true)}>
                  تحویل خودرو + یادآوری
                </button>
              )}
              {rec.status === "ready" && !isOwner && (
                <span className="tiny" style={{ margin: 0 }}>تحویل فقط توسط مالک ثبت می‌شود.</span>
              )}
            </div>
          ) : (
            <div className="empty">پرونده تحویل شده و بسته است.</div>
          )}

          {waitingOpen && canWait && (
            <form className="waiting-box" onSubmit={submitWaiting}>
              <h4 style={{ marginTop: 0 }}>ثبت «منتظر قطعه»</h4>
              <label>
                نام قطعه
                <input value={wait.part_name} onChange={(e) => setWait({ ...wait, part_name: e.target.value })} placeholder="مثلاً لنت ترمز جلو" />
              </label>
              <label>
                دلیل / توضیح *
                <input required value={wait.reason} onChange={(e) => setWait({ ...wait, reason: e.target.value })} placeholder="مثلاً سفارش به تأمین‌کننده" />
              </label>
              <label>
                زمان تقریبی رسیدن (اختیاری)
                <input type="date" value={wait.part_eta} onChange={(e) => setWait({ ...wait, part_eta: e.target.value })} />
              </label>
              <button type="submit" disabled={busy === "waiting"}>{busy === "waiting" ? "..." : "ثبت منتظر قطعه"}</button>
            </form>
          )}

          {rec.status === "testing" && repair && (
            <form className="test-box" onSubmit={submitTest}>
              <h4 style={{ marginTop: 0 }}>تست نهایی</h4>
              <div className="tiny" style={{ marginTop: 0 }}>
                تا نتیجه تست موفق ثبت نشود، «آماده تحویل» ممکن نیست.
              </div>
              <label>
                نتیجه
                <select value={test.passed} onChange={(e) => setTest({ ...test, passed: e.target.value })}>
                  <option value="true">موفق</option>
                  <option value="false">ناموفق — بازگشت به تعمیر</option>
                </select>
              </label>
              <label>
                شرح تست *
                <textarea required rows={2} value={test.result} onChange={(e) => setTest({ ...test, result: e.target.value })} placeholder="مثلاً تست ترمز و موتور در سرعت..." />
              </label>
              <label>
                یادداشت (اختیاری)
                <input value={test.notes} onChange={(e) => setTest({ ...test, notes: e.target.value })} />
              </label>
              <button type="submit" disabled={busy === "test"}>{busy === "test" ? "..." : "ثبت نتیجه تست"}</button>
            </form>
          )}
        </div>

        <div className="card">
          <h3>پرونده تعمیر</h3>
          {repair ? (
            <>
              <div className="case-meta">
                <span>{repair.number} • <StatusPill status={repair.status} label={repair.status_label} /></span>
                {repair.mechanic_name && <span>تعمیرکار: {repair.mechanic_name}</span>}
                {repair.started_at && <span>شروع: {faDateTime(repair.started_at)}</span>}
                {repair.ended_at && <span>پایان: {faDateTime(repair.ended_at)}</span>}
              </div>
              <div><strong>{repair.title}</strong></div>
              {repair.description && <div className="tiny">{repair.description}</div>}
              {repair.waiting_since && (
                <div className="waiting-box">
                  منتظر قطعه{repair.part_name ? `: ${repair.part_name}` : ""}
                  {repair.waiting_reason ? ` — ${repair.waiting_reason}` : ""}
                  {repair.part_eta ? ` • تقریباً ${faDate(repair.part_eta)}` : ""}
                  {repair.waiting_since ? ` • از ${faDateTime(repair.waiting_since)}` : ""}
                </div>
              )}
              {repair.test_result && (
                <div className={repair.test_passed === false ? "test-box" : ""}>
                  نتیجه تست: {repair.test_result}
                  {repair.test_passed === false ? " (ناموفق)" : repair.test_passed ? " (موفق)" : ""}
                  {repair.tested_by_name ? ` • ${repair.tested_by_name}` : ""}
                  {repair.tested_at ? ` • ${faDateTime(repair.tested_at)}` : ""}
                </div>
              )}
              {repair.test_notes && <div className="tiny">یادداشت تست: {repair.test_notes}</div>}
            </>
          ) : (
            <div className="empty">پرونده تعمیر ساخته نشده است.</div>
          )}

          {isOwner && (
            <>
              <h4>مالی</h4>
              {estimate ? (
                <div>
                  <div>
                    برآورد #{estimate.id} • {estimate.status}
                    {estimate.total != null ? ` • جمع: ${faM(estimate.total)}` : ""}
                  </div>
                  {(estimate.lines || []).map((l) => (
                    <div key={l.id} className="tiny" style={{ marginTop: 2 }}>
                      {KIND_FA[l.kind] || l.kind} • {l.title} × {faN(l.qty)} — {faM(l.unit_price)}
                    </div>
                  ))}
                </div>
              ) : (
                <button type="button" className="btn-ghost" disabled={!!busy} onClick={createEstimate}>
                  + ساخت برآورد (اختیاری)
                </button>
              )}

              {invoices && invoices.items.length > 0 ? (
                <>
                  {invoices.items.map((inv) => (
                    <div key={inv.id}>
                      <Link to={`/invoices/${inv.id}`}>{inv.number}</Link> • {inv.status} • مانده:{" "}
                      <strong>{faM(inv.balance)}</strong>
                    </div>
                  ))}
                  <div className="tiny">
                    جمع فاکتورها: {faM(invoices.totals.total)} • پرداخت‌شده: {faM(invoices.totals.paid)} • مانده:{" "}
                    <strong>{faM(invoices.totals.balance)}</strong>
                  </div>
                </>
              ) : (
                <div className="tiny">فاکتور لینک‌شده‌ای نیست.</div>
              )}
              <button type="button" className="btn-ghost" disabled={!!busy} onClick={createInvoice}>
                + فاکتور جدید برای این پذیرش
              </button>
              <button type="button" className="btn-ghost" disabled={!!busy} onClick={sendDeliveryReport}>
                {busy === "send-report" ? "..." : "ارسال گزارش و فاکتور به مشتری"}
              </button>
              <div className="tiny" style={{ marginTop: 0 }}>
                هنگام ثبت تحویل نهایی، این گزارش به‌صورت خودکار در پنل مشتری ارسال می‌شود.
              </div>
            </>
          )}
        </div>
      </div>

      <div className="case-grid">
        <div className="card">
          <h3>قطعات مصرف‌شده ({faN(parts.length)})</h3>
          {parts.length === 0 && <div className="empty">قطعه‌ای برای این پرونده ثبت نشده است.</div>}
          {parts.map((p) => (
            <div key={p.id}>
              <span>{p.part_name} × {faN(p.qty)}</span>
              <span className="tiny" style={{ margin: 0 }}>{p.reason || ""} • {p.user || "—"} • {faDateTime(p.created_at)}</span>
            </div>
          ))}
          {repair && (
            <form onSubmit={consumePart}>
              <label>
                قطعه (جست‌وجوی نام)
                <ModelSelect
                  value={part.part}
                  onChange={(v) => setPart({ ...part, part: v })}
                  endpoint="/inventory/parts/"
                  labelOf={(o) => `${o.name} • موجودی ${faN(o.stock)}`}
                  placeholder="جست‌وجوی قطعه..."
                  required
                  ariaLabel="قطعه"
                  serverSearch
                />
              </label>
              <label>
                تعداد
                <input type="number" min="1" required value={part.qty} onChange={(e) => setPart({ ...part, qty: e.target.value })} />
              </label>
              <label>
                دلیل (اختیاری)
                <input value={part.reason} onChange={(e) => setPart({ ...part, reason: e.target.value })} />
              </label>
              <button type="submit" disabled={busy === "part" || !part.part}>
                {busy === "part" ? "..." : "ثبت مصرف قطعه"}
              </button>
            </form>
          )}
        </div>

        <div className="card">
          <h3>سوابق تعمیر ({faN(operations.length)})</h3>
          {repair && (
            <form onSubmit={addOperation}>
              <label>
                نوع
                <select value={op.kind} onChange={(e) => setOp({ ...op, kind: e.target.value })}>
                  <option value="work">کار انجام‌شده</option>
                  <option value="diagnosis">عیب‌یابی</option>
                  <option value="note">یادداشت</option>
                </select>
              </label>
              <label>
                متن *
                <textarea required rows={2} value={op.text} onChange={(e) => setOp({ ...op, text: e.target.value })} />
              </label>
              <button type="submit" disabled={busy === "op"}>{busy === "op" ? "..." : "ثبت"}</button>
            </form>
          )}
          {operations.length === 0 && <div className="empty">سابقه‌ای ثبت نشده است.</div>}
          {operations.map((o) => (
            <div key={o.id}>
              <strong>{OP_FA[o.kind] || o.kind}</strong>
              <span>{o.text}</span>
              <span className="tiny" style={{ margin: 0 }}>{o.user_name || "—"} • {faDateTime(o.created_at)}</span>
            </div>
          ))}
        </div>
      </div>

      <h2>عکس‌ها ({faN(photos.length)})</h2>
      <div className="card">
        <form onSubmit={uploadPhoto}>
          <label>
            نوع
            <select value={photo.kind} onChange={(e) => setPhoto({ ...photo, kind: e.target.value })}>
              {Object.entries(PHOTO_FA).map(([v, l]) => (
                <option key={v} value={v}>{l}</option>
              ))}
            </select>
          </label>
          <label>
            فایل (jpg/png/webp/mp4 تا ۱۰ مگ)
            <input
              type="file"
              accept="image/*,video/mp4,video/quicktime"
              onChange={(e) => setPhoto({ ...photo, file: e.target.files?.[0] || null })}
              required
            />
          </label>
          <button type="submit" disabled={busy === "photo" || !photo.file}>
            {busy === "photo" ? "..." : "آپلود"}
          </button>
        </form>
        {photos.map((p) => {
          const isVideo = /\.(mp4|mov)$/i.test(p.file || "");
          return (
            <div key={p.id} className="photo-row">
              {isVideo ? (
                <video className="photo-thumb" src={p.file} controls preload="metadata" />
              ) : (
                <a href={p.file} target="_blank" rel="noreferrer">
                  <img className="photo-thumb" src={p.file} alt={p.caption || "عکس پذیرش"} loading="lazy" />
                </a>
              )}
              <div className="photo-meta">
                <span>{PHOTO_FA[p.kind] || p.kind}</span>
                <small>{p.caption || faDateTime(p.created_at)}</small>
              </div>
              <button
                type="button"
                className="btn btn-sm btn-danger"
                disabled={busy === `photo-del-${p.id}`}
                onClick={() => run(`photo-del-${p.id}`, () => api.delete(`/receptions/photos/${p.id}/`), "عکس حذف شد")}
              >
                حذف
              </button>
            </div>
          );
        })}
        {photos.length === 0 && <div className="empty">عکسی ثبت نشده است.</div>}
      </div>

      <h2>تاریخچه وضعیت ({faN(status_events.length)})</h2>
      <div className="card">
        {status_events.length === 0 && <div className="empty">تاریخچه‌ای ثبت نشده است.</div>}
        {status_events.map((e) => (
          <div key={e.id} className="timeline-item">
            <div>
              {e.from_status ? `${RECEPTION_STATUS_FA[e.from_status] || e.from_status} ← ` : ""}
              <strong>{RECEPTION_STATUS_FA[e.to_status] || REPAIR_STATUS_FA[e.to_status] || e.to_status}</strong>
              {e.part_name ? ` • ${e.part_name}` : ""}
            </div>
            {e.reason && <div className="tiny" style={{ margin: 0 }}>{e.reason}</div>}
            <div className="tiny" style={{ margin: 0 }}>
              {e.user || "سیستم"} • {faDateTime(e.created_at)}
              {e.part_eta ? ` • زمان تقریبی قطعه: ${faDate(e.part_eta)}` : ""}
            </div>
          </div>
        ))}
      </div>

      {reminderOpen && (
        <ServiceReminderModal
          vehicleLabel={`${vehicle.label}${vehicle.plate ? ` (${vehicle.plate})` : ""}`}
          currentKm={vehicle.current_km}
          onClose={() => !busy && setReminderOpen(false)}
          onSubmit={deliver}
        />
      )}
    </div>
  );
}
