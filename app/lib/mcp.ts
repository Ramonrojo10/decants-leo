/**
 * Servidor MCP (Streamable HTTP, JSON-RPC por POST) para el Claude de Leo.
 * Solo expone herramientas del catálogo: nada de código, archivos fuera de dataDir(), entorno ni shell.
 */

import type { ExtraPhoto, Product, ProductStatus } from "../data/products";
import {
  MAX_IMAGE_BYTES,
  attachPhoto,
  createUploadToken,
  imageUrl,
  listSnapshots,
  mutateCatalog,
  readCatalog,
  restoreSnapshot,
  saveImage,
  uniqueId,
} from "./catalog-store";
import { visitSummary } from "./visits";

const LATEST = "2025-06-18";
const SUPPORTED = [LATEST, "2025-03-26"];

const INSTRUCTIONS =
  "Este conector administra únicamente el catálogo de la tienda decantsleo.online (productos, precios, estados, fotos y orden). " +
  "También muestra las visitas de la página (ver_visitas, solo lectura). No da acceso a nada más. Los cambios se publican al instante en la tienda. " +
  "\"Quitar\" un producto solo lo oculta y se puede restaurar; ninguna acción borra información de forma definitiva y siempre se puede deshacer. " +
  "Antes de quitar productos o hacer cambios masivos, confirma con Leo qué piezas y qué cambios. " +
  "Para fotos: si Leo adjunta fotos en el chat, no se pueden pasar directamente; usa crear_link_de_fotos para que las suba desde su celular, o agregar_foto_por_url si tiene un enlace público. " +
  "Responde siempre en español.";

/* ── descarga segura de imágenes por URL ───────────────────── */

function isPrivateIp(ip: string): boolean {
  const v = ip.toLowerCase();
  if (v.includes(":")) {
    if (v === "::" || v === "::1") return true;
    const mapped = v.match(/^::ffff:(\d+\.\d+\.\d+\.\d+)$/);
    if (mapped) return isPrivateIp(mapped[1]);
    return /^f[cd]/.test(v) || /^fe[89ab]/.test(v) || v.startsWith("ff");
  }
  const p = v.split(".").map(Number);
  if (p.length !== 4 || p.some((n) => !Number.isInteger(n) || n < 0 || n > 255)) return true;
  const [a, b] = p;
  return (
    a === 0 || a === 10 || a === 127 || a >= 224 ||
    (a === 169 && b === 254) ||
    (a === 172 && b >= 16 && b <= 31) ||
    (a === 192 && b === 168) ||
    (a === 192 && b === 0) ||
    (a === 100 && b >= 64 && b <= 127) ||
    (a === 198 && (b === 18 || b === 19))
  );
}

async function assertPublicHost(url: URL) {
  if (url.protocol !== "http:" && url.protocol !== "https:") throw new Error("Solo se aceptan enlaces http o https.");
  const host = url.hostname.replace(/^\[|\]$/g, "");
  if (!host || host === "localhost" || host.endsWith(".localhost") || host.endsWith(".internal") || host.endsWith(".local"))
    throw new Error("Ese enlace no es público.");
  const isLiteral = /^[\d.]+$/.test(host) || host.includes(":");
  if (isLiteral) {
    if (isPrivateIp(host)) throw new Error("Ese enlace no es público.");
    return;
  }
  const { lookup } = await import("node:dns/promises");
  const addresses = await lookup(host, { all: true }).catch(() => []);
  if (!addresses.length) throw new Error("No se pudo resolver el enlace de la imagen.");
  if (addresses.some((a) => isPrivateIp(a.address))) throw new Error("Ese enlace no es público.");
}

