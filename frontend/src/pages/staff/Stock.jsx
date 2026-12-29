import CrudPage from "../../components/data/CrudPage";
import { faDateTime } from "../../utils/format";

export function CategoriesPage() {
  return (
    <CrudPage
      title="دسته‌بندی قطعات"
      endpoint="/inventory/categories/"
      serverSearch
      searchPlaceholder="نام دسته..."
      columns={[{ key: "name", label: "نام" }]}
      formFields={[{ name: "name", label: "نام", required: true }]}
    />
  );
}

export function SuppliersPage() {
  return (
    <CrudPage
      title="تأمین‌کنندگان"
      endpoint="/inventory/suppliers/"
      serverSearch
      searchPlaceholder="نام، تلفن..."
      columns={[
        { key: "name", label: "نام" },
        { key: "phone", label: "تلفن" },
        { key: "address", label: "آدرس" },
      ]}
      formFields={[
        { name: "name", label: "نام", required: true },
        { name: "phone", label: "تلفن" },
        { name: "address", label: "آدرس", type: "textarea" },
        { name: "notes", label: "یادداشت" },
      ]}
    />
  );
}

export function TransactionsPage() {
  return (
    <CrudPage
      title="گردش موجودی"
      endpoint="/inventory/transactions/"
      canCreate={false}
      canEdit={false}
      canDelete={false}
      columns={[
        { key: "part_name", label: "قطعه" },
        { key: "kind", label: "نوع" },
        { key: "qty", label: "تعداد" },
        { key: "after", label: "موجودی بعد" },
        { key: "created_at", label: "زمان", render: (r) => faDateTime(r.created_at) },
      ]}
      note="فقط خواندنی — گردش از خرید/مصرف ساخته می‌شود."
    />
  );
}

export function PriceHistoryPage() {
  return (
    <CrudPage
      title="سوابق تغییر قیمت"
      endpoint="/inventory/price-history/"
      canCreate={false}
      canEdit={false}
      canDelete={false}
      columns={[
        { key: "part_name", label: "قطعه" },
        { key: "purchase_price", label: "خرید" },
        { key: "sale_price", label: "فروش" },
        { key: "trade_price", label: "صنفی" },
        { key: "created_at", label: "زمان", render: (r) => faDateTime(r.created_at) },
      ]}
      note="فقط خواندنی — با هر تغییر قیمت قطعه ثبت می‌شود."
    />
  );
}
