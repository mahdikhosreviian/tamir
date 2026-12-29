// انتخاب رکورد (مشتری/خودرو/...) برای فرم‌های CrudPage.
// به‌جای «کد»: جست‌وجو با نام/موبایل/پلاک + انتخاب. خروجی همیشه id است.
export const relCustomer = (extra = {}) => ({
  name: "customer", label: "مشتری", type: "select", required: true,
  optionsUrl: "/customers/", serverSearch: true,
  labelOf: (o) => `${o.name} • ${o.mobile}`,
  placeholder: "جست‌وجو نام/موبایل...",
  ...extra,
});

export const relVehicle = (extra = {}) => ({
  name: "vehicle", label: "خودرو", type: "select",
  optionsUrl: "/vehicles/", serverSearch: true,
  labelOf: (o) => `${o.brand || ""} ${o.model || ""} • ${o.plate || `#${o.id}`}`,
  placeholder: "جست‌وجو برند/مدل/پلاک...",
  ...extra,
});

export const relReception = (extra = {}) => ({
  name: "reception", label: "پذیرش", type: "select",
  optionsUrl: "/receptions/",
  labelOf: (o) => `${o.number || `#${o.id}`} • ${o.status || ""}`,
  placeholder: "انتخاب پذیرش...",
  ...extra,
});

export const relInvoice = (extra = {}) => ({
  name: "invoice", label: "فاکتور", type: "select", required: true,
  optionsUrl: "/finance/invoices/",
  labelOf: (o) => `${o.number || `#${o.id}`} • ${Number(o.total || 0).toLocaleString("fa-IR")}`,
  placeholder: "انتخاب فاکتور...",
  ...extra,
});

export const relSupplier = (extra = {}) => ({
  name: "supplier", label: "تأمین‌کننده", type: "select", required: true,
  optionsUrl: "/inventory/suppliers/", serverSearch: true,
  labelOf: (o) => `${o.name}${o.phone ? ` • ${o.phone}` : ""}`,
  placeholder: "جست‌وجو نام...",
  ...extra,
});

export const relSegment = (extra = {}) => ({
  name: "segment", label: "بخش مشتریان", type: "select",
  optionsUrl: "/engage/segments/",
  labelOf: (o) => o.name,
  placeholder: "انتخاب بخش...",
  ...extra,
});

export const relPart = (extra = {}) => ({
  name: "part", label: "قطعه", type: "select", required: true,
  optionsUrl: "/inventory/parts/", serverSearch: true,
  labelOf: (o) => `${o.name} • موجودی ${Number(o.stock ?? 0).toLocaleString("fa-IR")}`,
  placeholder: "جست‌وجو نام قطعه...",
  ...extra,
});

export const relAccount = (extra = {}) => ({
  name: "account", label: "حساب وفاداری", type: "select", required: true,
  optionsUrl: "/engage/accounts/",
  labelOf: (o) => `حساب #${o.id} • ${Number(o.points ?? 0).toLocaleString("fa-IR")} امتیاز`,
  placeholder: "انتخاب حساب...",
  ...extra,
});