export async function downloadImage(rawUrl: string): Promise<Uint8Array> {
  let url: URL;
  try {
    url = new URL(rawUrl);
  } catch {
    throw new Error("El enlace de la imagen no es válido.");
  }
  const signal = AbortSignal.timeout(20_000);
  for (let hop = 0; hop < 4; hop++) {
    await assertPublicHost(url);
    let response: Response;
    try {
      response = await fetch(url, { redirect: "manual", signal, headers: { accept: "image/*", "user-agent": "DecantsCatalogo/1.0" } });
    } catch {
      throw new Error("No se pudo descargar la imagen (tiempo agotado o enlace caído).");
    }
    if (response.status >= 300 && response.status < 400) {
      const next = response.headers.get("location");
      if (!next) throw new Error("Redirección inválida al descargar la imagen.");
      url = new URL(next, url);
      continue;
    }
    if (!response.ok) throw new Error(`La descarga falló (HTTP ${response.status}).`);
    const type = (response.headers.get("content-type") ?? "").toLowerCase();
    if (!type.startsWith("image/")) throw new Error("El enlace no es una imagen (usa el enlace directo a la foto).");
    const declared = Number(response.headers.get("content-length") ?? 0);
    if (declared > MAX_IMAGE_BYTES) throw new Error("La imagen pesa más de 15 MB.");
    const reader = response.body?.getReader();
    if (!reader) throw new Error("La descarga no devolvió datos.");
    const chunks: Uint8Array[] = [];
    let total = 0;
    try {
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        total += value.byteLength;
        if (total > MAX_IMAGE_BYTES) {
          await reader.cancel();
          throw new Error("La imagen pesa más de 15 MB.");
        }
        chunks.push(value);
      }
    } catch (error) {
      if (error instanceof Error && error.message.includes("15 MB")) throw error;
      throw new Error("No se pudo descargar la imagen (tiempo agotado).");
    }
    const out = new Uint8Array(total);
    let offset = 0;
    for (const chunk of chunks) {
      out.set(chunk, offset);
      offset += chunk.byteLength;
    }
    return out;
  }
  throw new Error("Demasiadas redirecciones al descargar la imagen.");
}

/* ── validación de campos ──────────────────────────────────── */

type Args = Record<string, unknown>;
const STATUSES: ProductStatus[] = ["disponible", "apartado", "vendido"];

function str(args: Args, key: string, max: number, required = false): string | undefined {
  const value = args[key];
  if (value === undefined || value === null) {
    if (required) throw new Error(`Falta el campo "${key}".`);
    return undefined;
  }
  if (typeof value !== "string") throw new Error(`"${key}" debe ser texto.`);
  const text = value.trim();
  if (required && !text) throw new Error(`Falta el campo "${key}".`);
  if (text.length > max) throw new Error(`"${key}" es demasiado largo (máx. ${max} caracteres).`);
  return text;
}

function bool(args: Args, key: string): boolean | undefined {
  const value = args[key];
  if (value === undefined || value === null) return undefined;
  if (typeof value !== "boolean") throw new Error(`"${key}" debe ser verdadero o falso.`);
  return value;
}

/** Campos editables comunes. Texto vacío en price/description/note/reference los limpia. */
function readPatch(args: Args): Partial<Product> {
  const patch: Partial<Product> = {};
  const name = str(args, "name", 120);
  if (name !== undefined) {
    if (!name) throw new Error('"name" no puede quedar vacío.');
    patch.name = name;
  }
  const category = str(args, "category", 60);
  if (category !== undefined) {
    if (!category) throw new Error('"category" no puede quedar vacía.');
    patch.category = category;
  }
  const price = str(args, "price", 60);
  if (price !== undefined) patch.price = price || undefined;
  const description = str(args, "description", 2000);
  if (description !== undefined) patch.description = description || undefined;
  const label = str(args, "label", 80);
  if (label !== undefined) patch.label = label;
  const note = str(args, "note", 600);
  if (note !== undefined) patch.note = note;
  const reference = str(args, "reference", 200);
  if (reference !== undefined) patch.reference = reference;
  const status = str(args, "status", 20);
  if (status !== undefined) {
    if (!STATUSES.includes(status as ProductStatus)) throw new Error('"status" debe ser disponible, apartado o vendido.');
    patch.status = status as ProductStatus;
  }
  const immediate = bool(args, "immediate");
  if (immediate !== undefined) patch.immediate = immediate;
  const featured = bool(args, "featured");
  if (featured !== undefined) patch.featured = featured;
  const hidden = bool(args, "hidden");
  if (hidden !== undefined) patch.hidden = hidden;
  if (args.order !== undefined && args.order !== null) {
    if (typeof args.order !== "number" || !Number.isFinite(args.order)) throw new Error('"order" debe ser un número.');
    patch.order = args.order;
  }
  const position = str(args, "position", 20);
  if (position !== undefined) {
    if (!/^\d{1,3}% \d{1,3}%$/.test(position)) throw new Error('"position" debe verse así: "50% 40%" (horizontal vertical).');
    patch.position = position;
  }
  return patch;
}

