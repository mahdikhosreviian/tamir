import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import api from "../../services/api";
import { useAuth } from "../../context/AuthContext";

const STATUS_FA = { pending: "در انتظار", accepted: "تایید شده", rejected: "رد شده", done: "انجام شد" };
const SERVICE_FA = {
  periodic: "سرویس دوره‌ای", diag: "دیاگ", brake: "ترمز",
  electrical: "برق", ac: "کولر", general: "تعمیر عمومی", other: "سایر",
};

export default function AppointmentDetail() {
  const { id } = useParams();
  const { userType } = useAuth();
  const [appt, setAppt] = useState(null);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const isOwner = userType === "owner";

  const load = async () => {
    try {
      const r = await api.get(`/appointments/${id}/`);
      setAppt(r.data);
      setError("");
    } catch {
      setError("دریافت نوبت ممکن نشد.");
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const act = async (action) => {
    if (busy) return;
    setBusy(true);
    setMsg("");
    try {
      await api.post(`/appointments/${id}/${action}/`);
      setMsg(action === "accept" ? "نوبت تأیید شد ✓ (اعلان به مشتری رفت)" : "نوبت رد شد (اعلان به مشتری رفت).");
      load();
    } catch (err) {
      setMsg(err.response?.data?.detail || "عملیات ممکن نشد (فقط مالک).");
    } finally {
      setBusy(false);
    }
  };

  const markDone = async () => {
    if (busy) return;
    setBusy(true);
    setMsg("");
    try {
      await api.patch(`/appointments/${id}/`, { status: "done" });
      setMsg("انجام شد ✓");
      load();
    } catch (err) {
      setMsg(err.response?.data?.detail || "ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  if (error && !appt) return <div className="page"><div className="error-banner">{error}</div></div>;
  if (!appt) return <div className="loading">در حال دریافت...</div>;

  const faDate = (iso) => {
    if (!iso) return "-";
    const d = new Date(`${iso}T00:00:00`);
    return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("fa-IR");
  };

  return (
    <div className="page">
      <h1>
        نوبت {faDate(appt.date)} • {appt.time}
      </h1>
      {msg && <div className="card">{msg}</div>}
      <div className="card">
        <div>مشتری: {appt.customer_name || `#${appt.customer}`} {appt.customer_mobile && <span className="ltr" dir="ltr">• {appt.customer_mobile}</span>}</div>
        <div>خدمت: {SERVICE_FA[appt.service] || appt.service}</div>
        <div>وضعیت: {STATUS_FA[appt.status] || appt.status}</div>
        {appt.note && <div>یادداشت: {appt.note}</div>}
      </div>
      {isOwner && appt.status === "pending" && (
        <div className="card">
          <button type="button" disabled={busy} onClick={() => act("accept")}>تأیید</button>
          <button type="button" disabled={busy} onClick={() => act("reject")}>رد</button>
          <p className="tiny">بعد از تأیید/رد، اعلان خودکار برای مشتری می‌رود.</p>
        </div>
      )}
      {isOwner && appt.status === "accepted" && (
        <div className="card">
          <button type="button" disabled={busy} onClick={markDone}>انجام شد</button>
        </div>
      )}
    </div>
  );
}
