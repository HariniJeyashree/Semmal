"use client";

import React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowRight,
  BarChart3,
  BookOpen,
  CheckCircle2,
  FileText,
  Lock,
  Search,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";
import SemmalLogo from "@/components/SemmalLogo";
import { InstallAppButton } from "@/components/ui/InstallAppButton";
import { FaqAccordion, FaqItem } from "@/components/ui/FaqAccordion";
import { useAuth } from "@/context/AuthContext";

const CAPABILITIES = [
  {
    icon: BarChart3,
    title: "Semantic Ranking & Bias Audit",
    description:
      "Evaluate single or batch resumes against any job description using session-isolated ChromaDB retrieval, with an independent Ethics Agent auditing every score for fairness.",
  },
  {
    icon: BookOpen,
    title: "Skill-Gap Intelligence",
    description:
      "Combines an ESCO 13,896-skill ML taxonomy with LLM reasoning to spotlight missing competencies and curated, verified free learning resources.",
  },
  {
    icon: FileText,
    title: "ATS-Safe One-Page Optimizer",
    description:
      "Rewrites and tailors your resume into a crisp, linear single-page A4 format with zero placeholders and instant downloadable PDF export.",
  },
  {
    icon: Search,
    title: "Targeted Job Discovery",
    description:
      "Analyzes your experience profile and generates tailored role titles, search keywords, and live search links for LinkedIn and Indeed.",
  },
  {
    icon: Users,
    title: "Interactive AI Interview Coach",
    description:
      "Generates role-specific technical and behavioral questions from your evaluation, scores your answers out of 10, and delivers actionable feedback.",
  },
  {
    icon: ShieldCheck,
    title: "Isolated Sessions & Resilience",
    description:
      "Every hiring session gets an isolated vector namespace and persistent history, backed by automatic Gemini-to-Groq failover and rate-limit protection.",
  },
];

const PIPELINE_STEPS = [
  {
    step: "01",
    title: "Set Your Goal & Upload PDFs",
    description:
      "Complete quick onboarding, paste your target job description, and upload one or more candidate PDF resumes.",
  },
  {
    step: "02",
    title: "Multi-Agent Evaluation",
    description:
      "Specialized agents extract JD requirements, retrieve relevant resume evidence, rank alignment, and audit for bias.",
  },
  {
    step: "03",
    title: "Optimize, Practice & Export",
    description:
      "Close skill gaps, export an ATS-ready A4 PDF resume, and rehearse custom interview questions with instant scoring.",
  },
];

const FAQS: FaqItem[] = [
  {
    question: "What is Semmal and who is it built for?",
    answer:
      "Semmal (செம்மல்) is a multi-agent career preparation and hiring copilot. Job seekers use it to spot skill gaps, rewrite resumes into ATS-safe A4 PDFs, and practice interviews, while recruiters use it to rank multiple candidate resumes fairly with automated bias auditing.",
  },
  {
    question: "How do I download Semmal as an app on my device?",
    answer:
      "Semmal is a Progressive Web App (PWA). Click any 'Download App' or 'Install App' button on this page, or use your browser's install prompt (Address bar install icon in Chrome/Edge, or Share → Add to Home Screen on iOS Safari) to run Semmal in its own standalone app window.",
  },
  {
    question: "How is my resume data kept private across sessions?",
    answer:
      "Each analysis session creates a dedicated, session-scoped vector collection in ChromaDB and stores results under your authenticated account in SQL storage. Deleting a session removes both the database records and the corresponding vector collection.",
  },
  {
    question: "What file formats and sizes are supported?",
    answer:
      "Semmal supports standard text-based PDF resumes up to 10 MB per file. You can upload a single resume for personal career coaching or multiple PDFs simultaneously for side-by-side candidate ranking.",
  },
  {
    question: "What happens if an AI provider hits a rate limit?",
    answer:
      "Semmal uses a resilient multi-provider LLM client with exponential backoff retries on transient rate limits (HTTP 429/5xx) and automatic fallback from Gemini to Groq so your workflow completes reliably.",
  },
];

