import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../../services/api";
import { useAuth } from "../../context/AuthContext";
import CrudPage from "../../components/data/CrudPage";
import { relCustomer, relVehicle } from "../../components/data/relOptions";
import { faDate } from "../../utils/format";

const STATUS = [
  ["pending", "در انتظار"],
  ["accepted", "تأیید شده"],
  ["rejected", "رد شده"],
  ["done", "انجام شد"],
];

const STATUS_FA = Object.fromEntries(STATUS);
const SERVICE_FA = {
  periodic: "سرویس دوره‌ای",
  diag: "دیاگ",
  brake: "ترمز",
  electrical: "برق",
  ac: "کولر",
  general: "تعمیر عمومی",
  other: "سایر",
};

// نوبت‌های در انتظار تأیید — دکمه تأیید/رد مستقیم همین‌جا (فقط مالک).
// بعد از تأیید/رد، اعلان خودکار برای مشتری ساخته می‌شود (بک‌اند).
function PendingApprovals({ refreshKey }) {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(null);

  const load = async () => {
    try {
      setLoading(true);
      setError("");
      const r = await api.get("/appointments/", { params: { status: "pending", page_size: 50 } });
      const d = r.data;
      setRows(Array.isArray(d) ? d : d.results || []);
    } catch {
      setError("دریافت نوبت‌های در انتظار ممکن نشد.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [refreshKey]);

  const act = async (id, action) => {
    if (busy) return;
    setBusy(id);
    setMsg("");
    try {
      await api.post(`/appointments/${id}/${action}/`);
      setMsg(action === "accept" ? "نوبت تأیید شد ✓ (اعلان به مشتری رفت)" : "نوبت رد شد (اعلان به مشتری رفت).");
      load();
    } catch (err) {
      setMsg(err.response?.data?.detail || "عملیات ممکن نشد.");
    } finally {
      setBusy(null);
    }
  };

  if (loading) return <div className="loading">در حال دریافت نوبت‌های در انتظار...</div>;
  if (error) {
    return (
      <div>
        <div className="error-banner">{error}</div>
        <button type="button" onClick={load}>تلاش مجدد</button>
      </div>
    );
  }

  return (
    <div className="card">
      <h2 style={{ marginTop: 0 }}>در انتظار تأیید ({Number(rows.length || 0).toLocaleString("fa-IR")})</h2>
      {msg && <p>{msg}</p>}
      {rows.length === 0 && <div className="empty">نوبت در انتظاری نیست. 🎉</div>}
      {rows.map((a) => (
        <div key={a.id}>
          <span>
            <strong>{faDate(a.date)} • {a.time}</strong>
            {" • "}{a.customer_name || `#${a.customer}`} • {SERVICE_FA[a.service] || a.service}
          </span>
          <span>
            <button type="button" disabled={busy === a.id} onClick={() => act(a.id, "accept")}>
              {busy === a.id ? "..." : "تأیید"}
            </button>
            <button type="button" disabled={busy === a.id} onClick={() => act(a.id, "reject")}>
              رد
            </button>
            <Link to={`/appointments/${a.id}`}>جزئیات</Link>
          </span>
        </div>
      ))}
    </div>
  );
}

export default function AppointmentsPage() {
  const { userType } = useAuth();
  const isOwner = userType === "owner";

  return (
    <div>
      {isOwner && <div className="page"><PendingApprovals refreshKey={0} /></div>}
      <CrudPage
          title="نوبت‌ها"
          endpoint="/appointments/"
          detailPath={(id) => `/appointments/${id}`}
          filters={[{ name: "status", label: "وضعیت", options: STATUS }]}
          columns={[
            { key: "date", label: "تاریخ", render: (r) => faDate(r.date) },
            { key: "time", label: "ساعت" },
            { key: "customer_name", label: "مشتری" },
            { key: "service", label: "خدمت", render: (r) => SERVICE_FA[r.service] || r.service },
            { key: "status", label: "وضعیت", render: (r) => STATUS_FA[r.status] || r.status },
          ]}
          formFields={[
            relCustomer(),
            relVehicle(),
            {
              name: "service", label: "خدمت", type: "select", required: true,
              options: [["periodic", "سرویس دوره‌ای"], ["diag", "دیاگ"], ["brake", "ترمز"], ["electrical", "برق"], ["ac", "کولر"], ["general", "تعمیر عمومی"], ["other", "سایر"]],
            },
            { name: "date", label: "تاریخ", type: "date", required: true },
            { name: "time", label: "ساعت", type: "time", required: true },
            { name: "note", label: "یادداشت" },
          ]}
        />
    </div>
  );
}
