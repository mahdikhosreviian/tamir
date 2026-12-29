import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import api from "../services/api";
import { faDateTime } from "../utils/format";

const QUICK_PROMPTS = [
  "قیمت سرویس دوره‌ای چقدر است؟",
  "چطور نوبت رزرو کنم؟",
  "آدرس و شماره تماس تعمیرگاه",
  "وضعیت خودروی من چطور است؟",
  "ماشین صبح‌ها صدای تق‌تق می‌دهد",
  "چراغ چک روشن شده",
];

const itemsOf = (d) => (Array.isArray(d) ? d : d?.results || []);

export default function CustomerChat() {
  const [vehicles, setVehicles] = useState([]);
  const [vehicleId, setVehicleId] = useState("");
  const [convId, setConvId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const endRef = useRef(null);

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const [v, c] = await Promise.all([
          api.get("/vehicles/"),
          api.get("/ai/", { params: { page_size: 10 } }),
        ]);
        if (!alive) return;
        setVehicles(itemsOf(v.data));
        const conv = itemsOf(c.data)[0];
        if (conv) {
          setConvId(conv.id);
          setMessages(conv.messages || []);
          if (conv.vehicle) setVehicleId(String(conv.vehicle));
        }
      } catch {
        if (alive) setError("دریافت گفت‌وگو ممکن نشد. می‌توانید گفت‌وگوی جدید شروع کنید.");
      } finally {
        if (alive) setLoading(false);
      }
    })();
    return () => {
      alive = false;
    };
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, busy]);

  const ask = async (e, preset) => {
    e?.preventDefault();
    const body = (preset ?? text).trim();
    if (busy || !body) return;
    setBusy(true);
    setError("");
    setText("");
    setMessages((m) => [...m, { role: "user", text: body, pending: true }]);
    try {
      let id = convId;
      if (!id) {
        const conv = await api.post(
          "/ai/",
          vehicleId ? { vehicle: Number(vehicleId) } : {}
        );
        id = conv.data.id;
        setConvId(id);
      }
      const res = await api.post(`/ai/${id}/ask/`, { text: body });
      setMessages((m) => [
        ...m.filter((x) => !x.pending),
        { role: "user", text: body },
        res.data,
      ]);
    } catch (err) {
      setMessages((m) => m.filter((x) => !x.pending));
      setError(err.response?.data?.detail || "ارسال سؤال ممکن نشد. دوباره تلاش کنید.");
      setText(body);
    } finally {
      setBusy(false);
    }
  };

  const reset = () => {
    setConvId(null);
    setMessages([]);
    setError("");
    setText("");
  };

  return (
    <div className="page">
      <div className="row-actions" style={{ justifyContent: "space-between", alignItems: "center" }}>
        <h1 style={{ margin: 0 }}>دستیار هوشمند MobinMotor</h1>
        <Link className="btn btn-ghost" to="/my">بازگشت به صفحه اصلی</Link>
      </div>
      <p className="tiny">
        هر سؤالی درباره خودرو، قیمت، نوبت، آدرس و خدمات بپرسید. پاسخ‌ها راهنمایی اولیه‌اند و
        جایگزین بررسی تخصصی نیستند.
      </p>

      {error && <div className="error-banner">{error}</div>}

      <div className="card">
        {vehicles.length > 0 && (
          <label>
            خودرو (اختیاری)
            <select value={vehicleId} onChange={(e) => setVehicleId(e.target.value)}>
              <option value="">بدون خودرو</option>
              {vehicles.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.brand} {v.model} {v.plate ? `• ${v.plate}` : ""}
                </option>
              ))}
            </select>
          </label>
        )}

        {loading ? (
          <div className="loading">در حال دریافت گفت‌وگو...</div>
        ) : (
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              gap: 10,
              minHeight: 220,
              maxHeight: "55vh",
              overflowY: "auto",
              padding: "8px 2px",
            }}
            aria-live="polite"
          >
            {messages.length === 0 && (
              <div className="empty">
                سلام! من دستیار MobinMotor هستم. سؤال خود را بنویسید یا یکی از گزینه‌های زیر را انتخاب کنید.
              </div>
            )}
            {messages.map((m, i) => {
              const mine = m.role === "user";
              return (
                <div
                  key={m.id || `m-${i}`}
                  style={{
                    alignSelf: mine ? "flex-start" : "flex-end",
                    maxWidth: "85%",
                    background: mine ? "#e2e8f0" : "#0f766e",
                    color: mine ? "#0f172a" : "#fff",
                    borderRadius: 14,
                    padding: "10px 12px",
                    whiteSpace: "pre-wrap",
                    lineHeight: 1.9,
                  }}
                >
                  <div>{m.text}</div>
                  <div
                    className="tiny"
                    style={{
                      margin: 0,
                      marginTop: 4,
                      color: mine ? "#475569" : "rgba(255,255,255,.8)",
                      fontSize: 11,
                    }}
                  >
                    {mine ? "شما" : "دستیار"}
                    {m.created_at ? ` • ${faDateTime(m.created_at)}` : ""}
                    {m.safety ? " • ⚠️ مورد ایمنی" : ""}
                  </div>
                </div>
              );
            })}
            {busy && <div className="tiny">دستیار در حال پاسخ دادن است...</div>}
            <div ref={endRef} />
          </div>
        )}

        <div className="row-actions" style={{ marginTop: 12 }}>
          {QUICK_PROMPTS.map((q) => (
            <button
              key={q}
              type="button"
              className="btn-ghost"
              disabled={busy}
              onClick={(e) => ask(e, q)}
            >
              {q}
            </button>
          ))}
        </div>

        <form onSubmit={ask} style={{ marginTop: 12 }}>
          <label>
            سؤال شما
            <input
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="مثلاً: هزینه تعویض لنت ترمز چقدر است؟"
              required
            />
          </label>
          <div className="row-actions">
            <button type="submit" disabled={busy}>{busy ? "..." : "ارسال"}</button>
            <button type="button" className="btn-ghost" onClick={reset} disabled={busy}>
              گفت‌وگوی جدید
            </button>
          </div>
        </form>
      </div>

      <p className="tiny">
        برای بازگشت به سایت <Link to="/">صفحه اصلی MobinMotor</Link> را بزنید.
      </p>
    </div>
  );
}
