"use client";

/* eslint-disable @next/next/no-img-element */

import { useRef, useState } from "react";
import { categoriesOf, coverOf, isInStock, type Product } from "../data/products";
import { PRICE_AROUND, PRICE_NOTE, whatsappLink } from "../lib/site";
import { Check, Heart, Plus, WhatsApp } from "./icons";
import { useStore } from "./store";

export function Catalog({ products: all }: { products: Product[] }) {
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
        <h2>Stock seleccionado</h2>
        <div className="text-lines">
          <p>Lo que está listo para entregarse en Tijuana.</p>
          <p className="price-line">
            <b>{PRICE_AROUND}</b>
            <span>{PRICE_NOTE}</span>
          </p>
          <p>Te confirmamos precio, componentes y disponibilidad por mensaje antes de comprar.</p>
        </div>
      </div>

      <div className="stock-bar" ref={barRef}>
        {filters.length > 2 && (
          <div className="filters" role="group" aria-label="Filtrar por categoría">
            {filters.map((item) => (
              <button
                key={item}
                className={filter === item ? "is-active" : ""}
                aria-pressed={filter === item}
                onClick={() => pick(item)}
              >
                {item}
              </button>
            ))}
          </div>
        )}
        <span className="stock-count">{visible.length} {visible.length === 1 ? "pieza" : "piezas"}</span>
      </div>

      <ul className="grid">
        {visible.map((product) => {
          const cover = coverOf(product);
          const saved = favorites.includes(product.id);
          const added = inquiry.includes(product.id);
          return (
            <li key={product.id} className="card">
              <button className="card-media" onClick={() => openDetail(product)} aria-label={`Ver ${product.name}`}>
                <img
                  src={cover.src}
                  alt={product.name}
                  width={800}
                  height={1000}
                  loading="lazy"
                  style={{ objectPosition: cover.position }}
                  className={cover.kind === "studio" ? "is-studio" : ""}
                />
                <span className="card-view">Ver pieza</span>
              </button>
              <div className="card-body">
                <div>
                  <h3>{product.name}</h3>
                  <p className={`status ${product.immediate ? "status--live" : ""}`}>{product.label}</p>
                  {(product.price || (product.status && product.status !== "disponible")) && (
                    <p className="card-meta">
                      {product.price && <span className="card-price">{product.price}</span>}
                      {product.status && product.status !== "disponible" && (
                        <span className={`badge badge--${product.status}`}>{product.status === "apartado" ? "Apartado" : "Vendido"}</span>
                      )}
                    </p>
                  )}
                </div>
                <div className="card-actions">
                  <button
                    className={`icon-btn ${saved ? "is-on" : ""}`}
                    onClick={() => toggleFavorite(product.id)}
                    aria-pressed={saved}
                    aria-label={saved ? `Quitar ${product.name} de favoritos` : `Guardar ${product.name}`}
                  >
                    <Heart filled={saved} />
                  </button>
                  <button
                    className={`icon-btn ${added ? "is-on" : ""}`}
                    onClick={() => toggleInquiry(product.id)}
                    aria-pressed={added}
                    aria-label={added ? `Quitar ${product.name} de mi selección` : `Agregar ${product.name} a mi selección`}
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
  const { openDetail } = useStore();
  const [all, setAll] = useState(false);
  const made = products.filter((product) => !isInStock(product));
  if (!made.length) return null;

  return (
    <section className="stock made" id="hechos">
      <div className="stock-head">
        <h2>Relojes que hemos hecho</h2>
        <p>
          Modelos que ya pasaron por nuestras manos. Si te gusta uno, te confirmamos si podemos
          hacerte otro igual o parecido.
        </p>
      </div>
      <ul className="grid">
        {(all ? made : made.slice(0, MADE_FIRST)).map((product) => {
          const cover = coverOf(product);
          return (
            <li key={product.id} className="card">
              <button className="card-media" onClick={() => openDetail(product)} aria-label={`Ver ${product.name}`}>
                <img
                  src={cover.src}
                  alt={product.name}
                  width={800}
                  height={1000}
                  loading="lazy"
                  style={{ objectPosition: cover.position }}
                  className={cover.kind === "studio" ? "is-studio" : ""}
                />
                <span className="card-view">Ver pieza</span>
              </button>
              <div className="made-body">
                <h3>{product.name}</h3>
                <p className="status">{product.label}</p>
                <a
                  className="btn btn--line"
                  href={whatsappLink(`Hola Decants Leo. Vi el ${product.name} en su página y quiero uno así. ¿Me confirman disponibilidad y precio?`)}
                  target="_blank"
                  rel="noreferrer"
                >
                  <WhatsApp /> Quiero uno así
                </a>
              </div>
            </li>
          );
        })}
      </ul>
      {!all && made.length > MADE_FIRST && (
        <button className="btn btn--quiet made-more" onClick={() => setAll(true)}>
          Ver todos ({made.length})
        </button>
      )}
    </section>
  );
}