export default function HeroLandingPage() {
  const { user, loading, logout } = useAuth();

  return (
    <div className="min-h-screen text-[#F5EFE6] selection:bg-[#D9A646]/30 flex flex-col">
      {/* Top Navigation */}
      <header className="sticky top-0 z-40 border-b border-[#D9A646]/15 bg-[#0D0604]/85 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-18 py-3 flex items-center justify-between gap-4">
          <Link href="/" className="flex items-center gap-3 group">
            <SemmalLogo width={44} height={44} />
            <div>
              <span className="text-xl font-bold font-serif tracking-tight text-[#D9A646] block leading-none">
                Semmal
              </span>
              <span className="text-[11px] text-[#F5EFE6]/60 italic">Know Your Worth. Find Your Way.</span>
            </div>
          </Link>

          <nav className="hidden md:flex items-center gap-7 text-sm text-[#F5EFE6]/80">
            <a href="#features" className="hover:text-[#D9A646] transition-colors">
              Capabilities
            </a>
            <a href="#how-it-works" className="hover:text-[#D9A646] transition-colors">
              How It Works
            </a>
            <a href="#faqs" className="hover:text-[#D9A646] transition-colors">
              FAQs
            </a>
          </nav>

          <div className="flex items-center gap-2.5">
            <InstallAppButton variant="compact" label="Download App" className="hidden sm:inline-flex" />
            {!loading && user ? (
              <>
                <Link
                  href={user.onboarding_completed ? "/workspace/" : "/onboarding/"}
                  className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-[#D9A646] to-[#F6D88A] text-[#3A0A11] text-sm font-semibold shadow-lg shadow-[#D9A646]/20 hover:brightness-105 transition-all"
                >
                  Open Workspace
                  <ArrowRight className="w-4 h-4" />
                </Link>
                <button
                  type="button"
                  onClick={logout}
                  className="hidden sm:inline-flex px-3 py-2.5 rounded-xl text-sm text-[#F5EFE6]/70 hover:text-[#F5EFE6] hover:bg-[#5C141F]/60 transition-colors cursor-pointer"
                >
                  Sign Out
                </button>
              </>
            ) : (
              <>
                <Link
                  href="/login/"
                  className="px-4 py-2.5 rounded-xl text-sm font-medium text-[#F5EFE6]/85 hover:text-[#F5EFE6] hover:bg-[#5C141F]/60 transition-colors"
                >
                  Sign In
                </Link>
                <Link
                  href="/register/"
                  className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-gradient-to-r from-[#D9A646] to-[#F6D88A] text-[#3A0A11] text-sm font-semibold shadow-lg shadow-[#D9A646]/20 hover:brightness-105 transition-all"
                >
                  Get Started
                  <ArrowRight className="w-4 h-4" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <main className="flex-1">
        <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-14 pb-20 lg:pt-20 lg:pb-24">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
            <motion.div
              initial={{ opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.45 }}
              className="lg:col-span-7 space-y-6"
            >
              <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#5C141F]/70 border border-[#D9A646]/35 text-xs font-medium text-[#F6D88A]">
                <Sparkles className="w-3.5 h-3.5 text-[#D9A646]" />
                Multi-Agent AI Career &amp; Hiring Copilot
              </div>

              <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold font-serif leading-[1.1] tracking-tight">
                Know Your Worth.{" "}
                <span className="text-transparent bg-clip-text bg-gradient-to-r from-[#D9A646] to-[#F6D88A]">
                  Find Your Way.
                </span>
              </h1>

              <p className="text-base sm:text-lg text-[#F5EFE6]/80 max-w-2xl leading-relaxed">
                <strong className="text-[#F6D88A]">Semmal (செம்மல்)</strong> unites specialized AI agents to
                benchmark resumes against real job descriptions, audit rankings for hidden bias, close your
                skill gaps, rewrite ATS-ready A4 PDFs, and coach you through tailored interviews.
              </p>

              <div className="flex flex-wrap items-center gap-3.5 pt-2">
                <Link
                  href={user ? (user.onboarding_completed ? "/workspace/" : "/onboarding/") : "/register/"}
                  className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-gradient-to-r from-[#D9A646] to-[#F6D88A] text-[#3A0A11] font-semibold text-sm sm:text-base shadow-xl shadow-[#D9A646]/25 hover:brightness-105 transition-all"
                >
                  {user ? "Launch Workspace" : "Get Started Free"}
                  <ArrowRight className="w-4 h-4" />
                </Link>

                {!user && (
                  <Link
                    href="/login/"
                    className="inline-flex items-center gap-2 px-5 py-3.5 rounded-xl bg-[#3A0A11] hover:bg-[#5C141F] border border-[#D9A646]/35 text-sm sm:text-base font-medium transition-colors"
                  >
                    Sign In
                  </Link>
                )}

                <InstallAppButton variant="secondary" label="Download App" className="py-3.5 px-5" />
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 pt-6 border-t border-[#D9A646]/15 max-w-xl">
                <div>
                  <div className="text-xl font-bold text-[#D9A646] font-serif">5 Agents</div>
                  <div className="text-xs text-[#F5EFE6]/65">Coordinated Pipeline</div>
                </div>
                <div>
                  <div className="text-xl font-bold text-[#D9A646] font-serif">13,896+</div>
                  <div className="text-xs text-[#F5EFE6]/65">ESCO Skills Taxonomy</div>
                </div>
                <div className="col-span-2 sm:col-span-1">
                  <div className="text-xl font-bold text-[#D9A646] font-serif">Installable PWA</div>
                  <div className="text-xs text-[#F5EFE6]/65">Desktop &amp; Mobile App</div>
                </div>
              </div>
            </motion.div>

            {/* Interactive Product Preview Card */}
            <motion.div
              initial={{ opacity: 0, scale: 0.97 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.5, delay: 0.1 }}
              className="lg:col-span-5"
            >
              <div className="rounded-3xl bg-gradient-to-br from-[#3A0A11] to-[#120807] border border-[#D9A646]/35 p-6 shadow-2xl relative overflow-hidden">
                <div className="absolute -top-20 -right-20 w-56 h-56 rounded-full bg-[#D9A646]/10 blur-3xl pointer-events-none" />
                <div className="flex items-center justify-between border-b border-[#D9A646]/20 pb-4 mb-5">
                  <div className="flex items-center gap-3">
                    <SemmalLogo width={38} height={38} />
                    <div>
                      <div className="text-sm font-bold text-[#F6D88A]">Semmal Agent Pipeline</div>
                      <div className="text-xs text-[#F5EFE6]/60">Live Orchestration Blueprint</div>
                    </div>
                  </div>
                  <span className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                    <Lock className="w-3 h-3" />
                    Session Isolated
                  </span>
                </div>

                <div className="space-y-3">
                  {[
                    {
                      agent: "JD Analyzer Agent",
                      detail: "Extracts hard skills, soft skills & core duties",
                      badge: "Structured",
                    },
                    {
                      agent: "Semantic Ranker (RAG)",
                      detail: "Per-session ChromaDB retrieval + 0–100 score",
                      badge: "Vector Search",
                    },
                    {
                      agent: "Ethics & Bias Auditor",
                      detail: "Screens reasoning against demographic & elitism bias",
                      badge: "Fairness Gate",
                    },
                    {
                      agent: "ATS Optimizer & Coach",
                      detail: "One-page A4 PDF rewrite + 3 custom interview Qs",
                      badge: "Actionable",
                    },
                  ].map((item) => (
                    <div
                      key={item.agent}
                      className="flex items-start justify-between gap-3 rounded-xl bg-[#0D0604]/55 border border-[#D9A646]/20 p-3.5"
                    >
                      <div className="flex items-start gap-2.5">
                        <CheckCircle2 className="w-4 h-4 text-[#D9A646] shrink-0 mt-0.5" />
                        <div>
                          <div className="text-sm font-semibold text-[#F5EFE6]">{item.agent}</div>
                          <div className="text-xs text-[#F5EFE6]/65 mt-0.5">{item.detail}</div>
                        </div>
                      </div>
                      <span className="text-[11px] px-2 py-0.5 rounded-md bg-[#5C141F] text-[#F6D88A] shrink-0">
                        {item.badge}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </motion.div>
          </div>
        </section>

        {/* Capabilities Grid */}
        <section id="features" className="border-t border-[#D9A646]/15 bg-[#120807]/60 py-20">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="text-center max-w-2xl mx-auto mb-14">
              <span className="text-xs uppercase tracking-widest text-[#D9A646] font-semibold">
                What Semmal Can Do
              </span>
              <h2 className="text-3xl sm:text-4xl font-bold font-serif mt-2">
                Five Workstations. One Unified Copilot.
              </h2>
              <p className="text-sm sm:text-base text-[#F5EFE6]/75 mt-3">
                Built for candidates elevating their applications and hiring teams evaluating talent fairly.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {CAPABILITIES.map((cap) => {
                const Icon = cap.icon;
                return (
                  <div
                    key={cap.title}
                    className="rounded-2xl bg-[#3A0A11]/55 border border-[#D9A646]/20 hover:border-[#D9A646]/45 p-6 transition-all shadow-lg"
                  >
                    <div className="w-11 h-11 rounded-xl bg-[#D9A646]/15 border border-[#D9A646]/30 flex items-center justify-center mb-4">
                      <Icon className="w-5 h-5 text-[#D9A646]" />
                    </div>
                    <h3 className="text-lg font-bold font-serif text-[#F6D88A] mb-2">{cap.title}</h3>
                    <p className="text-sm text-[#F5EFE6]/75 leading-relaxed">{cap.description}</p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        {/* How It Works */}
        <section id="how-it-works" className="py-20 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-14">
            <span className="text-xs uppercase tracking-widest text-[#D9A646] font-semibold">Workflow</span>
            <h2 className="text-3xl sm:text-4xl font-bold font-serif mt-2">From Resume PDF to Offer-Ready</h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {PIPELINE_STEPS.map((item) => (
              <div
                key={item.step}
                className="rounded-2xl bg-[#3A0A11]/45 border border-[#D9A646]/25 p-6 relative"
              >
                <div className="text-3xl font-bold font-serif text-[#D9A646]/40 mb-3">{item.step}</div>
                <h3 className="text-lg font-bold text-[#F5EFE6] mb-2">{item.title}</h3>
                <p className="text-sm text-[#F5EFE6]/75 leading-relaxed">{item.description}</p>
              </div>
            ))}
          </div>
        </section>

        {/* FAQs */}
        <section id="faqs" className="border-t border-[#D9A646]/15 bg-[#120807]/60 py-20">
          <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="text-center mb-12">
              <span className="text-xs uppercase tracking-widest text-[#D9A646] font-semibold">FAQs</span>
              <h2 className="text-3xl sm:text-4xl font-bold font-serif mt-2">Frequently Asked Questions</h2>
            </div>

            <FaqAccordion items={FAQS} />

            {/* Bottom Download & CTA Banner */}
            <div className="mt-14 rounded-3xl bg-gradient-to-r from-[#5C141F] to-[#3A0A11] border border-[#D9A646]/40 p-8 text-center shadow-2xl">
              <h3 className="text-2xl font-bold font-serif text-[#F6D88A] mb-2">
                Ready to Put Semmal on Your Desktop or Phone?
              </h3>
              <p className="text-sm text-[#F5EFE6]/80 max-w-xl mx-auto mb-6">
                Install Semmal as a standalone web app or jump straight into your workspace in seconds.
              </p>
              <div className="flex flex-wrap justify-center gap-3">
                <InstallAppButton variant="primary" label="Download Semmal App" />
                <Link
                  href={user ? "/workspace/" : "/register/"}
                  className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#0D0604]/60 hover:bg-[#0D0604] border border-[#D9A646]/40 text-sm font-medium text-[#F5EFE6] transition-colors"
                >
                  {user ? "Open Workspace" : "Create Free Account"}
                  <ArrowRight className="w-4 h-4" />
                </Link>
              </div>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-[#D9A646]/15 py-8 bg-[#0D0604]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-[#F5EFE6]/60">
          <div className="flex items-center gap-2.5">
            <SemmalLogo width={28} height={28} />
            <span>
              <strong className="text-[#D9A646]">Semmal</strong> &mdash; Know Your Worth. Find Your Way.
            </span>
          </div>
          <div className="flex items-center gap-5">
            <a href="#features" className="hover:text-[#D9A646]">
              Capabilities
            </a>
            <a href="#faqs" className="hover:text-[#D9A646]">
              FAQs
            </a>
            <Link href="/login/" className="hover:text-[#D9A646]">
              Sign In
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
