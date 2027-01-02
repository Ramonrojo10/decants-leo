/* eslint-disable @next/next/no-img-element */

import { ScrollVideo } from "./scroll-video";
import { Catalog, MadeWatches } from "./catalog";
import { WatchBuilder } from "./watch-builder";
import { Header } from "./header";
import { ArrowUpRight, Instagram, WhatsApp } from "./icons";
import { LangProvider } from "./lang";
import { SiteFooter } from "./site-footer";
import { StoreProvider } from "./store";
import { VisitTracker } from "./visit-tracker";
import { readPublicCatalog } from "../lib/catalog-store";
import { startAutoUpdate } from "../lib/auto-update";
import { pathIn, tr, type Lang } from "../lib/i18n";
import { GENERAL_MESSAGE, INSTAGRAM_URL, LAST_DELIVERY_URL, US_NOTE, whatsappLink } from "../lib/site";

const modSteps = [
  {
    title: "Eliges la silueta",
    text: "Parte de una pieza del stock o de una referencia que te guste: caja, bisel y brazalete.",
  },
  {
    title: "Definimos los componentes",
    text: "Esfera, manecillas y cristal. Te confirmamos cada componente antes de armar.",
  },
  {
    title: "Se arma y se entrega",
    text: "Montado sobre movimiento japonés automático y entregado en mano en Tijuana.",
  },
];

/** Portada en los dos idiomas: "/" y "/en". */
export async function HomePage({ lang }: { lang: Lang }) {
  const t = (text: string) => tr(lang, text);
  startAutoUpdate();
  const products = await readPublicCatalog();
  return (
    <LangProvider lang={lang} path="">
    <StoreProvider products={products}>
      <VisitTracker />
      <Header />
      <main>
        <ScrollVideo />

        <Catalog products={products} />

        <MadeWatches products={products} />

        <WatchBuilder />

        <p className="style-links">
          {t("Páginas por estilo:")} <a href={pathIn(lang, "/gmt")}>{t("Mod GMT / Submariner")}</a> · <a href={pathIn(lang, "/datejust")}>{t("Estilo Datejust / Oyster")}</a> ·{" "}
          <a href={pathIn(lang, "/nautilus")}>{t("Estilo Nautilus")}</a> ·{" "}
          <a href={pathIn(lang, "/santos")}>{t("Estilo Santos")}</a> · <a href={pathIn(lang, "/daytona")}>{t("Estilo Daytona")}</a> ·{" "}
          <a href={pathIn(lang, "/day-date")}>{t("Estilo Day-Date")}</a>
        </p>

        <section className="mods" id="mods">
          <div className="mods-figure">
            <img src="/products/coleccion-seiko-mods-decants-leo.jpg" alt={t("Colección de Mods de Decants Leo en estuche sobre mesa de billar, foto real")} loading="lazy" />
          </div>
          <div className="mods-text">
            <h2>Mods:<br /><em>{t("una base confiable, una estética tuya.")}</em></h2>
            <p>
              {t("Un Mod reúne componentes seleccionados alrededor de un movimiento japonés. Es una pieza personalizada para quien quiere una silueta distinta sin perder lo mecánico.")}
            </p>
            <ol className="steps">
              {modSteps.map((step) => (
                <li key={step.title}>
                  <h3>{t(step.title)}</h3>
                  <p>{t(step.text)}</p>
                </li>
              ))}
            </ol>
            <a href="#arma" className="btn btn--solid">
              {t("Arma el tuyo")} <ArrowUpRight />
            </a>
            <p className="fine-print">
              {t("Los Mods son piezas personalizadas independientes. No son relojes originales de las marcas cuyos diseños sirven de inspiración, ni hay afiliación con ellas.")}
            </p>
          </div>
        </section>

        <section className="community">
          <img src="/brand/leon-decants-leo.jpg" alt={t("León dorado, símbolo de Decants Leo")} loading="lazy" />
          <div>
            <h2>{t("Cada entrega, en historias.")}</h2>
            <p>
              {t("El stock se publica primero en Instagram. Desde ahí hasta la entrega hablas directamente con Leo: preguntas, comparas y confirmas cada detalle.")}
            </p>
            <div className="community-actions">
              <a href={LAST_DELIVERY_URL} target="_blank" rel="noreferrer" className="btn btn--solid">
                {t("Ver última entrega")} <ArrowUpRight />
              </a>
              <a href={INSTAGRAM_URL} target="_blank" rel="noreferrer" className="btn btn--line">
                <Instagram /> @decants.leo
              </a>
            </div>
          </div>
        </section>

        <section className="closing" id="contacto">
          <h2>{t("¿Cuál va contigo?")}</h2>
          <p>{t("Cuéntanos qué buscas. Te mandamos opciones, stock y detalles reales.")}</p>
          {lang === "en" && <p>{US_NOTE}</p>}
          <a href={whatsappLink(t(GENERAL_MESSAGE))} target="_blank" rel="noreferrer" className="btn btn--solid btn--large">
            <WhatsApp /> {t("Hablar con Leo")}
          </a>
        </section>
      </main>

      <SiteFooter lang={lang} />
    </StoreProvider>
    </LangProvider>
  );
}
