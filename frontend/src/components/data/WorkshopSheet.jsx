import { useEffect, useId, useState } from "react";
import { Link } from "react-router-dom";
import api from "../../services/api";
import { useAuth } from "../../context/AuthContext";
import ModelSelect from "./ModelSelect";

const REC_STATUS_FA = {
  reception: "پذیرش", diagnosis: "تشخیص", repair: "در حال تعمیر",
  waiting_part: "منتظر قطعه", waiting_lathe: "در انتظار تراشکار", testing: "تست نهایی",
  ready: "آماده تحویل", delivered: "تحویل شده",
};
const EST_STATUS_FA = { pending: "در انتظار تأیید", approved: "تأیید شده", rejected: "رد شده", expired: "منقضی" };
const KIND_FA = { part: "قطعه", labor: "اجرت", service: "خدمت" };
const VISIT_FA = { first: "مراجعه اول", followup: "پیگیری", periodic: "سرویس دوره‌ای", other: "سایر" };

const faN = (v) => Number(v || 0).toLocaleString("fa-IR");
const faM = (v) => `${faN(v)} تومان`;
const itemsOf = (d) => (Array.isArray(d) ? d : d?.results || []);

// برگه کار خودرو — paziresh-e sade: mashin → km + moshkel + ojrat (ekhtiari).
// Ba yek «ثبت»: paziresh + baravord + khatt-e ojrat khodkar (malek).
// Jozaiat-e ezafi (noe-e moraje'e/olaviat) zir-e «جزئیات بیشتر».
// Naghsh: shagerd hame-chiz joz gheymat (bakhsh-e ojrat faghat malek).
export default function WorkshopSheet({ onClose }) {
  const { userType } = useAuth();
  const isOwner = userType === "owner";
  const [vehicleId, setVehicleId] = useState("");
  const [vehicle, setVehicle] = useState(null);
  const [customerName, setCustomerName] = useState("");
  const [reception, setReception] = useState(null);
  const [estimate, setEstimate] = useState(null);
  const [lines, setLines] = useState([]);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState("");
  const [loading, setLoading] = useState(false);
  const [more, setMore] = useState(false);
  const [rec, setRec] = useState({ km: "", problem: "", priority: "normal", visit_type: "first", ajrat: "" });
  const [line, setLine] = useState({ kind: "labor", title: "", qty: 1, unit_price: "" });
  const titleId = useId();

  useEffect(() => {
    const onKey = (e) => {
      if (e.key === "Escape" && !busy) onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  const loadAll = async (vid) => {
    setLoading(true);
    setMsg("");
    setReception(null);
    setEstimate(null);
    setLines([]);
    try {
      const v = (await api.get(`/vehicles/${vid}/`)).data;
      setVehicle(v);
      if (v.customer) {
        api
          .get(`/customers/${v.customer}/`)
          .then((r) => setCustomerName(r.data?.name || ""))
          .catch(() => setCustomerName(""));
      }
      const recs = await api.get("/receptions/", { params: { vehicle: vid, page_size: 20 } });
      const rlist = itemsOf(recs.data);
      const open = rlist.find((r) => r.status !== "delivered") || null;
      setReception(open);
      if (!open) {
        setRec({ km: v.current_km ? String(v.current_km) : "", problem: "", priority: "normal", visit_type: "first", ajrat: "" });
      }
      if (open) await loadEstimate(open.id);
    } catch {
      setMsg("دریافت اطلاعات خودرو ممکن نشد.");
    } finally {
      setLoading(false);
    }
  };

  const loadEstimate = async (rid) => {
    try {
      const r = await api.get("/panel/estimates/", { params: { reception: rid, page_size: 20 } });
      const list = itemsOf(r.data);
      const e0 = list.find((e) => e.status === "pending") || list[0] || null;
      setEstimate(e0);
      if (e0 && isOwner) {
        const l = await api.get("/panel/estimate-lines/", { params: { estimate: e0.id, page_size: 200 } });
        setLines(itemsOf(l.data));
      } else {
        setLines([]);
      }
    } catch {
      // برآورد اختیاری است — خطا آرام
    }
  };

  // مالک: baravord-e in paziresh ra bargardan (agar nist, besaz) ta ojrat foran sabt shavad.
  const ensureEstimate = async (rid, vehId) => {
    try {
      const r = await api.get("/panel/estimates/", { params: { reception: rid, page_size: 5 } });
      let e0 = itemsOf(r.data)[0] || null;
      if (!e0) e0 = (await api.post("/panel/estimates/", { reception: rid, vehicle: vehId })).data;
      await loadEstimate(rid);
      return e0;
    } catch {
      return null; // sakht-e dasti ba dokme hanuz momken ast
    }
  };

  const pickVehicle = (v) => {
    setVehicleId(v);
    setCustomerName("");
    setMore(false);
    if (v) loadAll(v);
    else {
      setVehicle(null);
      setReception(null);
      setEstimate(null);
      setLines([]);
    }
  };

  const createReception = async (e) => {
    e.preventDefault();
    if (busy || !vehicle) return;
    setBusy("rec");
    setMsg("");
    try {
      const res = await api.post("/receptions/", {
        customer: vehicle.customer, vehicle: vehicle.id,
        km: Number(rec.km) || 0, problem: rec.problem.trim(),
        priority: rec.priority, visit_type: rec.visit_type,
      });
      const rid = res.data?.id;
      const ajrat = Number(rec.ajrat) || 0;
      setRec({ km: "", problem: "", priority: "normal", visit_type: "first", ajrat: "" });
      if (isOwner && rid && ajrat > 0) {
        const est = await ensureEstimate(rid, vehicle.id);
        let lineOk = false;
        if (est) {
          try {
            await api.post("/panel/estimate-lines/", {
              estimate: est.id, kind: "labor", title: "اجرت", qty: 1, unit_price: ajrat,
            });
            lineOk = true;
          } catch {
            // paziresh sabt shode — ojrat ra az bakhsh-e 3 mishavad ezafe kard
          }
        }
        await loadAll(vehicle.id);
        setMsg(lineOk ? "پذیرش و اجرت ثبت شد ✓ — در تعمیرهای فعال" : "پذیرش ثبت شد ✓ — در تعمیرهای فعال؛ ثبت اجرت نشد، از بخش ۳ اضافه کنید.");
      } else {
        await loadAll(vehicle.id);
        setMsg("پذیرش ثبت شد ✓ — در تعمیرهای فعال");
      }
    } catch (err) {
      setMsg(err.response?.data?.detail || "ثبت پذیرش ممکن نشد.");
    } finally {
      setBusy("");
    }
  };

  const createEstimate = async () => {
    if (busy || !isOwner || !reception || !vehicle) return;
    setBusy("est");
    setMsg("");
    try {
      await api.post("/panel/estimates/", { reception: reception.id, vehicle: vehicle.id });
      setMsg("برآورد ساخته شد ✓ حالا اجرت اضافه کنید.");
      loadEstimate(reception.id);
    } catch {
      setMsg("ساخت برآورد ممکن نشد.");
    } finally {
      setBusy("");
    }
  };

  const addLine = async (e) => {
    e.preventDefault();
    if (busy || !isOwner || !estimate || !line.title.trim()) return;
    setBusy("line");
    setMsg("");
    try {
      await api.post("/panel/estimate-lines/", {
        estimate: estimate.id, kind: line.kind, title: line.title.trim(),
        qty: Number(line.qty) || 1, unit_price: Number(line.unit_price) || 0,
      });
      setMsg("ثبت شد ✓");
      setLine({ kind: line.kind, title: "", qty: 1, unit_price: "" });
      loadEstimate(reception.id);
    } catch (err) {
      setMsg(err.response?.data?.detail || "ثبت ممکن نشد (فقط برآورد در انتظار).");
    } finally {
      setBusy("");
    }
  };

  const notifyEstimate = async () => {
    if (busy || !isOwner || !estimate) return;
    setBusy("notify");
    setMsg("");
    try {
      const res = await api.post(`/panel/estimates/${estimate.id}/notify/`);
      setMsg(res.data?.sent ? "برآورد برای مشتری پیامک شد ✓" : "پیامک ارسال نشد؛ وضعیت را در بخش پیام‌ها بررسی کنید.");
    } catch (err) {
      setMsg(err.response?.data?.detail || "ارسال پیامک ممکن نشد.");
    } finally {
      setBusy("");
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal modal-lg" role="dialog" aria-modal="true" aria-labelledby={titleId} onClick={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <h2 id={titleId} style={{ margin: 0 }}>برگه کار خودرو</h2>
          <button type="button" className="icon-btn" aria-label="بستن برگه" onClick={onClose}>✕</button>
        </div>
        <div className="modal-body">
        {msg && <div className="card">{msg}</div>}

        <h3>۱. خودرو</h3>
        <ModelSelect
          value={vehicleId}
          onChange={pickVehicle}
          endpoint="/vehicles/"
          labelOf={(o) => `${o.brand || ""} ${o.model || ""} • ${o.plate || `#${o.id}`}`}
          placeholder="جست‌وجو برند/مدل/پلاک..."
          ariaLabel="خودرو" serverSearch
        />
        {loading && <div className="loading">در حال دریافت...</div>}
        {vehicle && (
          <p className="tiny">
            {customerName ? `مشتری: ${customerName} • ` : ""}
            کیلومتر ثبت‌شده: {faN(vehicle.current_km)} کیلومتر
          </p>
        )}

        {vehicle && (
          <>
            <h3>۲. پذیرش</h3>
            {reception ? (
              <div className="card">
                <div><strong>{reception.number || `#${reception.id}`}</strong> • {REC_STATUS_FA[reception.status] || reception.status} • {faN(reception.km)} کیلومتر{reception.visit_type ? ` • ${VISIT_FA[reception.visit_type] || reception.visit_type}` : ""}</div>
                {reception.problem && <div>{reception.problem}</div>}
                <div><Link to={`/receptions/${reception.id}`}>پرونده، تست و تحویل</Link></div>
              </div>
            ) : (
              <form className="card" onSubmit={createReception}>
                <label>
                  کیلومتر *
                  <input
                    type="number" min="0" required value={rec.km}
                    onChange={(e) => setRec({ ...rec, km: e.target.value })}
                  />
                </label>
                <label>
                  مشکل / شرح کار *
                  <textarea required rows={2} value={rec.problem} onChange={(e) => setRec({ ...rec, problem: e.target.value })} />
                </label>
                {isOwner && (
                  <label>
                    اجرت (تومان) — اختیاری
                    <input
                      type="number" min="0" value={rec.ajrat}
                      placeholder="مثلاً 500000"
                      onChange={(e) => setRec({ ...rec, ajrat: e.target.value })}
                    />
                  </label>
                )}
                <button type="button" className="btn-ghost" onClick={() => setMore(!more)}>
                  {more ? "بستن جزئیات" : "جزئیات بیشتر"}
                </button>
                {more && (
                  <>
                    <label>
                      نوع مراجعه
                      <select value={rec.visit_type} onChange={(e) => setRec({ ...rec, visit_type: e.target.value })}>
                        <option value="first">مراجعه اول</option>
                        <option value="followup">پیگیری</option>
                        <option value="periodic">سرویس دوره‌ای</option>
                        <option value="other">سایر</option>
                      </select>
                    </label>
                    <label>
                      اولویت
                      <select value={rec.priority} onChange={(e) => setRec({ ...rec, priority: e.target.value })}>
                        <option value="low">کم</option>
                        <option value="normal">عادی</option>
                        <option value="high">زیاد</option>
                        <option value="urgent">فوری</option>
                      </select>
                    </label>
                  </>
                )}
                <button type="submit" disabled={busy === "rec"}>{busy === "rec" ? "..." : "ثبت پذیرش"}</button>
              </form>
            )}

            {reception && isOwner && (
              <>
                <h3>۳. قطعات و خدمات بیشتر</h3>
                {!estimate ? (
                  <div className="card">
                    <button type="button" disabled={busy === "est"} onClick={createEstimate}>
                      {busy === "est" ? "..." : "+ ساخت برآورد"}
                    </button>
                  </div>
                ) : (
                  <div className="card">
                    <div>برآورد #{estimate.id} • {EST_STATUS_FA[estimate.status] || estimate.status} • جمع: <strong>{faM(estimate.total)}</strong></div>
                    {(lines || []).map((l) => (
                      <div key={l.id}>
                        {KIND_FA[l.kind] || l.kind} • {l.title} × {faN(l.qty)} — {faM(l.unit_price)}
                      </div>
                    ))}
                    {estimate.status === "pending" && (
                      <button type="button" className="btn-ghost" disabled={busy === "notify"} onClick={notifyEstimate}>
                        {busy === "notify" ? "..." : "ارسال برآورد به مشتری (پیامک)"}
                      </button>
                    )}
                    {estimate.status === "pending" && (
                      <form onSubmit={addLine}>
                        <label>
                          نوع
                          <select value={line.kind} onChange={(e) => setLine({ ...line, kind: e.target.value })}>
                            <option value="labor">اجرت</option>
                            <option value="part">قطعه</option>
                            <option value="service">خدمت</option>
                          </select>
                        </label>
                        <label>
                          عنوان *
                          <input required value={line.title} onChange={(e) => setLine({ ...line, title: e.target.value })} placeholder="مثلاً لنت ترمز جلو" />
                        </label>
                        <label>
                          تعداد
                          <input type="number" min="1" required value={line.qty} onChange={(e) => setLine({ ...line, qty: e.target.value })} />
                        </label>
                        <label>
                          مبلغ واحد (تومان) *
                          <input type="number" min="0" required value={line.unit_price} onChange={(e) => setLine({ ...line, unit_price: e.target.value })} placeholder="مثلاً 500000" />
                        </label>
                        <button type="submit" disabled={busy === "line"}>{busy === "line" ? "..." : "افزودن"}</button>
                      </form>
                    )}
                  </div>
                )}
              </>
            )}
          </>
        )}

        <div className="modal-actions">
          <button type="button" className="btn-ghost" onClick={onClose}>بستن برگه</button>
        </div>
        </div>
      </div>
    </div>
  );
}
