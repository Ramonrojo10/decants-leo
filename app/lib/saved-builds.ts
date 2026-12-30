import { decodeBuild } from "../data/builder";

/** Relojes que el cliente guarda en el armador. Solo códigos de armado (?arma=…), sin datos personales. */
export const SAVED_MAX = 30;
export const SAVED_COOKIE = "dl_armados";
export const SAVED_KEY = "decants-leo-armados";
/** Avisa al menú que cambió la lista en esta misma página. */
export const SAVED_EVENT = "decants-leo-armados-cambio";

/** Deja solo armados válidos, sin repetir y con tope: sirve igual en el navegador y en el servidor. */
export function cleanSaved(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  const codes = value.filter((v): v is string => typeof v === "string" && v.length <= 80 && decodeBuild(v) !== null);
  return [...new Set(codes)].slice(0, SAVED_MAX);
}

/** null = nunca ha guardado en este navegador (o Safari lo borró); [] = los quitó todos. */
export function readLocal(): string[] | null {
  try {
    const raw = localStorage.getItem(SAVED_KEY);
    return raw === null ? null : cleanSaved(JSON.parse(raw));
  } catch {
    return null;
  }
}

export function writeLocal(codes: string[]) {
  try {
    localStorage.setItem(SAVED_KEY, JSON.stringify(codes));
  } catch {}
  window.dispatchEvent(new CustomEvent<number>(SAVED_EVENT, { detail: codes.length }));
}

/** Respaldo en cookie del servidor: Safari borra el localStorage tras 7 días sin visitas. */
export async function readBackup(): Promise<string[]> {
  try {
    const response = await fetch("/api/guardados", { cache: "no-store" });
    return response.ok ? cleanSaved(((await response.json()) as { armados?: unknown }).armados) : [];
  } catch {
    return [];
  }
}

export function writeBackup(codes: string[]) {
  fetch("/api/guardados", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ armados: codes }),
    keepalive: true,
  }).catch(() => {});
}
