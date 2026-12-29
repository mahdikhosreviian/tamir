import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { motion, useReducedMotion } from "framer-motion";

import { useAuth } from "../context/AuthContext";

const SAFE_NEXT = new Set(["/my", "/chat", "/", "/dashboard"]);

// فیلد رمز با نمایش/مخفی (UI-only — منطق اعتبارسنجی همان است).
function PwField({ label, value, onChange, autoComplete, minLength, placeholder, showKey, show, onToggle }) {
  return (
    <label>
      {label}
      <span className="pw-wrap">
        <input
          type={show ? "text" : "password"}
          value={value}
          onChange={onChange}
          required
          autoComplete={autoComplete}
          minLength={minLength}
          placeholder={placeholder}
        />
        <button
          type="button"
          className="btn-ghost pw-toggle"
          aria-label={show ? "مخفی‌کردن رمز" : "نمایش رمز"}
          aria-pressed={!!show}
          onClick={onToggle}
        >
          {show ? "مخفی" : "نمایش"}
        </button>
      </span>
    </label>
  );
}

// mode: otp (پیامک) | register (ثبت‌نام با رمز) | staff (ورود با رمز)
export default function Login() {
  const { login, otpRequest, otpVerify, register, isAuthenticated, loading: authLoading, userType } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const wantRegister = params.get("register") === "1";
  const next = SAFE_NEXT.has(params.get("next") || "") ? params.get("next") : "";

  const [mode, setMode] = useState(wantRegister ? "register" : "otp"); // otp | register | staff
  // ورود با رمز (همکار + مشتری‌ای که رمز دارد)
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  // پیامک
  const [phone, setPhone] = useState("");
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [codeSent, setCodeSent] = useState(false);
  // ثبت‌نام با رمز
  const [rName, setRName] = useState("");
  const [rPhone, setRPhone] = useState("");
  const [rPass, setRPass] = useState("");
  const [rPass2, setRPass2] = useState("");
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [busy, setBusy] = useState(false);
  const [show, setShow] = useState({}); // pw visibility toggles (UI-only)
  const reduce = useReducedMotion();
  const toggleShow = (k) => setShow((s) => ({ ...s, [k]: !s[k] }));

  const afterLogin = (u) => {
    if (next && SAFE_NEXT.has(next)) {
      const t = u?.user_type || u?.role;
      if (next === "/dashboard" && t !== "owner" && t !== "apprentice") return navigate("/my", { replace: true });
      if (next === "/my" && t !== "customer") return navigate("/dashboard", { replace: true });
      if (next === "/chat" && t !== "customer") return navigate("/dashboard", { replace: true });
      return navigate(next, { replace: true });
    }
    navigate(u?.user_type === "customer" || u?.role === "customer" ? "/my" : "/dashboard", { replace: true });
  };

  // Agar ghablan login hast, mostaghim be maghsad.
  useEffect(() => {
    if (!authLoading && isAuthenticated) {
      if (next && SAFE_NEXT.has(next)) navigate(next, { replace: true });
      else navigate(userType === "customer" ? "/my" : "/dashboard", { replace: true });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [authLoading, isAuthenticated]);

  const submit = async (e) => {
    e.preventDefault();
    if (busy) return;
    setError("");
    setBusy(true);
    try {
      const u = await login(username.trim(), password);
      afterLogin(u);
    } catch (err) {
      if (!err.response) {
        setError("سرور در دسترس نیست؛ اتصال را بررسی کنید.");
      } else if (err.response.status === 429) {
        setError("تلاش زیاد است؛ کمی بعد دوباره امتحان کنید.");
      } else if (err.response.status >= 500) {
        setError("خطای سرور؛ لطفاً بعداً تلاش کنید.");
      } else {
        setError("نام کاربری یا رمز اشتباه است");
      }
    } finally {
      setBusy(false);
    }
  };

  const validPhone = (p) => /^09\d{9}$/.test((p || "").trim());

  const sendCode = async (e) => {
    e.preventDefault();
    if (busy) return;
    setError("");
    setInfo("");
    if (!validPhone(phone)) {
      setError("شماره موبایل معتبر نیست (مثل 09120000000).");
      return;
    }
    if (name.trim() && name.trim().length < 2) {
      setError("نام باید حداقل ۲ حرف باشد (یا خالی بگذارید).");
      return;
    }
    setBusy(true);
    try {
      const data = await otpRequest(phone.trim());
      setCodeSent(true);
      setInfo(`کد ورود ارسال شد (${Math.floor((data.expires_in || 300) / 60)} دقیقه معتبر است).`);
    } catch (err) {
      if (!err.response) {
        setError("سرور در دسترس نیست؛ اتصال را بررسی کنید.");
      } else {
        setError(err.response?.data?.detail || "ارسال کد ممکن نشد");
      }
    } finally {
      setBusy(false);
    }
  };

  const verifyCode = async (e) => {
    e.preventDefault();
    if (busy) return;
    setError("");
    if (!/^\d{6}$/.test(code.trim())) {
      setError("کد ۶رقمی را کامل وارد کنید.");
      return;
    }
    setBusy(true);
    try {
      const u = await otpVerify(phone.trim(), code.trim(), name.trim());
      afterLogin(u);
    } catch (err) {
      if (!err.response) setError("سرور در دسترس نیست؛ اتصال را بررسی کنید.");
      else setError(err.response?.data?.detail || "کد اشتباه است");
    } finally {
      setBusy(false);
    }
  };

  const submitRegister = async (e) => {
    e.preventDefault();
    if (busy) return;
    setError("");
    setInfo("");
    if (rName.trim().length < 2) {
      setError("نام باید حداقل ۲ حرف باشد.");
      return;
    }
    if (!validPhone(rPhone)) {
      setError("شماره موبایل معتبر نیست (مثل 09120000000).");
      return;
    }
    if (rPass.length < 8) {
      setError("رمز باید حداقل ۸ حرف باشد.");
      return;
    }
    if (rPass !== rPass2) {
      setError("تکرار رمز با رمز یکی نیست.");
      return;
    }
    setBusy(true);
    try {
      const u = await register(rPhone.trim(), rPass, rName.trim());
      afterLogin(u);
    } catch (err) {
      if (!err.response) setError("سرور در دسترس نیست؛ اتصال را بررسی کنید.");
      else {
        const d = err.response?.data?.detail;
        setError(typeof d === "string" ? d : "ثبت‌نام ممکن نشد.");
      }
    } finally {
      setBusy(false);
    }
  };

  const tab = (id, label) => (
    <button
      key={id}
      type="button"
      role="tab"
      aria-selected={mode === id}
      className={mode === id ? "btn-primary" : "btn-ghost"}
      onClick={() => { setMode(id); setError(""); setInfo(""); }}
    >
      {label}
    </button>
  );

  return (
    <div className="auth-page">
      <motion.div
        className="auth-wrap"
        initial={reduce ? false : { opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, ease: "easeOut" }}
      >
        <motion.aside
          className="auth-visual" aria-label="معرفی تعمیرگاه"
          initial={reduce ? false : { opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.8 }}
        >
          <span className="auth-brand">
            <span className="brand-mark" aria-hidden="true">
              <img src="/icons/logo-192.png" alt="" />
            </span>
            <strong>MobinMotor</strong>
          </span>
          <span>تعمیرگاه سنتی، تجربه‌ای مدرن</span>
          <h2>پرونده دیجیتال خودروی شما اینجاست</h2>
          <ul>
            <li>رزرو آنلاین نوبت</li>
            <li>مشاهده وضعیت تعمیر</li>
            <li>فاکتور شفاف و سابقه خودرو</li>
          </ul>
          <Link className="btn btn-ghost" to="/">بازگشت به سایت</Link>
        </motion.aside>
        <div className="card auth-card">
          <h1>{wantRegister && mode === "register" ? "ثبت‌نام مشتری" : "ورود"}</h1>
        <p className="tiny">
          مشتری: با پیامک یا با رمز ثبت‌نام — بعدش مستقیم می‌تونید آنلاین نوبت رزرو کنید.
        </p>

        <div className="toolbar" role="tablist" aria-label="نوع ورود">
          {tab("otp", "مشتری (پیامک)")}
          {tab("register", "ثبت‌نام (رمز)")}
          {tab("staff", "ورود با رمز")}
        </div>

        {mode === "staff" && (
          <form onSubmit={submit}>
            <label>
              نام کاربری / موبایل
              <input
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                autoComplete="username"
                placeholder="نام کاربری همکار یا موبایل مشتری"
              />
            </label>
            <PwField
              label="رمز عبور" value={password} onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password" showKey="staff" show={show.staff}
              onToggle={() => toggleShow("staff")}
            />
            {error && <div className="error-banner" role="alert">{error}</div>}
            <button type="submit" disabled={busy}>
              {busy ? "در حال ورود..." : "ورود"}
            </button>
            <p className="tiny">مشتری‌ای که با پیامک وارد شده می‌تواند بعداً از پنل خودش رمز بگذارد.</p>
          </form>
        )}

        {mode === "register" && (
          <form onSubmit={submitRegister}>
            <label>
              نام
              <input
                value={rName}
                onChange={(e) => setRName(e.target.value)}
                placeholder="مثلاً علی رضایی"
                autoComplete="name"
                maxLength={60}
                required
              />
            </label>
            <label>
              شماره موبایل
              <input
                className="ltr"
                value={rPhone}
                onChange={(e) => setRPhone(e.target.value)}
                placeholder="09120000000"
                inputMode="tel"
                autoComplete="tel"
                dir="ltr"
                required
              />
            </label>
            <PwField
              label="رمز (حداقل ۸ حرف)" value={rPass} onChange={(e) => setRPass(e.target.value)}
              autoComplete="new-password" minLength={8} showKey="r1" show={show.r1}
              onToggle={() => toggleShow("r1")}
            />
            <PwField
              label="تکرار رمز" value={rPass2} onChange={(e) => setRPass2(e.target.value)}
              autoComplete="new-password" showKey="r2" show={show.r2}
              onToggle={() => toggleShow("r2")}
            />
            {error && <div className="error-banner" role="alert">{error}</div>}
            {info && <div className="card">{info}</div>}
            <button type="submit" disabled={busy}>
              {busy ? "در حال ثبت‌نام..." : "ثبت‌نام و ورود"}
            </button>
            <p className="tiny">
              فقط شماره جدید — اگر این شماره قبلاً ثبت شده، با پیامک یا رمز وارد شوید.
              نقش شما همیشه «مشتری» است.
            </p>
          </form>
        )}

        {mode === "otp" && (
          <div>
            <p className="tiny" aria-label="مراحل">
              مرحله {codeSent ? "۲ از ۲: وارد کردن کد" : "۱ از ۲: شماره موبایل"}
            </p>
            {!codeSent ? (
              <form onSubmit={sendCode}>
                <label>
                  شماره موبایل
                  <input
                    className="ltr"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    placeholder="09120000000"
                    inputMode="tel"
                    autoComplete="tel"
                    dir="ltr"
                    required
                  />
                </label>
                <label>
                  نام (فقط برای ثبت‌نام اول — اختیاری)
                  <input
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="مثلاً علی رضایی"
                    autoComplete="name"
                    maxLength={60}
                  />
                </label>
                {error && <div className="error-banner" role="alert">{error}</div>}
                {info && <div className="card">{info}</div>}
                <button type="submit" disabled={busy}>
                  {busy ? "در حال ارسال..." : "ارسال کد ورود"}
                </button>
                <p className="tiny">
                  با ورود اول، حساب مشتری شما خودکار ساخته می‌شود و می‌توانید آنلاین نوبت رزرو کنید.
                </p>
              </form>
            ) : (
              <form onSubmit={verifyCode}>
                <p>
                  کد ارسال‌شده به <strong className="ltr" dir="ltr">{phone}</strong> را وارد کنید.{" "}
                  <button type="button" className="btn-ghost" onClick={() => { setCodeSent(false); setCode(""); setError(""); }}>
                    اصلاح شماره
                  </button>
                </p>
                <label>
                  کد ۶رقمی
                  <input
                    className="ltr"
                    value={code}
                    onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
                    inputMode="numeric"
                    dir="ltr"
                    placeholder="------"
                    required
                  />
                </label>
                {error && <div className="error-banner" role="alert">{error}</div>}
                <button type="submit" disabled={busy}>
                  {busy ? "در حال بررسی..." : "ورود"}
                </button>
              </form>
            )}
          </div>
        )}

        <p className="tiny" style={{ marginTop: 12 }}>
          <Link to="/">← بازگشت به سایت</Link>
          {" • "}
          <Link to="/login?register=1&next=/my">ثبت‌نام مشتری برای رزرو نوبت</Link>
        </p>
        </div>
      </motion.div>
    </div>
  );
}
