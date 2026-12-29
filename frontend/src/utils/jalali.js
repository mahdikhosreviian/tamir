// تبدیل تاریخ میلادی/شمسی و ابزار تقویم شمسی (بدون وابستگی خارجی).
// الگوریتم بر اساس jalaali-js است و با تست‌های backend هم‌خوان است.

const BREAKS = [
  -61, 9, 38, 199, 426, 686, 756, 818, 1111, 1181, 1210, 1635, 2060, 2097,
  2192, 2262, 2324, 2394, 2456, 3178,
];

const div = (a, b) => Math.trunc(a / b);
const mod = (a, b) => a - Math.trunc(a / b) * b;
const pad = (n) => String(n).padStart(2, "0");

function jalCal(jy, withoutLeap = false) {
  const bl = BREAKS.length;
  const gy = jy + 621;
  let leapJ = -14;
  let jp = BREAKS[0];
  let jump = 0;

  if (jy < jp || jy >= BREAKS[bl - 1]) {
    throw new Error(`سال شمسی نامعتبر: ${jy}`);
  }

  for (let i = 1; i < bl; i += 1) {
    const jm = BREAKS[i];
    jump = jm - jp;
    if (jy < jm) break;
    leapJ += div(jump, 33) * 8 + div(mod(jump, 33), 4);
    jp = jm;
  }

  let n = jy - jp;
  leapJ += div(n, 33) * 8 + div(mod(n, 33) + 3, 4);
  if (mod(jump, 33) === 4 && jump - n === 4) leapJ += 1;

  const leapG = div(gy, 4) - div((div(gy, 100) + 1) * 3, 4) - 150;
  const march = 20 + leapJ - leapG;

  let leap = 0;
  if (!withoutLeap) {
    if (jump - n < 6) n = n - jump + div(jump + 4, 33) * 33;
    leap = mod(mod(n + 1, 33) - 1, 4);
    if (leap === -1) leap = 4;
  }

  return { leap, gy, march };
}

function g2d(gy, gm, gd) {
  let d =
    div((gy + div(gm - 8, 6) + 100100) * 1461, 4) +
    div(153 * mod(gm + 9, 12) + 2, 5) +
    gd -
    34840408;
  d = d - div(div(gy + 100100 + div(gm - 8, 6), 100) * 3, 4) + 752;
  return d;
}

function d2g(jdn) {
  let j = 4 * jdn + 139361631;
  j = j + div(div(4 * jdn + 183187720, 146097) * 3, 4) * 4 - 3908;
  const i = div(mod(j, 1461), 4) * 5 + 308;
  const gd = div(mod(i, 153), 5) + 1;
  const gm = mod(div(i, 153), 12) + 1;
  const gy = div(j, 1461) - 100100 + div(8 - gm, 6);
  return { gy, gm, gd };
}

function j2d(jy, jm, jd) {
  const r = jalCal(jy, true);
  return g2d(r.gy, 3, r.march) + (jm - 1) * 31 - div(jm, 7) * (jm - 7) + jd - 1;
}

function d2j(jdn) {
  const gy = d2g(jdn).gy;
  let jy = gy - 621;
  const r = jalCal(jy, false);
  const jdn1f = g2d(gy, 3, r.march);
  let k = jdn - jdn1f;

  if (k >= 0) {
    if (k <= 185) {
      return { jy, jm: 1 + div(k, 31), jd: mod(k, 31) + 1 };
    }
    k -= 186;
  } else {
    jy -= 1;
    k += 179;
    if (r.leap === 1) k += 1;
  }
  return { jy, jm: 7 + div(k, 30), jd: mod(k, 30) + 1 };
}

export const JALALI_MONTHS = [
  "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
  "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
];

export const JALALI_WEEKDAYS = ["ش", "ی", "د", "س", "چ", "پ", "ج"];

export const toFa = (n) => Number(n || 0).toLocaleString("fa-IR");
export const faDigits = (n) =>
  Number(n || 0).toLocaleString("fa-IR", { useGrouping: false });

export const isoToJalali = (iso) => {
  if (!iso) return null;
  const [gy, gm, gd] = String(iso).slice(0, 10).split("-").map(Number);
  if (!gy || !gm || !gd) return null;
  return d2j(g2d(gy, gm, gd));
};

export const jalaliToIso = (jy, jm, jd) => {
  const g = d2g(j2d(jy, jm, jd));
  return `${g.gy}-${pad(g.gm)}-${pad(g.gd)}`;
};

export const isJalaliLeap = (jy) => jalCal(jy).leap === 0;

export const jalaliMonthLength = (jy, jm) => {
  if (jm <= 6) return 31;
  if (jm <= 11) return 30;
  return isJalaliLeap(jy) ? 30 : 29;
};

// امروز به وقت تهران (نه UTC) — با تغییر روز، شمارش معکوس هم روزانه کم می‌شود.
export const todayIsoTehran = () => {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: "Asia/Tehran",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(new Date());
  const get = (type) => parts.find((p) => p.type === type)?.value || "";
  return `${get("year")}-${get("month")}-${get("day")}`;
};

// ماه شمسی + n ماه، با اصلاح روز برای ماه‌های ۳۰/۲۹ روزه.
export const addJalaliMonths = (iso, months) => {
  const j = isoToJalali(iso);
  if (!j) return iso;
  const total = j.jm - 1 + Number(months || 0);
  const jy = j.jy + Math.floor(total / 12);
  const jm = ((total % 12) + 12) % 12 + 1;
  const jd = Math.min(j.jd, jalaliMonthLength(jy, jm));
  return jalaliToIso(jy, jm, jd);
};

const dayNumber = (iso) => {
  const [y, m, d] = String(iso).slice(0, 10).split("-").map(Number);
  return Math.round(Date.UTC(y, m - 1, d) / 86400000);
};

// تعداد روز باقی‌مانده تا تاریخ (امروز = 0، گذشته = منفی).
export const daysFromToday = (iso, today = todayIsoTehran()) => {
  if (!iso) return null;
  return dayNumber(iso) - dayNumber(today);
};

export const faJalali = (iso, withYear = true) => {
  const j = isoToJalali(iso);
  if (!j) return "-";
  return withYear
    ? `${faDigits(j.jd)} ${JALALI_MONTHS[j.jm - 1]} ${faDigits(j.jy)}`
    : `${faDigits(j.jd)} ${JALALI_MONTHS[j.jm - 1]}`;
};

export const jalaliMonthLabel = (jy, jm) =>
  `${JALALI_MONTHS[jm - 1]} ${faDigits(jy)}`;

// خانه‌های تقویم یک ماه شمسی؛ خانه‌های خالی ابتدای ماه null هستند.
export const jalaliMonthCells = (jy, jm) => {
  const first = jalaliToIso(jy, jm, 1);
  const [gy, gm, gd] = first.split("-").map(Number);
  const jsDay = new Date(Date.UTC(gy, gm - 1, gd)).getUTCDay(); // شنبه=6
  const startCol = (jsDay + 1) % 7; // شنبه=0
  const cells = Array(startCol).fill(null);
  for (let d = 1; d <= jalaliMonthLength(jy, jm); d += 1) {
    cells.push({ day: d, iso: jalaliToIso(jy, jm, d) });
  }
  return cells;
};

export const monthIndex = (jy, jm) => jy * 12 + (jm - 1);
