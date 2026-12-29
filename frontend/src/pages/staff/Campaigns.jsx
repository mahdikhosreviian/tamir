import CrudPage from "../../components/data/CrudPage";
import { relSegment } from "../../components/data/relOptions";

export default function CampaignsPage() {
  return (
    <CrudPage
      title="کمپین‌ها"
      endpoint="/engage/campaigns/"
      detailPath={(id) => `/campaigns/${id}`}
      columns={[
        { key: "title", label: "عنوان" },
        { key: "channel", label: "کانال" },
        { key: "status", label: "وضعیت" },
      ]}
      formFields={[
        { name: "title", label: "عنوان", required: true },
        { name: "description", label: "شرح" },
        relSegment(),
        {
          name: "channel", label: "کانال", type: "select",
          options: [["sms", "پیامک"], ["telegram", "تلگرام"], ["bale", "بله"], ["web", "وب"]],
        },
        { name: "offer", label: "پیشنهاد/تخفیف" },
      ]}
    />
  );
}
