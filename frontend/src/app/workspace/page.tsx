"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import {
  AlertCircle,
  BarChart,
  BookOpen,
  FileText,
  LogOut,
  Menu,
  Play,
  Search,
  Settings,
  Users,
  X,
} from "lucide-react";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import { JobDescriptionPanel } from "@/components/JobDescriptionPanel";
import { FileUploadZone } from "@/components/FileUploadZone";
import { AgentViewerPanel } from "@/components/AgentViewerPanel";
import HistorySidebar from "@/components/HistorySidebar";
import ProfileSettingsModal from "@/components/ProfileSettingsModal";
import SemmalLogo from "@/components/SemmalLogo";
import { InstallAppButton } from "@/components/ui/InstallAppButton";
import { SkillGapTab } from "@/components/tabs/SkillGapTab";
import { OptimizerTab } from "@/components/tabs/OptimizerTab";
import { JobFinderTab } from "@/components/tabs/JobFinderTab";
import { InterviewTab } from "@/components/tabs/InterviewTab";
import { useAuth } from "@/context/AuthContext";
import { useJob } from "@/context/JobContext";
import { extractApiErrorMessage } from "@/lib/ApiClient";
import { authService } from "@/lib/services/AuthService";
import { hiringService } from "@/lib/services/HiringService";
import { RankingResult } from "@/lib/types";

