"use client";

import { useEffect } from "react";
import { pwaManager } from "@/lib/pwa/PwaManager";

export function PwaRegistrar() {
  useEffect(() => {
    pwaManager.init();
  }, []);

  return null;
}
