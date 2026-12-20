"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowLeft, ArrowRight, Briefcase, CheckCircle2, Sparkles, UserCheck } from "lucide-react";
import SemmalLogo from "@/components/SemmalLogo";
import { InstallAppButton } from "@/components/ui/InstallAppButton";
import { useAuth } from "@/context/AuthContext";
import { useJob } from "@/context/JobContext";
import { extractApiErrorMessage } from "@/lib/ApiClient";
import { authService } from "@/lib/services/AuthService";
import { RoleMode } from "@/lib/types";

const ROLE_SUGGESTIONS = [
  "Applied AI Engineer",
  "Full-Stack Engineer",
  "Data Scientist",
  "Backend Python Engineer",
  "Product Manager",
];

const EXPERIENCE_LEVELS = ["Internship", "Entry-Level", "Mid-Level", "Senior", "Executive"];

const SAMPLE_JD = `Applied AI Engineer
We are seeking an Applied AI Engineer experienced in Python, FastAPI, TypeScript/Next.js, RAG pipelines (ChromaDB or pgvector), and LLM evaluation.
Responsibilities:
- Design multi-agent orchestration pipelines with structured JSON outputs and resilient retries.
- Build semantic search and skill-matching workflows backed by PostgreSQL and vector stores.
- Collaborate across product and engineering to ship reliable AI-assisted user experiences.`;

