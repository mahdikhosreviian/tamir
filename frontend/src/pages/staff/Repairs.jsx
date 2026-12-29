import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import api from "../../services/api";
import { useAuth } from "../../context/AuthContext";
import ServiceReminderModal from "../../components/data/ServiceReminderModal";
import StatusPill, { RECEPTION_STATUS_FA as STATUS_FA } from "../../components/data/StatusPill";

// «تعمیرهای فعال» — markaz-e kar-e roozane:
// hame-e paziresh-haye baz ba vaziat, entezar-e ghat'e, akharin amaliat va
// action-haye sari. File-e kamel dar /receptions/:id ast.

const STATUS_TABS = [
  ["", "همه"],
  ["reception", "پذیرش"],
  ["diagnosis", "تشخیص"],
  ["repair", "در حال تعمیر"],
  ["waiting_part", "منتظر قطعه"],
  ["waiting_lathe", "در انتظار تراشکار"],
  ["lathe", "تراشکاری"],
  ["testing", "تست نهایی"],
  ["ready", "آماده تحویل"],
];

const OP_FA = { diagnosis: "عیب‌یابی", work: "کار انجام‌شده", note: "یادداشت" };
const PRIORITY_FA = { low: "کم", normal: "عادی", high: "زیاد", urgent: "فوری" };

const faN = (v) => Number(v || 0).toLocaleString("fa-IR");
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

