import CrudPage from "../../components/data/CrudPage";
import { relReception, relVehicle } from "../../components/data/relOptions";

export default function FindingsPage() {
  return (
    <div>
      <CrudPage
        title="بازرسی‌ها"
        endpoint="/inspections/"
        canCreate={false}
        note="ثبت جدید فقط از «برگه کار خودرو» (تب پذیرش‌ها)."
        columns={[
          { key: "id", label: "کد" },
          { key: "vehicle", label: "خودرو" },
          { key: "note", label: "یادداشت" },
        ]}
        formFields={[
          relVehicle({ required: true }),
          relReception(),
          { name: "note", label: "یادداشت", type: "textarea" },
        ]}
      />
    </div>
  );
}
