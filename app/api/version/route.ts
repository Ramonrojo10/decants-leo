/** Versión en ejecución y estado de la auto-publicación: GET /api/version */
import { readStatus, runningSha, startedAt } from "../../lib/auto-update";

export const dynamic = "force-dynamic";

export async function GET() {
  const [running, status] = await Promise.all([runningSha(), readStatus()]);
  return Response.json(
    { running, builtAt: startedAt(), status },
    { headers: { "Cache-Control": "no-store" } },
  );
}
