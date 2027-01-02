/**
 * Número de WhatsApp de Decants Leo en formato internacional, solo dígitos
 * (ej. "526641234567"). Si se vacía, los enlaces abren WhatsApp sin destinatario.
 */
export const WHATSAPP_NUMBER = "526651426008";
export const WHATSAPP_DISPLAY = "+52 665 142 6008";
export const SITE_URL = "https://decantsleo.online";

export const INSTAGRAM_URL = "https://www.instagram.com/decants.leo/";

/** Reel de la entrega más reciente; se cambia aquí cuando haya una nueva. */
export const LAST_DELIVERY_URL = "https://www.instagram.com/decants.leo/reel/DhgQe63BbcV/";

/** Precio aproximado que se muestra cuando una pieza no tiene precio propio. */
export const PRICE_AROUND = "Rondan los $4,000 pesos";
export const PRICE_NOTE = "(el precio puede variar dependiendo del modelo)";
export const DEPOSIT_NOTE = "Con el 50% de anticipo comenzamos el proceso.";

/** Solo en la versión en inglés, mientras no exista la compra en línea para Estados Unidos. */
export const US_NOTE = "U.S. shipping (about 2 weeks) and online checkout are coming soon. For now, message Leo on WhatsApp.";

export function whatsappLink(message: string) {
  const base = WHATSAPP_NUMBER ? `https://wa.me/${WHATSAPP_NUMBER}` : "https://wa.me/";
  return `${base}?text=${encodeURIComponent(message)}`;
}

export const GENERAL_MESSAGE =
  "Hola Decants Leo. Quiero conocer el stock disponible de relojes.";
