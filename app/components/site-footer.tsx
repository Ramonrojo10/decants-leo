import { Wordmark } from "./header";
import { INSTAGRAM_URL, WHATSAPP_DISPLAY, whatsappLink, GENERAL_MESSAGE } from "../lib/site";

export function SiteFooter({ home = "" }: { home?: string }) {
  return (
    <footer className="footer">
      <Wordmark />
      <nav aria-label="Pie de página">
        <a href={`${home}#stock`}>Stock</a>
        <a href={`${home}#hechos`}>Hechos</a>
        <a href={`${home}#mods`}>Mods</a>
        <a href="/gmt">Mod GMT / Submariner</a>
        <a href="/datejust">Estilo Datejust / Oyster</a>
        <a href="/nautilus">Estilo Nautilus</a>
        <a href="/santos">Estilo Santos</a>
        <a href="/daytona">Estilo Daytona</a>
        <a href="/day-date">Estilo Day-Date</a>
        <a href={INSTAGRAM_URL} target="_blank" rel="noreferrer">Instagram</a>
        <a href={whatsappLink(GENERAL_MESSAGE)} target="_blank" rel="noreferrer">WhatsApp</a>
      </nav>
      <p>
        <a href={whatsappLink(GENERAL_MESSAGE)} target="_blank" rel="noreferrer">{WHATSAPP_DISPLAY}</a>
        {" · "}Entrega en persona en Tijuana
      </p>
      <p>Tijuana · Baja California · © {new Date().getFullYear()} Decants Leo</p>
      <p className="footer-legal">
        Todos los relojes son piezas personalizadas (mods) independientes, no son originales de las marcas que los
        inspiran. Decants Leo no tiene afiliación con esas marcas ni con los fabricantes de los componentes. Los
        nombres mencionados son solo referencia de estilo y pertenecen a sus respectivos dueños.
      </p>
    </footer>
  );
}
