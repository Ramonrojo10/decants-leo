/**
 * Catálogo en vivo (solo servidor).
 *
 * Los productos viven en `<dataDir>/catalog.json`; si el archivo no existe se parte de
 * la semilla estática (app/data/products.ts). Cada escritura es atómica (archivo
 * temporal + rename) y guarda antes una copia del estado anterior en
 * `<dataDir>/history/<fecha>__<acción>.json` (se conservan las últimas 200).
 * Las fotos subidas se guardan en `<dataDir>/images/` y se sirven en /catalogo-img/<archivo>.
 * Los enlaces de subida de fotos viven en `<dataDir>/upload-tokens.json` (solo su hash).
 *
 * En producción dataDir() cae dentro de RENDERS_DIR (volumen persistente).
 */

import { products as seedProducts, type ExtraPhoto, type Product } from "../data/products";

function env(name: string) {
  const value = (globalThis as { process?: { env?: Record<string, string | undefined> } }).process?.env?.[name];
  return value && value.trim() ? value.trim() : undefined;
}

export function dataDir() {
  const explicit = env("CATALOG_DIR");
  if (explicit) return explicit;
  const renders = env("RENDERS_DIR");
  return renders ? `${renders.replace(/\/+$/, "")}/catalog` : "./data/catalog-local";
}

const HISTORY_KEEP = 200;
export const MAX_IMAGE_BYTES = 15 * 1024 * 1024;
export const IMAGE_FILE_RE = /^[a-z0-9-]+\.(jpg|jpeg|png|webp)$/;
export const SNAPSHOT_RE = /^[0-9TZ.-]+__[a-z0-9_-]+$/;

const fsp = () => import("node:fs/promises");

/* ── utilidades ─────────────────────────────────────────────── */

export function randomHex(bytes = 16) {
  const buf = new Uint8Array(bytes);
  crypto.getRandomValues(buf);
  return [...buf].map((b) => b.toString(16).padStart(2, "0")).join("");
}

export async function sha256Hex(text: string) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

export function safeEqual(a: string, b: string) {
  const length = Math.max(a.length, b.length);
  let diff = a.length ^ b.length;
  for (let i = 0; i < length; i++) diff |= (a.charCodeAt(i) || 0) ^ (b.charCodeAt(i) || 0);
  return diff === 0;
}

async function writeAtomic(file: string, data: string | Uint8Array) {
  const f = await fsp();
  const tmp = `${file}.${randomHex(6)}.tmp`;
  await f.writeFile(tmp, data);
  await f.rename(tmp, file);
}

/* ── lectura / escritura del catálogo ───────────────────────── */

type CatalogFile = { version: 1; products: Product[] };

function normalize(input: Product, index: number): Product {
  return {
    ...input,
    label: input.label ?? "",
    immediate: Boolean(input.immediate),
    image: input.image ?? "",
    position: input.position || "50% 50%",
    note: input.note ?? "",
    reference: input.reference ?? "",
    order: typeof input.order === "number" ? input.order : index,
  };
}

function sorted(items: Product[]) {
  return items
    .map((p, i) => ({ p, i }))
    .sort((a, b) => (a.p.order ?? a.i) - (b.p.order ?? b.i) || a.i - b.i)
    .map((x) => x.p);
}

/** Todos los productos (incluidos ocultos), en el orden del catálogo. */
export async function readCatalog(): Promise<Product[]> {
  const f = await fsp();
  let raw: string | null = null;
  try {
    raw = await f.readFile(`${dataDir()}/catalog.json`, "utf8");
  } catch {
    raw = null;
  }
  if (raw === null) return sorted(seedProducts.map((p, i) => normalize(structuredClone(p), i)));
  const parsed = JSON.parse(raw) as CatalogFile | Product[];
  const list = Array.isArray(parsed) ? parsed : parsed.products;
  return sorted(list.map(normalize));
}

/** Lo que ve el público: sin ocultos ni piezas sin foto; las destacadas primero. */
export async function readPublicCatalog(): Promise<Product[]> {
  const list = (await readCatalog()).filter((p) => !p.hidden && p.image);
  return [...list.filter((p) => p.featured), ...list.filter((p) => !p.featured)];
}

let chain: Promise<unknown> = Promise.resolve();
function locked<T>(fn: () => Promise<T>): Promise<T> {
  const run = chain.then(fn, fn);
  chain = run.catch(() => undefined);
  return run;
}