const findIn = (list: Product[], id: string) => {
  const product = list.find((p) => p.id === id);
  if (!product) throw new Error(`No existe el producto "${id}". Usa ver_catalogo para ver los ids.`);
  return product;
};

/* ── herramientas ──────────────────────────────────────────── */

type Ctx = { origin: string };
type ToolResult = { text: string; data?: unknown };
type Tool = {
  name: string;
  description: string;
  inputSchema: Record<string, unknown>;
  run: (args: Args, ctx: Ctx) => Promise<ToolResult>;
};

const idProp = { type: "string", description: "Id del producto (ver_catalogo)." };
const fieldProps = {
  name: { type: "string", description: "Nombre de la pieza." },
  category: { type: "string", description: 'Categoría. Sugeridas: "Mods", "Relojes", "Accesorios"; puede ser otra.' },
  price: { type: "string", description: 'Precio como texto, ej. "$3,500 MXN". Vacío para quitarlo.' },
  description: { type: "string", description: "Descripción larga. Vacío para quitarla." },
  label: { type: "string", description: 'Etiqueta bajo el nombre, ej. "Entrega inmediata".' },
  note: { type: "string", description: "Nota corta que se ve en el detalle." },
  reference: { type: "string", description: "Referencia / especificación." },
  status: { type: "string", enum: STATUSES, description: "Estado: disponible, apartado o vendido." },
  immediate: { type: "boolean", description: "Marca de entrega inmediata (punto rojo)." },
  featured: { type: "boolean", description: "Destacado: aparece primero en la tienda." },
};

