import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api from "../../services/api";
import { faDate, faMoney, faNum } from "../../utils/format";

export default function TradeListDetail({ listId = null }) {
  const { id: routeId } = useParams();
  const id = listId ?? routeId;
  const [list, setList] = useState(null);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [q, setQ] = useState("");
  const [form, setForm] = useState({ title: "", price: "" });

  const load = async () => {
    try {
      const r = await api.get(`/inventory/trade-lists/${id}/`);
      setList(r.data);
      setError("");
    } catch {
      setError("دریافت فهرست ممکن نشد.");
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const items = useMemo(() => {
    const all = list?.items || [];
    const term = q.trim().toLowerCase();
    if (!term) return all;
    return all.filter((it) => (it.title || "").toLowerCase().includes(term));
  }, [list, q]);

  const add = async (e) => {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setMsg("");
    try {
      await api.post("/inventory/trade-items/", {
        price_list: Number(id),
        origin: list.origin,
        title: form.title.trim(),
        price: Number(form.price),
      });
      setMsg("تعمیر و قیمت ثبت شد ✓");
      setForm({ title: "", price: "" });
      load();
    } catch (err) {
      setMsg(err.response?.data?.detail || "ثبت ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  const remove = async (item) => {
    if (busy) return;
    if (!window.confirm(`«${item.title}» از لیست این خودرو حذف شود؟`)) return;
    setBusy(true);
    setMsg("");
    try {
      await api.delete(`/inventory/trade-items/${item.id}/`);
      setMsg("تعمیر حذف شد.");
      load();
    } catch {
      setMsg("حذف ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  if (error && !list) {
    return (
      <div className="page">
        <div className="error-banner">{error}</div>
        <Link className="btn btn-ghost" to="/trade-lists">بازگشت به خودروها</Link>
      </div>
    );
  }
  if (!list) return <div className="loading">در حال دریافت...</div>;

  const count = list.item_count ?? list.items?.length ?? 0;

  return (
    <div className="page">
      <div className="row-actions" style={{ marginBottom: 8 }}>
        <Link className="btn btn-ghost" to="/trade-lists">همه خودروها</Link>
      </div>
      <h1>{list.name}</h1>
      <p className="tiny" style={{ marginTop: 0 }}>
        {list.origin_label} • نسخه {faNum(list.version)} • {faNum(count)} تعمیر • از {faDate(list.effective_from)}
      </p>
      {msg && <div className="card">{msg}</div>}

      <div className="toolbar">
        <input
          type="search"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="جست‌وجوی تعمیر..."
          aria-label="جست‌وجوی تعمیر"
        />
      </div>

      <div className="card">
        {items.map((it) => (
          <div
            key={it.id}
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              gap: 12,
              padding: "8px 0",
              borderBottom: "1px solid var(--card-border, #e2e8f0)",
            }}
          >
            <strong>{it.title}</strong>
            <span style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <strong style={{ whiteSpace: "nowrap" }}>{faMoney(it.price)}</strong>
              <button
                type="button"
                className="btn btn-ghost"
                style={{ padding: "4px 10px", minHeight: 0 }}
                disabled={busy}
                onClick={() => remove(it)}
              >
                حذف
              </button>
            </span>
          </div>
        ))}
        {items.length === 0 && <div className="empty">تعمیری با این عنوان ثبت نشده است.</div>}
      </div>

      <h2>افزودن تعمیر و قیمت</h2>
      <form className="card" onSubmit={add}>
        <p className="tiny" style={{ marginTop: 0 }}>
          قیمت برای خودرو <strong>{list.name}</strong> ثبت می‌شود.
        </p>
        <label>
          نام تعمیر / کار
          <input
            required
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            placeholder="مثلاً تعویض روغن"
          />
        </label>
        <label>
          مبلغ (تومان)
          <input
            type="number"
            min="0"
            required
            value={form.price}
            onChange={(e) => setForm({ ...form, price: e.target.value })}
          />
        </label>
        <button type="submit" disabled={busy}>
          {busy ? "..." : "افزودن"}
        </button>
      </form>
    </div>
  );
}
