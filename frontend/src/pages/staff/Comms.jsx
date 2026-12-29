import { useEffect, useState } from "react";
import api from "../../services/api";
import { useAuth } from "../../context/AuthContext";
import CrudPage from "../../components/data/CrudPage";
import { relCustomer, relVehicle } from "../../components/data/relOptions";
import { faDate, faDateTime } from "../../utils/format";

const NOTIF_KINDS = [
  ["reception", "پذیرش"], ["status", "وضعیت"], ["approval", "تأیید"],
  ["invoice", "فاکتور"], ["payment", "پرداخت"], ["reminder", "یادآوری"],
  ["reward", "پاداش"], ["campaign", "کمپین"], ["referral", "معرفی"],
  ["appointment", "نوبت"], ["digest", "خلاصه روزانه"], ["custom", "سفارشی"],
];

const itemsOf = (d) => (Array.isArray(d) ? d : d?.results || []);
const localToday = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};
const errorText = (e) => {
  const d = e.response?.data;
  if (!d) return "ثبت گروهی ممکن نشد.";
  if (typeof d === "string") return d;
  if (d.detail) return Array.isArray(d.detail) ? d.detail[0] : d.detail;
  for (const key of ["customers", "due_date", "due_km", "message"]) {
    if (d[key]) return Array.isArray(d[key]) ? d[key][0] : d[key];
  }
  return "ثبت گروهی ممکن نشد.";
};

