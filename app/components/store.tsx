"use client";

/* eslint-disable @next/next/no-img-element */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import { coverOf, galleryOf, type Product } from "../data/products";
import { GENERAL_MESSAGE, PRICE_AROUND, PRICE_NOTE, whatsappLink } from "../lib/site";
import { track } from "../lib/track";
import { ArrowUpRight, Close, WhatsApp } from "./icons";
import { useLang, useT } from "./lang";

type StoreState = {
  favorites: string[];
  inquiry: string[];
  toggleFavorite: (id: string) => void;
  toggleInquiry: (id: string) => void;
  openDetail: (product: Product) => void;
  openDrawer: () => void;
  inquiryLink: string;
  products: Product[];
};

const StoreContext = createContext<StoreState | null>(null);

function Gallery({ product }: { product: Product }) {
  const t = useT();
  const images = galleryOf(product);
  const [index, setIndex] = useState(0);
  const current = images[index];

  return (
    <div className="sheet-media">
      <figure className={`gallery-main ${current.kind === "studio" ? "is-studio" : ""}`}>
        <img src={current.src} alt={`${t(product.name)}, ${t(current.caption)}`} style={{ objectPosition: current.position }} />
        <figcaption>{t(current.caption)}</figcaption>
      </figure>
      {images.length > 1 && (
        <div className="gallery-thumbs" role="tablist" aria-label={t("Vistas de la pieza")}>
          {images.map((image, i) => (
            <button
              key={image.src}
              role="tab"
              aria-selected={i === index}
              aria-label={t(image.caption)}
              className={i === index ? "is-active" : ""}
              onClick={() => setIndex(i)}
            >
              <img src={image.src} alt="" style={{ objectPosition: image.position }} />
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

export function useStore() {
  const value = useContext(StoreContext);
  if (!value) throw new Error("useStore must be used inside <StoreProvider>");
  return value;
}

function usePersistentList(key: string) {
  const [list, setList] = useState<string[]>([]);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const frame = requestAnimationFrame(() => {
      try {
        const stored = JSON.parse(localStorage.getItem(key) || "[]");
        if (Array.isArray(stored)) setList(stored.filter((id) => typeof id === "string"));
      } catch {
        // Storage can be blocked in private sessions; the page still works.
      }
      setReady(true);
    });
    return () => cancelAnimationFrame(frame);
  }, [key]);

  useEffect(() => {
    if (!ready) return;
    try {
      localStorage.setItem(key, JSON.stringify(list));
    } catch {}
  }, [key, list, ready]);

  const toggle = useCallback(
    (id: string) =>
      setList((current) =>
        current.includes(id) ? current.filter((item) => item !== id) : [...current, id],
      ),
    [],
  );

  return [list, toggle] as const;
}

export function StoreProvider({ children, products = [] }: { children: React.ReactNode; products?: Product[] }) {
  const t = useT();
  const lang = useLang(); // en inglés no se muestran precios (lo pidió Leo)
  const [favorites, toggleFavorite] = usePersistentList("dl-favorites");
  const [inquiry, toggleInquiry] = usePersistentList("dl-inquiry");
  const [detail, setDetail] = useState<Product | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);

  const inquiryProducts = products.filter((product) => inquiry.includes(product.id));
  const inquiryLink = whatsappLink(
    inquiryProducts.length
      ? t("Hola Decants Leo. Me interesan estas piezas: {names}. ¿Me comparten disponibilidad, especificaciones y precio?", {
          names: inquiryProducts.map((product) => t(product.name)).join(", "),
        })
      : t(GENERAL_MESSAGE),
  );

  const sheetOpen = Boolean(detail) || drawerOpen;

  useEffect(() => {
    document.documentElement.classList.toggle("is-locked", sheetOpen);
    if (!sheetOpen) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setDetail(null);
        setDrawerOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [sheetOpen]);

  const value = useMemo<StoreState>(
    () => ({
      favorites,
      inquiry,
      toggleFavorite,
      toggleInquiry,
      openDetail: (product) => {
        setDrawerOpen(false);
        setDetail(product);
        track("producto", product.id);
      },
      openDrawer: () => {
        setDetail(null);
        setDrawerOpen(true);
      },
      inquiryLink,
      products,
    }),
    [favorites, inquiry, toggleFavorite, toggleInquiry, inquiryLink, products],
  );

  return (
    <StoreContext.Provider value={value}>
      {children}

      <div className={`sheet-shell ${sheetOpen ? "is-open" : ""}`} aria-hidden={!sheetOpen}>
        <button
          className="sheet-backdrop"
          tabIndex={-1}
          aria-label={t("Cerrar")}
          onClick={() => {
            setDetail(null);
            setDrawerOpen(false);
          }}
        />

        {detail && (
          <aside className="sheet sheet--detail" role="dialog" aria-modal="true" aria-label={t(detail.name)}>
            <button className="sheet-close" onClick={() => setDetail(null)} aria-label={t("Cerrar detalle")}>
              <Close />
            </button>
            <Gallery key={detail.id} product={detail} />
            <div className="sheet-body">
              <p className="sheet-category">{t(detail.category)}</p>
              <h2>{t(detail.name)}</h2>
              <p className={`status ${detail.immediate ? "status--live" : ""}`}>{t(detail.label)}</p>
              {detail.status && detail.status !== "disponible" && (
                <p className={`badge badge--${detail.status}`}>{t(detail.status === "apartado" ? "Apartado" : "Vendido")}</p>
              )}
              {detail.note && <p className="sheet-note">{t(detail.note)}</p>}
              {detail.description && <p className="sheet-note">{t(detail.description)}</p>}
              <dl className="spec-table">
                {detail.reference && <div><dt>{t("Referencia")}</dt><dd>{t(detail.reference)}</dd></div>}
                {lang === "es" && <div><dt>{t("Precio")}</dt><dd>{detail.price || <>{t(PRICE_AROUND)}<br /><small>{t(PRICE_NOTE)}</small></>}</dd></div>}
                <div><dt>{t("Entrega")}</dt><dd>{t("Se confirma al solicitar")}</dd></div>
              </dl>
              <div className="sheet-actions">
                <button
                  className={`btn ${inquiry.includes(detail.id) ? "btn--quiet" : "btn--solid"}`}
                  onClick={() => toggleInquiry(detail.id)}
                >
                  {t(inquiry.includes(detail.id) ? "Quitar de mi selección" : "Agregar a mi selección")}
                </button>
                <a
                  className="btn btn--line"
                  href={whatsappLink(
                    t("Hola Decants Leo. Me interesa {name}. ¿Me comparten disponibilidad, especificaciones y precio?", { name: t(detail.name) }),
                  )}
                  target="_blank"
                  rel="noreferrer"
                >
                  <WhatsApp /> {t("Preguntar por esta pieza")}
                </a>
              </div>
              <p className="fine-print">
                {t("Fotos reales del inventario. La configuración y los componentes se confirman antes de cualquier compra.")}
              </p>
            </div>
          </aside>
        )}

        {drawerOpen && (
          <aside className="sheet sheet--drawer" role="dialog" aria-modal="true" aria-label={t("Mi selección")}>
            <header className="drawer-head">
              <h2>{t("Mi selección")}</h2>
              <button className="sheet-close" onClick={() => setDrawerOpen(false)} aria-label={t("Cerrar selección")}>
                <Close />
              </button>
            </header>
            {inquiryProducts.length ? (
              <ul className="drawer-list">
                {inquiryProducts.map((product) => (
                  <li key={product.id}>
                    <img src={coverOf(product).src} alt="" style={{ objectPosition: coverOf(product).position }} />
                    <div>
                      <span>{t(product.category)}</span>
                      <b>{t(product.name)}</b>
                    </div>
                    <button onClick={() => toggleInquiry(product.id)} aria-label={t("Quitar {name}", { name: t(product.name) })}>
                      <Close size={16} />
                    </button>
                  </li>
                ))}
              </ul>
            ) : (
              <div className="drawer-empty">
                <h3>{t("Todavía no eliges piezas.")}</h3>
                <p>{t("Abre cualquier reloj del stock y agrégalo. Mandamos tu lista completa por WhatsApp en un solo mensaje.")}</p>
              </div>
            )}
            <footer className="drawer-foot">
              <p>{t("Te respondemos con precio, componentes y disponibilidad de cada pieza.")}</p>
              <a className="btn btn--solid" href={inquiryLink} target="_blank" rel="noreferrer">
                {t("Enviar por WhatsApp")} <ArrowUpRight />
              </a>
            </footer>
          </aside>
        )}
      </div>
    </StoreContext.Provider>
  );
}
