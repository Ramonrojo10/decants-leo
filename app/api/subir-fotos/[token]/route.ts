/** Recibe las fotos del enlace de subida: POST multipart (campo "file"), un archivo por petición. */

import { attachPhoto, claimMain, findUploadToken, imageUrl, saveImage, MAX_IMAGE_BYTES } from "../../../lib/catalog-store";
import { clientIp, rateLimited } from "../../../lib/mcp";

export const dynamic = "force-dynamic";

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });

export async function POST(request: Request, { params }: { params: Promise<{ token: string }> }) {
  if (rateLimited(`up:${clientIp(request)}`, 60)) return json({ error: "Demasiados intentos, espera un minuto." }, 429);
  const { token } = await params;
  const entry = await findUploadToken(token);
  if (!entry) return json({ error: "Este enlace venció. Pide uno nuevo." }, 404);
  const declared = Number(request.headers.get("content-length") ?? 0);
  if (declared > MAX_IMAGE_BYTES + 1024 * 1024) return json({ error: "La foto pesa más de 15 MB." }, 413);

  let file: FormDataEntryValue | null;
  try {
    file = (await request.formData()).get("file");
  } catch {
    return json({ error: "No se pudo leer la foto." }, 400);
  }
  if (!file || typeof file === "string") return json({ error: "Falta la foto." }, 400);
  if (file.size > MAX_IMAGE_BYTES) return json({ error: "La foto pesa más de 15 MB." }, 413);
  if (file.type && !file.type.startsWith("image/")) return json({ error: "El archivo no es una imagen." }, 400);

  try {
    const name = await saveImage(new Uint8Array(await file.arrayBuffer()));
    const asMain = await claimMain(token);
    const product = await attachPhoto(entry.productId, name, asMain);
    return json({ ok: true, src: imageUrl(name), main: asMain, product: product.name });
  } catch (error) {
    return json({ error: error instanceof Error ? error.message : "No se pudo guardar la foto." }, 400);
  }
}