let lastMs = 0;
function stamp() {
  lastMs = Math.max(Date.now(), lastMs + 1);
  return new Date(lastMs).toISOString().replace(/:/g, "-");
}

async function snapshot(action: string, products: Product[]) {
  const f = await fsp();
  const dir = `${dataDir()}/history`;
  await f.mkdir(dir, { recursive: true });
  const safeAction = action.toLowerCase().replace(/[^a-z0-9_-]+/g, "-").slice(0, 40) || "cambio";
  const name = `${stamp()}__${safeAction}`;
  await writeAtomic(`${dir}/${name}.json`, JSON.stringify({ action, products }, null, 1));
  const names = (await f.readdir(dir)).filter((n) => n.endsWith(".json")).sort();
  for (const old of names.slice(0, Math.max(0, names.length - HISTORY_KEEP))) await f.unlink(`${dir}/${old}`).catch(() => {});
  return name;
}

/**
 * Aplica un cambio al catálogo: lee, guarda copia del estado actual, escribe atómicamente.
 * `fn` recibe la lista completa y devuelve la nueva lista junto con un resultado.
 */
export function mutateCatalog<T>(action: string, fn: (list: Product[]) => { products: Product[]; result: T }): Promise<T> {
  return locked(async () => {
    const f = await fsp();
    const current = await readCatalog();
    const { products, result } = fn(structuredClone(current));
    const now = new Date().toISOString();
    const before = new Map(current.map((p) => [p.id, JSON.stringify(p)]));
    const next = products.map((p) => (before.get(p.id) === JSON.stringify(p) ? p : { ...p, updatedAt: now }));
    await snapshot(action, current);
    await f.mkdir(dataDir(), { recursive: true });
    await writeAtomic(`${dataDir()}/catalog.json`, JSON.stringify({ version: 1, products: next } satisfies CatalogFile, null, 1));
    return result;
  });
}

/* ── historial ──────────────────────────────────────────────── */

export type SnapshotInfo = { name: string; action: string; at: string; products: number };

export async function listSnapshots(limit = 20): Promise<SnapshotInfo[]> {
  const f = await fsp();
  const dir = `${dataDir()}/history`;
  let names: string[] = [];
  try {
    names = (await f.readdir(dir)).filter((n) => n.endsWith(".json")).sort().reverse().slice(0, limit);
  } catch {
    return [];
  }
  const out: SnapshotInfo[] = [];
  for (const file of names) {
    const name = file.slice(0, -5);
    const [at, action = ""] = name.split("__");
    let count = 0;
    try {
      count = (JSON.parse(await f.readFile(`${dir}/${file}`, "utf8")).products as unknown[]).length;
    } catch {}
    out.push({ name, action, at: at.replace(/T(\d+)-(\d+)-(.*)Z$/, "T$1:$2:$3Z"), products: count });
  }
  return out;
}

export async function restoreSnapshot(name?: string) {
  if (name !== undefined && !SNAPSHOT_RE.test(name)) throw new Error("Nombre de copia no válido.");
  const f = await fsp();
  const target = name ?? (await listSnapshots(1))[0]?.name;
  if (!target) throw new Error("No hay cambios anteriores que deshacer.");
  let data: { products?: Product[] };
  try {
    data = JSON.parse(await f.readFile(`${dataDir()}/history/${target}.json`, "utf8"));
  } catch {
    throw new Error(`No existe la copia "${target}". Usa ver_historial para ver las disponibles.`);
  }
  if (!Array.isArray(data.products)) throw new Error("La copia está dañada.");
  const restored = data.products;
  await mutateCatalog("deshacer", () => ({ products: restored, result: null }));
  return target;
}

/* ── imágenes ───────────────────────────────────────────────── */

