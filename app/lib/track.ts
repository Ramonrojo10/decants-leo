import type { VisitEvent, VisitSource } from "./visits";

const OPT_OUT = "dl-no-contar";

/** Leo abre /?no-contar=1 una vez en cada equipo suyo y sus visitas dejan de sumar. */
function skipped() {
  if (navigator.webdriver) return true;
  try {
    const flag = new URLSearchParams(window.location.search).get("no-contar");
    if (flag === "1") localStorage.setItem(OPT_OUT, "1");
    if (flag === "0") localStorage.removeItem(OPT_OUT);
    return localStorage.getItem(OPT_OUT) === "1";
  } catch {
    return false;
  }
}

function sourceOf(): VisitSource {
  const utm = new URLSearchParams(window.location.search).get("utm_source") ?? "";
  let host = "";
  try {
    host = document.referrer ? new URL(document.referrer).hostname : "";
  } catch {}
  const hint = `${utm} ${host} ${navigator.userAgent}`;
  if (/instagram/i.test(hint)) return "instagram";
  if (/tiktok|musical_ly|bytedance/i.test(hint)) return "tiktok";
  if (/facebook|fban|fbav/i.test(hint)) return "facebook";
  if (/whatsapp|wa\.me/i.test(hint)) return "whatsapp";
  if (/google/i.test(`${utm} ${host}`)) return "google";
  return host && host !== window.location.hostname ? "otra página" : "directo";
}

export function track(event: VisitEvent, product?: string) {
  if (typeof window === "undefined" || skipped()) return;
  const page = window.location.pathname.replace(/\/+$/, "") || "/";
  const body = JSON.stringify({ event, page, product, source: event === "pagina" ? sourceOf() : undefined });
  fetch("/api/visita", { method: "POST", body, keepalive: true, headers: { "content-type": "application/json" } }).catch(() => undefined);
}
