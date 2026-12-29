import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Wrench, Cpu, Disc, Cog, Zap, Snowflake, Droplets, ClipboardCheck,
  ChevronLeft, ShieldCheck, FileText, Search, BadgeCheck, MessageCircle,
  Timer, Car, BellRing,
} from "lucide-react";

import api from "../../services/api";
import { useAuth } from "../../context/AuthContext";
import Reveal from "./Reveal";
import BookingFlow from "./BookingFlow";

// LandingSections mesle oil — content KAMEL az tamir shop.config.json + landing feli.
// Hich content jadid/fake ezafe nashode.
const trustFeatures = [
  { Icon: FileText, title: "فاکتور شفاف", desc: "قبل از تعمیر، هزینه مشخص است" },
  { Icon: ClipboardCheck, title: "پرونده دیجیتال", desc: "سوابق خودرو ثبت می‌شود" },
  { Icon: Search, title: "عیب‌یابی ساختاریافته", desc: "بازرسی و دیاگ دقیق" },
  { Icon: ShieldCheck, title: "ضمانت قابل پیگیری", desc: "برای خدمات واجد شرایط" },
  { Icon: MessageCircle, title: "ارتباط آسان", desc: "وب، پیام‌رسان، تماس" },
];

const services = [
  { id: "mechanic", title: "مکانیکی", desc: "موتور، گیربکس، تعمیرات عمومی", Icon: Wrench },
  { id: "diag", title: "دیاگ و عیب‌یابی", desc: "OBD، خطاهای ECU، بررسی تخصصی", Icon: Cpu },
  { id: "brake", title: "ترمز", desc: "لنت، دیسک، سیستم ترمز", Icon: Disc },
  { id: "suspension", title: "تعلیق و جلوبندی", desc: "کمک‌فنر، جلوبندی، سیستم تعلیق", Icon: Cog },
  { id: "electrical", title: "برق خودرو", desc: "باتری، استارت، دینام", Icon: Zap },
  { id: "ac", title: "کولر و سرمایش", desc: "کمپرسور، گاز، سیستم سرمایش", Icon: Snowflake },
  { id: "periodic", title: "سرویس دوره‌ای", desc: "روغن، فیلتر، بازدید دوره‌ای", Icon: Droplets },
  { id: "inspection", title: "بازرسی خودرو", desc: "کارشناسی قبل از خرید و سلامت", Icon: ClipboardCheck },
];

const strip = [
  { Icon: Timer, title: "پذیرش سریع", desc: "بدون معطلی، ثبت زیر یک دقیقه" },
  { Icon: Car, title: "همه خودروها", desc: "سواری داخلی و خارجی" },
  { Icon: ShieldCheck, title: "ضمانت قابل پیگیری", desc: "برای خدمات واجد شرایط" },
  { Icon: BellRing, title: "یادآوری سرویس", desc: "زمان و کیلومتر، خودکار" },
];

const faq = [
  { q: "آیا بدون نوبت می‌توانم مراجعه کنم؟", a: "برای اطمینان، قبل از مراجعه تماس بگیرید یا آنلاین نوبت رزرو کنید." },
  { q: "آیا وضعیت تعمیر خودرو را آنلاین می‌توانم ببینم؟", a: "بله. با ورود به پنل مشتری، وضعیت پذیرش تا تحویل قابل مشاهده است." },
  { q: "آیا سوابق خودرو ثبت می‌شود؟", a: "بله. سرویس‌ها، تعمیرات، دیاگ و بازرسی‌ها در پرونده دیجیتال خودرو ذخیره می‌شود." },
  { q: "آیا قبل از تعمیر هزینه را می‌بینم؟", a: "برای موارد مشمول تایید مشتری، بله." },
  { q: "آیا خدمات ضمانت دارند؟", a: "بر اساس شرایط ضمانت هر خدمت و قطعه." },
  { q: "مبین موتور (MobinMotor) چه خدماتی ارائه می‌دهد؟", a: "مکانیک، برق خودرو، دیاگ و عیب‌یابی، ترمز، جلوبندی و تعلیق، کولر و سرمایش، سرویس دوره‌ای و بازرسی خودرو." },
  { q: "تعمیرگاه مبین موتور کجاست؟", a: "در کرمان، خیابان سربازه، کوچه شماره ۱۶ شرقی ۱. برای هماهنگی و رزرو با ۰۹۹۲۳۷۲۲۲۱۲ تماس بگیرید." },
];