export default function OnboardingPage() {
  const { user, loading, updateUser } = useAuth();
  const { setJobDescription } = useJob();
  const router = useRouter();

  const [step, setStep] = useState(1);
  const [fullNameDraft, setFullNameDraft] = useState<string | null>(null);
  const [roleModeDraft, setRoleModeDraft] = useState<RoleMode | null>(null);
  const [targetRoleDraft, setTargetRoleDraft] = useState<string | null>(null);
  const [experienceLevelDraft, setExperienceLevelDraft] = useState<string | null>(null);
  const [preloadSampleJd, setPreloadSampleJd] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fullName = fullNameDraft ?? user?.full_name ?? "";
  const roleMode: RoleMode = roleModeDraft ?? user?.role_mode ?? "candidate";
  const targetRole = targetRoleDraft ?? user?.target_role ?? "Applied AI Engineer";
  const experienceLevel = experienceLevelDraft ?? user?.experience_level ?? "Mid-Level";

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login/");
    }
  }, [loading, user, router]);

  const finishOnboarding = async (skipTemplate: boolean = false) => {
    setIsSaving(true);
    setError(null);
    try {
      const updated = await authService.updateOnboarding({
        full_name: fullName.trim() || undefined,
        role_mode: roleMode,
        target_role: targetRole.trim() || undefined,
        experience_level: experienceLevel,
        onboarding_completed: true,
      });
      updateUser(updated);
      if (!skipTemplate && preloadSampleJd) {
        setJobDescription(SAMPLE_JD);
      }
      router.push("/workspace/");
    } catch (err: unknown) {
      setError(extractApiErrorMessage(err, "Could not save onboarding preferences."));
    } finally {
      setIsSaving(false);
    }
  };

  if (loading || !user) {
    return (
      <div className="min-h-screen flex items-center justify-center text-[#F5EFE6]/70">
        Loading onboarding...
      </div>
    );
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-4 py-10 text-[#F5EFE6]">
      <div className="w-full max-w-2xl bg-[#3A0A11]/90 border border-[#D9A646]/30 rounded-3xl p-6 sm:p-8 shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between gap-4 border-b border-[#D9A646]/20 pb-5 mb-6">
          <div className="flex items-center gap-3">
            <SemmalLogo width={44} height={44} />
            <div>
              <h1 className="text-xl font-bold font-serif text-[#D9A646]">Welcome to Semmal</h1>
              <p className="text-xs text-[#F5EFE6]/65">Step {step} of 3 &mdash; Personalize your copilot</p>
            </div>
          </div>

          <button
            type="button"
            disabled={isSaving}
            onClick={() => finishOnboarding(true)}
            className="text-xs text-[#F5EFE6]/65 hover:text-[#D9A646] transition-colors cursor-pointer"
          >
            Skip for now
          </button>
        </div>

        {/* Step progress bar */}
        <div className="grid grid-cols-3 gap-2 mb-8">
          {[1, 2, 3].map((idx) => (
            <div
              key={idx}
              className={`h-1.5 rounded-full transition-colors ${
                idx <= step ? "bg-gradient-to-r from-[#D9A646] to-[#F6D88A]" : "bg-[#5C141F]"
              }`}
            />
          ))}
        </div>

        {error && (
          <div className="mb-5 p-3.5 rounded-xl bg-rose-500/15 border border-rose-500/35 text-sm text-rose-200">
            {error}
          </div>
        )}

        {/* Step 1: Role Mode & Name */}
        {step === 1 && (
          <div className="space-y-6">
            <div>
              <h2 className="text-2xl font-bold font-serif text-[#F5EFE6]">How will you use Semmal?</h2>
              <p className="text-sm text-[#F5EFE6]/70 mt-1">
                We tailor your workspace defaults depending on your primary workflow.
              </p>
            </div>

            <div>
              <label htmlFor="onb-name" className="block text-sm font-medium text-[#F5EFE6]/85 mb-1.5">
                Your Name
              </label>
              <input
                id="onb-name"
                type="text"
                value={fullName}
                onChange={(e) => setFullNameDraft(e.target.value)}
                placeholder="e.g. Priya Sharma"
                className="w-full px-4 py-2.5 bg-[#120807] border border-[#D9A646]/25 rounded-xl text-sm focus:outline-none focus:border-[#D9A646]"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <button
                type="button"
                onClick={() => setRoleModeDraft("candidate")}
                className={`p-5 rounded-2xl border text-left transition-all cursor-pointer ${
                  roleMode === "candidate"
                    ? "bg-[#5C141F] border-[#D9A646] shadow-lg shadow-[#D9A646]/10"
                    : "bg-[#120807]/50 border-[#D9A646]/20 hover:border-[#D9A646]/45"
                }`}
              >
                <UserCheck className="w-6 h-6 text-[#D9A646] mb-3" />
                <div className="font-bold text-[#F5EFE6]">Candidate / Job Seeker</div>
                <p className="text-xs text-[#F5EFE6]/70 mt-1">
                  Benchmark your resume, uncover missing skills, export an ATS PDF, and practice interviews.
                </p>
              </button>

              <button
                type="button"
                onClick={() => setRoleModeDraft("recruiter")}
                className={`p-5 rounded-2xl border text-left transition-all cursor-pointer ${
                  roleMode === "recruiter"
                    ? "bg-[#5C141F] border-[#D9A646] shadow-lg shadow-[#D9A646]/10"
                    : "bg-[#120807]/50 border-[#D9A646]/20 hover:border-[#D9A646]/45"
                }`}
              >
                <Briefcase className="w-6 h-6 text-[#D9A646] mb-3" />
                <div className="font-bold text-[#F5EFE6]">Recruiter / Hiring Team</div>
                <p className="text-xs text-[#F5EFE6]/70 mt-1">
                  Rank multiple candidate PDFs, audit scoring for bias, and generate structured interview plans.
                </p>
              </button>
            </div>
          </div>
        )}

        {/* Step 2: Target Role & Experience */}
        {step === 2 && (
          <div className="space-y-6">
            <div>
              <h2 className="text-2xl font-bold font-serif text-[#F5EFE6]">Target Role &amp; Level</h2>
              <p className="text-sm text-[#F5EFE6]/70 mt-1">
                Pre-configures Job Finder filters and skill-gap context for faster runs.
              </p>
            </div>

            <div>
              <label htmlFor="onb-role" className="block text-sm font-medium text-[#F5EFE6]/85 mb-1.5">
                Primary Role Title
              </label>
              <input
                id="onb-role"
                type="text"
                value={targetRole}
                onChange={(e) => setTargetRoleDraft(e.target.value)}
                placeholder="e.g. Applied AI Engineer"
                className="w-full px-4 py-2.5 bg-[#120807] border border-[#D9A646]/25 rounded-xl text-sm focus:outline-none focus:border-[#D9A646]"
              />
              <div className="flex flex-wrap gap-2 mt-3">
                {ROLE_SUGGESTIONS.map((role) => (
                  <button
                    key={role}
                    type="button"
                    onClick={() => setTargetRoleDraft(role)}
                    className={`text-xs px-3 py-1.5 rounded-full border transition-colors cursor-pointer ${
                      targetRole === role
                        ? "bg-[#D9A646] text-[#3A0A11] border-[#D9A646] font-semibold"
                        : "bg-[#120807]/60 text-[#F5EFE6]/80 border-[#D9A646]/25 hover:border-[#D9A646]/50"
                    }`}
                  >
                    {role}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-[#F5EFE6]/85 mb-2">Experience Level</label>
              <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
                {EXPERIENCE_LEVELS.map((level) => (
                  <button
                    key={level}
                    type="button"
                    onClick={() => setExperienceLevelDraft(level)}
                    className={`px-3 py-2 rounded-xl text-xs font-medium border transition-colors cursor-pointer ${
                      experienceLevel === level
                        ? "bg-[#D9A646] text-[#3A0A11] border-[#D9A646] font-semibold"
                        : "bg-[#120807]/60 text-[#F5EFE6]/80 border-[#D9A646]/25 hover:border-[#D9A646]/50"
                    }`}
                  >
                    {level}
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Step 3: Starter Setup & PWA Install */}
        {step === 3 && (
          <div className="space-y-6">
            <div>
              <h2 className="text-2xl font-bold font-serif text-[#F5EFE6]">Ready to Launch</h2>
              <p className="text-sm text-[#F5EFE6]/70 mt-1">
                Optionally pre-load a sample Job Description and install Semmal on your device.
              </p>
            </div>

            <label className="flex items-start gap-3 p-4 rounded-2xl bg-[#120807]/60 border border-[#D9A646]/25 cursor-pointer">
              <input
                type="checkbox"
                checked={preloadSampleJd}
                onChange={(e) => setPreloadSampleJd(e.target.checked)}
                className="mt-1 accent-[#D9A646]"
              />
              <div>
                <div className="text-sm font-semibold text-[#F6D88A]">
                  Pre-load a sample Applied AI Engineer Job Description
                </div>
                <p className="text-xs text-[#F5EFE6]/70 mt-0.5">
                  Lets you test Ranking, Skill Gap, and Resume Optimization right away after uploading a PDF.
                </p>
              </div>
            </label>

            <div className="p-5 rounded-2xl bg-[#5C141F]/50 border border-[#D9A646]/30 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div className="flex items-start gap-3">
                <Sparkles className="w-5 h-5 text-[#D9A646] shrink-0 mt-0.5" />
                <div>
                  <div className="text-sm font-semibold text-[#F5EFE6]">Download Semmal as a Web App</div>
                  <p className="text-xs text-[#F5EFE6]/70 mt-0.5">
                    Launch Semmal directly from your desktop or mobile home screen.
                  </p>
                </div>
              </div>
              <InstallAppButton variant="secondary" label="Download App" className="shrink-0" />
            </div>
          </div>
        )}

        {/* Footer Controls */}
        <div className="flex items-center justify-between pt-6 mt-8 border-t border-[#D9A646]/20">
          <button
            type="button"
            disabled={step === 1 || isSaving}
            onClick={() => setStep((s) => Math.max(1, s - 1))}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm text-[#F5EFE6]/75 hover:text-[#F5EFE6] disabled:opacity-35 cursor-pointer"
          >
            <ArrowLeft className="w-4 h-4" />
            Back
          </button>

          {step < 3 ? (
            <button
              type="button"
              onClick={() => setStep((s) => Math.min(3, s + 1))}
              className="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl bg-gradient-to-r from-[#D9A646] to-[#F6D88A] text-[#3A0A11] font-semibold text-sm shadow-lg shadow-[#D9A646]/20 cursor-pointer"
            >
              Continue
              <ArrowRight className="w-4 h-4" />
            </button>
          ) : (
            <button
              type="button"
              disabled={isSaving}
              onClick={() => finishOnboarding(false)}
              className="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl bg-gradient-to-r from-[#D9A646] to-[#F6D88A] text-[#3A0A11] font-semibold text-sm shadow-lg shadow-[#D9A646]/20 disabled:opacity-50 cursor-pointer"
            >
              <CheckCircle2 className="w-4 h-4" />
              {isSaving ? "Saving..." : "Enter Workspace"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
