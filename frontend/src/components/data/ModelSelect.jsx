import { useEffect, useRef, useState } from "react";
import api from "../../services/api";

// سلکت جست‌وجوشونده برای رکوردهای واقعی (مشتری/خودرو/پذیرش/...).
// به‌جای تایپ «کد»: نام/موبایل/پلاک را جست‌وجو کن، رکورد را انتخاب کن.
// serverSearch=true → جست‌وجوی سروری (?search=)؛ وگرنه ۲۰۰ تای اول + فیلتر محلی.
export default function ModelSelect({
  value, onChange, endpoint, labelOf, placeholder = "جست‌وجو و انتخاب...",
  required = false, ariaLabel = "انتخاب", serverSearch = false,
  params = {}, disabled = false, lockedLabel = null,
}) {
  const [options, setOptions] = useState([]);
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const timer = useRef(null);
  const paramsKey = JSON.stringify(params);

  const label = (o) => {
    try {
      return labelOf(o);
    } catch {
      return `#${o.id}`;
    }
  };

  const cleanParams = (extra = {}) => {
    const p = { page: 1, page_size: 200, ...JSON.parse(paramsKey), ...extra };
    Object.keys(p).forEach((k) => (p[k] === "" || p[k] === undefined || p[k] === null) && delete p[k]);
    return p;
  };

  const fetchAll = async () => {
    try {
      setLoading(true);
      setError("");
      const r = await api.get(endpoint, { params: cleanParams() });
      const d = r.data;
      setOptions(Array.isArray(d) ? d : d.results || []);
    } catch {
      setError("دریافت فهرست ممکن نشد.");
    } finally {
      setLoading(false);
    }
  };

  const searchServer = async (needle) => {
    try {
      setLoading(true);
      const r = await api.get(endpoint, { params: cleanParams({ search: needle }) });
      const d = r.data;
      setOptions(Array.isArray(d) ? d : d.results || []);
    } catch {
      // نگه‌داشتن نتایج قبلی + خطای آرام
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [endpoint, paramsKey]);

  useEffect(() => {
    if (!serverSearch) return;
    if (timer.current) window.clearTimeout(timer.current);
    const needle = q.trim();
    if (!needle) {
      fetchAll();
      return;
    }
    timer.current = window.setTimeout(() => searchServer(needle), 300);
    return () => window.clearTimeout(timer.current);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q]);

  const needle = q.trim();
  const visible = serverSearch || !needle
    ? options
    : options.filter((o) => label(o).includes(needle));

  if (lockedLabel) {
    return (
      <div>
        <select value={value ?? ""} disabled aria-label={ariaLabel}>
          <option value={value ?? ""}>{lockedLabel}</option>
        </select>
        <span className="tiny">مالک خودکار از روی خودرو انتخاب شد ✓</span>
      </div>
    );
  }

  return (
    <div>
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder="جست‌وجو (نام، موبایل، پلاک...)"
        aria-label="جست‌وجو در فهرست"
        disabled={disabled}
      />
      <select
        value={value ?? ""}
        onChange={(e) => onChange(e.target.value)}
        required={required}
        aria-label={ariaLabel}
        disabled={disabled || (loading && options.length === 0)}
      >
        <option value="">{loading ? "در حال دریافت..." : placeholder}</option>
        {visible.map((o) => (
          <option key={o.id} value={o.id}>
            {label(o)}
          </option>
        ))}
      </select>
      {error && <span className="tiny">{error}</span>}
      {!serverSearch && options.length >= 200 && (
        <span className="tiny">فقط ۲۰۰ تای اول — دقیق‌تر جست‌وجو کنید.</span>
      )}
    </div>
  );
}
