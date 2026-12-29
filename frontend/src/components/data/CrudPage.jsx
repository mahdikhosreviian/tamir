import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import api from "../../services/api";
import ModelSelect from "./ModelSelect";
import ConfirmDialog from "./ConfirmDialog";
import FormModal from "./FormModal";

const faN = (v) => Number(v || 0).toLocaleString("fa-IR");

// صفحه فهرست generic: جست‌وجو + فیلتر + صفحه‌بندی واقعی + ساخت/ویرایش/حذف.
// همه عملیات بعد از تأیید سرور اعمال می‌شوند (بدون mock، بدون موفقیت زودهنگام).
export default function CrudPage({
  title,
  endpoint,
  columns = [],
  formFields = [],
  serverSearch = false,
  searchPlaceholder = "جست‌وجو...",
  filters = [],
  canCreate = true,
  canEdit = true,
  canDelete = true,
  detailPath = null,
  note = "",
}) {
  const [items, setItems] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [q, setQ] = useState("");
  const [fq, setFq] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({});
  const [options, setOptions] = useState({});
  const [busy, setBusy] = useState(false);
  const [pendingDelete, setPendingDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const openerRef = useRef(null);
  // لینک دوطرفه مشتری↔خودرو: اگر فرم هر دو فیلد select مشتری+خودرو را داشت،
  // انتخاب مشتری → فقط خودروهای خودش؛ انتخاب خودرو → قفل مشتری روی مالک.
  const customerField = formFields.find((f) => f.name === "customer" && f.type === "select" && f.optionsUrl);
  const vehicleField = formFields.find((f) => f.name === "vehicle" && f.type === "select" && f.optionsUrl);
  const linkedPair = !!(customerField && vehicleField);
  const [ownerLock, setOwnerLock] = useState(null); // {id, label}
  const hasReceptionVehicle = !!(
    formFields.find((f) => f.name === "reception" && f.type === "select" && f.optionsUrl) && vehicleField
  );

  // انتخاب پذیرش → خودرو همان پذیرش خودکار پر می‌شود (بدون قفل).
  useEffect(() => {
    if (!hasReceptionVehicle || !form.reception) return;
    let alive = true;
    api.get(`/receptions/${form.reception}/`).then((r) => {
      if (!alive) return;
      const vid = r.data?.vehicle;
      if (vid) setForm((f) => ({ ...f, vehicle: vid }));
    }).catch(() => {});
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [form.reception, hasReceptionVehicle]);

  // وقتی خودرو انتخاب شد، مالکش را بیاور و مشتری را قفل کن.
  useEffect(() => {
    if (!linkedPair) return;
    const vid = form.vehicle;
    if (!vid) {
      setOwnerLock(null);
      return;
    }
    let alive = true;
    (async () => {
      try {
        const v = (await api.get(`/vehicles/${vid}/`)).data || {};
        const ownerId = v.customer;
        if (!ownerId || !alive) return;
        let label = `مشتری #${ownerId}`;
        try {
          const c = (await api.get(`/customers/${ownerId}/`)).data || {};
          if (c.name) label = `${c.name} • ${c.mobile || ""}`;
        } catch {
          // نام نیامد — همان کد نمایش داده می‌شود
        }
        if (!alive) return;
        setForm((f) => ({ ...f, customer: ownerId }));
        setOwnerLock({ id: ownerId, label });
      } catch {
        // خودرو نامعتبر — قفل نکن
      }
    })();
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [form.vehicle, linkedPair]);

  const handleSelectChange = (f, v) => {
    const val = v === "" ? "" : Number(v);
    if (linkedPair && f.name === "customer") {
      // تعویض مشتری → خودروی قبلی پاک + قفل باز (فقط خودروهای خودش می‌آید).
      setOwnerLock(null);
      setForm({ ...form, customer: val, vehicle: "" });
    } else if (linkedPair && f.name === "vehicle") {
      setForm({ ...form, vehicle: val });
    } else {
      setForm({ ...form, [f.name]: val });
    }
  };

  const load = async (p = 1, query = q, fvals = fq) => {
    try {
      setLoading(true);
      setError("");
      const params = { page: p, page_size: 20 };
      if (serverSearch && query.trim()) params.search = query.trim();
      filters.forEach((f) => {
        if (fvals[f.name]) params[f.name] = fvals[f.name];
      });
      const res = await api.get(endpoint, { params });
      const d = res.data;
      let list = Array.isArray(d) ? d : d.results || [];
      if (!serverSearch && query.trim()) {
        const needle = query.trim();
        list = list.filter((o) =>
          columns.some((c) => String(o[c.key] ?? "").includes(needle))
        );
      }
      setItems(list);
      setCount(Array.isArray(d) ? d.length : (d.count ?? list.length));
      setPage(p);
    } catch (err) {
      setError(err.response?.data?.detail || "دریافت فهرست ممکن نشد.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(1);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [endpoint]);

  const openCreate = async () => {
    setEditing(null);
    setForm({});
    setOwnerLock(null);
    setMsg("");
    await loadOptions();
    setShowForm(true);
  };

  const openEdit = async (row) => {
    const init = {};
    formFields.forEach((f) => {
      init[f.name] = row[f.name] ?? "";
    });
    setEditing(row);
    setForm(init);
    setOwnerLock(null);
    setMsg("");
    await loadOptions();
    setShowForm(true);
  };

  const loadOptions = async () => {
    // فیلدهای optionsUrl خودشان با ModelSelect لود می‌کنند (جست‌وجوشونده)؛
    // اینجا فقط selectهای استاتیک لازم نیست — چیزی برای preload نیست.
    setOptions((o) => ({ ...o }));
  };

  const submit = async (e) => {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setMsg("");
    try {
      const body = {};
      formFields.forEach((f) => {
        let v = form[f.name];
        if (v === "" || v === undefined) return;
        if (f.type === "number") v = Number(v);
        body[f.name] = v;
      });
      if (editing) {
        await api.patch(`${endpoint}${editing.id}/`, body);
        setMsg("ویرایش ثبت شد ✓");
      } else {
        await api.post(endpoint, body);
        setMsg("ثبت شد ✓");
      }
      setShowForm(false);
      load(editing ? page : 1);
    } catch (err) {
      const d = err.response?.data;
      setMsg(typeof d?.detail === "string" ? d.detail : JSON.stringify(d || "خطا در ثبت"));
    } finally {
      setBusy(false);
    }
  };

  const remove = (row) => {
    openerRef.current = document.activeElement;
    setPendingDelete(row);
  };

  const doRemove = async () => {
    const row = pendingDelete;
    if (!row || deleting) return;
    setDeleting(true);
    setMsg("");
    try {
      await api.delete(`${endpoint}${row.id}/`);
      setMsg("حذف شد.");
      setPendingDelete(null);
      if (openerRef.current?.focus) openerRef.current.focus();
      load(page);
    } catch (err) {
      setMsg(err.response?.data?.detail || "حذف ممکن نشد.");
    } finally {
      setDeleting(false);
    }
  };

  const totalPages = Math.max(1, Math.ceil(count / 20));

  return (
    <div className="page">
      <h1>{title}</h1>
      {note && <p className="tiny">{note}</p>}

      <div className="toolbar">
        <form
          className="search-form"
          onSubmit={(e) => {
            e.preventDefault();
            load(1);
          }}
        >
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder={searchPlaceholder}
            aria-label="جست‌وجو"
          />
          <button type="submit">جست‌وجو</button>
        </form>
        {filters.map((f) => (
          <label key={f.name}>
            {f.label}
            <select
              value={fq[f.name] || ""}
              onChange={(e) => {
                const v = { ...fq, [f.name]: e.target.value };
                setFq(v);
                load(1, q, v);
              }}
            >
              <option value="">همه</option>
              {f.options.map(([v, t]) => (
                <option key={v} value={v}>
                  {t}
                </option>
              ))}
            </select>
          </label>
        ))}
        {canCreate && (
          <button type="button" onClick={openCreate}>
            + جدید
          </button>
        )}
      </div>

      {msg && <div className="msg-success" aria-live="polite">{msg}</div>}
      {error && (
        <div>
          <div className="error-banner" role="alert">{error}</div>
          <button type="button" className="btn-ghost" onClick={() => load(page)}>
            تلاش مجدد
          </button>
        </div>
      )}

      {loading ? (
        <div className="loading">در حال دریافت...</div>
      ) : items.length === 0 ? (
        <div className="empty">موردی نیست.</div>
      ) : (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                {columns.map((c) => (
                  <th key={c.key}>{c.label}</th>
                ))}
                {(canEdit || canDelete || detailPath) && <th>عملیات</th>}
              </tr>
            </thead>
            <tbody>
              {items.map((row) => (
                <tr key={row.id}>
                  {columns.map((c, i) => (
                    <td key={c.key}>
                      {i === 0 && detailPath ? (
                        <Link to={detailPath(row.id)}>{c.render ? c.render(row) : String(row[c.key] ?? "-")}</Link>
                      ) : c.render ? (
                        c.render(row)
                      ) : (
                        String(row[c.key] ?? "-")
                      )}
                    </td>
                  ))}
                  {(canEdit || canDelete || detailPath) && (
                    <td>
                      {canEdit && (
                        <button type="button" className="btn-secondary btn-sm" onClick={() => openEdit(row)}>
                          ویرایش
                        </button>
                      )}
                      {canDelete && (
                        <button type="button" className="btn-danger btn-sm" onClick={() => remove(row)}>
                          حذف
                        </button>
                      )}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="pager">
        <button type="button" disabled={page <= 1 || loading} onClick={() => load(page - 1)}>
          قبلی
        </button>
        <span>
          صفحه {faN(page)} از {faN(totalPages)} (مجموع {faN(count)})
        </span>
        <button type="button" disabled={page >= totalPages || loading} onClick={() => load(page + 1)}>
          بعدی
        </button>
      </div>

      {showForm && (
        <FormModal
          title={`${editing ? "ویرایش" : "جدید"} — ${title}`}
          busy={busy}
          onClose={() => setShowForm(false)}
        >
          <form onSubmit={submit}>
              {formFields.map((f) => (
                <label key={f.name}>
                  {f.label}
                  {f.type === "select" ? (
                    f.optionsUrl ? (
                      <ModelSelect
                        value={form[f.name] ?? ""}
                        onChange={(v) => handleSelectChange(f, v)}
                        endpoint={f.optionsUrl}
                        labelOf={f.labelOf || ((o) => o.name || o.title || o.id)}
                        placeholder={f.placeholder || "جست‌وجو و انتخاب..."}
                        required={!!f.required}
                        ariaLabel={f.label}
                        serverSearch={!!f.serverSearch}
                        params={linkedPair && f.name === "vehicle" && form.customer ? { customer: form.customer } : {}}
                        disabled={linkedPair && f.name === "customer" && !!ownerLock}
                        lockedLabel={linkedPair && f.name === "customer" ? ownerLock?.label || null : null}
                      />
                    ) : (
                    <select
                      value={form[f.name] ?? ""}
                      onChange={(e) => setForm({ ...form, [f.name]: e.target.value })}
                      required={!!f.required}
                    >
                      <option value="">انتخاب...</option>
                      {(f.options || options[f.name] || []).map((o) =>
                        Array.isArray(o) ? (
                          <option key={o[0]} value={o[0]}>
                            {o[1]}
                          </option>
                        ) : (
                          <option key={o.id} value={o.id}>
                            {f.labelOf ? f.labelOf(o) : (o.name || o.title || o.id)}
                          </option>
                        )
                      )}
                    </select>
                    )
                  ) : f.type === "textarea" ? (
                    <textarea
                      value={form[f.name] ?? ""}
                      onChange={(e) => setForm({ ...form, [f.name]: e.target.value })}
                      required={!!f.required}
                    />
                  ) : (
                    <input
                      type={f.type || "text"}
                      value={form[f.name] ?? ""}
                      onChange={(e) => setForm({ ...form, [f.name]: e.target.value })}
                      required={!!f.required}
                      placeholder={f.placeholder || ""}
                    />
                  )}
                </label>
              ))}
              <div className="modal-actions">
                <button type="submit" className={busy ? "btn-loading" : ""} disabled={busy}>
                  {busy ? "در حال ثبت..." : "ثبت"}
                </button>
                <button type="button" className="btn-ghost" onClick={() => setShowForm(false)} disabled={busy}>
                  انصراف
                </button>
              </div>
            </form>
        </FormModal>
      )}
      <ConfirmDialog
        open={!!pendingDelete}
        title="حذف رکورد"
        body={pendingDelete ? `«${pendingDelete[columns[0]?.key] ?? pendingDelete.id}» حذف شود؟ این عمل قابل بازگشت نیست.` : ""}
        confirmLabel="حذف"
        danger
        busy={deleting}
        onConfirm={doRemove}
        onCancel={() => { setPendingDelete(null); if (openerRef.current?.focus) openerRef.current.focus(); }}
      />
    </div>
  );
}
