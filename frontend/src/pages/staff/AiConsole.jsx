import { useEffect, useState } from "react";
import api from "../../services/api";

export default function AiConsole() {
  const [convs, setConvs] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState(null);
  const [msgs, setMsgs] = useState([]);
  const [text, setText] = useState("");
  const [disclaimer, setDisclaimer] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = async (p = 1) => {
    try {
      setLoading(true);
      setMsg("");
      const r = await api.get("/ai/", { params: { page: p, page_size: 20 } });
      const d = r.data;
      setConvs(Array.isArray(d) ? d : d.results || []);
      setCount(Array.isArray(d) ? d.length : (d.count ?? 0));
      setPage(p);
    } catch {
      setMsg("دریافت مکالمات ممکن نشد.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(1);
    api.get("/ai/disclaimer/").then((r) => setDisclaimer(r.data.disclaimer || "")).catch(() => {});
  }, []);

  const open = async (c) => {
    setSelected(c);
    try {
      const r = await api.get(`/ai/${c.id}/`);
      setMsgs(r.data.messages || []);
    } catch {
      setMsg("دریافت پیام‌ها ممکن نشد.");
    }
  };

  const ask = async (e) => {
    e.preventDefault();
    if (busy || !text.trim() || !selected) return;
    setBusy(true);
    try {
      const r = await api.post(`/ai/${selected.id}/ask/`, { text: text.trim() });
      setMsgs((m) => [...m, { role: "user", text: text.trim() }, r.data]);
      setText("");
    } catch {
      setMsg("ارسال ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page">
      <h1>دستیار هوشمند</h1>
      {disclaimer && <p className="tiny">{disclaimer}</p>}
      {msg && <div className="card">{msg}</div>}
      <h2>مکالمات مشتریان</h2>
      {loading ? (
        <div className="loading">در حال دریافت...</div>
      ) : (
      <div className="kpi-grid">
        {convs.map((c) => (
          <button key={c.id} className="stat-card" onClick={() => open(c)}>
            <strong>مکالمه #{c.id}</strong>
            <span>مشتری: {c.customer ?? "-"} • خودرو: {c.vehicle ?? "-"}</span>
          </button>
        ))}
        {convs.length === 0 && <div className="empty">مکالمه‌ای نیست.</div>}
      </div>
      )}
      <div className="pager">
        <button type="button" disabled={page <= 1 || loading} onClick={() => load(page - 1)}>قبلی</button>
        <span>صفحه {Number(page || 1).toLocaleString("fa-IR")} (مجموع {Number(count || 0).toLocaleString("fa-IR")})</span>
        <button type="button" disabled={loading || convs.length < 20} onClick={() => load(page + 1)}>بعدی</button>
        <button type="button" onClick={() => load(page)} disabled={loading}>تلاش مجدد</button>
      </div>
      {selected && (
        <div className="card">
          <h3>مکالمه #{selected.id}</h3>
          {msgs.map((m, i) => (
            <div key={i}>
              <strong>{m.role === "user" ? "مشتری" : "دستیار"}:</strong> {m.text}
              {m.safety && <span> ⚠️</span>}
            </div>
          ))}
          <form onSubmit={ask}>
            <label>
              پاسخ/ادامه به‌عنوان همکار
              <input value={text} onChange={(e) => setText(e.target.value)} required />
            </label>
            <button type="submit" disabled={busy}>ارسال</button>
          </form>
        </div>
      )}
    </div>
  );
}
