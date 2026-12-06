import { createContext, useContext, useMemo, useState } from "react";
import { api } from "./api.js";

const STORAGE_KEY = "rentmate.session";
const AuthContext = createContext(null);

function readSession() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY)) || null;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [session, setSession] = useState(readSession);

  const value = useMemo(
    () => ({
      user: session?.user ?? null,
      token: session?.token ?? null,
      async login(email, password) {
        const result = await api.login({ email, password });
        const next = {
          token: result.data.accessToken,
          user: result.data.user,
        };
        localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
        setSession(next);
      },
      async register(form) {
        await api.register(form);
        const result = await api.login({
          email: form.email,
          password: form.password,
        });
        const next = {
          token: result.data.accessToken,
          user: result.data.user,
        };
        localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
        setSession(next);
      },
      logout() {
        localStorage.removeItem(STORAGE_KEY);
        setSession(null);
      },
    }),
    [session]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
