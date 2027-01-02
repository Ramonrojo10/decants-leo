import { Header } from "./header";
import { SiteFooter } from "./site-footer";
import { StoreProvider } from "./store";
import { VisitTracker } from "./visit-tracker";
import { WatchBuilder } from "./watch-builder";
import { ArrowUpRight, WhatsApp } from "./icons";
import { STEPS, combosOf, type ClassId } from "../data/builder";
import { US_NOTE, DEPOSIT_NOTE, PRICE_AROUND, PRICE_NOTE, SITE_URL, whatsappLink } from "../lib/site";
import { languagesOf, pathIn, tr, type Lang } from "../lib/i18n";
import { withSharedBuild } from "../lib/share-meta";
import { LangProvider } from "./lang";
import { faqsEn, heroEn, STYLE_PAGES_EN } from "./style-landing-en";

export const STYLE_PAGES: Record<
  ClassId,
  { slug: string; h1: string; short: string; title: string; description: string; crumb: string; waMessage: string; intro: string }
> = {
  gmt: {
    slug: "gmt",
    h1: "Mod GMT y Submariner en Tijuana",
    short: "Mod GMT / Submariner",
    crumb: "GMT / Submariner",
    title: "Seiko Mod GMT y Submariner en Tijuana",
    description:
      "Arma tu Seiko Mod GMT o Submariner en Tijuana pieza por pieza: caja, esfera, bisel y extensible. Automático NH34 o NH35, armado a mano por Leo y entrega en persona.",
    waMessage: "Hola Decants Leo. Quiero armar un Mod GMT o Submariner. ¿Me ayudan a elegir las piezas?",
    intro: "Eliges si lo quieres GMT, con aguja GMT, o Submariner, sin ella; y luego caja, esfera, bisel y extensible.",
  },
  datejust: {
    slug: "datejust",
    h1: "Mod estilo Datejust y Oyster en Tijuana",
    short: "Estilo Datejust / Oyster",
    crumb: "Datejust / Oyster",
    title: "Seiko Mod estilo Datejust y Oyster en Tijuana",
    description:
      "Arma tu Seiko Mod estilo Datejust u Oyster en Tijuana pieza por pieza: caja con bisel, esfera y extensible. Automático NH35, armado a mano por Leo y entrega en persona.",
    waMessage: "Hola Decants Leo. Quiero armar un Mod estilo Datejust u Oyster. ¿Me ayudan a elegir las piezas?",
    intro: "En esta clase eliges caja con bisel, esfera y extensible o correa.",
  },
  nautilus: {
    slug: "nautilus",
    h1: "Mod estilo Nautilus en Tijuana",
    short: "Estilo Nautilus",
    crumb: "Estilo Nautilus",
    title: "Seiko Mod estilo Nautilus en Tijuana",
    description:
      "Arma tu Seiko Mod estilo Nautilus en Tijuana pieza por pieza: caja, esfera y correa. Automático NH35, NH38 o NH72, armado a mano por Leo y entrega en persona.",
    waMessage: "Hola Decants Leo. Quiero armar un Mod estilo Nautilus. ¿Me ayudan a elegir las piezas?",
    intro: "En esta clase eliges caja, esfera y correa o extensible.",
  },
  santos: {
    slug: "santos",
    h1: "Mod estilo Santos en Tijuana",
    short: "Estilo Santos",
    crumb: "Estilo Santos",
    title: "Seiko Mod estilo Santos en Tijuana",
    description:
      "Arma tu Seiko Mod estilo Santos en Tijuana pieza por pieza: caja, esfera y correa. Automático NH35 o cronógrafo, armado a mano por Leo y entrega en persona.",
    waMessage: "Hola Decants Leo. Quiero armar un Mod estilo Santos. ¿Me ayudan a elegir las piezas?",
    intro: "En esta clase eliges caja, esfera y correa o extensible.",
  },
  daytona: {
    slug: "daytona",
    h1: "Mod estilo Daytona en Tijuana",
    short: "Estilo Daytona",
    crumb: "Estilo Daytona",
    title: "Seiko Mod estilo Daytona en Tijuana",
    description:
      "Arma tu Seiko Mod estilo Daytona en Tijuana: caja con bisel, esfera y extensible. Cronógrafo VK63, armado a mano por Leo y entrega en persona.",
    waMessage: "Hola Decants Leo. Quiero armar un Mod estilo Daytona. ¿Me ayudan a elegir las piezas?",
    intro: "En esta clase eliges caja con bisel, esfera y extensible o correa.",
  },
  daydate: {
    slug: "day-date",
    h1: "Mod estilo Day-Date en Tijuana",
    short: "Estilo Day-Date",
    crumb: "Estilo Day-Date",
    title: "Seiko Mod estilo Day-Date en Tijuana",
    description:
      "Arma tu Seiko Mod estilo Day-Date en Tijuana: caja con bisel acanalado, esfera y extensible President o Jubilee. Automático Miyota 8285, armado a mano por Leo.",
    waMessage: "Hola Decants Leo. Quiero armar un Mod estilo Day-Date. ¿Me ayudan a elegir las piezas?",
    intro: "En esta clase eliges caja con bisel, esfera y extensible.",
  },
};

