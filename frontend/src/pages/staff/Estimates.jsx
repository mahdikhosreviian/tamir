import { useEffect, useState } from "react";
import api from "../../services/api";
import { useAuth } from "../../context/AuthContext";

const STATUS_FA = { pending: "در انتظار تأیید", approved: "تأیید شده", rejected: "رد شده", expired: "منقضی" };
const KIND_FA = { part: "قطعه", labor: "اجرت", service: "خدمت" };

const faN = (v) => Number(v || 0).toLocaleString("fa-IR");
const faM = (v) => `${faN(v)} تومان`;

// برآورد و اجرت (تب سوم تعمیرگاه): قیمت قبل از تعمیر مشخص است.
// مالک: ساخت برآورد + اقلام (قطعه/اجرت/خدمت). شاگرد: فقط وضعیت (بدون قیمت).
export default function EstimatesTab() {
  const { userType } = useAuth();
  const isOwner = userType === "owner";
  const [rows, setRows] = useState([]);
  const [selected, setSelected] = useState(null); // estimate detail {lines}
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);

  const load = async () => {
    try {
      setLoading(true);
      setError("");
      const r = await api.get("/panel/estimates/", { params: { page_size: 100 } });
      const d = r.data;
      setRows(Array.isArray(d) ? d : d.results || []);
    } catch {
      setError("دریافت برآوردها ممکن نشد.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const openEstimate = async (e) => {
    if (busy) return;
    setBusy("open");
    setMsg("");
    try {
      const [est, lines] = await Promise.all([
        api.get(`/panel/estimates/${e}/`),
        isOwner ? api.get("/panel/estimate-lines/", { params: { estimate: e, page_size: 200 } }) : Promise.resolve({ data: [] }),
      ]);
      const ld = lines.data;
      setSelected({ ...est.data, lines: Array.isArray(ld) ? ld : ld.results || [] });
    } catch {
      setMsg("دریافت برآورد ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <div className="loading">در حال دریافت...</div>;

  return (
    <div className="page">
      <h1>برآورد و اجرت</h1>
      <p className="tiny">ثبت برآورد و اجرت جدید فقط از «برگه کار خودرو» (دکمه بالای صفحه).</p>
      {error && (
        <div>
          <div className="error-banner">{error}</div>
          <button type="button" onClick={load}>تلاش مجدد</button>
        </div>
      )}
      {msg && <div className="card">{msg}</div>}
      {!isOwner && <p className="tiny">قیمت‌ها فقط برای مالک است — شما فقط وضعیت را می‌بینید.</p>}

      <div className="card">
        {rows.map((e) => (
          <div key={e.id}>
            <span>
              <strong>برآورد #{e.id}</strong> • پذیرش {e.reception} • {isOwner && e.total != null ? <strong>{faM(e.total)}</strong> : ""} • {STATUS_FA[e.status] || e.status}
            </span>
            <span>
              <button type="button" disabled={busy === "open"} onClick={() => openEstimate(e.id)}>اقلام و جزئیات</button>
            </span>
          </div>
        ))}
        {rows.length === 0 && <div className="empty">برآوردی نیست.</div>}
      </div>

      {selected && (
        <div className="card">
          <h3>برآورد #{selected.id} • {STATUS_FA[selected.status] || selected.status}</h3>
          {isOwner && (
            <>
              {(selected.lines || []).map((l) => (
                <div key={l.id}>
                  {KIND_FA[l.kind] || l.kind} • {l.title} × {faN(l.qty)} — {faM(l.unit_price)}
                </div>
              ))}
              <div>جمع: <strong>{faM(selected.total)}</strong> {selected.discount ? `(تخفیف ${faM(selected.discount)})` : ""}</div>
              {selected.approval && <p>نظر مشتری: {selected.approval.decision}</p>}
            </>
          )}
          <button type="button" onClick={() => setSelected(null)}>بستن</button>
        </div>
      )}
    </div>
  );
}
