import { useState } from "react";
import { Link } from "react-router-dom";
import api from "../../services/api";
import CrudPage from "../../components/data/CrudPage";

// فرم سریع «مشتری + خودرو» — ثبت هر دو پشت سر هم، همون‌جا.
// اول مشتری (بعد از تأیید سرور)، بعد خودرو با کد همان مشتری.
// اگر خودرو خطا بخورد، مشتری می‌ماند + لینک پرونده نمایش داده می‌شود (صادقانه).
function CustomerWithVehicle() {
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({
    name: "", mobile: "", brand: "", model: "", plate: "", vin: "", year: "", color: "", current_km: "",
  });
  const [msg, setMsg] = useState("");
  const [newId, setNewId] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const save = async (e) => {
    e.preventDefault();
    if (busy) return;
    setMsg("");
    setNewId(null);
    if (!form.name.trim() || !/^09\d{9}$/.test(form.mobile.trim())) {
      setMsg("نام و موبایل معتبر (09120000000) لازم است.");
      return;
    }
    const wantVehicle = form.brand.trim() || form.model.trim() || form.plate.trim() || form.vin.trim();
    if (wantVehicle && (!form.brand.trim() || !form.model.trim())) {
      setMsg("برای خودرو برند و مدل هر دو لازم است (یا هر دو را خالی بگذارید).");
      return;
    }
    setBusy(true);
    try {
      const c = await api.post("/customers/", { name: form.name.trim(), mobile: form.mobile.trim() });
      const cid = c.data.id;
      setNewId(cid);
      if (!wantVehicle) {
        setMsg("مشتری ثبت شد ✓ (بدون خودرو — بعداً از پرونده اضافه کنید)");
        setForm({ name: "", mobile: "", brand: "", model: "", plate: "", vin: "", year: "", color: "", current_km: "" });
        setOpen(false);
        return;
      }
      try {
        const body = { customer: cid, brand: form.brand.trim(), model: form.model.trim() };
        if (form.plate.trim()) body.plate = form.plate.trim();
        if (form.vin.trim()) body.vin = form.vin.trim();
        if (form.color.trim()) body.color = form.color.trim();
        if (form.year.trim()) body.year = Number(form.year);
        if (form.current_km.trim()) body.current_km = Number(form.current_km);
        await api.post("/vehicles/", body);
        setMsg("مشتری + خودرو ثبت شد ✓");
        setForm({ name: "", mobile: "", brand: "", model: "", plate: "", vin: "", year: "", color: "", current_km: "" });
        setOpen(false);
      } catch {
        setMsg("مشتری ثبت شد ولی خودرو خطا خورد — از پرونده زیر ادامه بدهید.");
      }
    } catch (err) {
      const d = err.response?.data;
      setMsg(typeof d?.detail === "string" ? d.detail : "ثبت مشتری ممکن نشد (موبایل تکراری؟).");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page">
      <button type="button" onClick={() => { setOpen(!open); setMsg(""); setNewId(null); }}>
        {open ? "بستن" : "+ مشتری جدید با خودرو"}
      </button>
      {msg && <div className="card">{msg}</div>}
      {newId && (
        <div className="card">
          <Link to={`/customers/${newId}`}>رفتن به پرونده مشتری #{newId}</Link>
        </div>
      )}
      {open && (
        <form className="card" onSubmit={save}>
          <h3 style={{ marginTop: 0 }}>مشتری</h3>
          <label>
            نام *
            <input value={form.name} onChange={set("name")} required />
          </label>
          <label>
            موبایل *
            <input className="ltr" dir="ltr" value={form.mobile} onChange={set("mobile")} required placeholder="09120000000" inputMode="tel" />
          </label>
          <h3>خودرو (همین‌جا)</h3>
          <label>
            برند *
            <input value={form.brand} onChange={set("brand")} required placeholder="مثلاً پژو" />
          </label>
          <label>
            مدل *
            <input value={form.model} onChange={set("model")} required placeholder="مثلاً 206" />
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
          <button type="submit" disabled={busy}>{busy ? "در حال ثبت..." : "ثبت مشتری + خودرو"}</button>
        </form>
      )}
    </div>
  );
}

export default function CustomersPage() {
  return (
    <div>
      <CustomerWithVehicle />
      <CrudPage
        title="مشتریان"
        endpoint="/customers/"
        serverSearch
        searchPlaceholder="نام، موبایل، پلاک، VIN..."
        detailPath={(id) => `/customers/${id}`}
        canCreate={false}
        columns={[
          { key: "code", label: "کد" },
          { key: "name", label: "نام" },
          { key: "mobile", label: "موبایل" },
          {
            key: "vehicles",
            label: "خودرو",
            render: (row) => {
              const vehicles = row.vehicles || [];
              if (!vehicles.length) return "بدون خودرو";
              return vehicles
                .map((v) => `${v.brand || ""} ${v.model || ""}${v.plate ? ` • ${v.plate}` : ""}`.trim())
                .join("، ");
            },
          },
          { key: "loyalty_points", label: "امتیاز" },
        ]}
        formFields={[
          { name: "name", label: "نام", required: true },
          { name: "mobile", label: "موبایل", required: true, placeholder: "09120000000" },
          { name: "mobile2", label: "موبایل دوم" },
          { name: "address", label: "آدرس", type: "textarea" },
          { name: "note", label: "یادداشت" },
        ]}
      />
    </div>
  );
}
