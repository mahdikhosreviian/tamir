export const RECEPTION_STATUS_FA = {
  reception: "پذیرش",
  diagnosis: "تشخیص",
  repair: "در حال تعمیر",
  waiting_part: "منتظر قطعه",
  waiting_lathe: "در انتظار تراشکار",
  lathe: "تراشکاری",
  testing: "تست نهایی",
  ready: "آماده تحویل",
  delivered: "تحویل شده",
};

export const REPAIR_STATUS_FA = {
  waiting: "منتظر شروع",
  in_progress: "در حال انجام",
  waiting_part: "منتظر قطعه",
  waiting_lathe: "در انتظار تراشکار",
  done: "تعمیر انجام شد",
  testing: "در حال تست",
  ready: "آماده تحویل",
  delivered: "تحویل شد",
};

export default function StatusPill({ status, label }) {
  return (
    <span className="status-pill" data-status={status}>
      {label || RECEPTION_STATUS_FA[status] || REPAIR_STATUS_FA[status] || status}
    </span>
  );
}
