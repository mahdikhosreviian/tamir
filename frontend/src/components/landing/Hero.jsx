import { motion, useReducedMotion } from "framer-motion";
import { Link } from "react-router-dom";
import { ShieldCheck, Database, BadgeCheck } from "lucide-react";

// Hero cinema-i (mockup 4): aks-e full-bleed + overlay + matn-e RTL +
// badge-haye icon-dar. Hich data ya edea-e fake nadarad.
const BADGES = [
  { Icon: ShieldCheck, title: "فاکتور شفاف", sub: "قبل از شروع تعمیر" },
  { Icon: Database, title: "پرونده دیجیتال", sub: "سوابق همیشه همراه خودرو" },
  { Icon: BadgeCheck, title: "ضمانت قابل پیگیری", sub: "برای خدمات واجد شرایط" },
];

export default function Hero() {
  const reduce = useReducedMotion();
  return (
    <section id="home" className="hero">
      <motion.div
        className="hero-bg"
        aria-hidden="true"
        initial={reduce ? false : { scale: 1.06, opacity: 0.6 }}
        animate={{ scale: 1, opacity: 1 }}
        transition={{ duration: 1.4, ease: "easeOut" }}
      />
      <span className="hero-watermark" aria-hidden="true">
        MobinMotor
      </span>
      <div className="hero-inner">
        <motion.div
          className="hero-text"
          initial={reduce ? false : { opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, ease: "easeOut" }}
        >
          <span className="eyebrow">مبین موتور · تعمیرگاه تخصصی خودرو در کرمان</span>
          <h1>
            مبین موتور؛ مراقبت حرفه‌ای از خودرو،<span className="accent"> آسودگی خاطر شما</span>
          </h1>
          <p className="lead">
            از سرویس دوره‌ای تا تعمیرات تخصصی؛ با شفافیت در هزینه‌ها و امکان
            پیگیری وضعیت خودرو.
          </p>
          <motion.div
            className="hero-cta"
            initial={reduce ? false : { opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.25, duration: 0.4 }}
          >
            <motion.a
              className="btn btn-primary btn-lg" href="#appointment"
              whileHover={reduce ? undefined : { y: -2 }} whileTap={reduce ? undefined : { scale: 0.98 }}
            >
              رزرو نوبت
            </motion.a>
            <motion.a
              className="btn btn-outline btn-lg" href="#services"
              whileHover={reduce ? undefined : { y: -2 }} whileTap={reduce ? undefined : { scale: 0.98 }}
            >
              مشاهده خدمات
            </motion.a>
          </motion.div>
          <div className="hero-badges" aria-label="مزیت‌ها">
            {BADGES.map(({ Icon, title, sub }) => (
              <span key={title} className="hero-badge">
                <Icon size={26} aria-hidden="true" />
                <span className="hero-badge-text">
                  <strong>{title}</strong>
                  <small>{sub}</small>
                </span>
              </span>
            ))}
          </div>
          <p className="tiny hero-login">
            مشتری هستید؟ <Link to="/login?next=/my">ورود سریع به پنل مشتری</Link>
          </p>
        </motion.div>
      </div>
    </section>
  );
}
