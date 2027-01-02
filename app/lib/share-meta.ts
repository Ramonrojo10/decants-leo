import { CLASSES, STEPS, decodeBuild, encodeBuild, optionOf } from "../data/builder";
import { tr, type Lang } from "./i18n";
import { SITE_URL } from "./site";

/** Si la URL trae un ?arma= válido, devuelve la imagen/título para compartir ese armado. */
export function sharedBuildMeta(arma: string | string[] | undefined, lang: Lang = "es") {
  const build = decodeBuild(typeof arma === "string" ? arma : null);
  if (!build) return null;
  const key = encodeBuild(build);
  const label = CLASSES.find((c) => c.id === build.cls)!.label;
  const parts = STEPS[build.cls].map((s) => tr(lang, optionOf(build.cls, s.id, build.parts[s.id]!).name).toLowerCase());
  const alt = lang === "en" ? `Custom ${label} style build: ${parts.join(", ")}` : `Seiko Mod ${label} armado: ${parts.join(", ")}`;
  return {
    title: lang === "en" ? `My custom ${label} style build · Decants Leo` : `Mi Seiko Mod ${label} · Decants Leo`,
    image: { url: `${SITE_URL}/api/og?arma=${encodeURIComponent(key)}`, width: 1200, height: 630, alt },
  };
}

/** Sobrescribe solo título e imagen social; el resto de la metadata queda igual. */
export function withSharedBuild<T extends { openGraph: object; twitter: object }>(
  base: T,
  arma: string | string[] | undefined,
  lang: Lang = "es",
): T {
  const shared = sharedBuildMeta(arma, lang);
  if (!shared) return base;
  return {
    ...base,
    openGraph: { ...base.openGraph, title: shared.title, images: [shared.image] },
    twitter: { ...base.twitter, title: shared.title, images: [{ url: shared.image.url, alt: shared.image.alt }] },
  };
}
