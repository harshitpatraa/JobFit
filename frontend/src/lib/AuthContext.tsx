import { createContext, ReactNode, useCallback, useContext, useEffect, useMemo, useState } from "react";
import * as api from "./api";
import type { User } from "./types";

interface Auth {
  user: User | null; loading: boolean;
  login: (email: string, pw: string) => Promise<void>;
  register: (email: string, pw: string, name?: string) => Promise<void>;
  google: (credential: string) => Promise<void>;
  logout: () => void; setUser: (u: User) => void; removeAccount: () => Promise<void>;
}
const Ctx = createContext<Auth | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(!!api.getToken());

  useEffect(() => {
    if (!api.getToken()) return;
    api.fetchMe().then(setUser).catch(() => api.setToken(null)).finally(() => setLoading(false)); // expired/invalid token: sign out quietly
  }, []);

  const accept = useCallback((r: api.AuthOut) => { api.setToken(r.access_token); setUser(r.user); }, []);
  const value = useMemo<Auth>(() => ({
    user, loading, setUser,
    login: async (e, p) => accept(await api.login(e, p)),
    register: async (e, p, n) => accept(await api.register(e, p, n)),
    google: async (c) => accept(await api.googleSignIn(c)),
    logout: () => { api.setToken(null); setUser(null); },
    removeAccount: async () => { await api.deleteAccount(); api.setToken(null); setUser(null); },
  }), [user, loading, accept]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth(): Auth {
  const c = useContext(Ctx);
  if (!c) throw new Error("useAuth must be used inside AuthProvider");
  return c;
}