const tools: Tool[] = [
  {
    name: "ver_catalogo",
    description: "Lista todos los productos del catálogo con todos sus campos, en el orden de la tienda.",
    inputSchema: { type: "object", properties: { include_hidden: { type: "boolean", description: "Incluir productos ocultos (quitados). Por defecto sí." } } },
    async run(args) {
      const includeHidden = args.include_hidden !== false;
      const list = (await readCatalog()).filter((p) => includeHidden || !p.hidden);
      const lines = list.map((p) => `- ${p.id}: ${p.name} (${p.category})${p.price ? ` ${p.price}` : ""} [${p.status ?? "disponible"}]${p.hidden ? " [OCULTO]" : ""}`);
      return { text: `${list.length} productos:\n${lines.join("\n")}`, data: list };
    },
  },
  {
    name: "ver_producto",
    description: "Muestra todos los datos de un producto.",
    inputSchema: { type: "object", properties: { id: idProp }, required: ["id"] },
    async run(args) {
      const product = findIn(await readCatalog(), str(args, "id", 80, true)!);
      return { text: `${product.name}: ${JSON.stringify(product)}`, data: product };
    },
  },
  {
    name: "agregar_producto",
    description:
      "Crea un producto nuevo. Si das image_url se descarga como foto principal y el producto queda visible; sin foto queda oculto hasta que tenga una (usa crear_link_de_fotos para que Leo suba fotos desde su celular).",
    inputSchema: {
      type: "object",
      properties: { ...fieldProps, image_url: { type: "string", description: "Enlace público (http/https) a la foto principal." } },
      required: ["name", "category"],
    },
    async run(args) {
      const patch = readPatch(args);
      const name = str(args, "name", 120, true)!;
      const category = str(args, "category", 60, true)!;
      const imageUrlArg = str(args, "image_url", 2000);
      const file = imageUrlArg ? await saveImage(await downloadImage(imageUrlArg)) : null;
      const created = await mutateCatalog("agregar", (list) => {
        const id = uniqueId(name, new Set(list.map((p) => p.id)));
        const status = patch.status ?? "disponible";
        const product: Product = {
          id,
          name,
          category,
          label: patch.label ?? (status === "disponible" ? "Disponible" : status === "apartado" ? "Apartado" : "Vendido"),
          immediate: patch.immediate ?? false,
          image: file ? imageUrl(file) : "",
          position: patch.position ?? "50% 50%",
          note: patch.note ?? "",
          reference: patch.reference ?? "",
          status,
          featured: patch.featured,
          hidden: file ? (patch.hidden ?? false) : true,
          price: patch.price,
          description: patch.description,
          order: Math.max(-1, ...list.map((p, i) => p.order ?? i)) + 1,
        };
        return { products: [...list, product], result: product };
      });
      const tail = file
        ? "Ya está visible en la tienda."
        : `Quedó OCULTO porque todavía no tiene foto. Usa crear_link_de_fotos con id "${created.id}" para que Leo suba fotos desde su celular; al subir la primera foto se publica solo.`;
      return { text: `Producto "${created.name}" creado con id "${created.id}". ${tail}`, data: created };
    },
  },
  {
    name: "editar_producto",
    description:
      "Edita cualquier subconjunto de campos de un producto (nombre, categoría, precio, descripción, estado, destacado, oculto, orden, posición de la foto, etc.). Solo cambia lo que envíes.",
    inputSchema: {
      type: "object",
      properties: {
        id: idProp,
        ...fieldProps,
        hidden: { type: "boolean", description: "true oculta el producto de la tienda; false lo muestra." },
        order: { type: "number", description: "Posición numérica en el catálogo (menor = antes). Para reordenar varios usa ordenar_catalogo." },
        position: { type: "string", description: 'Encuadre de la foto principal, ej. "50% 40%" (horizontal vertical).' },
      },
      required: ["id"],
    },
    async run(args) {
      const id = str(args, "id", 80, true)!;
      const patch = readPatch(args);
      if (!Object.keys(patch).length) throw new Error("No enviaste ningún campo para cambiar.");
      const updated = await mutateCatalog("editar", (list) => {
        const product = findIn(list, id);
        if (patch.hidden === false && !product.image) throw new Error(`"${product.name}" no tiene foto principal; agrega una antes.`);
        Object.assign(product, patch);
        return { products: list, result: structuredClone(product) };
      });
      return { text: `Producto "${updated.name}" actualizado.`, data: updated };
    },
  },
  {
    name: "quitar_producto",
    description: "Quita un producto de la tienda (lo oculta; no se borra y se puede restaurar). Confirma con Leo antes.",
    inputSchema: { type: "object", properties: { id: idProp }, required: ["id"] },
    async run(args) {
      const id = str(args, "id", 80, true)!;
      const p = await mutateCatalog("quitar", (list) => {
        const product = findIn(list, id);
        product.hidden = true;
        return { products: list, result: structuredClone(product) };
      });
      return { text: `"${p.name}" ya no se muestra en la tienda. Se puede volver a mostrar con restaurar_producto.`, data: p };
    },
  },
  {
    name: "restaurar_producto",
    description: "Vuelve a mostrar en la tienda un producto que se había quitado. Si no tiene foto, no se puede mostrar.",
    inputSchema: { type: "object", properties: { id: idProp }, required: ["id"] },
    async run(args) {
      const id = str(args, "id", 80, true)!;
      const p = await mutateCatalog("restaurar", (list) => {
        const product = findIn(list, id);
        if (!product.image) throw new Error(`"${product.name}" no tiene foto principal; agrega una antes (crear_link_de_fotos o agregar_foto_por_url).`);
        product.hidden = false;
        return { products: list, result: structuredClone(product) };
      });
      return { text: `"${p.name}" vuelve a mostrarse en la tienda.`, data: p };
    },
  },
  {
    name: "agregar_foto_por_url",
    description: "Descarga una foto desde un enlace público (http/https, máx. 15 MB) y la agrega al producto, como foto extra o como principal.",
    inputSchema: {
      type: "object",
      properties: { id: idProp, image_url: { type: "string", description: "Enlace directo a la imagen." }, as_main: { type: "boolean", description: "true para usarla como foto principal." } },
      required: ["id", "image_url"],
    },
    async run(args) {
      const id = str(args, "id", 80, true)!;
      findIn(await readCatalog(), id);
      const file = await saveImage(await downloadImage(str(args, "image_url", 2000, true)!));
      const p = await attachPhoto(id, file, args.as_main === true);
      return { text: `Foto agregada a "${p.name}" (${args.as_main === true ? "principal" : "extra"}).`, data: p };
    },
  },
  {
    name: "crear_link_de_fotos",
    description:
      "Crea un enlace de subida de fotos para un producto, válido 24 horas. Leo lo abre en su celular y elige las fotos de su galería. Úsalo cuando Leo adjunta fotos en el chat (Claude no puede pasarlas directamente a las herramientas).",
    inputSchema: {
      type: "object",
      properties: { id: idProp, as_main: { type: "boolean", description: "true: la primera foto que suba será la principal." } },
      required: ["id"],
    },
    async run(args, ctx) {
      const id = str(args, "id", 80, true)!;
      const product = findIn(await readCatalog(), id);
      const { token, expiresAt } = await createUploadToken(id, args.as_main === true);
      const url = `${ctx.origin}/subir-fotos/${token}`;
      return {
        text:
          `Enlace de subida para "${product.name}" (válido 24 horas, hasta ${expiresAt}):\n${url}\n` +
          "Dile a Leo que abra este enlace en su celular, toque \"Elegir fotos\", seleccione las fotos y las suba; se agregan solas al producto. " +
          (product.image ? "" : "Como el producto aún no tiene foto, al subir la primera se publica solo en la tienda."),
        data: { url, expiresAt, id },
      };
    },
  },
  {
    name: "quitar_foto",
    description: "Quita una foto de un producto (la imagen no se borra del disco; se puede deshacer). No se puede quitar la única foto.",
    inputSchema: { type: "object", properties: { id: idProp, src: { type: "string", description: "Ruta de la foto, tal como aparece en ver_producto." } }, required: ["id", "src"] },
    async run(args) {
      const id = str(args, "id", 80, true)!;
      const src = str(args, "src", 500, true)!;
      const p = await mutateCatalog("quitar-foto", (list) => {
        const product = findIn(list, id);
        const extras: ExtraPhoto[] = product.photos ?? [];
        if (extras.some((x) => x.src === src)) product.photos = extras.filter((x) => x.src !== src);
        else if (product.image === src) {
          if (!extras.length) throw new Error("Es la única foto del producto; agrega otra primero o quita el producto.");
          product.image = extras[0].src;
          product.position = extras[0].position ?? "50% 50%";
          product.photos = extras.slice(1);
        } else throw new Error("Esa foto no pertenece al producto (revisa ver_producto).");
        return { products: list, result: structuredClone(product) };
      });
      return { text: `Foto quitada de "${p.name}".`, data: p };
    },
  },
  {
    name: "ordenar_catalogo",
    description: "Define el orden de la tienda. Los ids enviados van primero, en ese orden; los demás siguen después en su orden actual.",
    inputSchema: { type: "object", properties: { ids: { type: "array", items: { type: "string" }, description: "Ids en el orden deseado." } }, required: ["ids"] },
    async run(args) {
      if (!Array.isArray(args.ids) || !args.ids.every((x) => typeof x === "string") || !args.ids.length) throw new Error('"ids" debe ser una lista de ids.');
      const ids = args.ids as string[];
      const result = await mutateCatalog("ordenar", (list) => {
        for (const id of ids) findIn(list, id);
        const first = [...new Set(ids)].map((id) => findIn(list, id));
        const rest = list.filter((p) => !first.includes(p));
        const all = [...first, ...rest].map((p, i) => ({ ...p, order: i }));
        return { products: all, result: all.map((p) => p.id) };
      });
      return { text: `Nuevo orden: ${result.join(", ")}`, data: result };
    },
  },
  {
    name: "ver_historial",
    description: "Lista las copias guardadas antes de cada cambio (las más recientes primero), para poder deshacer.",
    inputSchema: { type: "object", properties: { limit: { type: "number", description: "Cuántas mostrar (1-100, por defecto 20)." } } },
    async run(args) {
      const limit = typeof args.limit === "number" ? Math.min(100, Math.max(1, Math.floor(args.limit))) : 20;
      const list = await listSnapshots(limit);
      return { text: list.length ? list.map((s) => `- ${s.name} (${s.products} productos)`).join("\n") : "Todavía no hay cambios guardados.", data: list };
    },
  },
  {
    name: "deshacer",
    description:
      "Restaura una copia del catálogo. Sin nombre, deshace el último cambio (vuelve al estado anterior). El estado actual también se guarda, así que deshacer se puede deshacer. Confirma con Leo antes.",
    inputSchema: { type: "object", properties: { snapshot: { type: "string", description: "Nombre de la copia (ver_historial). Opcional." } } },
    async run(args) {
      const name = str(args, "snapshot", 120);
      const restored = await restoreSnapshot(name || undefined);
      return { text: `Catálogo restaurado a la copia ${restored}.`, data: { restored } };
    },
  },
  {
    name: "ver_visitas",
    description:
      "Visitas de la página en los últimos días (solo lectura): personas por día, de dónde llegan, relojes más vistos, toques a WhatsApp y uso del armador. Las personas se cuentan por día: quien entra dos días cuenta dos veces.",
    inputSchema: { type: "object", properties: { dias: { type: "number", description: "Cuántos días incluir contando hoy (1-90, por defecto 7)." } } },
    async run(args) {
      const days = typeof args.dias === "number" && Number.isFinite(args.dias) ? Math.min(90, Math.max(1, Math.floor(args.dias))) : 7;
      const data = await visitSummary(days);
      const top = (counts: Record<string, number>) =>
        Object.entries(counts).sort((a, b) => b[1] - a[1]).map(([key, n]) => `${key}: ${n}`).join(", ") || "sin datos";
      const text = [
        `Últimos ${days} días: ${data.visitors} visitantes, ${data.events.pagina ?? 0} páginas vistas, ${data.events.whatsapp ?? 0} toques a WhatsApp.`,
        `Llegan de: ${top(data.sources)}`,
        `Equipo: ${top(data.devices)}`,
        `Relojes más vistos: ${top(data.products)}`,
        `Armador: ${data.events.armador ?? 0} lo empezaron, ${data.events.armador_resumen ?? 0} llegaron al resumen, ${data.events.armador_enviado ?? 0} lo enviaron.`,
      ].join("\n");
      return { text, data };
    },
  },
];

