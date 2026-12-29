import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import api from "../../services/api";

// دستور تعمیر دیگر صفحه مستقل ندارد؛ همه‌چیز در پرونده واحد پذیرش است.
export default function RepairDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    api
      .get(`/repair-orders/${id}/`)
      .then((res) => {
        if (!alive) return;
        if (res.data?.reception) navigate(`/receptions/${res.data.reception}`, { replace: true });
        else setError("این دستور تعمیر به پذیرشی متصل نیست.");
      })
      .catch(() => alive && setError("دریافت دستور تعمیر ممکن نشد."));
    return () => {
      alive = false;
    };
  }, [id, navigate]);

  if (error) {
    return (
      <div className="page">
        <div className="error-banner">{error}</div>
        <Link className="btn btn-ghost" to="/repairs">تعمیرهای فعال</Link>
      </div>
    );
  }
  return <div className="loading">در حال انتقال به پرونده خودرو...</div>;
}
