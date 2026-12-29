// ابزارهای نمایش فارسی: عدد، مبلغ و تاریخ شمسی.
// مرورگرهای مدرن با locale «fa-IR» تقویم جلالی را خودکار انتخاب می‌کنند.

export const faNum = (v) => Number(v || 0).toLocaleString("fa-IR");

export const faMoney = (v) => `${faNum(v)} تومان`;

const parseDate = (v) => {
  if (!v) return null;
  if (v instanceof Date) return Number.isNaN(v.getTime()) ? null : v;
  const s = String(v).trim();
  // تاریخ خالص (YYYY-MM-DD) را به وقت محلی بخوان تا یک روز جابه‌جا نشود.
  const d = new Date(s.length === 10 ? `${s}T00:00:00` : s);
  return Number.isNaN(d.getTime()) ? null : d;
};

export const faDate = (v) => {
  const d = parseDate(v);
  return d ? d.toLocaleDateString("fa-IR") : v || "-";
};

export const faDateTime = (v) => {
  const d = parseDate(v);
  return d
    ? d.toLocaleString("fa-IR", { dateStyle: "short", timeStyle: "short" })
    : v || "-";
};