/* ── JSON-RPC ──────────────────────────────────────────────── */

type Rpc = { jsonrpc?: string; id?: string | number | null; method?: string; params?: Record<string, unknown> };
const ok = (id: Rpc["id"], result: unknown) => ({ jsonrpc: "2.0", id: id ?? null, result });
const fail = (id: Rpc["id"], code: number, message: string) => ({ jsonrpc: "2.0", id: id ?? null, error: { code, message } });

async function handleOne(msg: Rpc, ctx: Ctx): Promise<unknown | null> {
  if (!msg || typeof msg !== "object" || msg.jsonrpc !== "2.0" || typeof msg.method !== "string") return fail(msg?.id, -32600, "Solicitud inválida");
  const isNotification = msg.id === undefined;
  switch (msg.method) {
    case "initialize": {
      const asked = typeof msg.params?.protocolVersion === "string" ? msg.params.protocolVersion : "";
      return ok(msg.id, {
        protocolVersion: SUPPORTED.includes(asked) ? asked : LATEST,
        capabilities: { tools: { listChanged: false } },
        serverInfo: { name: "Decants Leo · Catálogo", version: "1.0.0" },
        instructions: INSTRUCTIONS,
      });
    }
    case "ping":
      return isNotification ? null : ok(msg.id, {});
    case "tools/list":
      return ok(msg.id, { tools: tools.map(({ name, description, inputSchema }) => ({ name, description, inputSchema })) });
    case "tools/call": {
      const tool = tools.find((t) => t.name === msg.params?.name);
      if (!tool) return fail(msg.id, -32602, `Herramienta desconocida: ${String(msg.params?.name)}`);
      const args = (msg.params?.arguments ?? {}) as Args;
      try {
        if (typeof args !== "object" || Array.isArray(args)) throw new Error("Los argumentos deben ser un objeto.");
        const { text, data } = await tool.run(args, ctx);
        const body = data === undefined ? text : `${text}\n\n${JSON.stringify(data)}`;
        return ok(msg.id, {
          content: [{ type: "text", text: body }],
          ...(data !== undefined ? { structuredContent: { result: data } } : {}),
        });
      } catch (error) {
        return ok(msg.id, { isError: true, content: [{ type: "text", text: error instanceof Error ? error.message : "Error inesperado." }] });
      }
    }
    default:
      if (isNotification || msg.method.startsWith("notifications/")) return null;
      return fail(msg.id, -32601, `Método no soportado: ${msg.method}`);
  }
}