export function NotificationsPage() {
  const { userType } = useAuth();
  const isOwner = userType === "owner";
  const [msg, setMsg] = useState("");
  const [digest, setDigest] = useState(null);
  const [busy, setBusy] = useState(false);

  const markRead = async () => {
    setMsg("");
    try {
      const res = await api.get("/auto/notifications/", { params: { page_size: 200 } });
      const d = res.data;
      const list = Array.isArray(d) ? d : d.results || [];
      const unread = list.filter((n) => !n.is_read);
      for (const n of unread) {
        await api.patch(`/auto/notifications/${n.id}/`, { is_read: true });
      }
      setMsg(`${unread.length} اعلان خوانده شد ✓`);
    } catch {
      setMsg("ممکن نشد.");
    }
  };

  const sendDigest = async () => {
    if (busy) return;
    setBusy(true);
    setMsg("");
    setDigest(null);
    try {
      const r = await api.post("/auto/digest/send/");
      setDigest(r.data);
      setMsg("خلاصه روزانه آماده شد ✓ (وضعیت هر کانال پایین صادقانه است)");
    } catch (err) {
      setMsg(err.response?.data?.detail || "ممکن نشد (فقط مالک).");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <div className="page">
        <button type="button" onClick={markRead}>خواندن همه</button>
        {isOwner && (
          <button type="button" disabled={busy} onClick={sendDigest}>
            {busy ? "..." : "خلاصه روزانه ۱۲ شب (ارسال تستی به ۳ کانال)"}
          </button>
        )}
        {msg && <div className="card">{msg}</div>}
        {digest && (
          <div className="card">
            <div>ساخته شد: {digest.created ? "بله ✓" : "قبلاً ساخته شده بود"}</div>
            {Object.entries(digest.channels || {}).map(([c, s]) => (
              <div key={c}>{c} • {s}</div>
            ))}
            {digest.stats && (
              <div>
                پذیرش امروز {Number(digest.stats.receptions_today || 0).toLocaleString("fa-IR")} •
                در انتظار تأیید {Number(digest.stats.pending_approval || 0).toLocaleString("fa-IR")} •
                آماده تحویل {Number(digest.stats.ready || 0).toLocaleString("fa-IR")} •
                نوبت امروز {Number(digest.stats.appointments_today || 0).toLocaleString("fa-IR")}
              </div>
            )}
          </div>
        )}
      </div>
      <CrudPage
        title="اعلان‌ها"
        endpoint="/auto/notifications/"
        filters={[{ name: "kind", label: "نوع", options: NOTIF_KINDS }]}
        columns={[
          { key: "title", label: "عنوان" },
          { key: "kind", label: "نوع" },
          { key: "is_read", label: "خوانده؟" },
        ]}
        formFields={[
          relCustomer(),
          { name: "kind", label: "نوع" },
          { name: "title", label: "عنوان", required: true },
          { name: "body", label: "متن", type: "textarea" },
        ]}
        canEdit={false}
        canDelete={false}
      />
    </div>
  );
}

function BulkReminderCard({ onCreated }) {
  const [customers, setCustomers] = useState([]);
  const [selected, setSelected] = useState([]);
  const [selectAll, setSelectAll] = useState(false);
  const [search, setSearch] = useState("");
  const [form, setForm] = useState({
    due_date: "", due_km: "", message: "",
  });
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api
      .get("/customers/", { params: { page_size: 500 } })
      .then((r) => setCustomers(itemsOf(r.data)))
      .catch(() => setMsg("دریافت لیست مشتریان ممکن نشد."));
  }, []);

  const filtered = customers.filter((c) => {
    const q = search.trim().toLowerCase();
    if (!q) return true;
    return `${c.name || ""} ${c.mobile || ""}`.toLowerCase().includes(q);
  });
  const targetCount = selectAll ? customers.length : selected.length;

  const toggle = (id) => {
    setSelected((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const submit = async (e) => {
    e.preventDefault();
    if (busy) return;
    if (!targetCount) {
      setMsg("حداقل یک مشتری انتخاب کن یا «همه مشتریان» را بزن.");
      return;
    }
    if (!form.message.trim()) {
      setMsg("متن یادآوری را بنویس.");
      return;
    }
    const immediate = !form.due_date && !form.due_km;
    const count = targetCount.toLocaleString("fa-IR");
    const when = immediate ? "همین حالا اعلان + پیامک برود" : "در موعد انتخابی اعلان + پیامک برود";
    if (!window.confirm(`برای ${count} مشتری یادآوری ثبت شود و ${when}؟`)) return;
    setBusy(true);
    setMsg("");
    try {
      const body = {
        all: selectAll,
        customers: selectAll ? [] : selected,
        kind: "service",
        message: form.message.trim(),
      };
      if (form.due_date) body.due_date = form.due_date;
      if (form.due_km) body.due_km = Number(form.due_km);
      const r = await api.post("/auto/reminders/bulk/", body);
      const d = r.data || {};
      const parts = [`${(d.created || 0).toLocaleString("fa-IR")} یادآوری ساخته شد`];
      if (d.notified) parts.push(`${d.notified.toLocaleString("fa-IR")} مورد همین حالا اعلان/پیامک گرفت`);
      if (d.skipped) parts.push(`${d.skipped.toLocaleString("fa-IR")} تکراری رد شد`);
      if (d.without_mobile) parts.push(`${d.without_mobile.toLocaleString("fa-IR")} مشتری موبایل نداشت`);
      setMsg(parts.join(" • "));
      setSelected([]);
      setSelectAll(false);
      onCreated?.();
    } catch (err) {
      setMsg(errorText(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="card" onSubmit={submit}>
      <h3>یادآوری گروهی (چند مشتری)</h3>
      <p className="empty" style={{ marginTop: 0 }}>
        می‌توانی چند مشتری را تیک بزنی یا همه را انتخاب کنی. برای هر مشتری یک یادآوری
        ساخته می‌شود. اگر تاریخ و کیلومتر خالی باشد، همان لحظه اعلان + پیامک می‌رود.
      </p>
      <label style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <input
          type="checkbox"
          checked={selectAll}
          onChange={(e) => {
            setSelectAll(e.target.checked);
            if (e.target.checked) setSelected([]);
          }}
        />
        همه مشتریان ({customers.length.toLocaleString("fa-IR")})
      </label>

      {!selectAll && (
        <>
          <input
            type="search"
            value={search}
            placeholder="جست‌وجوی نام یا موبایل..."
            onChange={(e) => setSearch(e.target.value)}
          />
          <div
            style={{
              maxHeight: 240,
              overflowY: "auto",
              border: "1px solid var(--card-border, #e2e8f0)",
              borderRadius: 8,
              padding: 8,
            }}
          >
            {filtered.map((c) => (
              <label
                key={c.id}
                style={{ display: "flex", alignItems: "center", gap: 8, padding: "4px 0" }}
              >
                <input
                  type="checkbox"
                  checked={selected.includes(c.id)}
                  onChange={() => toggle(c.id)}
                />
                <span>
                  {c.name || "بدون نام"} • {c.mobile || "بدون موبایل"}
                </span>
              </label>
            ))}
            {filtered.length === 0 && (
              <div className="empty">مشتری‌ای پیدا نشد.</div>
            )}
          </div>
          <p className="empty" style={{ marginTop: 4 }}>
            انتخاب‌شده: {selected.length.toLocaleString("fa-IR")} نفر
          </p>
        </>
      )}

      <label>
        تاریخ یادآوری (اختیاری)
        <input
          type="date"
          min={localToday()}
          value={form.due_date}
          onChange={(e) => setForm({ ...form, due_date: e.target.value })}
        />
      </label>
      <label>
        کیلومتر یادآوری (اختیاری)
        <input
          type="number"
          min="1"
          value={form.due_km}
          placeholder="مثلاً 105000"
          onChange={(e) => setForm({ ...form, due_km: e.target.value })}
        />
      </label>
      <label>
        متن پیام
        <textarea
          required
          maxLength={200}
          value={form.message}
          placeholder="مثلاً: زمان سرویس دوره‌ای خودرو فرا رسیده است؛ برای هماهنگی نوبت تماس بگیرید."
          onChange={(e) => setForm({ ...form, message: e.target.value })}
        />
      </label>
      {msg && <div className="card" aria-live="polite">{msg}</div>}
      <div className="modal-actions">
        <button type="submit" className="btn-primary" disabled={busy}>
          {busy
            ? "..."
            : `ثبت یادآوری برای ${
                targetCount ? targetCount.toLocaleString("fa-IR") : "—"
              } مشتری`}
        </button>
      </div>
    </form>
  );
}

function InspectionSettingsCard() {
  const { userType, user } = useAuth();
  const isOwner = userType === "owner";
  const [shop, setShop] = useState(null);
  const [form, setForm] = useState({
    enabled: false, start_date: "", repeat: true, message: "",
  });
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState("");

  useEffect(() => {
    if (!isOwner) return;
    api
      .get("/auth/shops/")
      .then((r) => {
        const list = Array.isArray(r.data) ? r.data : r.data?.results || [];
        const s = list[0];
        if (!s) return;
        setShop(s);
        setForm({
          enabled: !!s.inspection_enabled,
          start_date: s.inspection_start_date || "",
          repeat: s.inspection_repeat_monthly !== false,
          message: s.inspection_message || "",
        });
      })
      .catch(() => setMsg("دریافت تنظیمات بازدید ممکن نشد."));
  }, [isOwner]);

  if (!isOwner) return null;

  const save = async (e) => {
    e.preventDefault();
    if (busy || !shop) return;
    if (form.enabled && !form.start_date) {
      setMsg("برای فعال‌سازی، تاریخ شروع را مشخص کنید.");
      return;
    }
    setBusy("save");
    setMsg("");
    try {
      const r = await api.patch(`/auth/shops/${shop.id}/`, {
        inspection_enabled: form.enabled,
        inspection_start_date: form.start_date || null,
        inspection_repeat_monthly: form.repeat,
        inspection_message: form.message,
      });
      setShop(r.data);
      setMsg(
        form.enabled
          ? "بازدید رایگان ذخیره شد ✓ از تاریخ شروع، ماهی یک‌بار برای مشتریان دارای خودرو پیام می‌رود."
          : "بازدید رایگان خاموش شد؛ پیام خودکار ارسال نمی‌شود."
      );
    } catch (err) {
      setMsg(err.response?.data?.detail || "ذخیره تنظیمات ممکن نشد.");
    } finally {
      setBusy("");
    }
  };

  const sendTest = async () => {
    const phone = (user?.phone || "").trim();
    if (!phone) {
      setMsg("شماره موبایل در پروفایل شما ثبت نشده است.");
      return;
    }
    if (!window.confirm(`یک پیامک نمونه فقط به ${phone} ارسال شود؟`)) return;
    setBusy("test");
    setMsg("");
    try {
      const r = await api.post("/auto/inspection/send/", {
        test: true,
        test_to: phone,
      });
      setMsg(
        r.data?.sent
          ? `پیام تست به ${phone} سپرده شد؛ وضعیت تحویل نهایی را در «پیام‌ها» ببینید.`
          : "ارسال تست ناموفق بود؛ تنظیمات پیامک را چک کنید."
      );
    } catch (err) {
      setMsg(err.response?.data?.detail || "ارسال تست ممکن نشد.");
    } finally {
      setBusy("");
    }
  };

  return (
    <form className="card" onSubmit={save}>
      <h3>بازدید رایگان ماهانه</h3>
      <p className="empty" style={{ marginTop: 0 }}>
        وقتی فعال شود، از تاریخ شروع به بعد هر ماه یک‌بار برای همه مشتریان دارای خودرو
        اعلان پنل + پیامک «بازدید رایگان و عیب‌یابی» ارسال می‌شود. هر مشتری در هر ماه فقط
        یک پیام می‌گیرد.
      </p>
      <label style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <input
          type="checkbox"
          checked={form.enabled}
          onChange={(e) => setForm({ ...form, enabled: e.target.checked })}
        />
        فعال باشد
      </label>
      <label>
        تاریخ شروع
        <input
          type="date"
          value={form.start_date}
          onChange={(e) => setForm({ ...form, start_date: e.target.value })}
        />
      </label>
      <label style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <input
          type="checkbox"
          checked={form.repeat}
          onChange={(e) => setForm({ ...form, repeat: e.target.checked })}
        />
        تکرار ماهانه
      </label>
      <label>
        متن پیام (اختیاری)
        <textarea
          value={form.message}
          placeholder="مثلاً: این ماه بازدید رایگان برای عیب‌یابی خودروها فعال است. برای رزرو نوبت تماس بگیرید."
          onChange={(e) => setForm({ ...form, message: e.target.value })}
        />
      </label>
      {msg && <div className="card" aria-live="polite">{msg}</div>}
      <div className="modal-actions">
        <button type="submit" className="btn-primary" disabled={!!busy || !shop}>
          {busy === "save" ? "..." : "ذخیره تنظیمات"}
        </button>
        <button type="button" onClick={sendTest} disabled={!!busy}>
          {busy === "test" ? "..." : "ارسال تست به شماره من"}
        </button>
      </div>
    </form>
  );
}

export function RemindersPage() {
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [refresh, setRefresh] = useState(0);

  const generate = async () => {
    if (busy) return;
    setBusy(true);
    setMsg("");
    try {
      const r = await api.post("/auto/reminders/generate-service/");
      const n = r.data.created ?? 0;
      setMsg(
        n > 0
          ? `${n} یادآوری خودکار ساخته شد و برای مشتری پیامک رفت ✓`
          : "هیچ خودرویی در بازه سرویس نیست؛ یادآوری جدیدی ساخته نشد."
      );
      setRefresh((x) => x + 1);
    } catch {
      setMsg("ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <div className="page">
        <button type="button" onClick={generate} disabled={busy} className={busy ? "btn-loading" : ""}>
          {busy ? "در حال بررسی..." : "ساخت خودکار یادآوری‌های سرویس"}
        </button>
        {msg && <div className="card" aria-live="polite">{msg}</div>}
      </div>
      <InspectionSettingsCard />
      <BulkReminderCard onCreated={() => setRefresh((x) => x + 1)} />
      <CrudPage
        key={refresh}
        title="یادآوری سرویس"
        endpoint="/auto/reminders/"
        columns={[
          { key: "customer_name", label: "مشتری", render: (r) => r.customer_name || "-" },
          { key: "vehicle_label", label: "خودرو", render: (r) => r.vehicle_label || "-" },
          { key: "kind_label", label: "نوع" },
          { key: "title", label: "سرویس", render: (r) => r.title || "-" },
          {
            key: "due_km", label: "کیلومتر",
            render: (r) => (r.due_km ? Number(r.due_km).toLocaleString("fa-IR") : "-"),
          },
          { key: "due_date", label: "تاریخ", render: (r) => faDate(r.due_date) },
          { key: "is_done", label: "وضعیت", render: (r) => (r.is_done ? "بسته" : "باز") },
        ]}
        filters={[
          {
            name: "is_done", label: "وضعیت",
            options: [["0", "باز"], ["1", "بسته"]],
          },
        ]}
        formFields={[
          relCustomer(),
          relVehicle(),
          {
            name: "kind", label: "نوع", type: "select", required: true,
            options: [
              ["service", "سرویس"],
              ["deferred", "تعمیر عقب‌افتاده"],
              ["warranty", "ضمانت"],
              ["debt", "بدهی"],
              ["custom", "سفارشی"],
            ],
          },
          {
            name: "title", label: "نام سرویس (برای شمارش معکوس مشتری)", type: "text",
            placeholder: "مثلاً تعویض لنت",
          },
          { name: "due_km", label: "کیلومتر سرویس پیشنهادی", type: "number" },
          { name: "due_date", label: "تاریخ یادآوری", type: "date" },
          {
            name: "message", label: "متن یادآوری (برای مشتری)", type: "textarea", required: true,
            placeholder: "مثلاً: برای سرویس ۵٬۰۰۰ کیلومتری وقت بگیرید.",
          },
          {
            name: "is_done", label: "وضعیت", type: "select",
            options: [["false", "باز"], ["true", "بسته"]],
          },
        ]}
        note="با ثبت یادآوری، برای مشتری اعلان در پنل + پیامک ارسال می‌شود. «ساخت خودکار» خودروهای نزدیک سرویس را می‌سازد."
      />
    </div>
  );
}

export function MessagesPage() {
  const [msg, setMsg] = useState("");
  const [form, setForm] = useState({ channel: "sms", to: "", body: "" });
  const [refresh, setRefresh] = useState(0);
  const [showRetry, setShowRetry] = useState(false);
  const [retryId, setRetryId] = useState("");
  const [busy, setBusy] = useState(false);

  const send = async (e) => {
    e.preventDefault();
    setMsg("");
    try {
      const r = await api.post("/integrate/logs/send/", form);
      setMsg(`وضعیت ارسال: ${r.data.status}`);
      setRefresh((x) => x + 1);
    } catch (err) {
      setMsg(err.response?.data?.detail || "ارسال ممکن نشد.");
    }
  };

  const retry = async (e) => {
    e.preventDefault();
    if (busy || !retryId.trim()) return;
    setBusy(true);
    setMsg("");
    try {
      const r = await api.post(`/integrate/logs/${retryId.trim()}/retry/`);
      setMsg(`وضعیت: ${r.data.status}`);
      setRefresh((x) => x + 1);
      setShowRetry(false);
      setRetryId("");
    } catch {
      setMsg("تلاش مجدد ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <div className="page">
        <h1>ارسال پیام</h1>
        {msg && <div className="card">{msg}</div>}
        <form className="card" onSubmit={send}>
          <label>
            کانال
            <select value={form.channel} onChange={(e) => setForm({ ...form, channel: e.target.value })}>
              <option value="sms">پیامک</option>
              <option value="telegram">تلگرام</option>
              <option value="bale">بله</option>
            </select>
          </label>
          <label>
            گیرنده
            <input required value={form.to} onChange={(e) => setForm({ ...form, to: e.target.value })} placeholder="شماره موبایل" />
          </label>
          <label>
            متن
            <textarea required value={form.body} onChange={(e) => setForm({ ...form, body: e.target.value })} />
          </label>
          <button type="submit">ارسال (وضعیت واقعی ثبت می‌شود)</button>
        </form>
        <button type="button" onClick={() => { setMsg(""); setShowRetry(true); }}>تلاش مجدد لاگ ناموفق</button>
        {showRetry && (
          <div className="modal-backdrop" onClick={() => !busy && setShowRetry(false)}>
            <div className="modal" role="dialog" aria-label="تلاش مجدد پیام" onClick={(e) => e.stopPropagation()}>
              <h3>تلاش مجدد پیام ناموفق</h3>
              <form onSubmit={retry}>
                <label>
                  کد لاگ ناموفق
                  <input required inputMode="numeric" value={retryId} onChange={(e) => setRetryId(e.target.value)} placeholder="مثلاً 7" />
                </label>
                <div className="modal-actions">
                  <button type="submit" disabled={busy}>{busy ? "..." : "تلاش مجدد"}</button>
                  <button type="button" onClick={() => setShowRetry(false)} disabled={busy}>انصراف</button>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>
      <CrudPage
        key={refresh}
        title="لاگ پیام‌ها"
        endpoint="/integrate/logs/"
        columns={[
          { key: "channel", label: "کانال" },
          { key: "to", label: "گیرنده" },
          { key: "status", label: "وضعیت" },
          { key: "created_at", label: "زمان", render: (r) => faDateTime(r.created_at) },
        ]}
        formFields={[]}
        canCreate={false}
        canEdit={false}
        canDelete={false}
      />
    </div>
  );
}
