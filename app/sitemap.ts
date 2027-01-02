import type { MetadataRoute } from "next";
import { pathIn } from "./lib/i18n";
import { SITE_URL } from "./lib/site";

export default function sitemap(): MetadataRoute.Sitemap {
  const now = new Date();
  return [
    { url: `${SITE_URL}/`, lastModified: now, changeFrequency: "weekly", priority: 1 },
    { url: `${SITE_URL}/en`, lastModified: now, changeFrequency: "weekly", priority: 0.9 },
    ...["gmt", "datejust", "nautilus", "santos", "daytona", "day-date"].flatMap((slug) => (["es", "en"] as const).map((lang) => ({
      url: `${SITE_URL}${pathIn(lang, `/${slug}`)}`,
      lastModified: now,
      changeFrequency: "monthly" as const,
      priority: 0.8,
    }))),
  ];
}
