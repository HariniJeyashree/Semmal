"use client";

import { useCallback, useEffect, useState } from "react";
import { pwaManager, PwaStateSnapshot } from "@/lib/pwa/PwaManager";

export function usePwaInstall() {
  const [state, setState] = useState<PwaStateSnapshot>(() => pwaManager.getSnapshot());
  const [showManualModal, setShowManualModal] = useState(false);

  useEffect(() => {
    pwaManager.init();
    return pwaManager.subscribe(setState);
  }, []);

  const installApp = useCallback(async () => {
    const outcome = await pwaManager.promptInstall();
    if (outcome === "manual") {
      setShowManualModal(true);
    }
    return outcome;
  }, []);

  return {
    ...state,
    showManualModal,
    setShowManualModal,
    installApp,
  };
}