const GROUP_TITLES: Record<string, string> = {
  case: "Cajas",
  dial: "Esferas",
  bezel: "Biseles",
  bracelet: "Extensibles",
  strap: "Extensibles y correas",
};

export function metadataFor(cls: ClassId, lang: Lang = "es") {
  const page = lang === "en" ? { ...STYLE_PAGES[cls], ...STYLE_PAGES_EN[cls] } : STYLE_PAGES[cls];
  const url = pathIn(lang, `/${page.slug}`);
  const image = { url: "/og.jpg", width: 1200, height: 630, alt: lang === "en" ? "Decants Leo: custom watch mods built in Tijuana" : "Decants Leo: Seiko Mods, relojes y accesorios en Tijuana" };
  return {
    title: page.title,
    description: page.description,
    alternates: { canonical: url, languages: languagesOf(`/${page.slug}`) },
    openGraph: {
      title: `${page.title} · Decants Leo`,
      description: page.description,
      url,
      siteName: "Decants Leo",
      type: "website" as const,
      locale: lang === "en" ? "en_US" : "es_MX",
      images: [image],
    },
    twitter: {
      card: "summary_large_image" as const,
      title: `${page.title} · Decants Leo`,
      description: page.description,
      images: [{ url: "/og.jpg", alt: image.alt }],
    },
  };
}

export async function generateStyleMetadata(cls: ClassId, searchParams: Promise<{ arma?: string | string[] }>, lang: Lang = "es") {
  return withSharedBuild(metadataFor(cls, lang), (await searchParams).arma, lang);
}

