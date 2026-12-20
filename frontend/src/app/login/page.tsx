"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { ArrowLeft, Eye, EyeOff, Lock, Mail, Sparkles } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { extractApiErrorMessage } from "@/lib/ApiClient";
import { authService } from "@/lib/services/AuthService";
import { InstallAppButton } from "@/components/ui/InstallAppButton";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const { user, loading, login } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && user) {
      router.replace(user.onboarding_completed ? "/workspace/" : "/onboarding/");
    }
  }, [user, loading, router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setIsLoading(true);

    try {
      const tokenRes = await authService.login(email.trim(), password);
      const userData = await authService.getMe(tokenRes.access_token);
      login(tokenRes.access_token, userData);
    } catch (err: unknown) {
      setError(extractApiErrorMessage(err, "Login failed. Please check your credentials."));
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#0D0604] text-[#F5EFE6] px-4 py-6">
      <div className="max-w-5xl w-full mx-auto flex items-center justify-between mb-6">
        <Link
          href="/"
          className="inline-flex items-center gap-2 text-sm text-[#F5EFE6]/75 hover:text-[#D9A646] transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Home
        </Link>
        <InstallAppButton variant="compact" label="Download App" />
      </div>

      <div className="flex-1 flex items-center justify-center">
        <div className="w-full max-w-md p-8 space-y-6 bg-[#3A0A11]/90 border border-[#D9A646]/30 rounded-3xl shadow-2xl">
          <div className="flex flex-col items-center text-center">
            <Image
              src="/Semmal_Logo_Final.png"
              alt="Semmal Logo"
              width={140}
              height={153}
              className="object-contain mb-3"
              unoptimized
              priority
            />
            <div className="inline-flex items-center gap-1.5 text-xs text-[#F6D88A] bg-[#5C141F] px-3 py-1 rounded-full mb-3">
              <Sparkles className="w-3.5 h-3.5 text-[#D9A646]" />
              Semmal AI Copilot
            </div>
            <h1 className="text-3xl font-bold font-serif text-[#D9A646]">Welcome Back</h1>
            <p className="text-sm text-[#F5EFE6]/70 mt-1">
              Sign in to access your hiring &amp; career preparation workspace
            </p>
          </div>

          {error && (
            <div className="p-3.5 bg-rose-500/15 border border-rose-500/35 text-rose-200 rounded-xl text-sm">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="login-email" className="block text-sm font-medium text-[#F5EFE6]/85 mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-[#D9A646]/70 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="login-email"
                  type="email"
                  required
                  autoComplete="email"
                  placeholder="you@example.com"
                  className="w-full pl-10 pr-4 py-2.5 bg-[#120807] border border-[#D9A646]/25 rounded-xl focus:ring-2 focus:ring-[#D9A646]/60 focus:border-[#D9A646] focus:outline-none text-sm"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </div>
            </div>

            <div>
              <label htmlFor="login-password" className="block text-sm font-medium text-[#F5EFE6]/85 mb-1.5">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-[#D9A646]/70 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="login-password"
                  type={showPassword ? "text" : "password"}
                  required
                  autoComplete="current-password"
                  placeholder="Enter your password"
                  className="w-full pl-10 pr-11 py-2.5 bg-[#120807] border border-[#D9A646]/25 rounded-xl focus:ring-2 focus:ring-[#D9A646]/60 focus:border-[#D9A646] focus:outline-none text-sm"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-[#F5EFE6]/50 hover:text-[#D9A646]"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="w-full py-3 px-4 bg-gradient-to-r from-[#D9A646] to-[#F6D88A] hover:brightness-105 text-[#3A0A11] rounded-xl font-semibold transition-all disabled:opacity-50 shadow-lg shadow-[#D9A646]/20 cursor-pointer"
            >
              {isLoading ? "Signing in..." : "Sign In"}
            </button>
          </form>

          <p className="text-center text-sm text-[#F5EFE6]/70">
            Don&apos;t have an account?{" "}
            <Link href="/register/" className="text-[#D9A646] hover:text-[#F6D88A] font-medium">
              Create one
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
