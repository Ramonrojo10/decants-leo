import type { ClassId } from "../data/builder";
import { US_NOTE } from "../lib/site";

/** Textos en inglés de las páginas por estilo. */
const page = (name: string, parts: string, movement: string) => ({
  h1: `Custom ${name} style watch mods`,
  short: `${name} style`,
  crumb: `${name} style`,
  title: `Custom ${name} style watch mods`,
  description: `Build your ${name} style watch mod piece by piece: ${parts}. ${movement}, built by hand by Leo in Tijuana.`,
  waMessage: `Hi Decants Leo. I'd like to build a ${name} style mod. Can you help me choose the parts?`,
});

export const STYLE_PAGES_EN: Record<ClassId, ReturnType<typeof page>> = {
  gmt: page("GMT / Submariner", "case, dial, bezel and bracelet", "Japanese NH34 or NH35 automatic"),
  datejust: page("Datejust / Oyster", "case with bezel, dial and bracelet", "Japanese NH35 automatic"),
  nautilus: page("Nautilus", "case, dial and strap", "Japanese NH35, NH38 or NH72 automatic"),
  santos: page("Santos", "case, dial and strap", "Japanese NH35 automatic or VK63 chronograph"),
  daytona: page("Daytona", "case with bezel, dial and bracelet", "Japanese VK63 chronograph"),
  daydate: page("Day-Date", "case with fluted bezel, dial and bracelet", "Japanese Miyota 8285 automatic"),
};

const MOVEMENT: Record<ClassId, string> = {
  gmt: "GMT builds use the Japanese NH34 automatic movement, which drives the GMT hand. Submariner style builds don't have that hand and use the Japanese NH35 automatic.",
  datejust: "Every build in this style uses the Japanese NH35 automatic movement.",
  nautilus: "Nautilus style builds use Japanese automatic movements: NH35 with date, NH38 for open heart dials and NH72 for the skeleton.",
  santos: "Santos style builds use the Japanese NH35 automatic movement. Chronograph versions use the Japanese VK63 meca-quartz: it runs on a battery and the chronograph is mechanically actuated.",
  daytona: "Daytona style builds use the Japanese VK63 meca-quartz movement: it runs on a battery and the chronograph is mechanically actuated.",
  daydate: "Day-Date style builds use the Japanese Miyota 8285 automatic movement, which shows the day of the week and the date.",
};

const COMBINE: Record<ClassId, string> = {
  gmt: "Cases, dials, bezels and bracelets all mix, for both GMT and Submariner. Only the left-handed case has its own dials, with the date at 9.",
  datejust: "Every part in this style can be combined.",
  nautilus: "Every part in this style can be combined.",
  santos: "Dial options are limited only on chronograph models. Straps fit every case.",
  daytona: "Every part in this style can be combined.",
  daydate: "Every part in this style can be combined.",
};

export const heroEn = (cls: ClassId) => [
  `Leo builds every watch by hand in Tijuana. ${MOVEMENT[cls]}`,
  "Each one is an independent custom piece inspired by this style, with no affiliation with the brand that inspires it.",
  `${COMBINE[cls]} Leo confirms components and price before starting. ${US_NOTE}`,
];

export const faqsEn = (cls: ClassId, combos: string) => [
  { q: "What movement does it use?", a: MOVEMENT[cls] },
  { q: "Can I combine any parts?", a: `Yes. ${COMBINE[cls]} There are ${combos} possible combinations.` },
  { q: "How do I order mine?", a: "Build your watch on this page and send your selection on WhatsApp. Leo confirms components and price before he starts building." },
  { q: "How much does it cost?", a: "Around $4,000 Mexican pesos (MXN); the price may vary by model. We start the build with a 50% deposit." },
  { q: "Do you ship to the United States?", a: `Not yet. ${US_NOTE} Delivery is in person in Tijuana.` },
];
