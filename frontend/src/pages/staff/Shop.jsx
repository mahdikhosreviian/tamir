import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api from "../../services/api";
import ModelSelect from "../../components/data/ModelSelect";
import ServiceReminderModal from "../../components/data/ServiceReminderModal";
import StatusPill, { REPAIR_STATUS_FA } from "../../components/data/StatusPill";
import { faJalali } from "../../utils/jalali";

const faM = (v) => `${Number(v || 0).toLocaleString("fa-IR")} تومان`;
const itemsOf = (d) => (Array.isArray(d) ? d : d?.results || []);

export function QrPage() {
  const [params] = useSearchParams();
  const initialVehicle = params.get("vehicle") || "";
  const [svg, setSvg] = useState("");
  const [url, setUrl] = useState("");
  const [error, setError] = useState("");
  const [vehicleId, setVehicleId] = useState(initialVehicle);
  const [vehicleQr, setVehicleQr] = useState(null);
  const [vehicleErr, setVehicleErr] = useState("");
  const [vehicleBusy, setVehicleBusy] = useState(false);

  useEffect(() => {
    api
      .get("/panel/qr/")
      .then((r) => {
        setSvg(r.data.svg || "");
        setUrl(r.data.url || "");
      })
      .catch(() => setError("دریافت QR ممکن نشد."));
  }, []);

  const showVehicle = async (id = vehicleId) => {
    if (!id || vehicleBusy) return;
    setVehicleBusy(true);
    setVehicleErr("");
    try {
      const r = await api.get("/panel/vehicle-qr/", { params: { vehicle: id } });
      setVehicleQr(r.data);
    } catch (err) {
      setVehicleErr(err.response?.data?.detail || "دریافت QR مشتری و خودرو ممکن نشد.");
    } finally {
      setVehicleBusy(false);
    }
  };

  useEffect(() => {
    if (initialVehicle) showVehicle(initialVehicle);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="page">
      <h1>QR مشتری و خودرو</h1>

      <h2>QR مشتری همراه خودرو</h2>
      <form
        className="card no-print"
        onSubmit={(e) => {
          e.preventDefault();
          showVehicle();
        }}
      >
        <label>
          خودرو (جست‌وجو پلاک/مدل)
          <ModelSelect
            value={vehicleId}
            onChange={setVehicleId}
            endpoint="/vehicles/"
            labelOf={(o) => `${o.brand || ""} ${o.model || ""} • ${o.plate || `#${o.id}`}`}
            placeholder="جست‌وجو پلاک..."
            ariaLabel="خودرو برای QR"
            serverSearch
          />
        </label>
        <button type="submit" disabled={!vehicleId || vehicleBusy}>
          {vehicleBusy ? "در حال ساخت..." : "نمایش QR مشتری و خودرو"}
        </button>
      </form>
      {vehicleErr && <div className="error-banner">{vehicleErr}</div>}

      {vehicleQr && (
        <div className="card qr-card print-area">
          <div className="inv-brand" style={{ marginBottom: 8 }}>
            <strong>MobinMotor</strong>
            <span>کارت مشتری و خودرو</span>
          </div>
          <div className="qr-meta">
            <strong>{vehicleQr.customer?.name}</strong>
            <span dir="ltr">{vehicleQr.customer?.mobile}</span>
            <span>
              {vehicleQr.vehicle?.label}
              {vehicleQr.vehicle?.plate ? ` • ${vehicleQr.vehicle.plate}` : ""}
            </span>
            {vehicleQr.vehicle?.vin && <span className="ltr">VIN: {vehicleQr.vehicle.vin}</span>}
          </div>
          <div className="qr-svg" dangerouslySetInnerHTML={{ __html: vehicleQr.svg }} />
          <p className="tiny" style={{ margin: "8px 0" }}>
            اسکن این QR اطلاعات مشتری همراه با مشخصات خودرو را نشان می‌دهد.
          </p>
          <button type="button" className="no-print" onClick={() => window.print()}>
            چاپ کارت QR
          </button>
        </div>
      )}

      <h2>QR ورود به پنل مشتری</h2>
      {error && <div className="error-banner">{error}</div>}
      {svg ? (
        <div className={`card print-area ${vehicleQr ? "no-print" : ""}`}>
          <div className="inv-brand" style={{ marginBottom: 12 }}>
            <strong>MobinMotor</strong>
            <span>QR ورود مشتری</span>
          </div>
          <div className="qr-svg" dangerouslySetInnerHTML={{ __html: svg }} />
          <p className="tiny">{url} — چاپ کنید و در تعمیرگاه نصب کنید.</p>
          <button type="button" className="no-print" onClick={() => window.print()}>چاپ</button>
        </div>
      ) : (
        !error && <div className="loading">در حال ساخت...</div>
      )}
    </div>
  );
}

// تحویل خودرو — ماشین‌محور: خودرو (جست‌وجو پلاک) → پذیرش بازش پیدا می‌شود →
// گزارش (تعمیرات انجام‌شده + فاکتور) + چاپ + ارسال به مشتری.
export function DeliveryPage() {
  const [vehicleId, setVehicleId] = useState("");
  const [receptionId, setReceptionId] = useState(null);
  const [report, setReport] = useState(null);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState("");
  const [reminderOpen, setReminderOpen] = useState(false);

  const show = async (e) => {
    e.preventDefault();
    if (busy || !vehicleId) return;
    setBusy("show");
    setMsg("");
    setReport(null);
    setReceptionId(null);
    try {
      const r = await api.get("/receptions/", { params: { vehicle: vehicleId, page_size: 20 } });
      const list = itemsOf(r.data);
      const active =
        list.find((x) => x.status === "ready") ||
        list.find((x) => x.status !== "delivered") ||
        list[0];
      if (!active) {
        setMsg("برای این خودرو پذیرشی نیست.");
        return;
      }
      setReceptionId(active.id);
      const d = await api.get(`/panel/delivery/?reception=${active.id}`);
      setReport(d.data);
    } catch {
      setMsg("گزارش تحویل ممکن نشد.");
    } finally {
      setBusy("");
    }
  };

  const refreshReport = async (rid) => {
    const d = await api.get(`/panel/delivery/?reception=${rid}`);
    setReport(d.data);
  };

  const submitDelivery = async (payload) => {
    if (busy || !receptionId || !report?.can_deliver) {
      throw new Error("تحویل نهایی برای این پرونده مجاز نیست.");
    }
    setBusy("deliver");
    setMsg("");
    try {
      const res = await api.post(`/receptions/${receptionId}/deliver/`, payload);
      await refreshReport(receptionId);
      const rem = res.data?.reminder;
      setMsg(
        rem
          ? `تحویل نهایی ثبت شد ✓ یادآوری «${rem.title || "سرویس"}» برای ${
              rem.due_date ? faJalali(rem.due_date) : "کیلومتر تعیین‌شده"
            } ذخیره شد.`
          : "تحویل نهایی ثبت شد و گزارش تعمیرات/فاکتور در پنل مشتری ارسال شد ✓"
      );
      setReminderOpen(false);
      return res;
    } catch (err) {
      const detail = err.response?.data?.detail;
      const text = Array.isArray(detail)
        ? detail.join(" • ")
        : detail || "ثبت تحویل ممکن نشد.";
      setMsg(text);
      throw new Error(text);
    } finally {
      setBusy("");
    }
  };

  const sendToCustomer = async () => {
    if (busy || !receptionId) return;
    setBusy("send");
    setMsg("");
    try {
      const r = await api.post("/panel/delivery/send/", { reception: receptionId });
      setMsg(`به ${r.data.customer || "مشتری"} ارسال شد ✓ (اعلان پنل مشتری)`);
    } catch (err) {
      setMsg(err.response?.data?.detail || "ارسال ممکن نشد.");
    } finally {
      setBusy("");
    }
  };

  return (
    <div className="page">
      <h1>تحویل خودرو</h1>
      {msg && <div className="card">{msg}</div>}
      <form className="card" onSubmit={show}>
        <label>
          خودرو (جست‌وجو پلاک/مدل)
          <ModelSelect
            value={vehicleId}
            onChange={setVehicleId}
            endpoint="/vehicles/"
            labelOf={(o) => `${o.brand || ""} ${o.model || ""} • ${o.plate || `#${o.id}`}`}
            placeholder="جست‌وجو پلاک..."
            required
            ariaLabel="خودرو"
            serverSearch
          />
        </label>
        <button type="submit" disabled={busy === "show"}>{busy === "show" ? "..." : "نمایش گزارش تحویل"}</button>
      </form>
      {report && (
        <div className="card print-area">
          <div className="inv-head">
            <div className="inv-brand">
              <strong>MobinMotor</strong>
              <span>گزارش تحویل خودرو</span>
            </div>
            <div className="inv-meta">
              <div>تاریخ: {new Date().toLocaleDateString("fa-IR")}</div>
            </div>
          </div>
          <h3>
            پذیرش {report.reception} • {report.vehicle} • {report.customer_name || ""}{" "}
            <StatusPill status={report.status} label={report.status_label} />
          </h3>
          <div className="case-meta">
            <span>
              نتیجه تست نهایی:{" "}
              {report.test_passed === true ? "موفق ✓" : report.test_passed === false ? "ناموفق" : "ثبت نشده"}
            </span>
            <span>تحویل نهایی: {report.can_deliver ? "مجاز" : report.status === "delivered" ? "انجام شده" : "غیرمجاز"}</span>
          </div>
          {report.status !== "delivered" && !report.can_deliver && (
            <div className="test-box">
              تحویل نهایی فقط وقتی ممکن است که پرونده «آماده تحویل» و تست نهایی موفق ثبت شده باشد.
              <Link to={`/receptions/${report.reception_id}`}> تکمیل پرونده و تست</Link>
            </div>
          )}
          <h4>تعمیرات انجام‌شده</h4>
          {(report.repairs || []).map((r, i) => (
            <div key={i}>
              {r.number} • {r.title} • {REPAIR_STATUS_FA[r.status] || r.status}
              {r.test && <span> • تست: {r.test}</span>}
              {r.test_passed === false && <span> (ناموفق)</span>}
            </div>
          ))}
          {(report.repairs || []).length === 0 && <div className="empty">تعمیر ثبت‌شده‌ای نیست.</div>}
          <h4>فاکتور</h4>
          {(report.invoices || []).map((i, k) => (
            <div key={k}>
              {i.number} • <strong>{faM(i.total)}</strong> • پرداخت: {faM(i.paid)} • مانده: <strong>{faM(i.balance)}</strong>
            </div>
          ))}
          {(report.invoices || []).length === 0 && <div className="empty">فاکتور لینک‌شده‌ای نیست — از پرونده پذیرش فاکتور بسازید.</div>}
          {(report.other_invoices || []).length > 0 && (
            <>
              <h4>سایر فاکتورهای باز این خودرو (لینک به این پذیرش نیست)</h4>
              {(report.other_invoices || []).map((i, k) => (
                <div key={k}>
                  {i.number} • <strong>{faM(i.total)}</strong> • مانده: <strong>{faM(i.balance)}</strong>
                </div>
              ))}
            </>
          )}
          {report.status !== "delivered" && (
            <div className="no-print">
              <h4>یادآوری سرویس بعدی</h4>
              <p className="empty" style={{ marginTop: 0 }}>
                با زدن «ثبت تحویل نهایی»، تقویم شمسی باز می‌شود؛ تاریخ سرویس بعدی و
                نام سرویس (مثلاً تعویض لنت) را انتخاب کنید. در آن تاریخ پیامک برای
                مشتری ارسال می‌شود و شمارش معکوس در پنل مشتری نمایش داده می‌شود.
              </p>
            </div>
          )}
          <div className="modal-actions no-print">
            <button type="button" onClick={() => window.print()}>چاپ / ذخیره PDF</button>
            <button type="button" disabled={busy === "send"} onClick={sendToCustomer}>
              {busy === "send" ? "..." : "ارسال مجدد گزارش به مشتری"}
            </button>
            <button
              type="button"
              disabled={busy === "deliver" || !report.can_deliver}
              onClick={() => setReminderOpen(true)}
              title={report.can_deliver ? "" : "ابتدا تست موفق و وضعیت آماده تحویل لازم است"}
            >
              {busy === "deliver" ? "..." : "ثبت تحویل نهایی + یادآوری"}
            </button>
          </div>
        </div>
      )}
      {report && reminderOpen && (
        <ServiceReminderModal
          vehicleLabel={`${report.vehicle || ""}${
            report.vehicle_plate ? ` (${report.vehicle_plate})` : ""
          }`}
          currentKm={report.current_km}
          onClose={() => !busy && setReminderOpen(false)}
          onSubmit={submitDelivery}
        />
      )}
    </div>
  );
}
