import CrudPage from "../../components/data/CrudPage";
import { relInvoice } from "../../components/data/relOptions";
import { faDate, faDateTime } from "../../utils/format";

export function PaymentsPage() {
  return (
    <CrudPage
      title="پرداخت‌ها"
      endpoint="/finance/payments/"
      columns={[
        { key: "invoice", label: "فاکتور" },
        { key: "amount", label: "مبلغ" },
        { key: "method", label: "روش" },
        { key: "created_at", label: "زمان", render: (r) => faDateTime(r.created_at) },
      ]}
      formFields={[
        relInvoice(),
        { name: "amount", label: "مبلغ", type: "number", required: true },
        {
          name: "method", label: "روش", type: "select",
          options: [["card", "کارت"], ["cash", "نقد"], ["transfer", "انتقال"], ["online", "آنلاین"]],
        },
        { name: "key", label: "کلید یکتایی (اختیاری)" },
      ]}
      canEdit={false}
      canDelete={false}
      note="پرداخت حذف/ویرایش نمی‌شود (سند مالی)."
    />
  );
}

const EXP_CATS = [
  ["rent", "اجاره"], ["utilities", "آب/برق/اینترنت"], ["tools", "ابزار"],
  ["salary", "حقوق"], ["parts", "قطعات"], ["transport", "حمل‌ونقل"],
  ["maintenance", "تعمیرات"], ["other", "سایر"],
];

export function ExpensesPage() {
  return (
    <CrudPage
      title="هزینه‌ها"
      endpoint="/finance/expenses/"
      columns={[
        { key: "category", label: "دسته" },
        { key: "amount", label: "مبلغ" },
        { key: "date", label: "تاریخ", render: (r) => faDate(r.date) },
        { key: "description", label: "شرح" },
      ]}
      formFields={[
        { name: "category", label: "دسته", type: "select", options: EXP_CATS, required: true },
        { name: "amount", label: "مبلغ", type: "number", required: true },
        { name: "date", label: "تاریخ", type: "date", required: true },
        { name: "description", label: "شرح" },
      ]}
    />
  );
}
