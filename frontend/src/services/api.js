import axios from "axios";

// Tamir backend: Django DRF Token auth, base /api/v1/
// Env: VITE_API_URL (build time). Production default is same-origin `/api/v1`
// (nginx proxies it to Django); dev default is the local Django server.
const rawBaseURL =
  import.meta.env.VITE_API_URL ||
  (import.meta.env.DEV ? "http://127.0.0.1:8001/api/v1" : "/api/v1");
const normalizedBaseURL = rawBaseURL.replace(/\/+$/, "");

const api = axios.create({
  baseURL: normalizedBaseURL,
  headers: {
    "Content-Type": "application/json",
  },
});

export function getStoredToken() {
  return localStorage.getItem("tamir_token") || "";
}

export function setStoredToken(token) {
  if (token) localStorage.setItem("tamir_token", token);
}

export function clearStoredToken() {
  localStorage.removeItem("tamir_token");
}

api.interceptors.request.use((config) => {
  // آپلود فایل: مرورگر باید خودش Content-Type را با boundary بسازد.
  // اگر روی اینستنس FormData هدر JSON بماند، DRF بدنه را JSON پارس می‌کند و 400 می‌دهد.
  if (typeof FormData !== "undefined" && config.data instanceof FormData) {
    if (typeof config.headers?.delete === "function") {
      config.headers.delete("Content-Type");
    } else {
      delete config.headers["Content-Type"];
      delete config.headers["content-type"];
    }
  }
  const token = getStoredToken();
  if (token) {
    config.headers.Authorization = `Token ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Token invalid/expired -> clear + notify AuthContext (state reset +
      // ProtectedRoute redirect). Auth endpoints (login/otp) excluded so
      // wrong-password 401 never logs out.
      const url = error.config?.url || "";
      const isAuthEndpoint =
        url.includes("auth/token") || url.includes("auth/otp/");
      if (!isAuthEndpoint) {
        clearStoredToken();
        window.dispatchEvent(new Event("tamir:unauthorized"));
      }
    }
    if (error.response?.status === 403) {
      // Global 403 signal — UI shows friendly access message (no logout).
      window.dispatchEvent(
        new CustomEvent("tamir:forbidden", {
          detail: { url: error.config?.url || "", msg: error.response?.data?.detail || "" },
        })
      );
    }
    return Promise.reject(error);
  }
);

export default api;
