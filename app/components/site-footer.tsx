import { Wordmark } from "./header";
import { pathIn, tr, type Lang } from "../lib/i18n";
import { INSTAGRAM_URL, WHATSAPP_DISPLAY, whatsappLink, GENERAL_MESSAGE } from "../lib/site";

export function SiteFooter({ home = "", lang = "es" }: { home?: string; lang?: Lang }) {
  const t = (text: string) => tr(lang, text);
  return (
    <footer className="footer">
      <Wordmark />
      <nav aria-label={t("Pie de página")}>
        <a href={`${home}#stock`}>{t("Stock")}</a>
        <a href={`${home}#hechos`}>{t("Hechos")}</a>
        <a href={`${home}#mods`}>Mods</a>
        <a href={pathIn(lang, "/gmt")}>{t("Mod GMT / Submariner")}</a>
        <a href={pathIn(lang, "/datejust")}>{t("Estilo Datejust / Oyster")}</a>
        <a href={pathIn(lang, "/nautilus")}>{t("Estilo Nautilus")}</a>
        <a href={pathIn(lang, "/santos")}>{t("Estilo Santos")}</a>
        <a href={pathIn(lang, "/daytona")}>{t("Estilo Daytona")}</a>
        <a href={pathIn(lang, "/day-date")}>{t("Estilo Day-Date")}</a>
        <a href={INSTAGRAM_URL} target="_blank" rel="noreferrer">Instagram</a>
        <a href={whatsappLink(t(GENERAL_MESSAGE))} target="_blank" rel="noreferrer">WhatsApp</a>
      </nav>
      <p>
        <a href={whatsappLink(t(GENERAL_MESSAGE))} target="_blank" rel="noreferrer">{WHATSAPP_DISPLAY}</a>
        {" · "}{t("Entrega en persona en Tijuana")}
      </p>
      <p>Tijuana · Baja California · © {new Date().getFullYear()} Decants Leo</p>
      <p className="footer-legal">
        {t(
          "Todos los relojes son piezas personalizadas (mods) independientes, no son originales de las marcas que los inspiran. Decants Leo no tiene afiliación con esas marcas ni con los fabricantes de los componentes. Los nombres mencionados son solo referencia de estilo y pertenecen a sus respectivos dueños.",
        )}
      </p>
    </footer>
  );
}
