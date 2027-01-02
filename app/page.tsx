import type { Metadata } from "next";
import { HomePage } from "./components/home-page";
import { metadata as baseMetadata } from "./layout";
import { languagesOf } from "./lib/i18n";
import { withSharedBuild } from "./lib/share-meta";

// El catálogo se lee en cada visita (lo edita Leo desde su conector), no se congela en el build.
export const dynamic = "force-dynamic";

export async function generateMetadata({ searchParams }: { searchParams: Promise<{ arma?: string | string[] }> }): Promise<Metadata> {
  const { openGraph, twitter } = withSharedBuild(
    { openGraph: baseMetadata.openGraph!, twitter: baseMetadata.twitter! },
    (await searchParams).arma,
  );
  return { alternates: { canonical: "/", languages: languagesOf("") }, openGraph, twitter };
}

export default function Page() {
  return <HomePage lang="es" />;
}
