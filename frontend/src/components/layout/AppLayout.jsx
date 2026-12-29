import { useEffect, useRef, useState } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  Home, Users, Car, ClipboardList, Wrench, Package, Wallet, Tag, Star,
  Bell, Bot, Settings, Globe, ChevronDown, Menu, X, CalendarDays,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import ThemeToggle from "./ThemeToggle";

// گروه‌های منوی مدیریت (متناسب با قابلیت‌های واقعی بک‌اند).
// roles: owner کامل؛ apprentice بدون مالی/کاربران/تنظیمات/تأمین‌کنندگان.
const GROUPS = [
  {
    id: "home", title: "صفحه اصلی", icon: Home, roles: ["owner", "apprentice", "customer"],
    items: [
      { to: "/dashboard", label: "داشبورد", roles: ["owner", "apprentice"] },
      { to: "/my", label: "پنل من", roles: ["customer"] },
    ],
  },
  {
    id: "people", title: "مشتریان و خودروها", icon: Users, roles: ["owner", "apprentice"],
    items: [
      { to: "/customers", label: "مشتریان", roles: ["owner"] },
      { to: "/vehicles", label: "خودروها", roles: ["owner", "apprentice"] },
    ],
  },
  {
    id: "workshop", title: "پذیرش و تعمیرگاه", icon: Wrench, roles: ["owner", "apprentice"],
    items: [
      { to: "/receptions", label: "پذیرش و کارشناسی", roles: ["owner", "apprentice"] },
      { to: "/repairs", label: "تعمیرهای فعال", roles: ["owner", "apprentice"] },
      { to: "/delivery", label: "تحویل خودرو", roles: ["owner"] },
      { to: "/appointments", label: "نوبت‌دهی", roles: ["owner", "apprentice"] },
    ],
  },
  {
    id: "stock", title: "قطعات و انبار", icon: Package, roles: ["owner", "apprentice"],
    items: [
      { to: "/parts", label: "موجودی قطعات", roles: ["owner", "apprentice"] },
      { to: "/categories", label: "دسته‌بندی قطعات", roles: ["owner"] },
      { to: "/suppliers", label: "تأمین‌کنندگان", roles: ["owner"] },
      { to: "/purchases", label: "خرید قطعات", roles: ["owner"] },
      { to: "/transactions", label: "گردش موجودی", roles: ["owner", "apprentice"] },
    ],
  },
  {
    id: "finance", title: "مالی", icon: Wallet, roles: ["owner"],
    items: [
      { to: "/invoices", label: "فاکتورها", roles: ["owner"] },
      { to: "/payments", label: "پرداخت‌ها", roles: ["owner"] },
      { to: "/debts", label: "بدهی مشتریان", roles: ["owner"] },
      { to: "/expenses", label: "هزینه‌ها", roles: ["owner"] },
      { to: "/reports", label: "گزارش‌های مالی", roles: ["owner"] },
    ],
  },
  {
    id: "prices", title: "قیمت‌ها", icon: Tag, roles: ["owner"],
    items: [
      { to: "/trade-lists", label: "لیست قیمت صنفی", roles: ["owner"] },
      { to: "/price-history", label: "سوابق تغییر قیمت", roles: ["owner"] },
    ],
  },
  {
    id: "club", title: "باشگاه مشتریان", icon: Star, roles: ["owner"],
    items: [
      { to: "/loyalty", label: "امتیازها", roles: ["owner"] },
      { to: "/referrals", label: "معرفی دوستان", roles: ["owner"] },
      { to: "/campaigns", label: "کمپین‌ها", roles: ["owner"] },
      { to: "/segments", label: "بخش‌بندی", roles: ["owner"] },
    ],
  },
  {
    id: "comms", title: "ارتباط با مشتری", icon: Bell, roles: ["owner", "apprentice"],
    items: [
      { to: "/notifications", label: "اعلان‌ها", roles: ["owner", "apprentice"] },
      { to: "/reminders", label: "یادآوری سرویس", roles: ["owner", "apprentice"] },
      { to: "/messages", label: "پیام‌ها و ارسال", roles: ["owner"] },
      { to: "/providers", label: "ارائه‌دهنده‌ها", roles: ["owner"] },
    ],
  },
  {
    id: "ai", title: "هوش مصنوعی", icon: Bot, roles: ["owner", "apprentice", "customer"],
    items: [
      { to: "/ai", label: "دستیار هوشمند", roles: ["owner", "apprentice"] },
      { to: "/chat", label: "گفت‌وگو با دستیار", roles: ["customer"] },
    ],
  },
  {
    id: "system", title: "مدیریت سیستم", icon: Settings, roles: ["owner"],
    items: [
      { to: "/users", label: "کاربران و نقش‌ها", roles: ["owner"] },
      { to: "/audit", label: "گزارش فعالیت‌ها", roles: ["owner"] },
      { to: "/settings", label: "تنظیمات تعمیرگاه", roles: ["owner"] },
    ],
  },
  {
    id: "web", title: "وب‌سایت", icon: Globe, roles: ["owner", "apprentice", "customer"],
    items: [
      { to: "/", label: "لندینگ", roles: ["owner", "apprentice", "customer"] },
      { to: "/qr", label: "QR مشتری و خودرو", roles: ["owner", "apprentice"] },
    ],
  },
];

const roleFa = { owner: "مالک", apprentice: "شاگرد", customer: "مشتری" };

