import { useEffect, useState } from "react";
import api from "../../services/api";

const faN = (v) => Number(v || 0).toLocaleString("fa-IR");
const faM = (v) => `${faN(v)} تومان`;

export default function ReportsPage() {
  const [fin, setFin] = useState(null);
  const [rep, setRep] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try {
      setLoading(true);
      setError("");
      const [f, r] = await Promise.all([
        api.get("/finance/summary/"),
        api.get("/reports/overview/"),
      ]);
      setFin(f.data);
      setRep(r.data);
    } catch {
      setError("دریافت گزارش‌ها ممکن نشد.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <div className="loading">در حال دریافت...</div>;

  return (
    <div className="page">
      <h1>گزارش‌ها</h1>
      {error && (
        <div>
          <div className="error-banner">{error}</div>
          <button type="button" onClick={load}>تلاش مجدد</button>
        </div>
      )}

      <h2>مالی امروز/ماه</h2>
      <div className="kpi-grid">
        <div className="stat-card"><span>دریافتی امروز</span><strong>{faM(fin?.received_today)}</strong></div>
        <div className="stat-card"><span>دریافتی ماه</span><strong>{faM(fin?.received_month)}</strong></div>
        <div className="stat-card"><span>هزینه امروز</span><strong>{faM(fin?.expense_today)}</strong></div>
        <div className="stat-card"><span>سود امروز</span><strong>{faM(fin?.profit_today)}</strong></div>
        <div className="stat-card"><span>بدهی باز</span><strong>{faM(fin?.open_debt)}</strong></div>
      </div>

      {rep && (
        <>
          <h2>عملکرد ماه</h2>
          <div className="kpi-grid">
            <div className="stat-card"><span>درآمد ماه</span><strong>{faM(rep.revenue_month)}</strong></div>
            <div className="stat-card"><span>هزینه ماه</span><strong>{faM(rep.expense_month)}</strong></div>
            <div className="stat-card"><span>سود ماه</span><strong>{faM(rep.profit_month)}</strong></div>
            <div className="stat-card"><span>مشتری جدید</span><strong>{faN(rep.new_customers)}</strong></div>
            <div className="stat-card"><span>بازگشتی</span><strong>{faN(rep.returning_customers)}</strong></div>
            <div className="stat-card"><span>غیرفعال</span><strong>{faN(rep.inactive_customers)}</strong></div>
            <div className="stat-card"><span>بدهکاران</span><strong>{faN(rep.debtors)}</strong></div>
            <div className="stat-card"><span>ارزش انبار</span><strong>{faM(rep.stock_value)}</strong></div>
          </div>

          <h2>تعمیرات به تفکیک وضعیت</h2>
          <div className="card">
            {(rep.repairs_by_status || []).map((r) => (
              <div key={r.status}>{r.status} • {faN(r.n)}</div>
            ))}
          </div>

          <h2>پرفروش‌ترین قطعات</h2>
          <div className="card">
            {(rep.top_parts || []).map((p) => (
              <div key={p.title}>{p.title} × {faN(p.qty)} — {faM(p.revenue)}</div>
            ))}
            {(rep.top_parts || []).length === 0 && <div className="empty">داده‌ای نیست.</div>}
          </div>
        </>
      )}
    </div>
  );
}
