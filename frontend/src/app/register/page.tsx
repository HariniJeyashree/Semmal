"use client";

import React, { useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { ArrowLeft, CheckCircle2, Eye, EyeOff, Lock, Mail, User } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { extractApiErrorMessage } from "@/lib/ApiClient";
import { authService } from "@/lib/services/AuthService";
import { InstallAppButton } from "@/components/ui/InstallAppButton";

export default function RegisterPage() {
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const router = useRouter();
  const { login } = useAuth();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    if (password.length < 8) {
      setError("Password must be at least 8 characters long.");
      return;
    }

    setIsLoading(true);
    try {
      const normalizedEmail = email.trim();
      await authService.register(normalizedEmail, password, fullName.trim() || undefined);

      // Auto-login and send straight to onboarding for a seamless first-run experience
      try {
        const tokenRes = await authService.login(normalizedEmail, password);
        const me = await authService.getMe(tokenRes.access_token);
        setSuccess(true);
        login(tokenRes.access_token, me);
        return;
      } catch {
        setSuccess(true);
        setTimeout(() => {
          router.push("/login/");
        }, 1200);
      }
    } catch (err: unknown) {
      setError(extractApiErrorMessage(err, "Registration failed. Please try again."));
    } finally {
      setIsLoading(false);
    }
  };

  if (success) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0D0604] text-[#F5EFE6] px-4">
        <div className="text-center space-y-4 bg-[#3A0A11]/85 border border-[#D9A646]/30 rounded-3xl p-8 max-w-md w-full">
          <CheckCircle2 className="w-12 h-12 text-emerald-400 mx-auto" />
          <h2 className="text-2xl font-bold font-serif text-[#F6D88A]">Account Created!</h2>
          <p className="text-sm text-[#F5EFE6]/75">Launching your personalized onboarding...</p>
        </div>
      </div>
    );
  }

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
              width={130}
              height={142}
              className="object-contain mb-3"
              unoptimized
              priority
            />
            <h1 className="text-3xl font-bold font-serif text-[#D9A646]">Create Account</h1>
            <p className="text-sm text-[#F5EFE6]/70 mt-1">
              Start analyzing resumes, skill gaps, and interviews with Semmal
            </p>
          </div>

          {error && (
            <div className="p-3.5 bg-rose-500/15 border border-rose-500/35 text-rose-200 rounded-xl text-sm">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="reg-name" className="block text-sm font-medium text-[#F5EFE6]/85 mb-1.5">
                Full Name <span className="text-xs text-[#F5EFE6]/50">(Optional)</span>
              </label>
              <div className="relative">
                <User className="w-4 h-4 text-[#D9A646]/70 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="reg-name"
                  type="text"
                  autoComplete="name"
                  placeholder="Alex Rivera"
                  className="w-full pl-10 pr-4 py-2.5 bg-[#120807] border border-[#D9A646]/25 rounded-xl focus:ring-2 focus:ring-[#D9A646]/60 focus:border-[#D9A646] focus:outline-none text-sm"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                />
              </div>
            </div>

            <div>
              <label htmlFor="reg-email" className="block text-sm font-medium text-[#F5EFE6]/85 mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-[#D9A646]/70 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="reg-email"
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
              <label htmlFor="reg-password" className="block text-sm font-medium text-[#F5EFE6]/85 mb-1.5">
                Password <span className="text-xs text-[#F5EFE6]/50">(min. 8 characters)</span>
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-[#D9A646]/70 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="reg-password"
                  type={showPassword ? "text" : "password"}
                  required
                  minLength={8}
                  autoComplete="new-password"
                  placeholder="Create a strong password"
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

            <div>
              <label htmlFor="reg-confirm" className="block text-sm font-medium text-[#F5EFE6]/85 mb-1.5">
                Confirm Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-[#D9A646]/70 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="reg-confirm"
                  type={showPassword ? "text" : "password"}
                  required
                  minLength={8}
                  autoComplete="new-password"
                  placeholder="Repeat your password"
                  className="w-full pl-10 pr-4 py-2.5 bg-[#120807] border border-[#D9A646]/25 rounded-xl focus:ring-2 focus:ring-[#D9A646]/60 focus:border-[#D9A646] focus:outline-none text-sm"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="w-full py-3 px-4 bg-gradient-to-r from-[#D9A646] to-[#F6D88A] hover:brightness-105 text-[#3A0A11] rounded-xl font-semibold transition-all disabled:opacity-50 shadow-lg shadow-[#D9A646]/20 cursor-pointer"
            >
              {isLoading ? "Creating Account..." : "Sign Up & Continue"}
            </button>
          </form>

          <p className="text-center text-sm text-[#F5EFE6]/70">
            Already have an account?{" "}
            <Link href="/login/" className="text-[#D9A646] hover:text-[#F6D88A] font-medium">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