export function Features() {
  return (
    <section id="services" className="services">
      <Reveal>
        <div className="services-head">
          <h2>خدمات تعمیرگاه مبین موتور</h2>
        </div>
        <p style={{ textAlign: "center" }}>هر چیزی که خودروی شما برای سلامت و عملکرد بهتر نیاز دارد.</p>
      </Reveal>
      <div className="service-grid">
        {services.map((s, i) => (
          <Reveal key={s.id} delay={Math.min(i * 0.06, 0.3)}>
            <div className="service-card" tabIndex={0}>
              <span className="svc-icon" aria-hidden="true"><s.Icon size={30} /></span>
              <strong>{s.title}</strong>
              <span>{s.desc}</span>
              <a className="svc-more" href="#appointment">
                رزرو این خدمت <ChevronLeft size={16} aria-hidden="true" />
              </a>
            </div>
          </Reveal>
        ))}
      </div>
      <Reveal>
        <div className="strip" aria-label="ویژگی‌ها">
          {strip.map(({ Icon, title, desc }) => (
            <div key={title} className="strip-item">
              <Icon size={24} aria-hidden="true" />
              <div>
                <strong>{title}</strong>
                <span>{desc}</span>
              </div>
            </div>
          ))}
        </div>
      </Reveal>
    </section>
  );
}

export function Trust() {
  return (
    <section id="smart" className="trust" aria-label="اعتماد">
      <Reveal>
        <div className="trust-grid">
        {trustFeatures.map(({ Icon, title, desc }) => (
          <div key={title} className="trust-item">
            <Icon size={26} aria-hidden="true" />
            <strong>{title}</strong>
            <span>{desc}</span>
          </div>
        ))}
        </div>
      </Reveal>
    </section>
  );
}

export function Faq() {
  return (
    <section id="faq" className="faq">
      <Reveal>
        <h2>سوالات پرتکرار</h2>
        {faq.map((f) => (
          <details key={f.q}>
            <summary>{f.q}</summary>
            <p>{f.a}</p>
          </details>
        ))}
      </Reveal>
    </section>
  );
}

export function Reviews() {
  // نظر واقعی از API نداریم — هیچ نظر جعلی ساخته نمی‌شود (empty state صادقانه).
  return (
    <section id="reviews" className="faq">
      <Reveal>
        <h2>مشتریان درباره ما چه می‌گویند؟</h2>
        <div className="empty">اولین تجربه خود را با ما ثبت کنید.</div>
      </Reveal>
    </section>
  );
}

export function About() {
  const [shop, setShop] = useState(null);

  useEffect(() => {
    api
      .get("/auth/shop/")
      .then((r) => setShop(r.data))
      .catch(() => setShop(null));
  }, []);

  return (
    <section id="about" className="about" aria-label="درباره تعمیرگاه">
      <Reveal>
        <div className="about-split">
          <img
            src="/images/2.jpg" alt="مکانیک‌ها در حال کار روی خودرو در تعمیرگاه"
            width="1920" height="1080" loading="lazy"
            className="about-photo"
          />
          <div className="about-copy">
            <h2>درباره تعمیرگاه مبین موتور</h2>
            <p>
              تعمیرگاه مبین موتور (MobinMotor) در کرمان؛ تعمیرگاهی حرفه‌ای و مدرن
              با پرونده دیجیتال خودرو، فاکتور شفاف و گزارش قبل و بعد. از پذیرش و
              عیب‌یابی تا تعمیر و تحویل — همه‌چیز شفاف و دیجیتال.
            </p>
            {shop && (shop.address || shop.phone) && (
              <div className="about-contact">
                {shop.address && <p>آدرس: {shop.address}</p>}
                {shop.phone && (
                  <p>
                    موبایل:{" "}
                    <a className="ltr" dir="ltr" href={`tel:${shop.phone}`}>{shop.phone}</a>
                  </p>
                )}
              </div>
            )}
            <Link className="btn btn-outline" to="/login">ورود به پنل مشتری</Link>
          </div>
        </div>
      </Reveal>
    </section>
  );
}

