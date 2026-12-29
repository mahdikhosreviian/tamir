import { useEffect } from "react";
import Navbar from "../components/landing/Navbar";
import Hero from "../components/landing/Hero";
import DashboardPreview from "../components/landing/DashboardPreview";
import InstallApp from "../components/landing/InstallApp";
import { Features, Trust, Faq, Footer, Reviews, About, AiNote, Booking, Qr, Process, Passport, Transparency, Warranty, WhyUs, Club, Location } from "../components/landing/LandingSections";

// Landing tamir — SAKHTAR component mesle oil Landing.jsx (Navbar/Hero/Preview/Sections)
// CONTENT az tamir shop.config.json + landing feli. Hich backend avaz nashode.
export default function Landing() {
  useEffect(() => {
    document.documentElement.lang = "fa-IR";
    document.documentElement.dir = "rtl";
    document.title = "مبین موتور (MobinMotor) | تعمیرگاه تخصصی خودرو در کرمان";
    // SEO: JSON-LD (WebSite/WebPage/AutoRepair/SoftwareApplication/FAQPage)
    // به‌صورت استاتیک در index.html قرار دارد تا Googlebot بدون اجرای JS هم ببیند.
  }, []);

  return (
    <div className="landing">
      <Navbar />
      <main className="landing-main">
        <Hero />
        <Trust />
        <Features />
        <Process />
        <Passport />
        <Transparency />
        <DashboardPreview />
        <Warranty />
        <AiNote />
        <Booking />
        <Club />
        <Reviews />
        <WhyUs />
        <About />
        <Qr />
        <Location />
        <Faq />
      </main>
      <Footer />
      <InstallApp />
      <div className="landing-sticky-bar" aria-label="اقدام سریع">
        <a href="#location" aria-label="تماس و آدرس">تماس</a>
        <a href="#appointment" className="primary">رزرو</a>
        <a href="/login?next=/my">پنل مشتری</a>
      </div>
    </div>
  );
}