export function StyleLanding({ cls, lang = "es" }: { cls: ClassId; lang?: Lang }) {
  const en = lang === "en";
  const t = (text: string) => tr(lang, text);
  const pageIn = (id: ClassId) => (en ? { ...STYLE_PAGES[id], ...STYLE_PAGES_EN[id] } : STYLE_PAGES[id]);
  const page = pageIn(cls);
  const home = pathIn(lang, "");
  const steps = STEPS[cls];
  const combos = combosOf(cls);
  const hasCrono = cls === "santos";
  const isDayDate = cls === "daydate";
  const isDaytona = cls === "daytona";
  const isGmt = cls === "gmt";
  const isNautilus = cls === "nautilus";
  const comboText = combos.toLocaleString(en ? "en-US" : "es-MX");
  const others = (Object.keys(STYLE_PAGES) as ClassId[]).filter((id) => id !== cls);
  const styleName = cls === "gmt" ? "GMT o Submariner" : cls === "datejust" ? "estilo Datejust u Oyster" : `estilo ${page.crumb.replace("Estilo ", "")}`;

  const faqs = en ? faqsEn(cls, comboText) : [
    {
      q: "¿Qué movimiento usa?",
      a: hasCrono
        ? "Los Mods estilo Santos usan movimiento japonés automático NH35. Las versiones cronógrafo usan movimiento japonés VK63 mecacuarzo: funciona con pila y el cronógrafo es de accionamiento mecánico."
        : isDayDate
          ? "Los Mods estilo Day-Date usan movimiento japonés automático Miyota 8285, que marca el día de la semana y la fecha."
          : isDaytona
            ? "Los Mods estilo Daytona usan movimiento japonés VK63 mecacuarzo: funciona con pila y el cronógrafo es de accionamiento mecánico."
            : isGmt
              ? "Los GMT usan movimiento japonés automático NH34, que mueve la aguja GMT. Los Submariner no llevan esa aguja y usan movimiento japonés automático NH35."
              : isNautilus
                ? "Los Mods estilo Nautilus usan movimiento japonés automático: NH35 con fecha, NH38 en los de corazón abierto y NH72 en el skeleton."
                : "Todos los Mods de esta clase usan movimiento japonés automático NH35.",
    },
    {
      q: "¿Puedo combinar cualquier pieza?",
      a: hasCrono
        ? `Sí. Solo en los modelos cronógrafo las opciones de carátula son limitadas. Las correas les quedan a todas las cajas. Hay ${comboText} combinaciones posibles.`
        : isGmt
          ? `Sí. Cajas, carátulas, biseles y extensibles se combinan entre sí, en GMT y en Submariner. Solo la caja zurda lleva su propia carátula, con la fecha a las 9. Hay ${comboText} combinaciones posibles.`
        : `Sí. Todas las piezas de la clase ${page.crumb.replace("Estilo ", "")} son combinables entre sí: hay ${comboText} combinaciones posibles.`,
    },
    {
      q: "¿Cómo pido el mío?",
      a: "Arma tu reloj en el armador de esta página y envía tu selección por WhatsApp. Leo confirma componentes y precio antes de empezar a armarlo.",
    },
    {
      q: "¿Cuánto cuesta?",
      a: `${PRICE_AROUND} ${PRICE_NOTE}. ${DEPOSIT_NOTE}`,
    },
    {
      q: "¿Dónde se entrega?",
      a: "Leo arma cada reloj a mano en Tijuana y la entrega es en persona en Tijuana.",
    },
  ];

  const jsonLd = {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "FAQPage",
        mainEntity: faqs.map((f) => ({
          "@type": "Question",
          name: f.q,
          acceptedAnswer: { "@type": "Answer", text: f.a },
        })),
      },
      {
        "@type": "BreadcrumbList",
        itemListElement: [
          { "@type": "ListItem", position: 1, name: en ? "Home" : "Inicio", item: `${SITE_URL}${home}` },
          { "@type": "ListItem", position: 2, name: page.crumb, item: `${SITE_URL}${pathIn(lang, `/${page.slug}`)}` },
        ],
      },
    ],
  };

  return (
    <LangProvider lang={lang} path={`/${page.slug}`}>
    <StoreProvider>
      <VisitTracker />
      <Header home={home} />
      <main>
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c") }}
        />
        <section className="style-hero">
          <nav className="style-crumbs" aria-label={en ? "Breadcrumb" : "Ruta"}>
            <a href={home}>{en ? "Home" : "Inicio"}</a> › <span>{page.crumb}</span>
          </nav>
          <h1>{page.h1}</h1>
          {en ? heroEn(cls).map((text) => <p key={text}>{text}</p>) : <>
          <p>
            Leo arma cada reloj a mano en Tijuana, {hasCrono ? "con movimiento automático NH35 o cronógrafo VK63 mecacuarzo" : isDayDate ? "sobre movimiento automático Miyota 8285" : isDaytona ? "con cronógrafo VK63 mecacuarzo" : isGmt ? "con movimiento automático NH34 (GMT) o NH35 (Submariner)" : isNautilus ? "sobre movimiento automático NH35, NH38 (corazón abierto) o NH72 (skeleton)" : "sobre movimiento automático NH35"}. Es un
            Mod {styleName}: una pieza personalizada, inspirada en ese estilo, sin afiliación con la
            marca que lo inspira.
          </p>
          <p>
            {hasCrono ? "En los modelos cronógrafo, las opciones de carátula son limitadas. Las correas les quedan a todas las cajas." : "Todas las piezas de la clase son combinables."} {page.intro} Leo confirma componentes y
            precio por WhatsApp antes de empezar, y la entrega es en persona en Tijuana.
          </p>
          </>}
        </section>

        <WatchBuilder initialClass={cls} />

        <section className="style-options" aria-labelledby="opciones-title">
          <h2 id="opciones-title">{en ? "Available parts" : "Piezas disponibles"} · {page.crumb}</h2>
          <p>
            {en ? `There are ${comboText} possible combinations in this style. These are the options in the builder.` : `Hay ${comboText} combinaciones posibles en esta clase. Estas son las opciones del armador.`}
          </p>
          <div className="style-options-grid">
            {steps.map((s) => (
              <div key={s.id}>
                <h3>{t(GROUP_TITLES[s.id] ?? s.label)}</h3>
                <ul>
                  {s.options.map((o) => (
                    <li key={o.id}>{t(o.name)}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>

        <section className="style-faq" aria-labelledby="faq-title">
          <h2 id="faq-title">{en ? "Frequently asked questions" : "Preguntas frecuentes"}</h2>
          {faqs.map((f) => (
            <div key={f.q} className="style-faq-item">
              <h3>{f.q}</h3>
              <p>{f.a}</p>
            </div>
          ))}
        </section>

        <section className="closing">
          <h2>{en ? "Ready to build it?" : "¿Listo para armarlo?"}</h2>
          <p>{en ? `Tell Leo which parts you want. He confirms components and price before starting. ${US_NOTE}` : "Cuéntale a Leo qué piezas quieres. Te confirma componentes y precio antes de empezar."}</p>
          <a href={whatsappLink(page.waMessage)} target="_blank" rel="noreferrer" className="btn btn--solid btn--large">
            <WhatsApp /> {t("Hablar con Leo")}
          </a>
          <p className="style-others">
            {en ? "We also build:" : "También armamos:"}{" "}
            {others.map((id, i) => (
              <span key={id}>
                {i > 0 && " · "}
                <a href={pathIn(lang, `/${STYLE_PAGES[id].slug}`)}>
                  {pageIn(id).short} <ArrowUpRight />
                </a>
              </span>
            ))}
          </p>
        </section>
      </main>
      <SiteFooter home={home} lang={lang} />
    </StoreProvider>
    </LangProvider>
  );
}
