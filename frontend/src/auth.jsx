import { createContext, useContext, useEffect, useState, useCallback } from "react";
import { api, getToken, setToken } from "./api";

const Ctx = createContext(null);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);

  const refresh = useCallback(async () => {
    if (!getToken()) { setUser(null); setReady(true); return; }
    try { setUser(await api("/api/auth/me")); } catch { setToken(null); setUser(null); }
    setReady(true);
  }, []);
  useEffect(() => { refresh(); }, [refresh]);

  const login = async (email, password) => {
    const r = await api("/api/auth/login", { method: "POST", body: { email, password }, auth: false });
    setToken(r.access_token); setUser(r.user); return r.user;
  };
  const register = async (payload) => {
    const r = await api("/api/auth/register", { method: "POST", body: payload, auth: false });
    setToken(r.access_token); setUser(r.user); return r.user;
  };
  const logout = async () => {
    try { await api("/api/auth/logout", { method: "POST" }); } catch { /* token mungkin sudah kedaluwarsa */ }
    setToken(null); setUser(null);
  };
  return <Ctx.Provider value={{ user, ready, login, register, logout, refresh }}>{children}</Ctx.Provider>;
}
