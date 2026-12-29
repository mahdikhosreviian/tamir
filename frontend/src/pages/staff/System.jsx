import { useEffect, useState } from "react";
import api from "../../services/api";
import CrudPage from "../../components/data/CrudPage";
import ConfirmDialog from "../../components/data/ConfirmDialog";
import { faDateTime } from "../../utils/format";

export function UsersPage() {
  const [users, setUsers] = useState([]);
  const [q, setQ] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try {
      setLoading(true);
      setMsg("");
      const r = await api.get("/auth/users/", { params: { page_size: 100 } });
      const d = r.data;
      setUsers(Array.isArray(d) ? d : d.results || []);
    } catch {
      setMsg("دریافت کاربران ممکن نشد.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const setRole = async (u, user_type) => {
    if (busy) return;
    setBusy(true);
    setMsg("");
    try {
      await api.patch(`/auth/users/${u.id}/`, { user_type });
      setMsg(`نقش ${u.username} شد: ${user_type} ✓`);
      load();
    } catch {
      setMsg("تغییر نقش ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  const setActive = async (u, is_active) => {
    if (busy) return;
    setBusy(true);
    setMsg("");
    try {
      await api.patch(`/auth/users/${u.id}/`, { is_active });
      setMsg("ثبت شد ✓");
      load();
    } catch {
      setMsg("ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page">
      <h1>کاربران و نقش‌ها</h1>
      {msg && <div className="card">{msg}</div>}
      <div className="toolbar">
        <form
          className="search-form"
          onSubmit={(e) => e.preventDefault()}
        >
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="جست‌وجو نام کاربری..."
            aria-label="جست‌وجو کاربر"
          />
        </form>
        <button type="button" onClick={load} disabled={loading}>بروزرسانی</button>
      </div>
      {loading ? (
        <div className="loading">در حال دریافت...</div>
      ) : (
      <div className="card">
        {users
          .filter((u) => !q.trim() || (u.username || "").includes(q.trim()))
          .map((u) => (
          <div key={u.id}>
            <strong>{u.username}</strong> • {u.user_type} • {u.is_active ? "فعال" : "غیرفعال"}
            <span>
              <select
                value={u.user_type}
                disabled={busy}
                onChange={(e) => setRole(u, e.target.value)}
                aria-label="نقش"
              >
                <option value="owner">مالک</option>
                <option value="apprentice">شاگرد</option>
                <option value="customer">مشتری</option>
              </select>
              <button type="button" disabled={busy} onClick={() => setActive(u, !u.is_active)}>
                {u.is_active ? "غیرفعال" : "فعال"}
              </button>
            </span>
          </div>
        ))}
        {users.length === 0 && <div className="empty">کاربری نیست.</div>}
        {users.length > 0 && users.filter((u) => !q.trim() || (u.username || "").includes(q.trim())).length === 0 && (
          <div className="empty">موردی با این جست‌وجو نیست.</div>
        )}
      </div>
      )}
    </div>
  );
}

export function AuditPage() {
  return (
    <CrudPage
      title="گزارش فعالیت‌ها"
      endpoint="/auth/audit/"
      columns={[
        { key: "username", label: "کاربر" },
        { key: "action", label: "رویداد" },
        { key: "object_ref", label: "مرجع" },
        { key: "created_at", label: "زمان", render: (r) => faDateTime(r.created_at) },
      ]}
      formFields={[]}
      canCreate={false}
      canEdit={false}
      canDelete={false}
      note="فقط خواندنی — ردپای عملیات حساس مالی و مدیریتی."
    />
  );
}

export function ShopPage() {
  const [shops, setShops] = useState([]);
  const [form, setForm] = useState({
    name: "", slug: "", phone: "", address: "", is_active: true,
  });
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);

  const load = async () => {
    try {
      const r = await api.get("/auth/shops/");
      const d = r.data;
      const list = Array.isArray(d) ? d : d.results || [];
      setShops(list);
      const shop = list.find((s) => s.is_active) || list[0];
      if (shop) {
        setForm({
          name: shop.name || "",
          slug: shop.slug || "",
          phone: shop.phone || "",
          address: shop.address || "",
          is_active: shop.is_active !== false,
        });
      }
    } catch {
      setMsg("دریافت تنظیمات ممکن نشد.");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const save = async (e) => {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setMsg("");
    try {
      const shop = shops.find((s) => s.is_active) || shops[0];
      if (shop) {
        await api.patch(`/auth/shops/${shop.id}/`, form);
        setMsg("تنظیمات ذخیره شد ✓ همین اطلاعات در صفحه اصلی و بخش تماس نمایش داده می‌شود.");
      } else {
        await api.post("/auth/shops/", form);
        setMsg("تعمیرگاه ثبت شد ✓");
      }
      load();
    } catch (err) {
      const d = err.response?.data;
      setMsg(
        typeof d?.detail === "string"
          ? d.detail
          : d
            ? Object.values(d).flat().join(" • ")
            : "ذخیره ممکن نشد."
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page">
      <h1>تنظیمات تعمیرگاه</h1>
      {msg && <div className="card">{msg}</div>}
      <form className="card" onSubmit={save}>
        <label>
          نام تعمیرگاه
          <input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
        </label>
        <label>
          شناسه (slug)
          <input required value={form.slug} onChange={(e) => setForm({ ...form, slug: e.target.value })} placeholder="markazi" />
        </label>
        <label>
          تلفن
          <input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
        </label>
        <label>
          آدرس
          <textarea value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} />
        </label>
        <label style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <input
            type="checkbox"
            checked={form.is_active}
            onChange={(e) => setForm({ ...form, is_active: e.target.checked })}
          />
          این تعمیرگاه در صفحه اصلی نمایش داده شود
        </label>
        <button type="submit" disabled={busy}>ذخیره</button>
      </form>
      <p className="tiny">
        این اطلاعات در بخش «تماس و آدرس» صفحه اصلی نمایش داده می‌شود.{" "}
        <a href="/#location" target="_blank" rel="noreferrer">پیش‌نمایش صفحه اصلی</a>
      </p>
    </div>
  );
}

const KIND_FA = { sms: "پیامک", telegram: "تلگرام", bale: "بله" };

// وبهوک ربات: مشتری در ربات شماره می‌دهد، chat_id خودکار به پرونده لینک می‌شود.
function WebhookBox({ provider, notify, reload }) {
  const [busy, setBusy] = useState(false);

  const setup = async () => {
    if (busy) return;
    setBusy(true);
    notify("");
    try {
      const r = await api.post(`/integrate/providers/${provider.id}/webhook/`);
      notify(r.data.api_ok ? "وبهوک تنظیم شد ✓ ربات وصل است" : `URL ساخته شد ولی API ربات خطا داد: ${JSON.stringify(r.data.api_response || "")}`);
      reload();
    } catch (err) {
      notify(err.response?.data?.detail || "تنظیم وبهوک ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <p className="tiny">
        لینک خودکار: مشتری در ربات شماره موبایل می‌دهد → chat_id به پرونده‌اش وصل می‌شود.
        {provider.webhook_url ? "" : " (اول BACKEND_PUBLIC_URL را در env بگذارید)"}
      </p>
      {provider.webhook_url && (
        <p className="tiny ltr" dir="ltr" style={{ wordBreak: "break-all" }}>{provider.webhook_url}</p>
      )}
      <button type="button" disabled={busy} onClick={setup}>
        {busy ? "..." : "ساخت کلید + تنظیم وبهوک ربات"}
      </button>
    </div>
  );
}

// ارائه‌دهنده‌های پیام (فقط مالک): اتصال واقعی تلگرام/بله/پیامک.
// config فقط نوشتنی است (توکن برنمی‌گردد)؛ configured نشان می‌دهد وصل است یا کنسول.
export function ProvidersPage() {
  const [rows, setRows] = useState([]);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState({ name: "", kind: "sms" });
  const [cfg, setCfg] = useState({}); // {id: {field: value}}
  const [test, setTest] = useState({}); // {id: {to, body}}
  const [pendingDel, setPendingDel] = useState(null);

  const load = async () => {
    try {
      setLoading(true);
      const r = await api.get("/integrate/providers/", { params: { page_size: 100 } });
      const d = r.data;
      setRows(Array.isArray(d) ? d : d.results || []);
    } catch {
      setMsg("دریافت ارائه‌دهنده‌ها ممکن نشد.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const create = async (e) => {
    e.preventDefault();
    if (busy || !form.name.trim()) return;
    setBusy(true);
    setMsg("");
    try {
      await api.post("/integrate/providers/", { name: form.name.trim(), kind: form.kind, is_active: true });
      setMsg("ارائه‌دهنده ساخته شد ✓ (حالا اتصال را ذخیره کنید)");
      setForm({ name: "", kind: "sms" });
      load();
    } catch {
      setMsg("ساخت ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  const toggle = async (p) => {
    setMsg("");
    try {
      await api.patch(`/integrate/providers/${p.id}/`, { is_active: !p.is_active });
      load();
    } catch {
      setMsg("تغییر وضعیت ممکن نشد.");
    }
  };

  const saveConfig = async (p) => {
    const c = cfg[p.id] || {};
    setMsg("");
    try {
      const body = { mode: "real" };
      if (p.kind === "sms") {
        body.api_key = (c.api_key || "").trim();
        body.api = c.api || p.sms_service || "kavenegar";
        const line = (c.sender || "").trim();
        body.line_number = line;
        body.sender = line;
      } else {
        body.bot_token = (c.bot_token || "").trim();
      }
      body.admin_to = (c.admin_to || "").trim();
      await api.patch(`/integrate/providers/${p.id}/`, { config: body });
      setMsg(`اتصال «${p.name}» ذخیره شد ✓ (از این به بعد ارسال واقعی است)`);
      setCfg({ ...cfg, [p.id]: {} });
      load();
    } catch (err) {
      setMsg(err.response?.data?.detail || "ذخیره اتصال ممکن نشد.");
    }
  };

  const sendTest = async (p) => {
    const t = test[p.id] || {};
    if (!t.to?.trim() || !t.body?.trim()) {
      setMsg("گیرنده و متن تست لازم است.");
      return;
    }
    setMsg("");
    try {
      const r = await api.post("/integrate/logs/send/", { channel: p.kind, to: t.to.trim(), body: t.body.trim() });
      setMsg(`تست ${KIND_FA[p.kind]}: ${r.data.status === "sent" ? "ارسال شد ✓" : `ناموفق — ${r.data.error || ""}`}`);
      load();
    } catch {
      setMsg("تست ممکن نشد.");
    }
  };

  const remove = async (p) => {
    setPendingDel(p);
  };

  const doRemove = async () => {
    const p = pendingDel;
    if (!p || busy) return;
    setBusy(true);
    try {
      await api.delete(`/integrate/providers/${p.id}/`);
      setPendingDel(null);
      load();
    } catch {
      setMsg("حذف ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <div className="page"><div className="loading">در حال دریافت...</div></div>;

  return (
    <div className="page">
      <h1>ارائه‌دهنده‌های پیام</h1>
      {msg && <div className="card">{msg}</div>}
      <form className="card" onSubmit={create}>
        <label>
          نام
          <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required placeholder="مثلاً ربات تلگرام" />
        </label>
        <label>
          کانال
          <select value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>
            <option value="sms">پیامک</option>
            <option value="telegram">تلگرام</option>
            <option value="bale">بله</option>
          </select>
        </label>
        <button type="submit" disabled={busy}>+ جدید</button>
      </form>
      {rows.map((p) => (
        <div key={p.id} className="card">
          <div>
            <strong>{p.name}</strong> • {KIND_FA[p.kind] || p.kind} • {p.configured ? "متصل ✓" : "کنسول (تست)"} • {p.is_active ? "فعال" : "غیرفعال"}
            <span>
              <button type="button" onClick={() => toggle(p)}>{p.is_active ? "غیرفعال" : "فعال"}</button>
              <button type="button" className="btn-danger btn-sm" onClick={() => remove(p)}>حذف</button>
            </span>
          </div>
          <label>
            {p.kind === "sms" ? "کلید API پیامک (sms.ir / کاوه‌نگار)" : "توکن ربات"} — جدید (جایگزین قبلی)
            <input
              type="password"
              value={(cfg[p.id] || {}).api_key || (cfg[p.id] || {}).bot_token || ""}
              onChange={(e) => setCfg({ ...cfg, [p.id]: { ...(cfg[p.id] || {}), ...(p.kind === "sms" ? { api_key: e.target.value } : { bot_token: e.target.value }) } })}
              placeholder={p.kind === "sms" ? "API key" : "Bot token"}
              autoComplete="off"
            />
          </label>
          {p.kind === "sms" && (
            <>
              <label>
                سرویس پیامک
                <select
                  value={(cfg[p.id] || {}).api || p.sms_service || "kavenegar"}
                  onChange={(e) => setCfg({ ...cfg, [p.id]: { ...(cfg[p.id] || {}), api: e.target.value } })}
                >
                  <option value="smsir">sms.ir</option>
                  <option value="kavenegar">کاوه‌نگار</option>
                </select>
              </label>
              <label>
                {((cfg[p.id] || {}).api || p.sms_service) === "smsir"
                  ? "شماره خط (lineNumber)"
                  : "شماره فرستنده (sender)"}
                <input
                  className="ltr" dir="ltr"
                  value={(cfg[p.id] || {}).sender || ""}
                  onChange={(e) => setCfg({ ...cfg, [p.id]: { ...(cfg[p.id] || {}), sender: e.target.value } })}
                  placeholder={((cfg[p.id] || {}).api || p.sms_service) === "smsir" ? "مثلاً 30001234" : "مثلاً 10001234"}
                />
              </label>
            </>
          )}
          <label>
            گیرنده مدیر (خلاصه ۱۲ شب به اینجا می‌رود): {p.kind === "sms" ? "موبایل" : "chat_id"}
            <input
              className="ltr" dir="ltr"
              value={(cfg[p.id] || {}).admin_to || ""}
              onChange={(e) => setCfg({ ...cfg, [p.id]: { ...(cfg[p.id] || {}), admin_to: e.target.value } })}
              placeholder={p.kind === "sms" ? "09120000000" : "123456789"}
            />
          </label>
          <button type="button" onClick={() => saveConfig(p)}>ذخیره اتصال</button>
          <label>
            تست ارسال — گیرنده
            <input
              className="ltr" dir="ltr"
              value={(test[p.id] || {}).to || ""}
              onChange={(e) => setTest({ ...test, [p.id]: { ...(test[p.id] || {}), to: e.target.value } })}
            />
          </label>
          <label>
            متن تست
            <input
              value={(test[p.id] || {}).body || ""}
              onChange={(e) => setTest({ ...test, [p.id]: { ...(test[p.id] || {}), body: e.target.value } })}
              placeholder="سلام، تست اتصال"
            />
          </label>
          <button type="button" onClick={() => sendTest(p)}>ارسال تست (وضعیت واقعی ثبت می‌شود)</button>
          {(p.kind === "telegram" || p.kind === "bale") && (
            <WebhookBox provider={p} notify={setMsg} reload={load} />
          )}
        </div>
      ))}
      {rows.length === 0 && <div className="empty">ارائه‌دهنده‌ای نیست — اول بسازید.</div>}
      <p className="tiny">توکن‌ها فقط ذخیره می‌شوند و هرگز خوانده/لاگ نمی‌شوند. بدون اتصال، پیام‌ها در کنسول سرور می‌مانند.</p>
      <ConfirmDialog
        open={!!pendingDel}
        title="حذف ارائه‌دهنده"
        body={pendingDel ? `«${pendingDel.name}» حذف شود؟ لاگ‌های قبلی می‌مانند.` : ""}
        confirmLabel="حذف"
        danger
        busy={busy}
        onConfirm={doRemove}
        onCancel={() => setPendingDel(null)}
      />
    </div>
  );
}
