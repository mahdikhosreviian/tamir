// حالت شب/روز — ذخیره در localStorage + اعمال روی <html data-theme="...">
const KEY = "tamir-theme";
const EVENT = "tamir:theme";

export function getTheme() {
  try {
    return localStorage.getItem(KEY) === "dark" ? "dark" : "light";
  } catch {
    return "light";
  }
}

export function applyTheme(theme) {
  const value = theme === "dark" ? "dark" : "light";
  document.documentElement.dataset.theme = value;
  try {
    localStorage.setItem(KEY, value);
  } catch {
    // حالت خصوصی/بدون دسترسی به storage — فقط برای همین نشست.
  }
  window.dispatchEvent(new CustomEvent(EVENT, { detail: value }));
  return value;
}

export function initTheme() {
  const theme = getTheme();
  document.documentElement.dataset.theme = theme;
  return theme;
}

export function toggleTheme() {
  return applyTheme(getTheme() === "dark" ? "light" : "dark");
}

export function onThemeChange(handler) {
  const fn = (e) => handler(e.detail);
  window.addEventListener(EVENT, fn);
  return () => window.removeEventListener(EVENT, fn);
}
