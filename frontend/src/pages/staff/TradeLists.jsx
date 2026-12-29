import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../../services/api";
import { faNum } from "../../utils/format";

const ORIGINS = [
  ["iranian", "ایرانی"],
  ["chinese", "چینی"],
  ["foreign", "خارجی"],
];

const itemsOf = (data) => (Array.isArray(data) ? data : data?.results || []);

export default function TradeListsPage() {
  const navigate = useNavigate();
  const [origin, setOrigin] = useState("iranian");
  const [q, setQ] = useState("");
  const [lists, setLists] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [form, setForm] = useState({ name: "" });
  const [busy, setBusy] = useState(false);

  const load = async () => {
    try {
      const r = await api.get("/inventory/trade-lists/", { params: { page_size: 200 } });
      setLists(itemsOf(r.data));
      setError("");
    } catch {
      setError("دریافت فهرست خودروها ممکن نشد.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const counts = useMemo(() => {
    const result = { iranian: 0, chinese: 0, foreign: 0 };
    for (const car of lists) {
      if (car.is_active !== false && result[car.origin] !== undefined) {
        result[car.origin] += 1;
      }
    }
    return result;
  }, [lists]);

  const cars = useMemo(() => {
    const term = q.trim().toLowerCase();
    return lists
      .filter((car) => car.is_active !== false && car.origin === origin)
      .filter((car) => !term || (car.name || "").toLowerCase().includes(term))
      .sort((a, b) => (a.name || "").localeCompare(b.name || "", "fa"));
  }, [lists, origin, q]);

  const addCar = async (e) => {
    e.preventDefault();
    if (busy) return;
    const name = form.name.trim();
    if (!name) return;
    setBusy(true);
    setMsg("");
    try {
      await api.post("/inventory/trade-lists/", {
        name,
        origin,
        version: 1,
        effective_from: new Date().toISOString().slice(0, 10),
        is_active: true,
      });
      setForm({ name: "" });
      setMsg(`خودرو «${name}» اضافه شد — روی کارت آن کلیک کنید و تعمیرات را وارد کنید.`);
      await load();
    } catch (err) {
      const d = err.response?.data;
      setMsg(
        d?.name?.[0] ||
          d?.detail ||
          (d ? Object.values(d).flat().join(" • ") : "افزودن خودرو ممکن نشد.")
      );
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <div className="loading">در حال دریافت...</div>;

  return (
    <div className="page">
      <h1>لیست قیمت صنفی</h1>
      <p className="tiny">
        خودرو را انتخاب کنید، سپس تعمیرات آن را با نام و قیمت ثبت کنید. مشتری در پنل خود
        اول ایرانی/چینی را انتخاب می‌کند و بعد خودرو را.
      </p>
      {error && <div className="error-banner">{error}</div>}
      {msg && <div className="card">{msg}</div>}

      <div className="toolbar">
        <div className="row-actions">
          {ORIGINS.map(([value, label]) => (
            <button
              key={value}
              type="button"
              className={origin === value ? "btn-primary" : "btn-ghost"}
              onClick={() => {
                setOrigin(value);
                setQ("");
              }}
            >
              {label} ({faNum(counts[value] || 0)})
            </button>
          ))}
        </div>
        <input
          type="search"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="جست‌وجوی خودرو..."
          aria-label="جست‌وجوی خودرو"
        />
      </div>

      <div className="kpi-grid">
        {cars.map((car) => (
          <button
            key={car.id}
            type="button"
            className="stat-card trade-car-card"
            onClick={() => navigate(`/trade-lists/${car.id}`)}
          >
            <strong>{car.name}</strong>
            <span>
              {faNum(car.item_count ?? car.items?.length ?? 0)} تعمیر ثبت شده
            </span>
            <span className="tiny">برای ثبت قیمت کلیک کنید</span>
          </button>
        ))}
      </div>
      {cars.length === 0 && <div className="empty">خودرویی در این دسته پیدا نشد.</div>}

      <h2>افزودن خودرو</h2>
      <form className="card" onSubmit={addCar}>
        <p className="tiny" style={{ marginTop: 0 }}>
          خودروی جدید در دسته{" "}
          <strong>{ORIGINS.find(([value]) => value === origin)?.[1]}</strong> ساخته می‌شود.
          برای دسته دیگر، اول تب آن دسته را بالا انتخاب کنید.
        </p>
        <label>
          نام خودرو
          <input
            required
            value={form.name}
            onChange={(e) => setForm({ name: e.target.value })}
            placeholder="مثلاً پژو ۲۰۶ تیپ ۲"
          />
        </label>
        <button type="submit" disabled={busy}>
          {busy ? "..." : "افزودن خودرو"}
        </button>
      </form>
    </div>
  );
}
