import { useState } from "react";
import api from "../../services/api";
import CrudPage from "../../components/data/CrudPage";
import { relAccount, relCustomer } from "../../components/data/relOptions";

export function LoyaltyPage() {
  return (
    <div>
      <CrudPage
        title="سطوح وفاداری"
        endpoint="/engage/levels/"
        columns={[
          { key: "name", label: "نام" },
          { key: "threshold", label: "آستانه" },
          { key: "order", label: "ترتیب" },
        ]}
        formFields={[
          { name: "name", label: "نام", required: true },
          { name: "threshold", label: "آستانه امتیاز", type: "number" },
          { name: "order", label: "ترتیب", type: "number" },
        ]}
      />
      <CrudPage
        title="تراکنش‌های امتیاز"
        endpoint="/engage/transactions/"
        columns={[
          { key: "account", label: "حساب" },
          { key: "delta", label: "تغییر" },
          { key: "reason", label: "دلیل" },
          { key: "ref", label: "ارجاع" },
        ]}
        formFields={[
          relAccount(),
          { name: "delta", label: "مقدار (+/-)", type: "number", required: true },
          { name: "reason", label: "دلیل", required: true },
          { name: "ref", label: "ارجاع یکتا (ضدتکرار)" },
        ]}
        canEdit={false}
        canDelete={false}
        note="تکرار همان ارجاع، همان رکورد را برمی‌گرداند (بدون امتیاز دوباره)."
      />
    </div>
  );
}

export function ReferralsPage() {
  const [msg, setMsg] = useState("");
  const [showQ, setShowQ] = useState(false);
  const [qid, setQid] = useState("");
  const [qpoints, setQpoints] = useState("100");
  const [busy, setBusy] = useState(false);

  const qualify = async (e) => {
    e.preventDefault();
    if (busy || !qid.trim()) return;
    setBusy(true);
    setMsg("");
    try {
      const r = await api.post(`/engage/events/${qid.trim()}/qualify/`, { points: Number(qpoints) || 0 });
      setMsg(r.data.rewarded ? `پاداش ثبت شد (${r.data.points}) ✓` : "قبلاً پاداش گرفته است.");
      setShowQ(false);
      setQid("");
    } catch (err) {
      setMsg(err.response?.data?.detail || "ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      {msg && <div className="page"><div className="card">{msg}</div></div>}
      <CrudPage
        title="رویدادهای معرفی"
        endpoint="/engage/events/"
        columns={[
          { key: "referrer", label: "معرف" },
          { key: "referred", label: "معرفی‌شده" },
          { key: "rewarded", label: "پاداش؟" },
        ]}
        formFields={[
          relCustomer({ name: "referrer", label: "معرف", required: true }),
          relCustomer({ name: "referred", label: "معرفی‌شده", required: true }),
        ]}
        canEdit={false}
        canDelete={false}
      />
      <div className="page">
        <button type="button" onClick={() => { setMsg(""); setShowQ(true); }}>ثبت پاداش معرفی (qualify)</button>
        {showQ && (
          <div className="modal-backdrop" onClick={() => !busy && setShowQ(false)}>
            <div className="modal" role="dialog" aria-label="ثبت پاداش معرفی" onClick={(e) => e.stopPropagation()}>
              <h3>ثبت پاداش معرفی</h3>
              <form onSubmit={qualify}>
                <label>
                  کد رویداد معرفی
                  <input required inputMode="numeric" value={qid} onChange={(e) => setQid(e.target.value)} placeholder="مثلاً 12" />
                </label>
                <label>
                  امتیاز (۱ تا ۱۰۰۰۰)
                  <input required type="number" min="1" max="10000" value={qpoints} onChange={(e) => setQpoints(e.target.value)} />
                </label>
                <div className="modal-actions">
                  <button type="submit" disabled={busy}>{busy ? "..." : "ثبت پاداش"}</button>
                  <button type="button" onClick={() => setShowQ(false)} disabled={busy}>انصراف</button>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
