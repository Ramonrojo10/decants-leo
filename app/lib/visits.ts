/**
 * Contador de visitas propio (solo servidor). Sin cookies y sin datos personales.
 *
 * Un archivo por día (hora de Tijuana) en `<dataDir>/visits/AAAA-MM-DD.json` con puros totales.
 * Para no contar dos veces a la misma persona en el día se guarda una huella irreversible
 * (hash con una sal al azar que cambia diario); la sal y las huellas se borran al terminar el día.
 */

import { dataDir, randomHex, sha256Hex } from "./catalog-store";

export const EVENTS = ["pagina", "producto", "whatsapp", "armador", "armador_resumen", "armador_enviado"] as const;
export type VisitEvent = (typeof EVENTS)[number];
const ROUTES = ["/gmt", "/datejust", "/nautilus", "/santos", "/daytona", "/day-date"];
export const PAGES = ["/", ...ROUTES, "/en", ...ROUTES.map((route) => `/en${route}`)];
export const SOURCES = ["instagram", "tiktok", "facebook", "whatsapp", "google", "otra página", "directo"] as const;
export type VisitSource = (typeof SOURCES)[number];

type Counts = Record<string, number>;
export type DayStats = {
  events: Counts;
  pages: Counts;
  sources: Counts;
  devices: Counts;
  products: Counts;
  visitors: number;
  salt?: string;
  seen?: string[];
};

const DAY_RE = /^\d{4}-\d{2}-\d{2}$/;
const MAX_SEEN = 20_000;
const fsp = () => import("node:fs/promises");
const dir = () => `${dataDir()}/visits`;

export function dayKey(date = new Date()) {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "America/Tijuana", year: "numeric", month: "2-digit", day: "2-digit" }).format(date);
}

const empty = (): DayStats => ({ events: {}, pages: {}, sources: {}, devices: {}, products: {}, visitors: 0 });
const bump = (counts: Counts, key: string) => {
  counts[key] = (counts[key] ?? 0) + 1;
};

async function readDay(day: string): Promise<DayStats | null> {
  try {
    const raw = await (await fsp()).readFile(`${dir()}/${day}.json`, "utf8");
    return { ...empty(), ...(JSON.parse(raw) as DayStats) };
  } catch {
    return null;
  }
}

async function writeDay(day: string, stats: DayStats) {
  const f = await fsp();
  await f.mkdir(dir(), { recursive: true });
  const tmp = `${dir()}/${day}.${randomHex(4)}.tmp`;
  await f.writeFile(tmp, JSON.stringify(stats));
  await f.rename(tmp, `${dir()}/${day}.json`);
}

/** Quita la sal y las huellas de los días que ya terminaron. */
async function forgetPastVisitors(today: string) {
  const files = await (await fsp()).readdir(dir()).catch(() => [] as string[]);
  for (const file of files) {
    const day = file.replace(/\.json$/, "");
    if (!DAY_RE.test(day) || day >= today) continue;
    const stats = await readDay(day);
    if (!stats || (!stats.salt && !stats.seen)) continue;
    delete stats.salt;
    delete stats.seen;
    await writeDay(day, stats);
  }
}

export type Visit = {
  event: VisitEvent;
  page: string;
  source: VisitSource;
  mobile: boolean;
  product?: string;
  /** IP + navegador: solo se usa para la huella del día, nunca se guarda. */
  fingerprint: string;
};

let queue: Promise<unknown> = Promise.resolve();

export function recordVisit(visit: Visit): Promise<void> {
  const job = queue.then(async () => {
    const today = dayKey();
    let stats = await readDay(today);
    if (!stats) {
      await forgetPastVisitors(today);
      stats = empty();
    }
    bump(stats.events, visit.event);
    if (visit.event === "producto" && visit.product) bump(stats.products, visit.product);
    if (visit.event === "pagina") {
      bump(stats.pages, visit.page);
      stats.salt ??= randomHex(16);
      stats.seen ??= [];
      const mark = (await sha256Hex(`${stats.salt}|${visit.fingerprint}`)).slice(0, 16);
      if (!stats.seen.includes(mark) && stats.seen.length < MAX_SEEN) {
        stats.seen.push(mark);
        stats.visitors += 1;
        bump(stats.sources, visit.source);
        bump(stats.devices, visit.mobile ? "celular" : "computadora");
      }
    }
    await writeDay(today, stats);
  });
  queue = job.catch(() => undefined);
  return job;
}

/** Totales de los últimos `days` días, incluido hoy. */
export async function visitSummary(days: number) {
  const total = empty();
  const perDay: { day: string; visitors: number; views: number; whatsapp: number }[] = [];
  for (let i = days - 1; i >= 0; i--) {
    const day = dayKey(new Date(Date.now() - i * 86_400_000));
    const stats = await readDay(day);
    if (!stats) continue;
    total.visitors += stats.visitors;
    for (const group of ["events", "pages", "sources", "devices", "products"] as const)
      for (const [key, n] of Object.entries(stats[group])) total[group][key] = (total[group][key] ?? 0) + n;
    perDay.push({ day, visitors: stats.visitors, views: stats.events.pagina ?? 0, whatsapp: stats.events.whatsapp ?? 0 });
  }
  const { events, pages, sources, devices, products, visitors } = total;
  return { days, visitors, events, pages, sources, devices, products, perDay };
}
