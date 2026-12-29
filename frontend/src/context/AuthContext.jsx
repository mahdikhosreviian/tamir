import { createContext, useContext, useEffect, useState, useCallback } from "react";
import api, { getStoredToken, setStoredToken, clearStoredToken } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [token, setToken] = useState(() => getStoredToken());

  const isAuthenticated = !!token && !!user;

  const loadUser = useCallback(async () => {
    const t = getStoredToken();
    if (!t) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const response = await api.get("/auth/me/");
      setUser(response.data);
    } catch (error) {
      const status = error.response?.status;
      if (status === 401 || status === 403) {
        clearStoredToken();
        setToken("");
        setUser(null);
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadUser();
  }, [loadUser]);

  const login = async (username, password) => {
    // Tamir backend: POST /api/v1/auth/token/ {username, password} -> {token}
    const response = await api.post("/auth/token/", { username, password });
    const { token: newToken } = response.data;
    setStoredToken(newToken);
    setToken(newToken);
    const userResponse = await api.get("/auth/me/");
    setUser(userResponse.data);
    return userResponse.data;
  };

  const otpRequest = async (phone) => {
    // POST /api/v1/auth/otp/request/ {phone} -> {detail, expires_in}
    const response = await api.post("/auth/otp/request/", { phone });
    return response.data;
  };

  const otpVerify = async (phone, code, name = "") => {
    // POST /api/v1/auth/otp/verify/ {phone, code, name?} -> {token}
    // name ekhtiari: faghat baraye sabt-nam aval (backend: sakht ya takmil
    // name pishfarz؛ name vagheyi mojod baznevisi nemishe).
    const body = { phone, code };
    if (name && name.trim()) body.name = name.trim();
    const response = await api.post("/auth/otp/verify/", body);
    const { token: newToken } = response.data;
    setStoredToken(newToken);
    setToken(newToken);
    const userResponse = await api.get("/auth/me/");
    setUser(userResponse.data);
    return userResponse.data;
  };

  const register = async (phone, password, name) => {
    // POST /api/v1/auth/register/ {phone, password, name} -> {token}
    // Faghat shomare jadid؛ tekrari/staff → 400 (bayaad login kone).
    const response = await api.post("/auth/register/", { phone, password, name });
    const { token: newToken } = response.data;
    setStoredToken(newToken);
    setToken(newToken);
    const userResponse = await api.get("/auth/me/");
    setUser(userResponse.data);
    return userResponse.data;
  };

  const logout = useCallback(() => {
    clearStoredToken();
    setToken("");
    setUser(null);
    // Shared-device hygiene: drop cached app shell (media/API are never cached).
    if ("caches" in window) {
      caches
        .keys()
        .then((keys) =>
          Promise.all(
            keys.filter((k) => k.startsWith("tamir-")).map((k) => caches.delete(k))
          )
        )
        .catch(() => {});
    }
  }, []);

  // 401 az interceptor (token expired/invalid) -> state reset (redirect auto).
  useEffect(() => {
    const handler = () => logout();
    window.addEventListener("tamir:unauthorized", handler);
    return () => window.removeEventListener("tamir:unauthorized", handler);
  }, [logout]);

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated,
        login,
        otpRequest,
        otpVerify,
        register,
        logout,
        // Tamir roles: owner / apprentice / customer (backend accounts)
        userType: user?.role || user?.user_type || null,
        refreshUser: loadUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
