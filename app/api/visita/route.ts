/** Suma una visita o acción al contador propio: POST /api/visita (sin cookies ni datos personales). */
import { readPublicCatalog } from "../../lib/catalog-store";
import { clientIp, rateLimited } from "../../lib/mcp";
import { EVENTS, PAGES, SOURCES, recordVisit, type VisitEvent, type VisitSource } from "../../lib/visits";

export const dynamic = "force-dynamic";

const BOTS = /bot|crawl|spider|slurp|preview|headless|facebookexternalhit|whatsapp\/|curl|wget|python|node|lighthouse|monitor/i;
const done = (status = 204) => new Response(null, { status, headers: { "cache-control": "no-store" } });

export async function POST(request: Request) {
  const agent = request.headers.get("user-agent") ?? "";
  const site = request.headers.get("sec-fetch-site");
  if (site && site !== "same-origin") return done(403);
  if (!agent || BOTS.test(agent)) return done();
  const ip = clientIp(request);
  if (rateLimited(`visita:${ip}`, 60)) return done(429);

  const text = await request.text();
  if (text.length > 500) return done(413);
  let body: Record<string, unknown>;
  try {
    body = JSON.parse(text);
  } catch {
    return done(400);
  }
  const event = body?.event as VisitEvent;
  const page = body?.page as string;
  if (!EVENTS.includes(event) || !PAGES.includes(page)) return done(400);
  let product: string | undefined;
  if (event === "producto") {
    product = (await readPublicCatalog()).find((p) => p.id === body.product)?.id;
    if (!product) return done(400);
  }
  const source = SOURCES.includes(body.source as VisitSource) ? (body.source as VisitSource) : "directo";
  try {
    await recordVisit({ event, page, source, product, mobile: /mobi|android|iphone|ipad/i.test(agent), fingerprint: `${ip}|${agent}` });
  } catch (error) {
    console.error("No se pudo guardar la visita", error);
  }
  return done();
}
