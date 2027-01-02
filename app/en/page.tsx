import type { Metadata } from "next";
import { HomePage } from "../components/home-page";
import { languagesOf } from "../lib/i18n";
import { withSharedBuild } from "../lib/share-meta";

export const dynamic = "force-dynamic";

const TITLE = "Decants Leo · Custom watch mods | Build your watch";
const DESCRIPTION =
  "Custom watch mods built by hand in Tijuana: pick the case, dial, bezel and bracelet and see your watch before it's built. Japanese movements.";
const image = { url: "/og.jpg", width: 1200, height: 630, alt: "Decants Leo: custom watch mods built in Tijuana" };

export async function generateMetadata({ searchParams }: { searchParams: Promise<{ arma?: string | string[] }> }): Promise<Metadata> {
  const { openGraph, twitter } = withSharedBuild(
    {
      openGraph: { title: TITLE, description: DESCRIPTION, url: "/en", siteName: "Decants Leo", type: "website" as const, locale: "en_US", images: [image] },
      twitter: { card: "summary_large_image" as const, title: TITLE, description: DESCRIPTION, images: [{ url: image.url, alt: image.alt }] },
    },
    (await searchParams).arma,
    "en",
  );
  return { title: { absolute: TITLE }, description: DESCRIPTION, alternates: { canonical: "/en", languages: languagesOf("") }, openGraph, twitter };
}

export default function Page() {
  return <HomePage lang="en" />;
}
