export interface BeforeInstallPromptEvent extends Event {
  readonly platforms: string[];
  readonly userChoice: Promise<{ outcome: "accepted" | "dismissed"; platform: string }>;
  prompt(): Promise<void>;
}

export interface PwaStateSnapshot {
  canPromptInstall: boolean;
  isInstalled: boolean;
  isIosSafari: boolean;
  swRegistered: boolean;
}

type Listener = (snapshot: PwaStateSnapshot) => void;

/**
 * Reusable OOP Progressive Web App manager handling service worker registration,
 * native `beforeinstallprompt` capture, standalone detection, and UI state updates.
 */
export class PwaManager {
  private deferredPrompt: BeforeInstallPromptEvent | null = null;
  private isInstalled = false;
  private isIosSafari = false;
  private swRegistered = false;
  private initialized = false;
  private listeners = new Set<Listener>();

  public init(): void {
    if (this.initialized || typeof window === "undefined") return;
    this.initialized = true;

    const nav = window.navigator as Navigator & { standalone?: boolean };
    const ua = nav.userAgent || "";
    const isIos = /iPad|iPhone|iPod/.test(ua);
    const isSafari = /Safari/.test(ua) && !/CriOS|FxiOS|EdgiOS|Chrome/.test(ua);
    this.isIosSafari = isIos && isSafari;

    const mediaStandalone = window.matchMedia?.("(display-mode: standalone)")?.matches ?? false;
    this.isInstalled = Boolean(mediaStandalone || nav.standalone);

    window.addEventListener("beforeinstallprompt", (event) => {
      event.preventDefault();
      this.deferredPrompt = event as BeforeInstallPromptEvent;
      this.emit();
    });

    window.addEventListener("appinstalled", () => {
      this.deferredPrompt = null;
      this.isInstalled = true;
      this.emit();
    });

    if ("serviceWorker" in navigator) {
      navigator.serviceWorker
        .register("/sw.js", { scope: "/" })
        .then(() => {
          this.swRegistered = true;
          this.emit();
        })
        .catch(() => {
          this.swRegistered = false;
        });
    }

    this.emit();
  }

  public getSnapshot(): PwaStateSnapshot {
    return {
      canPromptInstall: Boolean(this.deferredPrompt),
      isInstalled: this.isInstalled,
      isIosSafari: this.isIosSafari,
      swRegistered: this.swRegistered,
    };
  }

  public subscribe(listener: Listener): () => void {
    this.listeners.add(listener);
    listener(this.getSnapshot());
    return () => {
      this.listeners.delete(listener);
    };
  }

  public async promptInstall(): Promise<"accepted" | "dismissed" | "manual"> {
    if (!this.deferredPrompt) {
      return "manual";
    }
    const promptEvent = this.deferredPrompt;
    await promptEvent.prompt();
    const { outcome } = await promptEvent.userChoice;
    if (outcome === "accepted") {
      this.deferredPrompt = null;
      this.isInstalled = true;
    }
    this.emit();
    return outcome;
  }

  private emit(): void {
    const snap = this.getSnapshot();
    this.listeners.forEach((listener) => listener(snap));
  }
}

export const pwaManager = new PwaManager();
