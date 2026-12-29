import { useState } from "react";
import CrudPage from "../../components/data/CrudPage";
import { relCustomer } from "../../components/data/relOptions";

export default function VehiclesPage() {
  const [customer, setCustomer] = useState("");
  const [applied, setApplied] = useState("");

  return (
    <div>
      <div className="toolbar">
        <form
          className="search-form"
          onSubmit={(e) => {
            e.preventDefault();
            setApplied(customer.trim());
          }}
        >
          <input
            value={customer}
            onChange={(e) => setCustomer(e.target.value)}
            placeholder="فیلتر کد مشتری (خالی = همه)"
            inputMode="numeric"
            aria-label="فیلتر مشتری"
          />
          <button type="submit">اعمال</button>
        </form>
      </div>
      <CrudPage
        key={applied || "all"}
        title="خودروها"
        endpoint={applied ? `/vehicles/?customer=${applied}` : "/vehicles/"}
        detailPath={(id) => `/vehicles/${id}`}
        serverSearch
        searchPlaceholder="برند، مدل، پلاک، VIN..."
        columns={[
          { key: "brand", label: "برند" },
          { key: "model", label: "مدل" },
          { key: "plate", label: "پلاک" },
          { key: "current_km", label: "کیلومتر" },
          { key: "status", label: "وضعیت" },
        ]}
        formFields={[
          relCustomer(),
          { name: "brand", label: "برند", required: true },
          { name: "model", label: "مدل", required: true },
          { name: "plate", label: "پلاک" },
          { name: "vin", label: "VIN" },
          { name: "year", label: "سال", type: "number" },
          { name: "color", label: "رنگ" },
        ]}
      />
    </div>
  );
}
