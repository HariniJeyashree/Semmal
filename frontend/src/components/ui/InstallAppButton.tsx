"use client";

import React from "react";
import { CheckCircle2, Download, Share, Smartphone, Sparkles, X } from "lucide-react";
import { usePwaInstall } from "@/hooks/usePwaInstall";

interface InstallAppButtonProps {
  variant?: "primary" | "secondary" | "compact";
  label?: string;
  className?: string;
}

export function InstallAppButton({
  variant = "secondary",
  label = "Download App",
  className = "",
}: InstallAppButtonProps) {
  const { isInstalled, isIosSafari, canPromptInstall, showManualModal, setShowManualModal, installApp } =
    usePwaInstall();

  const baseStyles =
    variant === "primary"
      ? "bg-gradient-to-r from-[#D9A646] to-[#F6D88A] text-[#3A0A11] font-semibold shadow-lg shadow-[#D9A646]/25 hover:brightness-105"
      : variant === "compact"
      ? "bg-[#5C141F]/80 hover:bg-[#5C141F] text-[#F6D88A] border border-[#D9A646]/35"
      : "bg-[#3A0A11]/80 hover:bg-[#5C141F] text-[#F5EFE6] border border-[#D9A646]/40";

  return (
    <>
      <button
        type="button"
        onClick={installApp}
        className={`inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium transition-all cursor-pointer ${baseStyles} ${className}`}
        aria-label={isInstalled ? "Semmal App Installed" : label}
      >
        {isInstalled ? (
          <>
            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            <span>App Installed</span>
          </>
        ) : (
          <>
            <Download className="w-4 h-4" />
            <span>{canPromptInstall ? "Install App" : label}</span>
          </>
        )}
      </button>

      {showManualModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="pwa-install-title"
        >
          <div className="w-full max-w-md rounded-2xl bg-[#3A0A11] border border-[#D9A646]/35 p-6 shadow-2xl text-[#F5EFE6]">
            <div className="flex items-start justify-between gap-4 mb-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-[#D9A646]/15 border border-[#D9A646]/40 flex items-center justify-center">
                  <Smartphone className="w-5 h-5 text-[#D9A646]" />
                </div>
                <div>
                  <h3 id="pwa-install-title" className="text-lg font-bold font-serif text-[#F6D88A]">
                    Install Semmal Web App
                  </h3>
                  <p className="text-xs text-[#F5EFE6]/70">Runs like a native app on Desktop &amp; Mobile</p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setShowManualModal(false)}
                className="p-1.5 rounded-lg text-[#F5EFE6]/60 hover:text-[#F5EFE6] hover:bg-[#5C141F]"
                aria-label="Close install instructions"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {isInstalled ? (
              <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-sm text-emerald-200 flex items-center gap-3">
                <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
                <span>Semmal is already installed on this device as a standalone app.</span>
              </div>
            ) : isIosSafari ? (
              <div className="space-y-3 text-sm text-[#F5EFE6]/85">
                <p>To install Semmal on your iPhone or iPad:</p>
                <ol className="list-decimal list-inside space-y-2 text-[#F5EFE6]/80">
                  <li className="flex items-center gap-2">
                    <span>1. Tap the</span>
                    <Share className="w-4 h-4 text-[#D9A646] inline" />
                    <strong>Share</strong>
                    <span>button in Safari.</span>
                  </li>
                  <li>
                    2. Scroll down and tap <strong>Add to Home Screen</strong>.
                  </li>
                  <li>
                    3. Tap <strong>Add</strong> to launch Semmal from your home screen.
                  </li>
                </ol>
              </div>
            ) : (
              <div className="space-y-3 text-sm text-[#F5EFE6]/85">
                <p>
                  Semmal is a Progressive Web App (PWA). Install it in seconds for offline shell support and
                  distraction-free window mode:
                </p>
                <ul className="space-y-2 text-[#F5EFE6]/80 bg-[#120807]/60 border border-[#D9A646]/20 rounded-xl p-4">
                  <li className="flex items-start gap-2">
                    <Sparkles className="w-4 h-4 text-[#D9A646] shrink-0 mt-0.5" />
                    <span>
                      <strong>Chrome / Edge (Desktop):</strong> Click the <strong>Install</strong> icon on the
                      right side of the address bar or open browser menu &rarr; <em>Install Semmal</em>.
                    </span>
                  </li>
                  <li className="flex items-start gap-2">
                    <Sparkles className="w-4 h-4 text-[#D9A646] shrink-0 mt-0.5" />
                    <span>
                      <strong>Android Chrome:</strong> Tap the three-dot menu &rarr; <em>Install app</em> or{" "}
                      <em>Add to Home screen</em>.
                    </span>
                  </li>
                </ul>
              </div>
            )}

            <div className="mt-6 flex justify-end">
              <button
                type="button"
                onClick={() => setShowManualModal(false)}
                className="px-5 py-2 rounded-xl bg-gradient-to-r from-[#D9A646] to-[#F6D88A] text-[#3A0A11] font-semibold text-sm"
              >
                Got it
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
