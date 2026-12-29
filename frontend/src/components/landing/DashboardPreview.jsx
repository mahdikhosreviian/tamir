import { Link } from "react-router-dom";

// DashboardPreview mesle oil — preview داشبورد tamir
export default function DashboardPreview() {
  return (
    <section className="preview" aria-label="پیش‌نمایش داشبورد">
      <h2>داشبورد امروز تعمیرگاه</h2>
      <p>خودروهای داخل، تعمیرهای فعال، منتظر قطعه، تست نهایی، آماده تحویل، درآمد و دریافتی امروز.</p>
      <Link className="btn btn-primary" to="/dashboard">مشاهده داشبورد</Link>
    </section>
  );
}
