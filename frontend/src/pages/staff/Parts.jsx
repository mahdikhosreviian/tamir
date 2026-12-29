import CrudPage from "../../components/data/CrudPage";
import { useAuth } from "../../context/AuthContext";

export default function PartsPage() {
  const { userType } = useAuth();
  const isOwner = userType === "owner";

  return (
    <CrudPage
      title="موجودی قطعات"
      endpoint="/inventory/parts/"
      serverSearch
      searchPlaceholder="نام، برند، شماره فنی..."
      columns={[
        { key: "name", label: "نام" },
        { key: "brand", label: "برند" },
        { key: "sale_price", label: "فروش" },
        { key: "stock", label: "موجودی" },
      ]}
      formFields={[
        { name: "name", label: "نام", required: true },
        { name: "brand", label: "برند" },
        { name: "part_number", label: "شماره فنی" },
        { name: "unit", label: "واحد" },
        ...(isOwner
          ? [
              { name: "purchase_price", label: "قیمت خرید", type: "number" },
              { name: "sale_price", label: "قیمت فروش", type: "number" },
              { name: "trade_price", label: "قیمت صنفی", type: "number" },
            ]
          : []),
        { name: "min_stock", label: "حداقل موجودی", type: "number" },
        { name: "location", label: "قفسه" },
      ]}
      canCreate={isOwner}
      canEdit
      canDelete={isOwner}
    />
  );
}
