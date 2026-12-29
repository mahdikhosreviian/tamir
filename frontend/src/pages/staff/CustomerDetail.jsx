import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api from "../../services/api";

const faN = (v) => Number(v || 0).toLocaleString("fa-IR");

export default function CustomerDetail() {
  const { id } = useParams();
  const [customer, setCustomer] = useState(null);
  const [vehicles, setVehicles] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const [c, v] = await Promise.all([
          api.get(`/customers/${id}/`),
          api.get("/vehicles/", { params: { customer: id, page_size: 100 } }),
        ]);
        setCustomer(c.data);
        const d = v.data;
        setVehicles(Array.isArray(d) ? d : d.results || []);
      } catch {
        setError("دریافت پرونده مشتری ممکن نشد.");
      } finally {
        setLoading(false);
      }
    })();
  }, [id]);

  if (loading) return <div className="loading">در حال دریافت...</div>;
  if (error) return <div className="page"><div className="error-banner">{error}</div></div>;
  if (!customer) return <div className="page"><div className="empty">یافت نشد.</div></div>;

  return (
    <div className="page">
      <h1>
        {customer.name} <span className="tiny">{customer.code}</span>
      </h1>
      <div className="card">
        <div>موبایل: {customer.mobile}</div>
        {customer.mobile2 && <div>موبایل دوم: {customer.mobile2}</div>}
        <div>تلگرام: {customer.telegram_chat_id ? "متصل ✓" : "متصل نیست — مشتری باید در ربات شماره بدهد"}</div>
        <div>بله: {customer.bale_chat_id ? "متصل ✓" : "متصل نیست — مشتری باید در ربات شماره بدهد"}</div>
        {customer.address && <div>آدرس: {customer.address}</div>}
        {customer.note && <div>یادداشت: {customer.note}</div>}
        <div>امتیاز وفاداری: {faN(customer.loyalty_points)}</div>
      </div>
      <h2>خودروها ({faN(vehicles.length)})</h2>
      <AddVehicleBox
        customerId={id}
        onAdded={() => api.get("/vehicles/", { params: { customer: id, page_size: 100 } }).then((r) => {
          const d = r.data;
          setVehicles(Array.isArray(d) ? d : d.results || []);
        }).catch(() => {})}
      />
      <div className="kpi-grid">
        {vehicles.map((v) => (
          <Link key={v.id} className="stat-card" to={`/vehicles/${v.id}`}>
            <strong>
              {v.brand} {v.model}
            </strong>
            <span>{v.plate || ""}</span>
            <span>{faN(v.current_km)} کیلومتر</span>
          </Link>
        ))}
        {vehicles.length === 0 && <div className="empty">خودرویی ثبت نشده است.</div>}
      </div>
    </div>
  );
}

function AddVehicleBox({ customerId, onAdded }) {
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ brand: "", model: "", plate: "", vin: "", year: "", color: "", current_km: "" });
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const save = async (e) => {
    e.preventDefault();
    if (busy) return;
    setMsg("");
    if (!form.brand.trim() || !form.model.trim()) {
      setMsg("برند و مدل لازم است.");
      return;
    }
    setBusy(true);
    try {
      const body = { customer: Number(customerId), brand: form.brand.trim(), model: form.model.trim() };
      if (form.plate.trim()) body.plate = form.plate.trim();
      if (form.vin.trim()) body.vin = form.vin.trim();
      if (form.color.trim()) body.color = form.color.trim();
      if (form.year.trim()) body.year = Number(form.year);
      if (form.current_km.trim()) body.current_km = Number(form.current_km);
      await api.post("/vehicles/", body);
      setMsg("خودرو ثبت شد ✓");
      setForm({ brand: "", model: "", plate: "", vin: "", year: "", color: "", current_km: "" });
      setOpen(false);
      onAdded();
    } catch (err) {
      const d = err.response?.data;
      setMsg(typeof d?.detail === "string" ? d.detail : "ثبت خودرو ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="card">
      <button type="button" onClick={() => { setOpen(!open); setMsg(""); }}>
        {open ? "بستن فرم" : "+ افزودن خودرو همین‌جا"}
      </button>
      {msg && <p>{msg}</p>}
      {open && (
        <form onSubmit={save}>
          <label>
            برند *
            <input value={form.brand} onChange={set("brand")} required />
          </label>
          <label>
            مدل *
            <input value={form.model} onChange={set("model")} required />
          </label>
          <label>
            پلاک
            <input className="ltr" dir="ltr" value={form.plate} onChange={set("plate")} />
          </label>
          <label>
            VIN
            <input className="ltr" dir="ltr" value={form.vin} onChange={set("vin")} />
          </label>
          <label>
            سال
            <input type="number" value={form.year} onChange={set("year")} />
          </label>
          <label>
            رنگ
            <input value={form.color} onChange={set("color")} />
          </label>
          <label>
            کیلومتر فعلی
            <input type="number" min="0" value={form.current_km} onChange={set("current_km")} />
          </label>
          <button type="submit" disabled={busy}>{busy ? "در حال ثبت..." : "ثبت خودرو"}</button>
        </form>
      )}
    </div>
  );
}
