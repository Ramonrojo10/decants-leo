/**
 * Conector (MCP, Streamable HTTP) del catálogo para el Claude de Leo.
 *   POST /api/mcp/<clave>   JSON-RPC 2.0 → application/json
 * La clave va en la ruta; se compara su SHA-256 contra app/lib/leo-key.ts. Cualquier otra → 404.
 */

import { LEO_KEY_SHA256 } from "../../../lib/leo-key";
import { safeEqual, sha256Hex } from "../../../lib/catalog-store";
import { clientIp, handleRpc, publicOrigin, rateLimited } from "../../../lib/mcp";

export const dynamic = "force-dynamic";

function expectedHash() {
  const override = (globalThis as { process?: { env?: Record<string, string | undefined> } }).process?.env?.LEO_KEY_SHA256?.trim().toLowerCase();
  return override || LEO_KEY_SHA256;
}

const notFound = () => new Response("Not found", { status: 404 });
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });

async function authorized(request: Request, params: Promise<{ key: string }>) {
  if (rateLimited(clientIp(request))) return json({ jsonrpc: "2.0", id: null, error: { code: -32000, message: "Demasiadas peticiones" } }, 429);
  const { key } = await params;
  if (!safeEqual(await sha256Hex(key ?? ""), expectedHash())) return notFound();
  return null;
}

export async function POST(request: Request, { params }: { params: Promise<{ key: string }> }) {
  const denied = await authorized(request, params);
  if (denied) return denied;
  let body: unknown;
  try {
    body = JSON.parse(await request.text());
  } catch {
    return json({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "JSON inválido" } }, 400);
  }
  const result = await handleRpc(body, { origin: publicOrigin(request) });
  if (result === null) return new Response(null, { status: 202 });
  return json(result);
}

export async function GET(request: Request, { params }: { params: Promise<{ key: string }> }) {
  const denied = await authorized(request, params);
  if (denied) return denied;
  return new Response("Method not allowed", { status: 405, headers: { allow: "POST" } });
}

export const DELETE = GET;
