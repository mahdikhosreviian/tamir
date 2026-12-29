import CrudPage from "../../components/data/CrudPage";
import { relSupplier } from "../../components/data/relOptions";

const STATUS = [
  ["draft", "پیش‌نویس"],
  ["ordered", "سفارش شد"],
  ["partial", "جزئی"],
  ["received", "تحویل شد"],
  ["cancelled", "لغو شده"],
];

export default function PurchasesPage() {
  return (
    <CrudPage
      title="خرید قطعات"
      endpoint="/inventory/orders/"
      detailPath={(id) => `/purchases/${id}`}
      filters={[{ name: "status", label: "وضعیت", options: STATUS }]}
      columns={[
        { key: "id", label: "کد" },
        { key: "status", label: "وضعیت" },
        { key: "expected_date", label: "تحویل موردانتظار" },
      ]}
      formFields={[
        relSupplier(),
        { name: "expected_date", label: "تاریخ تحویل", type: "date" },
      ]}
    />
  );
}
