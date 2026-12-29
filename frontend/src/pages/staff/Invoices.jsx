import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../../services/api";
import CrudPage from "../../components/data/CrudPage";
import { relCustomer, relReception, relVehicle } from "../../components/data/relOptions";

const faN = (v) => Number(v || 0).toLocaleString("fa-IR");
const faM = (v) => `${faN(v)} تومان`;

const STATUS = [
  ["draft", "پیش‌نویس"],
  ["issued", "صادر شده"],
  ["partially_paid", "جزئی پرداخت"],
  ["paid", "پرداخت شده"],
  ["overdue", "سررسید گذشته"],
  ["cancelled", "لغو شده"],
];

export default function InvoicesPage() {
  return (
    <CrudPage
      title="فاکتورها"
      endpoint="/finance/invoices/"
      detailPath={(id) => `/invoices/${id}`}
      filters={[{ name: "status", label: "وضعیت", options: STATUS }]}
      columns={[
        { key: "number", label: "شماره" },
        { key: "total", label: "مبلغ" },
        { key: "balance", label: "مانده" },
        { key: "status", label: "وضعیت" },
      ]}
      formFields={[
        relCustomer(),
        relVehicle(),
        relReception(),
        { name: "discount", label: "تخفیف", type: "number" },
        { name: "notes", label: "یادداشت" },
      ]}
    />
  );
}

export function DebtsPage() {
  const [rows, setRows] = useState([]);
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    try {
      setLoading(true);
      setError("");
      const res = await api.get("/finance/invoices/", { params: { page_size: 200 } });
      const d = res.data;
      const list = Array.isArray(d) ? d : d.results || [];
      setRows(list.filter((i) => (i.balance || 0) > 0 && i.status !== "cancelled"));
    } catch {
      setError("دریافت بدهی‌ها ممکن نشد.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const filtered = rows.filter(
    (i) => !q.trim() || String(i.number || i.id || "").includes(q.trim())
  );
  const total = filtered.reduce((s, i) => s + (i.balance || 0), 0);

  if (loading) return <div className="loading">در حال دریافت...</div>;

  return (
    <div className="page">
      <h1>بدهی مشتریان</h1>
      {error && (
        <div>
          <div className="error-banner">{error}</div>
          <button type="button" onClick={load}>تلاش مجدد</button>
        </div>
      )}
      <div className="toolbar">
        <form className="search-form" onSubmit={(e) => e.preventDefault()}>
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="جست‌وجو شماره فاکتور..." aria-label="جست‌وجو بدهی" />
        </form>
      </div>
      <div className="card">
        مجموع مانده باز: <strong>{faM(total)}</strong> ({faN(filtered.length)} فاکتور)
      </div>
      <div className="card">
        {filtered.map((i) => (
          <div key={i.id}>
            <Link to={`/invoices/${i.id}`}>
              <strong>{i.number || `#${i.id}`}</strong>
            </Link>{" "}
            • مانده: <strong>{faM(i.balance)}</strong> • {i.status}
          </div>
        ))}
        {filtered.length === 0 && <div className="empty">بدهی بازی نیست. 🎉</div>}
      </div>
      <p className="tiny">فهرست از ۲۰۰ فاکتور اخیر ساخته می‌شود — برای بدهی قدیمی‌تر از فهرست فاکتورها جست‌وجو کنید.</p>
    </div>
  );
}
