/** Categorías sugeridas; la categoría de un producto puede ser cualquier texto. */
export type Category = "Mods" | "Relojes" | "Accesorios";
export const SUGGESTED_CATEGORIES: Category[] = ["Mods", "Relojes", "Accesorios"];

export type ProductStatus = "disponible" | "apartado" | "vendido";

export type ExtraPhoto = { src: string; alt?: string; caption?: string; position?: string };

export type Product = {
  id: string;
  name: string;
  category: string;
  label: string;
  immediate: boolean;
  /** Foto real tomada con teléfono (siempre se muestra en la galería). */
  image: string;
  position: string;
  note: string;
  reference: string;
  /** Campos opcionales que maneja el catálogo en vivo (conector de Claude). */
  price?: string;
  description?: string;
  status?: ProductStatus;
  /** Borrado suave: no se muestra en la tienda. */
  hidden?: boolean;
  featured?: boolean;
  order?: number;
  /** Fotos extra subidas por Leo (después de la foto principal). */
  photos?: ExtraPhoto[];
  updatedAt?: string;
};

export type GalleryImage = {
  src: string;
  alt: string;
  kind: "studio" | "photo";
  caption: string;
  position: string;
};

/**
 * Renders de estudio por pieza: /products/studio/<id>-front.jpg (portada) y
 * <id>-angle.jpg (segunda vista). Solo se listan los que ya existen.
 */
export const studioRenders: Record<string, { front?: boolean; angle?: boolean }> = {
  "santos-dumont": { front: true, angle: true },
  "gmt-bruce-wayne": { front: true, angle: true },
  "santos-classic": { front: true, angle: true },
  "daytona-rainbow": { front: true, angle: true },
  "big-bang": { front: true, angle: true },
  "santos-full-ice": { front: true, angle: true },
  "octagonal-necklace": { front: true, angle: true },
};

export function galleryOf(product: Product): GalleryImage[] {
  const renders = studioRenders[product.id] ?? {};
  const images: GalleryImage[] = [];
  if (renders.front)
    images.push({
      src: `/products/studio/${product.id}-front.jpg`,
      alt: `${product.name}, render de estudio de frente`,
      kind: "studio",
      caption: "Render de estudio",
      position: "50% 50%",
    });
  if (renders.angle)
    images.push({
      src: `/products/studio/${product.id}-angle.jpg`,
      alt: `${product.name}, render de estudio en otro ángulo`,
      kind: "studio",
      caption: "Render · otro ángulo",
      position: "50% 50%",
    });
  if (product.image)
    images.push({
      src: product.image,
      alt: `${product.name}, foto real del inventario`,
      kind: "photo",
      caption: "Foto real",
      position: product.position,
    });
  for (const photo of product.photos ?? [])
    images.push({
      src: photo.src,
      alt: photo.alt || `${product.name}, foto real`,
      kind: "photo",
      caption: photo.caption || "Foto real",
      position: photo.position || "50% 50%",
    });
  return images;
}

export function coverOf(product: Product) {
  return galleryOf(product)[0] ?? { src: "", alt: product.name, kind: "photo" as const, caption: "", position: "50% 50%" };
}

/**
 * Stock = listo para entregar. En cuanto la etiqueta dice "Sujeto a disponibilidad" (o se marca
 * vendido, o se quita entrega inmediata) la pieza pasa sola a "Relojes que hemos hecho".
 */
export function isInStock(product: Product) {
  return product.immediate && product.status !== "vendido" && !/sujeto a disponibilidad/i.test(product.label);
}

/** Filtros del catálogo: solo las categorías presentes, las sugeridas primero. */
export function categoriesOf(items: Product[]): string[] {
  const present = [...new Set(items.map((p) => p.category))];
  const known = SUGGESTED_CATEGORIES.filter((c) => present.includes(c));
  return [...known, ...present.filter((c) => !known.includes(c as Category))];
}

/** Semilla: el catálogo en vivo arranca de aquí si todavía no existe catalog.json. */
export const products: Product[] = [
  {
    id: "santos-dumont",
    name: "Santos Dumont",
    category: "Mods",
    label: "Entrega inmediata",
    immediate: true,
    image: "/products/santos-dumont-seiko-mod.jpg",
    position: "45% 60%",
    note: "Diseño rectangular, esfera clara y correa de piel negra.",
    reference: "Mod personalizado con movimiento japonés",
  },
  {
    id: "gmt-bruce-wayne",
    name: "GMT Bruce Wayne",
    category: "Mods",
    label: "Entrega inmediata",
    immediate: true,
    image: "/products/gmt-bruce-wayne-seiko-mod.jpg",
    position: "50% 40%",
    note: "Bisel GMT bicolor y brazalete estilo jubilee.",
    reference: "Mod personalizado con movimiento japonés",
  },
  {
    id: "santos-classic",
    name: "Santos Classic",
    category: "Mods",
    label: "Disponible",
    immediate: true,
    image: "/products/santos-seiko-mod.jpg",
    position: "50% 30%",
    note: "Acero, números romanos y una silueta limpia.",
    reference: "Mod personalizado con movimiento japonés",
  },
  {
    id: "daytona-rainbow",
    name: "Daytona Rainbow",
    category: "Mods",
    label: "Pieza especial",
    immediate: true,
    image: "/products/daytona-rainbow-seiko-mod.jpg",
    position: "50% 45%",
    note: "Cronógrafo visual con bisel multicolor y acabado bicolor.",
    reference: "Mod personalizado con movimiento japonés",
  },
  {
    id: "big-bang",
    name: "Big Bang",
    category: "Mods",
    label: "Entrega inmediata",
    immediate: true,
    image: "/products/big-bang-seiko-mod.jpg",
    position: "50% 45%",
    note: "Caja deportiva, correa de caucho y presencia contundente.",
    reference: "Mod personalizado con movimiento japonés",
  },
  {
    id: "santos-full-ice",
    name: "Santos Full Ice",
    category: "Relojes",
    label: "Consultar disponibilidad",
    immediate: false,
    image: "/products/santos-full-ice.jpg",
    position: "50% 50%",
    note: "Acabado brillante y esfera negra de alto contraste.",
    reference: "Pieza de catálogo · especificaciones por confirmar",
  },
  {
    id: "octagonal-necklace",
    name: "Octagonal Necklace",
    category: "Accesorios",
    label: "Disponible",
    immediate: true,
    image: "/products/octagonal-necklace.jpg",
    position: "62% 72%",
    note: "Accesorio de cuello con caja octagonal y acabado monocromático.",
    reference: "Accesorio inspirado · marca independiente",
  },
];
