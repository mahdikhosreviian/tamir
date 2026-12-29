import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import api from "../../services/api";

const faN = (v) => Number(v || 0).toLocaleString("fa-IR");
const faM = (v) => `${faN(v)} تومان`;

export default function CampaignDetail() {
  const { id } = useParams();
  const [camp, setCamp] = useState(null);
  const [funnel, setFunnel] = useState(null);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);

  const load = async () => {
    try {
      const [c, f] = await Promise.all([
        api.get(`/engage/campaigns/${id}/`),
        api.get(`/engage/campaigns/${id}/funnel/`),
      ]);
      setCamp(c.data);
      setFunnel(f.data);
    } catch {
      setMsg("دریافت کمپین ممکن نشد.");
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const build = async () => {
    if (busy) return;
    setBusy(true);
    setMsg("");
    try {
      const r = await api.post(`/engage/campaigns/${id}/build-audience/`);
      setMsg(`${faN(r.data.added)} مخاطب اضافه شد ✓`);
      load();
    } catch (err) {
      setMsg(err.response?.data?.detail || "ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  if (!camp && !msg) return <div className="loading">در حال دریافت...</div>;
  if (!camp) return <div className="page"><div className="error-banner">{msg}</div></div>;

  return (
    <div className="page">
      <h1>{camp.title}</h1>
      {msg && <div className="card">{msg}</div>}
      <div className="card">
        {camp.offer && <div>پیشنهاد: {camp.offer}</div>}
        <div>کانال: {camp.channel} • وضعیت: {camp.status}</div>
      </div>
      <h2>مخاطبان</h2>
      <div className="card">
        <button type="button" disabled={busy} onClick={build}>
          ساخت مخاطب از بخش
        </button>
      </div>
      <h2>قیف عملکرد</h2>
      <div className="card">
        {funnel ? (
          <div>
            ارسال: {faN(funnel.sent)} • تحویل: {faN(funnel.delivered)} • تعامل:{" "}
            {faN(funnel.engaged)} • رزرو: {faN(funnel.booked)} • درآمد: {faM(funnel.revenue)}
          </div>
        ) : (
          <div className="empty">داده‌ای نیست.</div>
        )}
      </div>
    </div>
  );
}