export default function RepairsPage() {
  const { userType } = useAuth();
  const isOwner = userType === "owner";
  const navigate = useNavigate();
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState("");
  const [search, setSearch] = useState("");
  const [deliverRow, setDeliverRow] = useState(null);
  const [params, setParams] = useSearchParams();
  const status = params.get("status") || "";
  const [ordering, setOrdering] = useState("-updated_at");

  const setStatus = (value) => {
    const next = new URLSearchParams(params);
    if (value) next.set("status", value);
    else next.delete("status");
    setParams(next, { replace: true });
  };

  const load = async (params = {}) => {
    setLoading(true);
    setError("");
    try {
      const res = await api.get("/receptions/active/", {
        params: { search: search.trim() || undefined, status: status || undefined, ordering, ...params },
      });
      setRows(res.data.results || []);
    } catch (err) {
      setError(err.response?.data?.detail || "دریافت تعمیرهای فعال ممکن نشد.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status, ordering]);

  const move = async (row, next, label) => {
    if (busy) return;
    setBusy(`${row.id}-${next}`);
    setMsg("");
    try {
      await api.post(`/receptions/${row.id}/status/`, { status: next });
      setMsg(`${row.number} → ${label || STATUS_FA[next]}`);
      load();
    } catch (err) {
      setMsg(err.response?.data?.detail || "تغییر وضعیت ممکن نشد.");
    } finally {
      setBusy("");
    }
  };

  const submitDelivery = async (row, payload) => {
    if (!row) throw new Error("پرونده مشخص نیست.");
    if (busy) throw new Error("عملیات قبلی در حال انجام است.");
    setBusy(`${row.id}-deliver`);
    setMsg("");
    try {
      const res = await api.post(`/receptions/${row.id}/deliver/`, payload);
      const rem = res.data?.reminder;
      setMsg(
        rem
          ? `${row.number} تحویل شد ✓ یادآوری «${rem.title || "سرویس"}» برای ${
              rem.due_date ? faDate(rem.due_date) : "کیلومتر تعیین‌شده"
            } ذخیره شد.`
          : `${row.number} تحویل شد و گزارش برای مشتری ارسال شد ✓`
      );
      setDeliverRow(null);
      load();
      return res;
    } catch (err) {
      const detail = err.response?.data?.detail;
      const text = Array.isArray(detail)
        ? detail.join(" • ")
        : detail || "تحویل ممکن نشد.";
      setMsg(text);
      throw new Error(text);
    } finally {
      setBusy("");
    }
  };

  const needsTestRetry = (row) => row.status === "ready" && row.repair && row.repair.test_passed !== true;

  return (
    <div className="page">
      <div>
        <h1>تعمیرهای فعال</h1>
        <p>مرکز کار روزانه: وضعیت، منتظر قطعه، تست نهایی و آماده تحویل.</p>
      </div>

      {msg && <div className="card">{msg}</div>}
      {error && <div className="error-banner">{error}</div>}

      <div className="toolbar">
        <form
          className="search-form"
          onSubmit={(e) => {
            e.preventDefault();
            load();
          }}
        >
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="جست‌وجو: شماره، مشتری، پلاک، مشکل..."
            aria-label="جست‌وجوی تعمیر فعال"
          />
          <button type="submit">جست‌وجو</button>
        </form>
        <label>
          وضعیت
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            {STATUS_TABS.map(([v, l]) => (
              <option key={v || "all"} value={v}>{l}</option>
            ))}
          </select>
        </label>
        <label>
          مرتب‌سازی
          <select value={ordering} onChange={(e) => setOrdering(e.target.value)}>
            <option value="-updated_at">آخرین تغییر</option>
            <option value="updated_at">قدیمی‌ترین تغییر</option>
            <option value="-created_at">جدیدترین پذیرش</option>
            <option value="created_at">قدیمی‌ترین پذیرش</option>
          </select>
        </label>
      </div>

      {loading ? (
        <div className="loading">در حال دریافت...</div>
      ) : rows.length === 0 ? (
        <div className="empty">موردی با این فیلترها در تعمیر فعال نیست.</div>
      ) : (
        rows.map((row) => {
          const repair = row.repair;
          return (
            <div className="card" key={row.id}>
              <div className="case-header">
                <div>
                  <strong>
                    <Link to={`/receptions/${row.id}`}>{row.number}</Link>
                  </strong>{" "}
                  <StatusPill status={row.status} label={row.status_label} />
                </div>
                <div className="tiny" style={{ margin: 0 }}>
                  آخرین تغییر: {faDateTime(row.last_activity)}
                </div>
              </div>

              <div className="case-meta">
                <span>
                  <strong>{row.vehicle?.label}</strong> • {row.vehicle?.plate || "بدون پلاک"}
                </span>
                <span>
                  مشتری: {row.customer?.name} {row.customer?.mobile ? `• ${row.customer.mobile}` : ""}
                </span>
                <span>کیلومتر: {faN(row.km)}</span>
                <span>اولویت: {PRIORITY_FA[row.priority] || row.priority}</span>
                {repair && <span>پرونده: {repair.number}</span>}
                {repair?.mechanic && <span>تعمیرکار: {repair.mechanic_name || repair.mechanic}</span>}
              </div>

              <div>{row.problem}</div>

              {row.waiting && (
                <div className="waiting-box">
                  <strong>منتظر قطعه</strong>
                  {row.waiting.part_name ? ` • ${row.waiting.part_name}` : ""}
                  {row.waiting.reason ? ` — ${row.waiting.reason}` : ""}
                  {row.waiting.part_eta ? ` • تقریباً: ${faDate(row.waiting.part_eta)}` : " • زمان تقریبی ثبت نشده"}
                  {row.waiting.since ? ` • از ${faDateTime(row.waiting.since)}` : ""}
                </div>
              )}

              {repair?.test_result && (
                <div className={repair.test_passed === false ? "test-box" : ""}>
                  نتیجه تست: {repair.test_result}
                  {repair.test_passed === false ? " (ناموفق — بازگشت به تعمیر)" : ""}
                  {repair.tested_at ? ` • ${faDateTime(repair.tested_at)}` : ""}
                </div>
              )}

              {row.last_operation && (
                <div className="tiny">
                  آخرین عملیات ({OP_FA[row.last_operation.kind] || row.last_operation.kind}):{" "}
                  {row.last_operation.text} • {row.last_operation.user || "—"} •{" "}
                  {faDateTime(row.last_operation.at)}
                </div>
              )}

              {needsTestRetry(row) && (
                <div className="test-box">
                  این پرونده از قبل «آماده تحویل» بوده ولی نتیجه تست ثبت نشده است؛ برای تحویل،
                  تست مجدد لازم است.
                </div>
              )}

              <div className="row-actions">
                <Link className="btn btn-ghost" to={`/receptions/${row.id}`}>پرونده کامل</Link>
                {row.vehicle?.id && (
                  <Link className="btn btn-ghost" to={`/qr?vehicle=${row.vehicle.id}`}>
                    QR مشتری و خودرو
                  </Link>
                )}
                {row.status === "reception" && (
                  <>
                    <button type="button" className="btn-ghost" onClick={() => move(row, "diagnosis")}>شروع تشخیص</button>
                    <button type="button" onClick={() => move(row, "repair")}>شروع تعمیر</button>
                  </>
                )}
                {row.status === "diagnosis" && (
                  <>
                    <button type="button" onClick={() => move(row, "repair")}>شروع تعمیر</button>
                    <button type="button" className="btn-ghost" onClick={() => move(row, "waiting_lathe")}>در انتظار تراشکار</button>
                    <button type="button" className="btn-ghost" onClick={() => move(row, "lathe")}>ارسال به تراشکاری</button>
                    <Link className="btn btn-ghost" to={`/receptions/${row.id}`}>ثبت «منتظر قطعه»</Link>
                  </>
                )}
                {row.status === "repair" && (
                  <>
                    <button type="button" onClick={() => move(row, "testing")}>شروع تست نهایی</button>
                    <button type="button" className="btn-ghost" onClick={() => move(row, "waiting_lathe")}>در انتظار تراشکار</button>
                    <button type="button" className="btn-ghost" onClick={() => move(row, "lathe")}>ارسال به تراشکاری</button>
                    <Link className="btn btn-ghost" to={`/receptions/${row.id}`}>ثبت «منتظر قطعه»</Link>
                  </>
                )}
                {row.status === "waiting_part" && (
                  <>
                    <button type="button" onClick={() => move(row, "repair")}>بازگشت به تعمیر</button>
                    <button type="button" className="btn-ghost" onClick={() => move(row, "waiting_lathe")}>در انتظار تراشکار</button>
                    <button type="button" className="btn-ghost" onClick={() => move(row, "lathe")}>ارسال به تراشکاری</button>
                  </>
                )}
                {row.status === "waiting_lathe" && (
                  <>
                    <button type="button" onClick={() => move(row, "lathe")}>شروع تراشکاری</button>
                    <button type="button" className="btn-ghost" onClick={() => move(row, "repair")}>بازگشت به تعمیر</button>
                    <Link className="btn btn-ghost" to={`/receptions/${row.id}`}>مشاهده پرونده</Link>
                  </>
                )}
                {row.status === "lathe" && (
                  <>
                    <button type="button" onClick={() => move(row, "repair")}>بازگشت از تراشکاری</button>
                    <Link className="btn btn-ghost" to={`/receptions/${row.id}`}>ثبت «منتظر قطعه»</Link>
                  </>
                )}
                {row.status === "testing" && (
                  <Link className="btn btn-primary" to={`/receptions/${row.id}`}>ثبت نتیجه تست</Link>
                )}
                {row.status === "ready" && (
                  isOwner ? (
                    repair?.test_passed === true ? (
                      <button type="button" onClick={() => setDeliverRow(row)} disabled={busy === `${row.id}-deliver`}>
                        {busy === `${row.id}-deliver` ? "..." : "تحویل + یادآوری"}
                      </button>
                    ) : (
                      <span className="tiny" style={{ margin: 0 }}>ابتدا نتیجه تست نهایی ثبت شود.</span>
                    )
                  ) : (
                    <span className="tiny" style={{ margin: 0 }}>تحویل فقط توسط مالک انجام می‌شود.</span>
                  )
                )}
                {needsTestRetry(row) && (
                  <button type="button" className="btn-ghost" onClick={() => move(row, "testing")}>
                    تست مجدد
                  </button>
                )}
                {row.status === "ready" && !isOwner && (
                  <button type="button" className="btn-ghost" onClick={() => navigate(`/receptions/${row.id}`)}>
                    جزئیات و تست
                  </button>
                )}
              </div>
            </div>
          );
        })
      )}

      {deliverRow && (
        <ServiceReminderModal
          vehicleLabel={`${deliverRow.vehicle?.label || ""}${
            deliverRow.vehicle?.plate ? ` (${deliverRow.vehicle.plate})` : ""
          }`}
          currentKm={deliverRow.vehicle?.current_km || deliverRow.km}
          onClose={() => !busy && setDeliverRow(null)}
          onSubmit={(payload) => submitDelivery(deliverRow, payload)}
        />
      )}
    </div>
  );
}
