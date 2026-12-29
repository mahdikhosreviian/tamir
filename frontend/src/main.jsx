import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";

import App from "./App";
import { AuthProvider } from "./context/AuthContext";
import { initTheme } from "./utils/theme";

import "./styles/tokens.css";
import "./index.css";

initTheme();

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <App />
      </AuthProvider>
    </BrowserRouter>
  </React.StrictMode>
);

// After a deploy, an old cached chunk can fail to load; reload once to pick
// up the new asset manifest instead of leaving a blank screen.
window.addEventListener("vite:preloadError", () => {
  window.location.reload();
});

// PWA: service worker registration (offline shell; API/media are network-only).
if ("serviceWorker" in navigator && import.meta.env.PROD) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  });
}
