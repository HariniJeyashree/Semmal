"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { tokenStorage } from "@/lib/ApiClient";
import { authService } from "@/lib/services/AuthService";
import { User } from "@/lib/types";

interface AuthContextType {
  user: User | null;
  loading: boolean;
  login: (token: string, user: User) => void;
  updateUser: (user: User) => void;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType>({
  user: null,
  loading: true,
  login: () => {},
  updateUser: () => {},
  logout: async () => {},
});

export const AuthProvider = ({ children }: { children: React.ReactNode }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    let active = true;
    const initAuth = async () => {
      const token = tokenStorage.getAccessToken();
      if (token) {
        try {
          const me = await authService.getMe(token);
          if (active) setUser(me);
        } catch {
          tokenStorage.clearAccessToken();
        }
      }
      if (active) setLoading(false);
    };
    initAuth();
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(
    (token: string, nextUser: User) => {
      tokenStorage.setAccessToken(token);
      setUser(nextUser);
      if (nextUser.onboarding_completed) {
        router.push("/workspace/");
      } else {
        router.push("/onboarding/");
      }
    },
    [router]
  );

  const updateUser = useCallback((nextUser: User) => {
    setUser(nextUser);
  }, []);

  const logout = useCallback(async () => {
    try {
      await authService.logout();
    } catch {
      // Clear local session even if logout cookie call fails offline
    }
    tokenStorage.clearAccessToken();
    setUser(null);
    router.push("/login/");
  }, [router]);

  return (
    <AuthContext.Provider value={{ user, loading, login, updateUser, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
