import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Car,
  Bell,
  AlertTriangle,
  TrendingUp,
  Wallet,
  Receipt,
  RefreshCw,
  Plus,
  ClipboardList,
  Hammer,
  Wrench,
  Users,
} from "lucide-react";

import api from "../services/api";
import { useAuth } from "../context/AuthContext";

// Dashboard tamir — SAKHTAR mesle oil Dashboard (sections) vali DATA az API tamir.
// Backend: /api/v1/ + Token auth (8001). Hich backend avaz nashode.
// Role-aware: apprentice hich API mali nemizane (finance OwnerOnly) — faghat ops.
export default function Dashboard() {
  const { user, userType } = useAuth();
  const navigate = useNavigate();
  const isOwner = userType === "owner";

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const faN = (v) => Number(v || 0).toLocaleString("fa-IR");
  const faM = (v) => `${faN(v)} تومان`;
  // Tarikh emrooz Tehran (na UTC) + namayesh Jalali (fa-IR).
  const tehranToday = () =>
    new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Tehran" }).format(new Date());
  const faDate = (iso) => {
    if (!iso) return "-";
    const d = new Date(`${iso}T00:00:00`);
    return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("fa-IR");
  };

  const load = async () => {
    try {
      setLoading(true);
      setError("");
      const get = (p) => api.get(p).then((r) => r.data);
      // Ops APIs (staff: owner + apprentice) — hamishe.
      // «تعمیرهای فعال» yek manba-e vahed baraye saf-e kar-e emrooz ast.
      const [rec, act, stk, appt] = await Promise.all([
        get("/receptions/?page_size=100"),
        get("/receptions/active/?ordering=-updated_at&page_size=200"),
        get("/inventory/parts/?low=1"),
        get("/appointments/?page_size=100"),
      ]);

      // Finance APIs (OwnerOnly) — faghat malek. Shagerd aslan sedash nemizane.
      let fin = null;
      let inv = { results: [] };
      let newDebt = null;
      if (isOwner) {
        try {
          [fin, inv] = await Promise.all([
            get("/finance/summary/"),
            get("/finance/invoices/?page_size=5"),
          ]);
        } catch (e) {
          if (e.response?.status === 403) {
            setError("دسترسی مالی فقط برای مالک است.");
          } else if (!e.response) {
            setError("سرور در دسترس نیست؛ اتصال را بررسی کنید.");
          } else {
            setError("دریافت اطلاعات مالی با خطا مواجه شد.");
          }
        }
        try {
          const today = tehranToday();
          const all = await get("/finance/invoices/?page_size=100");
          newDebt = 0;
          (all.results || []).forEach((i) => {
            if ((i.created_at || "").slice(0, 10) === today) {
              newDebt += i.total - (i.paid_amount || 0);
            }
          });
        } catch {
          // ignore — bedehi emrooz ekhtiari
        }
      }

      const R = rec.results || [];
      const A = act.results || [];
      const inShop = R.filter((r) => r.status !== "delivered").length;
      const cnt = (s) => A.filter((r) => r.status === s).length;
      const activeCount = A.filter((r) =>
        ["reception", "diagnosis", "repair", "waiting_part", "waiting_lathe", "lathe", "testing"].includes(r.status)
      ).length;

      const todayStr = tehranToday();
      const todaysAppt = (appt.results || []).filter((a) => (a.date || "") === todayStr);
      const upcomingAppt = (appt.results || [])
        .filter((a) => (a.date || "") >= todayStr && a.status !== "rejected" && a.status !== "done")
        .sort((x, y) => `${x.date} ${x.time || ""}`.localeCompare(`${y.date} ${y.time || ""}`))
        .slice(0, 5);

      const vlabel = (row) => {
        const v = row.vehicle || {};
        return `${v.label || `${v.brand || ""} ${v.model || ""}`.trim()}${v.plate ? ` • ${v.plate}` : ""}`;
      };

      setData({
        kpis: {
          cars_in_shop: inShop,
          active_repairs: activeCount,
          waiting_diagnosis: cnt("diagnosis"),
          waiting_part: cnt("waiting_part"),
          waiting_lathe: cnt("waiting_lathe"),
          lathe: cnt("lathe"),
          testing: cnt("testing"),
          ready_delivery: cnt("ready"),
          today_receptions: R.filter((r) => (r.created_at || "").slice(0, 10) === todayStr).length,
          today_appointments: todaysAppt.length,
          // Mali: faghat malek (shagerd null = namayesh dade nemishe, na sefr jali).
          income_today: fin ? fin.received_today : null,
          received_today: fin ? fin.received_today : null,
          new_debt_today: newDebt,
          expense_today: fin ? fin.expense_today : null,
          profit_today: fin ? fin.profit_today : null,
        },
        waiting_part_list: A.filter((r) => r.status === "waiting_part")
          .slice(0, 5)
          .map((r) => ({
            rid: r.id,
            id: r.number || `REC-${r.id}`,
            vehicle: vlabel(r),
            part: r.waiting?.part_name || "قطعه نامشخص",
            reason: r.waiting?.reason || "",
            eta: r.waiting?.part_eta || null,
          })),
        testing_list: A.filter((r) => r.status === "testing")
          .slice(0, 5)
          .map((r) => ({
            rid: r.id,
            id: r.number || `REC-${r.id}`,
            vehicle: vlabel(r),
            last: r.last_operation?.text || "",
          })),
        ready_list: A.filter((r) => r.status === "ready")
          .slice(0, 5)
          .map((r) => ({ rid: r.id, id: r.number || `REC-${r.id}`, vehicle: vlabel(r) })),
        recent_invoices: (inv.results || []).map((i) => ({
          no: i.number || `INV-${i.id}`,
          total: i.total,
          status: i.balance === 0 ? "paid" : i.paid_amount > 0 ? "partial" : "unpaid",
        })),
        upcoming_appointments: upcomingAppt.map((a) => ({
          id: a.id,
          when: `${faDate(a.date)} • ${a.time || ""}`,
          customer: a.customer_name || `#${a.customer}`,
          service: a.service,
          status: a.status,
        })),
        low_stock: (stk.results || []).map((p) => ({ name: p.name, stock: p.stock })),
      });
    } catch (err) {
      console.error(err);
      if (err.response?.status === 403) {
        setError("دسترسی مالک لازم است.");
      } else if (!err.response) {
        setError("سرور در دسترس نیست؛ اتصال را بررسی کنید.");
      } else {
        setError("دریافت اطلاعات داشبورد با خطا مواجه شد.");
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) {
    return (
      <motion.div className="loading" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <RefreshCw size={28} />
        <span>در حال دریافت اطلاعات...</span>
      </motion.div>
    );
  }

  // خطای کامل: صفر جعلی نشان نده — خطا + تلاش مجدد.
  if (error && !data) {
    return (
      <div className="page">
        <h1>داشبورد</h1>
        <div className="error-banner">{error}</div>
        <button onClick={load} type="button">
          <RefreshCw size={17} />
          <span>تلاش مجدد</span>
        </button>
      </div>
    );
  }

  const k = data?.kpis || {};

  // Mali — faghat malek (shagerd aslan nemibine).
  const financial = isOwner
    ? [
        { title: "درآمد امروز", value: k.income_today, icon: Wallet, cls: "revenue", to: "/payments" },
        { title: "هزینه امروز", value: k.expense_today, icon: Receipt, cls: "expenses", to: "/expenses" },
        { title: "سود تقریبی امروز", value: k.profit_today, icon: TrendingUp, cls: "profit", to: "/reports" },
      ]
    : [];

  // Ops — hame (malek + shagerd). Har card yek voroodi-e clickable be safhe-e marboot.
  const stats = [
    { title: "خودروهای داخل تعمیرگاه", value: k.cars_in_shop, icon: Car, to: "/receptions" },
    { title: "تعمیرهای فعال", value: k.active_repairs, icon: Hammer, to: "/repairs" },
    { title: "منتظر تشخیص", value: k.waiting_diagnosis, icon: Bell, to: "/repairs?status=diagnosis" },
    { title: "منتظر قطعه", value: k.waiting_part, icon: AlertTriangle, to: "/repairs?status=waiting_part" },
    { title: "در انتظار تراشکار", value: k.waiting_lathe, icon: Wrench, to: "/repairs?status=waiting_lathe" },
    { title: "در تراشکاری", value: k.lathe, icon: Wrench, to: "/repairs?status=lathe" },
    { title: "در تست نهایی", value: k.testing, icon: ClipboardList, to: "/repairs?status=testing" },
    { title: "آماده تحویل", value: k.ready_delivery, icon: Car, to: "/repairs?status=ready" },
    { title: "پذیرش امروز", value: k.today_receptions, icon: ClipboardList, to: "/receptions" },
    { title: "نوبت‌های امروز", value: k.today_appointments, icon: Bell, to: "/appointments" },
  ];
  const moneyStats = isOwner
    ? [
        { title: "دریافتی امروز", value: k.received_today, icon: Wallet, money: true, to: "/payments" },
        { title: "بدهی جدید امروز", value: k.new_debt_today, icon: Receipt, money: true, to: "/debts" },
      ]
    : [];

  // Quick actions — navigation vagheyi (na scroll). Role-aware.
  const quickActions = isOwner
    ? [
        { t: "پذیرش جدید", icon: Plus, to: "/receptions" },
        { t: "مشتری جدید", icon: Users, to: "/customers" },
        { t: "ثبت پرداخت", icon: Wallet, to: "/payments" },
        { t: "تعمیرهای فعال", icon: Hammer, to: "/repairs" },
      ]
    : [
        { t: "پذیرش‌ها", icon: ClipboardList, to: "/receptions" },
        { t: "خودروها", icon: Car, to: "/vehicles" },
        { t: "تعمیرهای فعال", icon: Hammer, to: "/repairs" },
        { t: "نوبت‌ها", icon: Bell, to: "/appointments" },
      ];

  return (
    <div className="page">
      {/* Header mesle oil */}
      <motion.div initial={{ opacity: 0, y: -15 }} animate={{ opacity: 1, y: 0 }}>
        <h1>سلام، {user?.username || (isOwner ? "مالک" : "همکار")} 👋</h1>
        <p>نمای امروز • {new Date().toLocaleDateString("fa-IR")}{!isOwner ? " • حالت شاگرد (بدون مالی)" : ""}</p>
        <button onClick={load} type="button" disabled={loading}>
          <RefreshCw size={17} />
          <span>بروزرسانی</span>
        </button>
      </motion.div>

      {error && <div className="error-banner">{error}</div>}

      {/* Financial — faghat malek */}
      {isOwner && (
        <>
          <h2>وضعیت مالی</h2>
          <div className="kpi-grid">
            {financial.map((item, i) => (
              <motion.button
                key={item.title}
                type="button"
                className={`stat-card ${item.cls}`}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.08 }}
                whileHover={{ y: -4 }}
                onClick={() => navigate(item.to)}
                aria-label={`${item.title} — مشاهده جزئیات`}
                title="مشاهده جزئیات"
              >
                <item.icon size={21} />
                <span>{item.title}</span>
                <strong>{item.value == null ? "—" : faM(item.value)}</strong>
              </motion.button>
            ))}
          </div>
        </>
      )}

      {/* Stats — ops hame + mali faghat malek */}
      <h2>آمار {isOwner ? "سیستم" : "کار امروز"}</h2>
      <p className="tiny" style={{ marginTop: 0 }}>روی هر آمار بزنید تا فهرست همان بخش باز شود.</p>
      <div className="kpi-grid">
        {[...stats, ...moneyStats].map((item, i) => (
          <motion.button
            key={item.title}
            type="button"
            className="stat-card"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.06 }}
            whileHover={{ y: -4 }}
            onClick={() => navigate(item.to)}
            aria-label={`${item.title} — مشاهده جزئیات`}
            title="مشاهده جزئیات"
          >
            <item.icon size={21} />
            <span>{item.title}</span>
            <strong>{item.value == null ? "—" : item.money ? faM(item.value) : faN(item.value)}</strong>
          </motion.button>
        ))}
      </div>

      {/* Quick actions — navigation vagheyi be route (na scroll). */}
      <h2>اقدام سریع</h2>
      <div className="kpi-grid">
        {quickActions.map((a) => (
          <motion.button
            key={a.t}
            className="stat-card"
            whileHover={{ y: -4 }}
            onClick={() => navigate(a.to)}
            aria-label={a.t}
          >
            <a.icon size={21} />
            <span>{a.t}</span>
            <Plus size={16} />
          </motion.button>
        ))}
      </div>

      {/* Today ops + recent mesle oil */}
      <h2 id="sec-testing">در تست نهایی ({faN(data?.testing_list?.length)})</h2>
      <div className="card">
        {(data?.testing_list || []).map((a) => (
          <div key={a.id}>
            <strong>{a.id}</strong> • {a.vehicle}
            {a.last ? ` • ${a.last}` : ""} • <Link to={`/receptions/${a.rid}`}>ثبت نتیجه تست</Link>
          </div>
        ))}
        {(data?.testing_list || []).length === 0 && (
          <div className="empty">خودرویی در صف تست نهایی نیست.</div>
        )}
      </div>

      <h2 id="sec-waiting">منتظر قطعه ({faN(data?.waiting_part_list?.length)})</h2>
      <div className="card">
        {(data?.waiting_part_list || []).map((a) => (
          <div key={a.id}>
            <strong>{a.id}</strong> • {a.vehicle} • {a.part}
            {a.reason ? ` — ${a.reason}` : ""}
            {a.eta ? ` • تقریباً ${faDate(a.eta)}` : ""} •{" "}
            <Link to={`/receptions/${a.rid}`}>پرونده</Link>
          </div>
        ))}
        {(data?.waiting_part_list || []).length === 0 && (
          <div className="empty">خودرویی منتظر قطعه نیست. 🎉</div>
        )}
      </div>

      <h2 id="sec-ready">آماده تحویل ({faN(data?.ready_list?.length)})</h2>
      <div className="card">
        {(data?.ready_list || []).map((a) => (
          <div key={a.id}>
            <strong>{a.id}</strong> • {a.vehicle} •{" "}
            <Link to={`/receptions/${a.rid}`}>پرونده و تحویل</Link>
          </div>
        ))}
        {(data?.ready_list || []).length === 0 && (
          <div className="empty">خودروی آماده تحویلی نیست.</div>
        )}
      </div>

      <h2 id="sec-appt">نوبت‌های آینده</h2>
      <div className="card">
        {(data?.upcoming_appointments || []).map((a) => (
          <div key={a.id}>
            <strong>{a.when}</strong> • {a.customer} • {a.service} • {a.status}
          </div>
        ))}
        {(data?.upcoming_appointments || []).length === 0 && (
          <div className="empty">نوبت آینده‌ای ثبت نشده است.</div>
        )}
      </div>

      {isOwner && (
        <>
          <h2 id="sec-invoices">فاکتورهای اخیر</h2>
          <div className="card">
            {(data?.recent_invoices || []).map((i) => (
              <div key={i.no}>
                <strong>{i.no}</strong> • <strong>{faM(i.total)}</strong> • {i.status}
              </div>
            ))}
            {(data?.recent_invoices || []).length === 0 && (
              <div className="empty">هنوز فاکتوری ثبت نشده است.</div>
            )}
          </div>
        </>
      )}

      <h2 id="sec-stock">هشدار انبار</h2>
      <div className="card">
        {(data?.low_stock || []).length === 0 ? (
          <div className="empty">موجودی انبار در وضعیت عادی است. ✅</div>
        ) : (
          (data?.low_stock || []).map((s) => (
            <div key={s.name}>
              {s.name} • <strong>{faN(s.stock)}</strong>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