export default function WorkspacePage() {
  const { jobDescription, setJobDescription, uploadedFiles, setUploadedFiles } = useJob();
  const [activeTab, setActiveTab] = useState("ranking");
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);
  const [isProfileModalOpen, setIsProfileModalOpen] = useState(false);
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(null);
  const [historyRefreshTrigger, setHistoryRefreshTrigger] = useState(0);

  const [isOrchestrating, setIsOrchestrating] = useState(false);
  const [rankingResults, setRankingResults] = useState<RankingResult[] | null>(null);

  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isBackendHealthy, setIsBackendHealthy] = useState<boolean | null>(null);

  const canRunAnalysis = jobDescription.trim().length > 0 && uploadedFiles.length > 0;
  const { user, loading, logout } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login/");
    } else if (!loading && user && !user.onboarding_completed) {
      router.replace("/onboarding/");
    }
  }, [user, loading, router]);

  useEffect(() => {
    let active = true;
    authService.checkHealth().then((healthy) => {
      if (active) setIsBackendHealthy(healthy);
    });
    return () => {
      active = false;
    };
  }, []);

  const handleSessionSelect = async (sessionId: string) => {
    setCurrentSessionId(sessionId);
    if (!sessionId) {
      setJobDescription("");
      setUploadedFiles([]);
      setRankingResults(null);
      setActiveTab("ranking");
      setIsDrawerOpen(false);
      return;
    }

    try {
      setIsOrchestrating(true);
      const data = await hiringService.getSessionDetails(sessionId);
      setJobDescription(data.session.job_description || "");
      setRankingResults(data.results);
      setIsDrawerOpen(false);
    } catch (error: unknown) {
      setErrorMessage(extractApiErrorMessage(error, "Failed to load session."));
    } finally {
      setIsOrchestrating(false);
    }
  };

  const handleRunRanking = async () => {
    if (!canRunAnalysis) return;

    setIsOrchestrating(true);
    setErrorMessage(null);
    setRankingResults(null);

    try {
      const data = await hiringService.analyzeCandidates(jobDescription, uploadedFiles);
      setRankingResults(data);
      if (data.length > 0 && data[0].session_id) {
        setCurrentSessionId(data[0].session_id);
        setHistoryRefreshTrigger((prev) => prev + 1);
      }
    } catch (error: unknown) {
      setErrorMessage(
        extractApiErrorMessage(error, "An unexpected error occurred while connecting to the backend.")
      );
    } finally {
      setIsOrchestrating(false);
    }
  };

  const tabs = [
    { id: "ranking", label: "Ranking & Bias", icon: BarChart },
    { id: "skills", label: "Skill Gap", icon: BookOpen },
    { id: "optimizer", label: "Optimizer", icon: FileText },
    { id: "jobs", label: "Job Finder", icon: Search },
    { id: "interview", label: "Interview", icon: Users },
  ];

  if (loading || !user || !user.onboarding_completed) {
    return (
      <div className="min-h-screen bg-transparent flex items-center justify-center">
        <div className="text-[#F5EFE6]/70">Loading workspace...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-transparent text-[#F5EFE6] selection:bg-[#D9A646]/30 flex overflow-hidden">
      {/* Sliding History Drawer */}
      <div
        className={`fixed inset-y-0 left-0 z-50 transform transition-transform duration-300 ease-in-out ${
          isDrawerOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <HistorySidebar
          onSelectSession={handleSessionSelect}
          currentSessionId={currentSessionId}
          onClose={() => setIsDrawerOpen(false)}
          refreshTrigger={historyRefreshTrigger}
        />
      </div>

      {isDrawerOpen && (
        <div className="fixed inset-0 bg-black/50 z-40 lg:hidden" onClick={() => setIsDrawerOpen(false)} />
      )}

      <main className="flex-1 max-w-7xl mx-auto p-4 md:p-8 overflow-y-auto">
        {/* Header */}
        <div className="mb-8 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <button
              type="button"
              onClick={() => setIsDrawerOpen(!isDrawerOpen)}
              className="p-2 text-[#F5EFE6]/70 hover:text-[#F5EFE6] hover:bg-[#5C141F] rounded-lg transition-colors cursor-pointer"
              aria-label="Toggle session history"
            >
              <Menu className="w-6 h-6" />
            </button>
            <Link href="/" className="flex items-center gap-3 group">
              <SemmalLogo width={56} height={56} />
              <div>
                <div className="flex items-center gap-2">
                  <h1 className="text-3xl font-bold tracking-tight text-[#D9A646] font-serif">Semmal</h1>
                  <span className="text-[11px] uppercase tracking-wider px-2 py-0.5 rounded-full bg-[#5C141F] text-[#F6D88A] border border-[#D9A646]/30">
                    {user.role_mode === "recruiter" ? "Recruiter" : "Candidate"}
                  </span>
                </div>
                <p className="text-[#F5EFE6]/70 mt-0.5 italic text-sm">
                  {user.full_name ? `Welcome back, ${user.full_name}` : "Know Your Worth. Find Your Way."}
                </p>
              </div>
            </Link>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <InstallAppButton variant="compact" label="Download App" />
            <button
              type="button"
              onClick={() => setIsProfileModalOpen(true)}
              className="flex items-center gap-2 px-4 py-2 text-sm text-[#F5EFE6]/75 hover:text-[#F5EFE6] hover:bg-[#5C141F] rounded-lg transition-colors cursor-pointer"
            >
              <Settings className="w-4 h-4" />
              Settings
            </button>
            <button
              type="button"
              onClick={logout}
              className="flex items-center gap-2 px-4 py-2 text-sm text-[#F5EFE6]/75 hover:text-[#F5EFE6] hover:bg-[#5C141F] rounded-lg transition-colors cursor-pointer"
            >
              <LogOut className="w-4 h-4" />
              Sign Out
            </button>
          </div>
        </div>

        {/* Error States */}
        {errorMessage && (
          <div className="mb-6 flex items-start justify-between bg-rose-950/40 border border-rose-900/50 p-4 rounded-xl shadow-lg">
            <div className="flex items-start gap-3">
              <AlertCircle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
              <div>
                <h3 className="text-sm font-medium text-rose-300">Action Failed</h3>
                <p className="text-sm text-rose-400/80 mt-1">{errorMessage}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setErrorMessage(null)}
              className="text-rose-400/50 hover:text-rose-300 transition-colors"
              aria-label="Dismiss error"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        )}

        {isBackendHealthy === false && (
          <div className="mb-6 flex items-start gap-3 bg-amber-950/40 border border-amber-900/50 p-4 rounded-xl shadow-lg">
            <AlertCircle className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" />
            <div>
              <h3 className="text-sm font-medium text-amber-300">Backend Unreachable</h3>
              <p className="text-sm text-amber-400/80 mt-1">
                Please ensure the FastAPI backend is running and reachable.
              </p>
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-4 space-y-6">
            <ErrorBoundary fallbackMessage="Job Description Panel crashed.">
              <JobDescriptionPanel
                value={jobDescription}
                onChange={setJobDescription}
                disabled={isOrchestrating}
              />
            </ErrorBoundary>

            <ErrorBoundary fallbackMessage="File Upload Zone crashed.">
              <FileUploadZone
                files={uploadedFiles}
                onFilesChange={setUploadedFiles}
                disabled={isOrchestrating}
              />
            </ErrorBoundary>
          </div>

          <div className="lg:col-span-8 flex flex-col h-full">
            <div className="flex overflow-x-auto border-b border-[#D9A646]/20 mb-6 scrollbar-hide">
              {tabs.map((tab) => {
                const Icon = tab.icon;
                const isActive = activeTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setActiveTab(tab.id)}
                    className={`relative flex items-center gap-2 px-6 py-4 text-sm font-medium transition-colors whitespace-nowrap cursor-pointer ${
                      isActive
                        ? "text-[#D9A646]"
                        : "text-[#F5EFE6]/70 hover:text-[#F5EFE6] hover:bg-[#5C141F]/30"
                    }`}
                  >
                    <Icon className="w-4 h-4 z-10 relative" />
                    <span className="z-10 relative">{tab.label}</span>
                    {isActive && (
                      <motion.div
                        layoutId="activeTabIndicator"
                        className="absolute bottom-0 left-0 right-0 h-0.5 bg-[#D9A646]"
                        transition={{ type: "spring", stiffness: 300, damping: 30 }}
                      />
                    )}
                  </button>
                );
              })}
            </div>

            <div className="flex-1 bg-[#3A0A11]/50 border border-[#D9A646]/20 rounded-2xl p-6 shadow-xl relative overflow-hidden">
              <div className="absolute inset-0 bg-gradient-to-br from-[#D9A646]/5 to-[#F6D88A]/5 pointer-events-none" />

              <AnimatePresence mode="wait">
                <motion.div
                  key={activeTab}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -10 }}
                  transition={{ duration: 0.2 }}
                  className="h-full flex flex-col relative z-10"
                >
                  {activeTab === "ranking" && (
                    <>
                      <div className="flex justify-between items-center mb-6">
                        <h2 className="text-xl font-bold font-serif text-[#F5EFE6]">
                          Ranking &amp; Bias Analysis
                        </h2>
                        <button
                          type="button"
                          onClick={handleRunRanking}
                          disabled={!canRunAnalysis || isOrchestrating}
                          className={`flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                            !canRunAnalysis
                              ? "bg-[#5C141F] text-[#F5EFE6]/50 cursor-not-allowed"
                              : isOrchestrating
                              ? "bg-[#D9A646]/50 text-[#3A0A11] cursor-wait"
                              : "bg-gradient-to-r from-[#D9A646] to-[#F6D88A] hover:bg-[#D9A646] text-[#3A0A11] shadow-lg shadow-[#D9A646]/20 cursor-pointer"
                          }`}
                        >
                          {isOrchestrating ? (
                            <div className="w-4 h-4 border-2 border-[#3A0A11]/20 border-t-[#3A0A11] rounded-full animate-spin" />
                          ) : (
                            <Play className="w-4 h-4" />
                          )}
                          {isOrchestrating ? "Analyzing..." : "Run Analysis"}
                        </button>
                      </div>
                      <ErrorBoundary fallbackMessage="Agent Viewer Panel crashed.">
                        <AgentViewerPanel isOrchestrating={isOrchestrating} results={rankingResults} />
                      </ErrorBoundary>
                    </>
                  )}

                  {activeTab === "skills" && <SkillGapTab />}
                  {activeTab === "optimizer" && <OptimizerTab />}
                  {activeTab === "jobs" && <JobFinderTab />}
                  {activeTab === "interview" && (
                    <InterviewTab currentSessionId={currentSessionId} rankingResults={rankingResults} />
                  )}
                </motion.div>
              </AnimatePresence>
            </div>
          </div>
        </div>
      </main>

      {isProfileModalOpen && <ProfileSettingsModal onClose={() => setIsProfileModalOpen(false)} />}
    </div>
  );
}