/** Procesa el cuerpo JSON-RPC (mensaje o lote). Devuelve null si solo había notificaciones. */
export async function handleRpc(body: unknown, ctx: Ctx): Promise<unknown | null> {
  if (Array.isArray(body)) {
    if (!body.length) return fail(null, -32600, "Lote vacío");
    const out = (await Promise.all(body.map((m) => handleOne(m as Rpc, ctx)))).filter((r) => r !== null);
    return out.length ? out : null;
  }
  return handleOne(body as Rpc, ctx);
}

/* ── límite de peticiones por IP ───────────────────────────── */

const hits = new Map<string, { count: number; reset: number }>();
export function rateLimited(ip: string, max = 120) {
  const now = Date.now();
  if (hits.size > 5000) for (const [k, v] of hits) if (v.reset < now) hits.delete(k);
  const entry = hits.get(ip);
  if (!entry || entry.reset < now) {
    hits.set(ip, { count: 1, reset: now + 60_000 });
    return false;
  }
  entry.count += 1;
  return entry.count > max;
}

export function clientIp(request: Request) {
  const fwd = request.headers.get("x-forwarded-for")?.split(",")[0]?.trim();
  return fwd || request.headers.get("x-real-ip") || "local";
}

export function publicOrigin(request: Request) {
  const host = (request.headers.get("x-forwarded-host") ?? request.headers.get("host") ?? "decantsleo.online").split(",")[0].trim();
  const local = /^(localhost|127\.|0\.0\.0\.0|\[::1\])/.test(host);
  const proto = (request.headers.get("x-forwarded-proto") ?? (local ? "http" : "https")).split(",")[0].trim();
  return `${proto}://${host}`;
}
