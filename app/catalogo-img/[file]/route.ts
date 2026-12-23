/** Fotos del catálogo subidas por Leo: GET /catalogo-img/<archivo> (nombre estricto, caché larga). */

import { IMAGE_FILE_RE, readImage } from "../../lib/catalog-store";

export const dynamic = "force-dynamic";

const TYPES: Record<string, string> = { jpg: "image/jpeg", jpeg: "image/jpeg", png: "image/png", webp: "image/webp" };

export async function GET(_request: Request, { params }: { params: Promise<{ file: string }> }) {
  const { file } = await params;
  if (!IMAGE_FILE_RE.test(file)) return new Response("Not found", { status: 404 });
  const data = await readImage(file);
  if (!data) return new Response("Not found", { status: 404 });
  return new Response(data as BodyInit, {
    headers: {
      "content-type": TYPES[file.split(".").pop() ?? ""] ?? "application/octet-stream",
      "cache-control": "public, max-age=31536000, immutable",
      "x-content-type-options": "nosniff",
    },
  });
}