/** Normaliza una foto subida: gira según EXIF, máx. 2000 px, sin metadatos. Devuelve el archivo guardado. */
export async function saveImage(input: Uint8Array): Promise<string> {
  if (input.byteLength === 0) throw new Error("El archivo está vacío.");
  if (input.byteLength > MAX_IMAGE_BYTES) throw new Error("La imagen pesa más de 15 MB.");
  // Import "escondido" para que el empaquetador no intente incluir el binario nativo de sharp.
  const spec = "sharp";
  const sharp = ((await import(/* @vite-ignore */ spec)) as typeof import("sharp")).default;
  let out: Uint8Array;
  let ext: string;
  try {
    const base = sharp(input, { failOn: "error" }).rotate().resize({ width: 2000, height: 2000, fit: "inside", withoutEnlargement: true });
    const meta = await sharp(input).metadata();
    if (meta.hasAlpha) {
      out = await base.webp({ quality: 86 }).toBuffer();
      ext = "webp";
    } else {
      out = await base.jpeg({ quality: 86, mozjpeg: true }).toBuffer();
      ext = "jpg";
    }
  } catch {
    throw new Error("El archivo no es una imagen válida.");
  }
  const f = await fsp();
  const dir = `${dataDir()}/images`;
  await f.mkdir(dir, { recursive: true });
  const file = `${randomHex(10)}.${ext}`;
  await writeAtomic(`${dir}/${file}`, out);
  return file;
}

export async function readImage(file: string): Promise<Uint8Array | null> {
  if (!IMAGE_FILE_RE.test(file)) return null;
  try {
    return await (await fsp()).readFile(`${dataDir()}/images/${file}`);
  } catch {
    return null;
  }
}

export const imageUrl = (file: string) => `/catalogo-img/${file}`;

/** Agrega una foto ya guardada a un producto (como principal o extra). */
export function attachPhoto(id: string, file: string, asMain: boolean, caption?: string) {
  return mutateCatalog("foto", (list) => {
    const product = list.find((p) => p.id === id);
    if (!product) throw new Error(`No existe el producto "${id}".`);
    const src = imageUrl(file);
    if (asMain || !product.image) {
      if (!product.image) product.hidden = false; // creado oculto a la espera de su primera foto
      if (product.image) product.photos = [{ src: product.image, caption: "Foto anterior" } as ExtraPhoto, ...(product.photos ?? [])];
      product.image = src;
      product.position = "50% 50%";
    } else {
      product.photos = [...(product.photos ?? []), caption ? { src, caption } : { src }];
    }
    return { products: list, result: structuredClone(product) };
  });
}

/* ── enlaces de subida de fotos ─────────────────────────────── */

type UploadToken = { hash: string; productId: string; asMain: boolean; mainUsed?: boolean; expires: number };
const TOKEN_TTL_MS = 24 * 60 * 60 * 1000;
const tokenFile = () => `${dataDir()}/upload-tokens.json`;

async function readTokens(): Promise<UploadToken[]> {
  try {
    const list = JSON.parse(await (await fsp()).readFile(tokenFile(), "utf8")) as UploadToken[];
    return list.filter((t) => t.expires > Date.now());
  } catch {
    return [];
  }
}

export function createUploadToken(productId: string, asMain: boolean) {
  return locked(async () => {
    const token = randomHex(20);
    const list = await readTokens();
    list.push({ hash: await sha256Hex(token), productId, asMain, expires: Date.now() + TOKEN_TTL_MS });
    await (await fsp()).mkdir(dataDir(), { recursive: true });
    await writeAtomic(tokenFile(), JSON.stringify(list));
    return { token, expiresAt: new Date(Date.now() + TOKEN_TTL_MS).toISOString() };
  });
}

export async function findUploadToken(token: string) {
  if (!/^[a-f0-9]{40}$/.test(token)) return null;
  const hash = await sha256Hex(token);
  return (await readTokens()).find((t) => safeEqual(t.hash, hash)) ?? null;
}

/** Marca que la foto principal de este enlace ya se usó (la primera foto es la principal). Devuelve si esta foto debe ser la principal. */
export function claimMain(token: string) {
  return locked(async () => {
    const hash = await sha256Hex(token);
    const list = await readTokens();
    const entry = list.find((t) => safeEqual(t.hash, hash));
    if (!entry) return false;
    const wants = entry.asMain && !entry.mainUsed;
    if (wants) {
      entry.mainUsed = true;
      await writeAtomic(tokenFile(), JSON.stringify(list));
    }
    return wants;
  });
}

/* ── ids ────────────────────────────────────────────────────── */

export function slugify(text: string) {
  return (
    text
      .normalize("NFD")
      .replace(/[̀-ͯ]/g, "")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "")
      .slice(0, 60) || "pieza"
  );
}

export function uniqueId(name: string, taken: Set<string>) {
  const base = slugify(name);
  let id = base;
  for (let n = 2; taken.has(id); n++) id = `${base}-${n}`;
  return id;
}