const STEPS = [
  ["۰۱", "پذیرش", "ثبت خودرو، کیلومتر و مشکل در کمتر از یک دقیقه"],
  ["۰۲", "بازرسی", "چک‌لیست فنی دسته‌بندی‌شده + عکس"],
  ["۰۳", "تشخیص", "یافته‌ها، شدت و پیشنهاد تعمیر"],
  ["۰۴", "تأیید تعمیر", "برآورد شفاف، تأیید/رد/موکول توسط شما"],
  ["۰۵", "تعمیر", "دستور تعمیر، قطعات مصرفی و مراحل"],
  ["۰۶", "تست", "تست نهایی و کنترل کیفیت"],
  ["۰۷", "تحویل", "گزارش تحویل + فاکتور + ضمانت"],
];

export function Process() {
  return (
    <section id="process" className="faq" aria-label="مراحل کار">
      <Reveal>
        <h2>از پذیرش تا تحویل، همه‌چیز شفاف است</h2>
        <p>هر خودرو همین مسیر مشخص را طی می‌کند و وضعیتش را آنلاین می‌بینید.</p>
        <img
          src="/images/3.jpg" alt="خودرو روی جک در تعمیرگاه MobinMotor"
          width="1920" height="1080" loading="lazy"
          className="section-photo"
        />
      </Reveal>
      <div className="process-steps">
        {STEPS.map(([n, t, d], i) => (
          <Reveal key={t} delay={Math.min(i * 0.07, 0.4)}>
            <div className="process-step">
              <strong>{n}</strong>
              <div>{t}</div>
              <span className="tiny">{d}</span>
            </div>
          </Reveal>
        ))}
      </div>
    </section>
  );
}

export function Passport() {
  return (
    <section id="passport" className="preview" aria-label="پرونده دیجیتال">
      <Reveal>
        <h2>خودروی شما یک پرونده دیجیتال دارد</h2>
        <p>
          آخرین سرویس، کیلومتر، تعمیرات، دیاگ، بازرسی و ضمانت — همه در پنل مشتری،
          بدون کاغذبازی.
        </p>
        <p className="tiny">
          از عکس‌های پذیرش تا گزارش قبل و بعد، همه برای همان خودرو ثبت و قابل
          پیگیری می‌شود.
        </p>
        <Link className="btn btn-primary" to="/login">مشاهده پنل مشتری</Link>
      </Reveal>
    </section>
  );
}

export function Transparency() {
  return (
    <section id="transparency" className="faq" aria-label="شفافیت">
      <Reveal>
        <h2>قبل از تعمیر، دقیقاً می‌دانید چه چیزی قرار است انجام شود</h2>
        <p>مشکل → پیشنهاد تعمیر → قطعات → اجرت → جمع → تأیید شما. بدون تأیید، تعمیر اضافه‌ای انجام نمی‌شود.</p>
      </Reveal>
    </section>
  );
}

export function Warranty() {
  return (
    <section id="warranty" className="faq" aria-label="ضمانت">
      <Reveal>
        <h2>خدمات با ضمانت و قابل پیگیری</h2>
        <p>برای تعمیرات و قطعات واجد شرایط، تاریخ، کیلومتر و شرایط ضمانت در پرونده خودرو ثبت می‌شود.</p>
      </Reveal>
    </section>
  );
}

