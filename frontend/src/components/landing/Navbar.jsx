import { useState } from "react";
import { Link } from "react-router-dom";
import { Menu, X } from "lucide-react";

// Navbar (mockup 4): brand mark + link-haye real + CTA ha. Hich link-e mordeh nadarad.
const LINKS = [
  ["خانه", "#home"],
  ["خدمات", "#services"],
  ["مراحل", "#process"],
  ["پرونده خودرو", "#passport"],
  ["چرا ما؟", "#why"],
  ["نظرات", "#reviews"],
  ["درباره ما", "#about"],
  ["تماس", "#location"],
];

export default function Navbar() {
  const [open, setOpen] = useState(false);
  return (
    <header className="navbar">
      <div className="nav-inner">
        <span className="brand">
          <span className="brand-mark" aria-hidden="true">
            <img src="/icons/logo-192.png" alt="" />
          </span>
          <span className="brand-text">
            <strong>مبین موتور</strong>
            <small>MobinMotor · تعمیرگاه خودرو کرمان</small>
          </span>
        </span>
        <nav className="nav-links" aria-label="ناوبری اصلی">
          {LINKS.map(([t, h]) => (
            <a key={h} href={h}>
              {t}
            </a>
          ))}
        </nav>
        <div className="nav-cta">
          <Link className="btn btn-ghost" to="/login?next=/my">پنل مشتری</Link>
          <a className="btn btn-primary" href="#appointment">رزرو نوبت</a>
          <button
            className="hamburger"
            type="button"
            aria-label={open ? "بستن منو" : "باز کردن منو"}
            aria-expanded={open}
            aria-controls="mobile-menu"
            onClick={() => setOpen(!open)}
          >
            {open ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
      </div>
      {open && (
        <div className="mobile-menu" id="mobile-menu">
          {LINKS.map(([t, h]) => (
            <a key={h} href={h} onClick={() => setOpen(false)}>
              {t}
            </a>
          ))}
          <div className="mobile-cta">
            <a className="btn btn-primary" href="#appointment" onClick={() => setOpen(false)}>
              رزرو نوبت
            </a>
            <Link className="btn btn-ghost" to="/login?next=/my" onClick={() => setOpen(false)}>
              پنل مشتری
            </Link>
          </div>
        </div>
      )}
    </header>
  );
}
