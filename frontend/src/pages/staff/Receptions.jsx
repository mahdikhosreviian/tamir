import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import CrudPage from "../../components/data/CrudPage";
import { relCustomer, relVehicle } from "../../components/data/relOptions";
import FindingsPage from "./Findings";
import EstimatesTab from "./Estimates";
import WorkshopSheet from "../../components/data/WorkshopSheet";

const STATUS = [
  ["reception", "پذیرش"],
  ["diagnosis", "تشخیص"],
  ["repair", "در حال تعمیر"],
  ["waiting_part", "منتظر قطعه"],
  ["waiting_lathe", "در انتظار تراشکار"],
  ["testing", "تست نهایی"],
  ["ready", "آماده تحویل"],
  ["delivered", "تحویل شده"],
];

function ReceptionList() {
  return (
    <CrudPage
      title="پذیرش‌ها"
      endpoint="/receptions/"
      detailPath={(id) => `/receptions/${id}`}
      canCreate={false}
      note="ثبت جدید فقط از «برگه کار خودرو» بالای صفحه."
      filters={[{ name: "status", label: "وضعیت", options: STATUS }]}
      columns={[
        { key: "number", label: "شماره" },
        { key: "problem", label: "مشکل" },
        { key: "status_label", label: "وضعیت" },
        { key: "priority", label: "اولویت" },
      ]}
      formFields={[
        relCustomer(),
        relVehicle({ required: true }),
        { name: "km", label: "کیلومتر", type: "number", required: true },
        { name: "problem", label: "شرح مشکل", type: "textarea", required: true },
        {
          name: "priority", label: "اولویت", type: "select",
          options: [["low", "کم"], ["normal", "عادی"], ["high", "زیاد"], ["urgent", "فوری"]],
        },
      ]}
    />
  );
}

// پذیرش + کارشناسی/عیب‌یابی + برآورد — ye flow, ye safhe (tab).
export default function ReceptionsPage() {
  const [params, setParams] = useSearchParams();
  const [sheet, setSheet] = useState(false);
  const tab = params.get("tab") === "insp" ? "insp" : params.get("tab") === "est" ? "est" : "rec";

  return (
    <div>
      <div className="page" style={{ paddingBottom: 0 }}>
        <div className="toolbar" role="tablist" aria-label="پذیرش و کارشناسی">
          <button
            type="button" role="tab" aria-selected={tab === "rec"}
            className={tab === "rec" ? "btn-primary" : "btn-ghost"}
            onClick={() => setParams({})}
          >
            پذیرش‌ها
          </button>
          <button
            type="button" role="tab" aria-selected={tab === "insp"}
            className={tab === "insp" ? "btn-primary" : "btn-ghost"}
            onClick={() => setParams({ tab: "insp" })}
          >
            بازرسی‌ها
          </button>
          <button
            type="button" role="tab" aria-selected={tab === "est"}
            className={tab === "est" ? "btn-primary" : "btn-ghost"}
            onClick={() => setParams({ tab: "est" })}
          >
            برآورد و اجرت
          </button>
          <button type="button" className="btn-primary" onClick={() => setSheet(true)}>
            برگه کار خودرو
          </button>
        </div>
      </div>
      {tab === "rec" ? <ReceptionList /> : tab === "insp" ? <FindingsPage /> : <EstimatesTab />}
      {sheet && <WorkshopSheet onClose={() => setSheet(false)} />}
    </div>
  );
}