const WHY = [
  ["شفافیت", "قبل از تعمیر، هزینه و خدمات مشخص است."],
  ["سابقه دیجیتال", "سوابق خودرو ثبت و قابل پیگیری است."],
  ["عیب‌یابی", "بازرسی و دیاگ ساختاریافته."],
  ["ارتباط آسان", "وب، پیام‌رسان و تماس."],
  ["ضمانت", "ضمانت قابل پیگیری برای موارد واجد شرایط."],
  ["پیگیری", "یادآوری سرویس و تعمیرات عقب‌افتاده."],
];

export function WhyUs() {
  return (
    <section id="why" className="services" aria-label="چرا ما">
      <Reveal>
        <h2>چرا ما؟</h2>
      </Reveal>
      <div className="why-grid">
        {WHY.map(([t, d], i) => (
          <Reveal key={t} delay={Math.min(i * 0.06, 0.3)}>
            <div className="service-card" tabIndex={0}>
              <strong>{t}</strong>
              <span>{d}</span>
            </div>
          </Reveal>
        ))}
      </div>
    </section>
  );
}

export function Club() {
  return (
    <section id="club" className="preview" aria-label="باشگاه مشتریان">
      <Reveal>
        <h2>مشتری ما بودن، مزیت دارد</h2>
        <p>با هر مراجعه و خدمات واجد شرایط، امتیاز بگیرید. دوستانتان را معرفی کنید و بعد از اولین خدمت واجد شرایط، پاداش بگیرید.</p>
        <p className="tiny">لازم نیست زمان سرویس را حفظ کنید — بر اساس زمان و کیلومتر یادآوری می‌شود.</p>
        <Link className="btn btn-outline" to="/login">باشگاه مشتریان</Link>
      </Reveal>
    </section>
  );
}

export function Location() {
  const [shop, setShop] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/auth/shop/")
      .then((r) => setShop(r.data))
      .catch(() => setError("اطلاعات تماس هنوز توسط مالک ثبت نشده است."));
  }, []);

  return (
    <section id="location" className="faq" aria-label="آدرس و تماس">
      <Reveal>
        <h2>تماس و آدرس تعمیرگاه مبین موتور</h2>
        <p className="tiny">اطلاعات زیر از تنظیمات تعمیرگاه توسط مالک ثبت می‌شود.</p>
        {shop ? (
          <div className="card location-card" style={{ textAlign: "right" }}>
            <p style={{ marginTop: 0 }}><strong>{shop.name || "MobinMotor"}</strong></p>
            {shop.address && (
              <p className="loc-address">آدرس: {shop.address}</p>
            )}
            {shop.phone && (
              <p>
                تلفن:{" "}
                <a className="ltr" dir="ltr" href={`tel:${shop.phone}`}>{shop.phone}</a>
              </p>
            )}
            {!shop.address && !shop.phone && (
              <p className="tiny">آدرس و تلفن هنوز ثبت نشده است.</p>
            )}
          </div>
        ) : (
          <p>{error || "در حال دریافت اطلاعات تماس..."}</p>
        )}
        <p className="tiny">برای رزرو و پیگیری آنلاین وارد پنل مشتری شوید — بدون نیاز به حفظ آدرس.</p>
        <div className="row-actions">
          <Link className="btn btn-primary" to="/login?next=/my">ورود به پنل مشتری</Link>
          <Link className="btn btn-outline" to="/login?next=/chat">پرسش از دستیار هوشمند</Link>
          <a className="btn btn-outline" href="#appointment">رزرو نوبت</a>
        </div>
      </Reveal>
    </section>
  );
}

export function AiNote() {
  return (
    <section className="preview" aria-label="دستیار هوشمند">
      <Reveal>
        <h2>قبل از مراجعه، از دستیار خودرو بپرسید</h2>
        <p>
          صدای غیرعادی، لرزش یا چراغ هشدار؟ پاسخ‌ها صرفاً راهنمایی اولیه هستند و
          جایگزین بررسی تخصصی نیستند.
        </p>
      </Reveal>
    </section>
  );
}

