import { useEffect, useState } from "react";
import { Moon, Sun } from "lucide-react";

import { getTheme, onThemeChange, toggleTheme } from "../../utils/theme";

// دکمه شب/روز — وضعیت بین همه دکمه‌ها و صفحه‌ها همگام می‌ماند.
export default function ThemeToggle({ compact = false, className = "" }) {
  const [theme, setTheme] = useState(getTheme);

  useEffect(() => onThemeChange(setTheme), []);

  const dark = theme === "dark";
  const label = dark ? "حالت روز" : "حالت شب";

  return (
    <button
      type="button"
      className={`theme-toggle ${className}`.trim()}
      onClick={() => toggleTheme()}
      aria-label={dark ? "روشن کردن حالت روز" : "روشن کردن حالت شب"}
      title={label}
    >
      {dark ? <Sun size={17} aria-hidden="true" /> : <Moon size={17} aria-hidden="true" />}
      {!compact && <span>{label}</span>}
    </button>
  );
}
