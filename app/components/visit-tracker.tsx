"use client";

import { useEffect } from "react";
import { track } from "../lib/track";

/** Cuenta la visita y los toques a WhatsApp. No usa cookies. */
export function VisitTracker() {
  useEffect(() => {
    track("pagina");
    const onClick = (event: MouseEvent) => {
      const link = (event.target as Element | null)?.closest?.('a[href*="wa.me/"]');
      if (!link) return;
      track("whatsapp");
      if (link.closest("#arma")) track("armador_enviado");
    };
    document.addEventListener("click", onClick);
    return () => document.removeEventListener("click", onClick);
  }, []);
  return null;
}
