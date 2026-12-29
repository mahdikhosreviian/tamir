import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import api from "../../services/api";
import ModelSelect from "../../components/data/ModelSelect";

export default function PurchaseDetail() {
  const { id } = useParams();
  const [order, setOrder] = useState(null);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [item, setItem] = useState({ part: "", qty: "", purchase_price: "" });
  const [recv, setRecv] = useState({});
  const [status, setStatus] = useState("");

  const load = async () => {
    try {
      const r = await api.get(`/inventory/orders/${id}/`);
      setOrder(r.data);
      setStatus(r.data.status);
      setError("");
    } catch {
      setError("دریافت سفارش ممکن نشد.");
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const addItem = async (e) => {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setMsg("");
    try {
      await api.post("/inventory/order-items/", {
        order: Number(id),
        part: Number(item.part),
        qty: Number(item.qty),
        purchase_price: Number(item.purchase_price),
      });
      setMsg("قلم اضافه شد ✓");
      setItem({ part: "", qty: "", purchase_price: "" });
      load();
    } catch (err) {
      setMsg(err.response?.data?.detail || "افزودن ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  const receive = async (itemId) => {
    const qty = Number(recv[itemId] || 0);
    if (busy || qty <= 0) return;
    setBusy(true);
    setMsg("");
    try {
      await api.post(`/inventory/orders/${id}/receive/`, {
        lines: [{ item_id: itemId, qty }],
      });
      setMsg("تحویل ثبت شد ✓");
      load();
    } catch (err) {
      const d = err.response?.data?.detail;
      setMsg(typeof d === "string" ? d : "تحویل ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  const saveStatus = async () => {
    if (busy || !status) return;
    setBusy(true);
    setMsg("");
    try {
      await api.patch(`/inventory/orders/${id}/`, { status });
      setMsg("وضعیت ثبت شد ✓");
      load();
    } catch (err) {
      setMsg(err.response?.data?.detail || "ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  if (error && !order) return <div className="page"><div className="error-banner">{error}</div></div>;
  if (!order) return <div className="loading">در حال دریافت...</div>;

  return (
    <div className="page">
      <h1>سفارش #{order.id}</h1>
      {msg && <div className="card">{msg}</div>}
      <div className="card">
        <div>وضعیت: {order.status}</div>
        <label>
          تغییر وضعیت
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="draft">پیش‌نویس</option>
            <option value="ordered">سفارش شد</option>
            <option value="cancelled">لغو شده</option>
          </select>
        </label>
        <button type="button" disabled={busy} onClick={saveStatus}>ثبت وضعیت</button>
      </div>

      <h2>اقلام</h2>
      <div className="card">
        {(order.items || []).map((it) => (
          <div key={it.id}>
            قطعه #{it.part} • سفارش: {it.qty} • تحویل‌شده: {it.received_qty} • خرید: {it.purchase_price}
            {it.received_qty < it.qty && (
              <span>
                <input
                  type="number" min="1" max={it.qty - it.received_qty} placeholder="تعداد تحویل"
                  value={recv[it.id] || ""}
                  onChange={(e) => setRecv({ ...recv, [it.id]: e.target.value })}
                  style={{ width: 110 }}
                />
                <button type="button" disabled={busy} onClick={() => receive(it.id)}>تحویل</button>
              </span>
            )}
          </div>
        ))}
        {(order.items || []).length === 0 && <div className="empty">قلمی نیست.</div>}
      </div>

      <h2>افزودن قلم</h2>
      <form className="card" onSubmit={addItem}>
        <label>
          قطعه (جست‌وجو نام)
          <ModelSelect
            value={item.part}
            onChange={(v) => setItem({ ...item, part: v })}
            endpoint="/inventory/parts/"
            labelOf={(o) => `${o.name} • موجودی ${Number(o.stock ?? 0).toLocaleString("fa-IR")}`}
            placeholder="جست‌وجو نام قطعه..."
            required
            ariaLabel="قطعه"
            serverSearch
          />
        </label>
        <label>
          تعداد
          <input type="number" min="1" required value={item.qty} onChange={(e) => setItem({ ...item, qty: e.target.value })} />
        </label>
        <label>
          قیمت خرید
          <input type="number" min="0" required value={item.purchase_price} onChange={(e) => setItem({ ...item, purchase_price: e.target.value })} />
        </label>
        <button type="submit" disabled={busy}>افزودن</button>
      </form>
    </div>
  );
}
