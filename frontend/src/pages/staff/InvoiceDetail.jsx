import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import api from "../../services/api";
import ConfirmDialog from "../../components/data/ConfirmDialog";

const faN = (v) => Number(v || 0).toLocaleString("fa-IR");
const faM = (v) => `${faN(v)} تومان`;
const faDate = (v) => (v ? new Date(v).toLocaleDateString("fa-IR") : "—");
const STATUS_FA = {
  draft: "پیش‌نویس",
  issued: "صادر شده",
  partially_paid: "جزئی پرداخت",
  paid: "پرداخت شده",
  overdue: "سررسید گذشته",
  cancelled: "لغو شده",
};
const METHOD_FA = { cash: "نقد", card: "کارت", transfer: "انتقال بانکی", online: "آنلاین", other: "سایر" };

export default function InvoiceDetail() {
  const { id } = useParams();
  const [inv, setInv] = useState(null);
  const [payments, setPayments] = useState([]);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [confirmCancel, setConfirmCancel] = useState(false);
  const [item, setItem] = useState({ kind: "service", title: "", qty: 1, unit_price: "" });
  const [pay, setPay] = useState({ amount: "", method: "card", key: "" });
  const [cust, setCust] = useState(null);
  const [veh, setVeh] = useState(null);

  const load = async () => {
    try {
      const [r, p] = await Promise.all([
        api.get(`/finance/invoices/${id}/`),
        api.get("/finance/payments/", { params: { page_size: 100 } }),
      ]);
      setInv(r.data);
      const pd = p.data;
      const list = Array.isArray(pd) ? pd : pd.results || [];
      setPayments(list.filter((x) => x.invoice === Number(id)));
      setError("");
      await Promise.all([
        r.data.customer
          ? api.get(`/customers/${r.data.customer}/`).then((x) => setCust(x.data)).catch(() => setCust(null))
          : Promise.resolve(),
        r.data.vehicle
          ? api.get(`/vehicles/${r.data.vehicle}/`).then((x) => setVeh(x.data)).catch(() => setVeh(null))
          : Promise.resolve(),
      ]);
    } catch {
      setError("دریافت فاکتور ممکن نشد.");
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
      await api.post("/finance/items/", {
        invoice: Number(id), kind: item.kind, title: item.title,
        qty: Number(item.qty), unit_price: Number(item.unit_price),
      });
      setMsg("قلم اضافه شد ✓");
      setItem({ kind: "service", title: "", qty: 1, unit_price: "" });
      load();
    } catch (err) {
      setMsg(err.response?.data?.detail || "افزودن ممکن نشد (فاکتور نهایی؟).");
    } finally {
      setBusy(false);
    }
  };

  const addPayment = async (e) => {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setMsg("");
    try {
      const body = { invoice: Number(id), amount: Number(pay.amount), method: pay.method };
      if (pay.key.trim()) body.key = pay.key.trim();
      await api.post("/finance/payments/", body);
      setMsg("پرداخت ثبت شد ✓");
      setPay({ amount: "", method: "card", key: "" });
      load();
    } catch (err) {
      const d = err.response?.data?.detail;
      setMsg(typeof d === "string" ? d : "پرداخت ممکن نشد (بیش از مانده؟).");
    } finally {
      setBusy(false);
    }
  };

  const finalize = async () => {
    if (busy) return;
    setBusy(true);
    setMsg("");
    try {
      await api.post(`/finance/invoices/${id}/finalize/`);
      setMsg("نهایی شد ✓");
      load();
    } catch (err) {
      setMsg(err.response?.data?.detail || "ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  const cancel = async () => {
    if (busy) return;
    setBusy(true);
    setMsg("");
    try {
      await api.post(`/finance/invoices/${id}/cancel/`);
      setMsg("لغو شد.");
      load();
    } catch (err) {
      setMsg(err.response?.data?.detail || "ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  if (error && !inv) return <div className="page"><div className="error-banner">{error}</div></div>;
  if (!inv) return <div className="loading">در حال دریافت...</div>;

  const isDraft = inv.status === "draft";

  return (
    <div className="page">
      <div className="case-header no-print">
        <h1>
          {inv.number || `#${inv.id}`} <span className="tiny">{STATUS_FA[inv.status] || inv.status}</span>
        </h1>
        <div className="invoice-actions">
          <button type="button" className="btn-primary" onClick={() => window.print()}>
            چاپ / ذخیره PDF
          </button>
        </div>
      </div>
      <div className="no-print">
      {msg && <div className="card">{msg}</div>}
      <div className="card">
        <div>جمع: <strong>{faM(inv.subtotal)}</strong> • تخفیف: {faM(inv.discount)} • نهایی: <strong>{faM(inv.total)}</strong></div>
        <div>پرداخت‌شده: {faM(inv.paid_amount)} • مانده: <strong>{faM(inv.balance)}</strong></div>
      </div>

      <h2>اقلام</h2>
      <div className="card">
        {(inv.items || []).map((l) => (
          <div key={l.id}>
            {l.title} × {faN(l.qty)} — {faM(l.unit_price)}
          </div>
        ))}
        {isDraft && (
          <form onSubmit={addItem}>
            <label>
              نوع
              <select value={item.kind} onChange={(e) => setItem({ ...item, kind: e.target.value })}>
                <option value="service">خدمت</option>
                <option value="part">قطعه</option>
                <option value="labor">اجرت</option>
              </select>
            </label>
            <label>
              عنوان
              <input required value={item.title} onChange={(e) => setItem({ ...item, title: e.target.value })} />
            </label>
            <label>
              تعداد
              <input type="number" min="1" required value={item.qty} onChange={(e) => setItem({ ...item, qty: e.target.value })} />
            </label>
            <label>
              مبلغ واحد
              <input type="number" min="0" required value={item.unit_price} onChange={(e) => setItem({ ...item, unit_price: e.target.value })} />
            </label>
            <button type="submit" disabled={busy}>افزودن قلم</button>
          </form>
        )}
      </div>

      <h2>پرداخت‌ها</h2>
      <div className="card">
        {payments.map((p) => (
          <div key={p.id}>
            {faM(p.amount)} • {p.method} • {faDate(p.created_at)}
          </div>
        ))}
        {payments.length === 0 && <div className="empty">پرداختی نیست.</div>}
        {inv.status !== "cancelled" && (
          <form onSubmit={addPayment}>
            <label>
              مبلغ
              <input type="number" min="1" required value={pay.amount} onChange={(e) => setPay({ ...pay, amount: e.target.value })} />
            </label>
            <label>
              روش
              <select value={pay.method} onChange={(e) => setPay({ ...pay, method: e.target.value })}>
                <option value="card">کارت</option>
                <option value="cash">نقد</option>
                <option value="transfer">انتقال</option>
                <option value="online">آنلاین</option>
              </select>
            </label>
            <label>
              کلید یکتایی (اختیاری)
              <input value={pay.key} onChange={(e) => setPay({ ...pay, key: e.target.value })} placeholder="برای جلوگیری از تکرار" />
            </label>
            <button type="submit" disabled={busy}>ثبت پرداخت</button>
          </form>
        )}
      </div>

      {isDraft && (
        <div className="card">
          <button type="button" className="btn-success" disabled={busy} onClick={finalize}>نهایی کردن</button>
        </div>
      )}
      {inv.status !== "cancelled" && (
        <div className="card">
          <button type="button" className="btn-danger" disabled={busy} onClick={() => setConfirmCancel(true)}>لغو فاکتور</button>
        </div>
      )}
      </div>

      <section className="print-area invoice-sheet" dir="rtl" aria-label="فاکتور قابل چاپ">
        <header className="inv-head">
          <div className="inv-brand">
            <strong>MobinMotor</strong>
            <span>تعمیرگاه خودرو</span>
          </div>
          <div className="inv-meta">
            <h2>صورتحساب</h2>
            <div>شماره: <b>{inv.number || `#${inv.id}`}</b></div>
            <div>تاریخ: {faDate(inv.created_at)}</div>
            <div>وضعیت: {STATUS_FA[inv.status] || inv.status}</div>
          </div>
        </header>

        <div className="inv-parties">
          <div>
            <span className="inv-label">مشتری</span>
            <strong>{cust?.name || `#${inv.customer}`}</strong>
            {cust?.mobile && <div>{cust.mobile}</div>}
          </div>
          <div>
            <span className="inv-label">خودرو</span>
            <strong>{`${veh?.brand || ""} ${veh?.model || ""}`.trim() || "—"}</strong>
            {veh?.plate && <div>پلاک: {veh.plate}</div>}
          </div>
        </div>

        <table className="inv-table">
          <thead>
            <tr><th>#</th><th>شرح</th><th>تعداد</th><th>مبلغ واحد</th><th>جمع</th></tr>
          </thead>
          <tbody>
            {(inv.items || []).map((l, i) => (
              <tr key={l.id}>
                <td>{faN(i + 1)}</td>
                <td>{l.title}</td>
                <td>{faN(l.qty)}</td>
                <td>{faM(l.unit_price)}</td>
                <td>{faM(l.qty * l.unit_price)}</td>
              </tr>
            ))}
            {(inv.items || []).length === 0 && (
              <tr><td colSpan={5}>قلمی ثبت نشده است.</td></tr>
            )}
          </tbody>
        </table>

        <div className="inv-totals">
          <div><span>جمع اقلام</span><b>{faM(inv.subtotal)}</b></div>
          <div><span>تخفیف</span><b>{faM(inv.discount)}</b></div>
          <div><span>مبلغ نهایی</span><b>{faM(inv.total)}</b></div>
          <div><span>پرداخت‌شده</span><b>{faM(inv.paid_amount)}</b></div>
          <div className="inv-due"><span>مانده</span><b>{faM(inv.balance)}</b></div>
        </div>

        {payments.length > 0 && (
          <div className="inv-payments">
            <h3>پرداخت‌ها</h3>
            {payments.map((p) => (
              <div key={p.id}>
                {faDate(p.created_at)} • {METHOD_FA[p.method] || p.method} • {faM(p.amount)}
              </div>
            ))}
          </div>
        )}

        {inv.notes && (
          <div className="inv-notes">
            <h3>توضیحات</h3>
            <p>{inv.notes}</p>
          </div>
        )}

        <footer className="inv-foot">
          <span>MobinMotor — صورتحساب سیستمی</span>
          <span>{faDate(inv.created_at)}</span>
        </footer>
      </section>

      <ConfirmDialog
        open={confirmCancel}
        title="لغو فاکتور"
        body="فاکتور لغو شود؟ با پرداخت ثبت‌شده، لغو ممنوع است و این عمل قابل بازگشت نیست."
        confirmLabel="لغو فاکتور"
        danger
        busy={busy}
        onConfirm={async () => { setConfirmCancel(false); await cancel(); }}
        onCancel={() => setConfirmCancel(false)}
      />
    </div>
  );
}
