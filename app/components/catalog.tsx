"use client";

/* eslint-disable @next/next/no-img-element */

import { useRef, useState } from "react";
import { categoriesOf, coverOf, isInStock, type Product } from "../data/products";
import { PRICE_AROUND, PRICE_NOTE, US_NOTE, whatsappLink } from "../lib/site";
import { Check, Heart, Plus, WhatsApp } from "./icons";
import { useLang, useT } from "./lang";
import { useStore } from "./store";

export function Catalog({ products: all }: { products: Product[] }) {
  const t = useT();
  const lang = useLang();
  const products = all.filter(isInStock);
  const filters = ["Todo", ...categoriesOf(products)];
  const [filter, setFilter] = useState("Todo");
  const barRef = useRef<HTMLDivElement>(null);

  // En móvil, al filtrar el grid se encoge: se deja la barra justo bajo el header para que no salte.
  const pick = (item: string) => {
    setFilter(item);
    const bar = barRef.current;
    if (!bar || !window.matchMedia("(max-width: 900px)").matches) return;
    const top = bar.getBoundingClientRect().top;
    if (top >= 76) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    window.scrollTo({ top: top + window.scrollY - 76, behavior: reduce ? "auto" : "smooth" });
  };
  const { favorites, inquiry, toggleFavorite, toggleInquiry, openDetail } = useStore();
  const visible = filter === "Todo" || !filters.includes(filter) ? products : products.filter((p) => p.category === filter);

  return (
    <section className="stock" id="stock">
      <div className="stock-head">
        <h2>{t("Stock seleccionado")}</h2>
        <div className="text-lines">
          <p>{t("Lo que está listo para entregarse en Tijuana.")}</p>
          {lang === "en" && <p>{US_NOTE}</p>}
          {lang === "es" && (
            <p className="price-line">
              <b>{t(PRICE_AROUND)}</b>
              <span>{t(PRICE_NOTE)}</span>
            </p>
          )}
          <p>{t("Te confirmamos precio, componentes y disponibilidad por mensaje antes de comprar.")}</p>
        </div>
      </div>

      <div className="stock-bar" ref={barRef}>
        {filters.length > 2 && (
          <div className="filters" role="group" aria-label={t("Filtrar por categoría")}>
            {filters.map((item) => (
              <button
                key={item}
                className={filter === item ? "is-active" : ""}
                aria-pressed={filter === item}
                onClick={() => pick(item)}
              >
                {t(item)}
              </button>
            ))}
          </div>
        )}
        <span className="stock-count">{visible.length} {t(visible.length === 1 ? "pieza" : "piezas")}</span>
      </div>

      <ul className="grid">
        {visible.map((product) => {
          const cover = coverOf(product);
          const saved = favorites.includes(product.id);
          const added = inquiry.includes(product.id);
          return (
            <li key={product.id} className="card">
              <button className="card-media" onClick={() => openDetail(product)} aria-label={t("Ver {name}", { name: t(product.name) })}>
                <img
                  src={cover.src}
                  alt={t(product.name)}
                  width={800}
                  height={1000}
                  loading="lazy"
                  style={{ objectPosition: cover.position }}
                  className={cover.kind === "studio" ? "is-studio" : ""}
                />
                <span className="card-view">{t("Ver pieza")}</span>
              </button>
              <div className="card-body">
                <div>
                  <h3>{t(product.name)}</h3>
                  <p className={`status ${product.immediate ? "status--live" : ""}`}>{t(product.label)}</p>
                  {((lang === "es" && product.price) || (product.status && product.status !== "disponible")) && (
                    <p className="card-meta">
                      {lang === "es" && product.price && <span className="card-price">{product.price}</span>}
                      {product.status && product.status !== "disponible" && (
                        <span className={`badge badge--${product.status}`}>{t(product.status === "apartado" ? "Apartado" : "Vendido")}</span>
                      )}
                    </p>
                  )}
                </div>
                <div className="card-actions">
                  <button
                    className={`icon-btn ${saved ? "is-on" : ""}`}
                    onClick={() => toggleFavorite(product.id)}
                    aria-pressed={saved}
                    aria-label={t(saved ? "Quitar {name} de favoritos" : "Guardar {name}", { name: t(product.name) })}
                  >
                    <Heart filled={saved} />
                  </button>
                  <button
                    className={`icon-btn ${added ? "is-on" : ""}`}
                    onClick={() => toggleInquiry(product.id)}
                    aria-pressed={added}
                    aria-label={t(added ? "Quitar {name} de mi selección" : "Agregar {name} a mi selección", { name: t(product.name) })}
                  >
                    {added ? <Check /> : <Plus />}
                  </button>
                </div>
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

const MADE_FIRST = 6;

/** Relojes ya vendidos o que no están en mano: se pueden volver a pedir. */
export function MadeWatches({ products }: { products: Product[] }) {
  const t = useT();
  const { openDetail } = useStore();
  const [all, setAll] = useState(false);
  const made = products.filter((product) => !isInStock(product));
  if (!made.length) return null;

  return (
    <section className="stock made" id="hechos">
      <div className="stock-head">
        <h2>{t("Relojes que hemos hecho")}</h2>
        <p>
          {t("Modelos que ya pasaron por nuestras manos. Si te gusta uno, te confirmamos si podemos hacerte otro igual o parecido.")}
        </p>
      </div>
      <ul className="grid">
        {(all ? made : made.slice(0, MADE_FIRST)).map((product) => {
          const cover = coverOf(product);
          return (
            <li key={product.id} className="card">
              <button className="card-media" onClick={() => openDetail(product)} aria-label={t("Ver {name}", { name: t(product.name) })}>
                <img
                  src={cover.src}
                  alt={t(product.name)}
                  width={800}
                  height={1000}
                  loading="lazy"
                  style={{ objectPosition: cover.position }}
                  className={cover.kind === "studio" ? "is-studio" : ""}
                />
                <span className="card-view">{t("Ver pieza")}</span>
              </button>
              <div className="made-body">
                <h3>{t(product.name)}</h3>
                <p className="status">{t(product.label)}</p>
                <a
                  className="btn btn--line"
                  href={whatsappLink(t("Hola Decants Leo. Vi el {name} en su página y quiero uno así. ¿Me confirman disponibilidad y precio?", { name: t(product.name) }))}
                  target="_blank"
                  rel="noreferrer"
                >
                  <WhatsApp /> {t("Quiero uno así")}
                </a>
              </div>
            </li>
          );
        })}
      </ul>
      {!all && made.length > MADE_FIRST && (
        <button className="btn btn--quiet made-more" onClick={() => setAll(true)}>
          {t("Ver todos ({n})", { n: made.length })}
        </button>
      )}
    </section>
  );
}