export function Booking() {
  const { isAuthenticated, userType } = useAuth();

  const submit = async (payload) => {
    await api.post("/appointments/", payload);
    return "نوبت شما ثبت شد ✓ (در انتظار تأیید تعمیرگاه)";
  };

  return (
    <section id="appointment" className="faq">
      <Reveal>
        <h2>رزرو نوبت آنلاین در تعمیرگاه مبین موتور</h2>
      </Reveal>
      {isAuthenticated && userType === "customer" ? (
        <BookingFlow
          onSubmit={submit}
          submitLabel="رزرو نوبت"
        />
      ) : (
        <div>
          <p>برای رزرو آنلاین، اول ثبت‌نام/ورود کنید (فقط با شماره موبایل — کمتر از یک دقیقه).</p>
          <Link className="btn btn-primary" to="/login?register=1&next=/my">
            ثبت‌نام و رزرو نوبت
          </Link>
        </div>
      )}
    </section>
  );
}

export function Qr() {
  const [svg, setSvg] = useState("");
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    api
      .get("/panel/qr/")
      .then((r) => setSvg(r.data.svg || ""))
      .catch(() => setFailed(true));
  }, []);

  if (failed) return null;
  if (!svg) return null;
  return (
    <section className="preview" aria-label="ورود با QR">
      <Reveal>
        <h2>پرونده خودروی خود را همیشه همراه داشته باشید</h2>
        <p>QR را اسکن کنید و وارد پنل دیجیتال خود شوید.</p>
      </Reveal>
      <div dangerouslySetInnerHTML={{ __html: svg }} />
    </section>
  );
}

export function Footer() {
  const [shop, setShop] = useState(null);
  const [shopError, setShopError] = useState(false);

  useEffect(() => {
    api
      .get("/auth/shop/")
      .then((r) => setShop(r.data))
      .catch(() => setShopError(true));
  }, []);

  return (
    <footer id="contact" className="footer">
      <div className="footer-grid">
        <div className="footer-brand">
          <span className="brand-mark" aria-hidden="true">
            <img src="/icons/logo-192.png" alt="" />
          </span>
          <strong>مبین موتور | MobinMotor</strong>
          <p>تعمیرگاه مبین موتور (MobinMotor) در کرمان؛ تعمیرگاه حرفه‌ای و مدرن با پرونده دیجیتال خودرو، فاکتور شفاف و گزارش قبل و بعد.</p>
        </div>
        <nav aria-label="دسترسی سریع">
          <strong>دسترسی سریع</strong>
          <a href="#home">خانه</a>
          <a href="#services">خدمات</a>
          <a href="#process">مراحل کار</a>
          <a href="#passport">پرونده خودرو</a>
          <a href="#about">درباره ما</a>
        </nav>
        <nav aria-label="حساب مشتری">
          <strong>حساب مشتری</strong>
          <a href="#appointment">رزرو نوبت</a>
          <Link to="/login">ورود به پنل</Link>
          <Link to="/login?register=1&next=/my">ثبت‌نام مشتری</Link>
        </nav>
        <div className="footer-contact">
          <strong>تماس و آدرس</strong>
          {shop ? (
            <>
              {shop.address && <p>آدرس: {shop.address}</p>}
              {shop.phone && (
                <p>
                  تلفن:{" "}
                  <a className="ltr" dir="ltr" href={`tel:${shop.phone}`}>{shop.phone}</a>
                </p>
              )}
              {!shop.address && !shop.phone && (
                <p className="tiny">آدرس و تلفن هنوز ثبت نشده است.</p>
              )}
            </>
          ) : (
            <p className="tiny">
              {shopError ? "اطلاعات تماس هنوز ثبت نشده است." : "در حال دریافت اطلاعات تماس..."}
            </p>
          )}
          <a href="#location">مشاهده بخش تماس و آدرس</a>
        </div>
      </div>
      <div className="footer-bottom">
        <span>© {new Date().getFullYear()} مبین موتور (MobinMotor)</span>
        <nav aria-label="پیوندهای پایانی">
          <a href="#faq">سوالات پرتکرار</a>
          <Link to="/login">ورود</Link>
        </nav>
      </div>
    </footer>
  );
}