export default function AppLayout({ children }) {
  const { user, userType, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [openGroups, setOpenGroups] = useState({});
  const [drawer, setDrawer] = useState(false);
  const [forbidden, setForbidden] = useState("");
  const menuBtnRef = useRef(null);

  const visibleGroups = GROUPS.map((g) => ({
    ...g,
    items: g.items.filter((i) => !userType || i.roles.includes(userType)),
  })).filter((g) => (userType ? g.roles.includes(userType) && g.items.length : g.items.length));

  // دسته حاوی صفحه فعال خودکار باز شود.
  useEffect(() => {
    setOpenGroups((prev) => {
      const next = { ...prev };
      visibleGroups.forEach((g) => {
        if (g.items.some((i) => location.pathname === i.to || location.pathname.startsWith(i.to + "/"))) {
          next[g.id] = true;
        }
      });
      return next;
    });
    setDrawer(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [location.pathname]);

  // Escape -> b groundbreaking drawer + focus return (a11y).
  useEffect(() => {
    if (!drawer) return;
    const onKey = (e) => {
      if (e.key === "Escape") {
        setDrawer(false);
        menuBtnRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [drawer]);

  // Global 403 -> friendly banner (no logout). Auto-hide 6s.
  useEffect(() => {
    const onForbidden = (e) => {
      setForbidden(e.detail?.msg || "به این بخش دسترسی ندارید (نقش شما مجاز نیست).");
      window.clearTimeout(window.__tamir403t);
      window.__tamir403t = window.setTimeout(() => setForbidden(""), 6000);
    };
    window.addEventListener("tamir:forbidden", onForbidden);
    return () => window.removeEventListener("tamir:forbidden", onForbidden);
  }, []);

  const toggle = (id) => setOpenGroups((o) => ({ ...o, [id]: !o[id] }));

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  // Bottom-nav role-aware (mobile, thumb-friendly): 4 maghsad porkarbord.
  // NOTE: field `path` (na `to`) ta check-nav (regex `to:`) faghat sidebar ro beshmare.
  const bottomLinks =
    userType === "customer"
      ? [
          { path: "/my", label: "پنل من", Icon: Users },
          { path: "/chat", label: "دستیار", Icon: Bot },
          { path: "/", label: "لندینگ", Icon: Globe },
        ]
      : userType === "apprentice"
        ? [
            { path: "/dashboard", label: "خانه", Icon: Home },
            { path: "/receptions", label: "پذیرش‌ها", Icon: ClipboardList },
            { path: "/vehicles", label: "خودروها", Icon: Car },
            { path: "/notifications", label: "اعلان‌ها", Icon: Bell },
          ]
        : [
            { path: "/dashboard", label: "خانه", Icon: Home },
            { path: "/receptions", label: "پذیرش‌ها", Icon: ClipboardList },
            { path: "/appointments", label: "نوبت‌ها", Icon: CalendarDays },
            { path: "/notifications", label: "اعلان‌ها", Icon: Bell },
          ];

  const sidebar = (
    <aside className="sidebar" aria-label="منوی اصلی">
      <div className="brand">
          <strong>MobinMotor</strong>
        <small>
          {user?.username || ""} {userType ? `• ${roleFa[userType] || userType}` : ""}
        </small>
      </div>
      <nav className="side-scroll">
        {visibleGroups.map((g) => (
          <div key={g.id} className="side-group">
            <button
              type="button"
              className="side-group-head"
              aria-expanded={!!openGroups[g.id]}
              onClick={() => toggle(g.id)}
            >
              <g.icon size={17} />
              <span>{g.title}</span>
              <ChevronDown size={15} className={openGroups[g.id] ? "chev open" : "chev"} />
            </button>
            {openGroups[g.id] && (
              <div className="side-sub">
                {g.items.map((i) => (
                  <NavLink
                    key={i.to}
                    to={i.to}
                    className={({ isActive }) => (isActive ? "active" : "")}
                  >
                    {i.label}
                  </NavLink>
                ))}
              </div>
            )}
          </div>
        ))}
      </nav>
      <div className="side-foot">
        <ThemeToggle />
        <button onClick={handleLogout} type="button">
          خروج
        </button>
      </div>
    </aside>
  );

  return (
    <div className="layout">
      <div className="desktop-side">{sidebar}</div>
      <div className={`drawer-backdrop ${drawer ? "show" : ""}`} onClick={() => setDrawer(false)} />
      <div className={`drawer ${drawer ? "open" : ""}`} role="dialog" aria-label="منوی اصلی" aria-hidden={!drawer}>
        <button type="button" className="drawer-close" aria-label="بستن منو" onClick={() => { setDrawer(false); menuBtnRef.current?.focus(); }}>
          <X size={20} />
        </button>
        {sidebar}
      </div>
      <div className="main">
        <header className="topbar">
          <button
            ref={menuBtnRef}
            type="button"
            className="menu-btn"
            aria-label="باز کردن منو"
            aria-expanded={drawer}
            aria-controls="main-menu"
            onClick={() => setDrawer(true)}
          >
            <Menu size={20} />
          </button>
        <strong>MobinMotor</strong>
        <ThemeToggle compact className="topbar-theme" />
        </header>
        <main>{children}</main>
        {forbidden && (
          <div className="error-banner" role="alert" style={{ margin: "12px 16px 0" }}>
            {forbidden}
            <button type="button" className="btn-ghost" onClick={() => setForbidden("")} aria-label="بستن پیام">
              ✕
            </button>
          </div>
        )}
        <nav className="bottom-nav" aria-label="ناوبری موبایل">
          {bottomLinks.map(({ path, label, Icon }) => (
            <NavLink key={path} to={path} aria-current={location.pathname === path ? "page" : undefined}>
              <Icon size={18} aria-hidden="true" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
      </div>
    </div>
  );
}
