import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import api from "../../services/api";

const faN = (v) => Number(v || 0).toLocaleString("fa-IR");

export default function VehicleDetail() {
  const { id } = useParams();
  const [vehicle, setVehicle] = useState(null);
  const [history, setHistory] = useState(null);
  const [passport, setPassport] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const [v, h, p] = await Promise.all([
          api.get(`/vehicles/${id}/`),
          api.get(`/vehicles/${id}/history/`),
          api.get(`/panel/passport/?vehicle=${id}`),
        ]);
        setVehicle(v.data);
        setHistory(h.data);
        setPassport(p.data);
      } catch {
        setError("دریافت پرونده خودرو ممکن نشد.");
      } finally {
        setLoading(false);
      }
    })();
  }, [id]);

  if (loading) return <div className="loading">در حال دریافت...</div>;
  if (error) return <div className="page"><div className="error-banner">{error}</div></div>;
  if (!vehicle) return <div className="page"><div className="empty">یافت نشد.</div></div>;

  return (
    <div className="page">
      <h1>
        {vehicle.brand} {vehicle.model} <span className="tiny">{vehicle.plate}</span>
      </h1>
      <div className="card">
        <div>کیلومتر فعلی: {faN(vehicle.current_km)}</div>
        <div>وضعیت: {vehicle.status}</div>
        {vehicle.vin && <div>VIN: {vehicle.vin}</div>}
        {vehicle.year && <div>سال: {faN(vehicle.year)}</div>}
        {vehicle.color && <div>رنگ: {vehicle.color}</div>}
      </div>
      {passport && (
        <>
          <h2>پاسپورت دیجیتال</h2>
          <div className="card">
            <div>پذیرش‌ها: {faN(passport.receptions)} • تعمیرات: {faN(passport.repairs)}</div>
            {passport.last_service_km != null && <div>آخرین سرویس: {faN(passport.last_service_km)} کیلومتر</div>}
            {(passport.deferred_repairs || []).map((d, i) => (
              <div key={i}>موکول‌شده: {d.title}</div>
            ))}
            {(passport.open_estimates || []).map((e) => (
              <div key={e.id}>برآورد باز #{e.id}</div>
            ))}
          </div>
        </>
      )}
      <h2>تاریخچه</h2>
      <div className="card">
        {(history?.timeline || []).map((t, i) => (
          <div key={i}>
            <strong>{t.ref}</strong> • {t.title} {t.status ? `(${t.status})` : ""}
          </div>
        ))}
        {(history?.timeline || []).length === 0 && <div className="empty">تاریخچه‌ای نیست.</div>}
      </div>
      {(history?.repeat_dtc || []).length > 0 && (
        <div className="card">خطاهای تکراری: {(history.repeat_dtc || []).join("، ")}</div>
      )}
    </div>
  );
}
