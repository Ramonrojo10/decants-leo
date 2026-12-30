import { cleanSaved, SAVED_COOKIE } from "../../lib/saved-builds";

/** Respaldo de los relojes guardados del cliente, en una cookie propia de su navegador. El servidor no guarda nada. */
const NO_STORE = { "cache-control": "no-store" };
const YEAR = 60 * 60 * 24 * 365;

export async function GET(request: Request) {
  const cookie = request.headers.get("cookie") ?? "";
  const found = cookie.split(/;\s*/).find((c) => c.startsWith(`${SAVED_COOKIE}=`));
  const armados = cleanSaved(found?.slice(SAVED_COOKIE.length + 1).split("~"));
  return Response.json({ armados }, { headers: NO_STORE });
}

export async function POST(request: Request) {
  const body = (await request.json().catch(() => null)) as { armados?: unknown } | null;
  if (!Array.isArray(body?.armados)) return Response.json({ error: "Solicitud inválida." }, { status: 400, headers: NO_STORE });
  const armados = cleanSaved(body.armados);
  const cookie = `${SAVED_COOKIE}=${armados.join("~")}; Path=/; Max-Age=${armados.length ? YEAR : 0}; HttpOnly; Secure; SameSite=Lax`;
  return Response.json({ armados }, { headers: { ...NO_STORE, "set-cookie": cookie } });
}
