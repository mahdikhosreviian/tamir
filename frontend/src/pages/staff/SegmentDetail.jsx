import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import api from "../../services/api";

const faN = (v) => Number(v || 0).toLocaleString("fa-IR");

export default function SegmentDetail() {
  const { id } = useParams();
  const [seg, setSeg] = useState(null);
  const [result, setResult] = useState(null);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api
      .get(`/engage/segments/${id}/`)
      .then((r) => setSeg(r.data))
      .catch(() => setMsg("دریافت بخش ممکن نشد."));
  }, [id]);

  const evaluate = async () => {
    if (busy) return;
    setBusy(true);
    setMsg("");
    try {
      const r = await api.get(`/engage/segments/${id}/evaluate/`);
      setResult(r.data);
    } catch {
      setMsg("ارزیابی ممکن نشد.");
    } finally {
      setBusy(false);
    }
  };

  if (!seg && !msg) return <div className="loading">در حال دریافت...</div>;

  return (
    <div className="page">
      <h1>بخش: {seg?.name || ""}</h1>
      {msg && <div className="card">{msg}</div>}
      <div className="card">
        <button type="button" disabled={busy} onClick={evaluate}>
          ارزیابی اعضا
        </button>
        {result && (
          <div>
            تعداد: <strong>{faN(result.count)}</strong>
          </div>
        )}
      </div>
    </div>
  );
}
