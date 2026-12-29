import CrudPage from "../../components/data/CrudPage";

export default function SegmentsPage() {
  return (
    <CrudPage
      title="بخش‌بندی مشتریان"
      endpoint="/engage/segments/"
      detailPath={(id) => `/segments/${id}`}
      columns={[{ key: "name", label: "نام" }]}
      formFields={[{ name: "name", label: "نام", required: true }]}
    />
  );
}
