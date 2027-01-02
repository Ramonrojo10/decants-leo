"use client";

import { useEffect, useRef, useState } from "react";
import { GENERAL_MESSAGE, whatsappLink } from "../lib/site";
import { ArrowDown, WhatsApp } from "./icons";
import { useT } from "./lang";

/**
 * Video de portada controlado por el scroll.
 *
 * El video se guarda como secuencia de cuadros WebP en dos versiones:
 *   /hero/pc/NNNN.webp   193 cuadros completos (1280 x 720)
 *   /hero/cel/NNNN.webp  97 cuadros recortados al centro (480 x 720), para pantallas verticales
 * El canvas mezcla cuadros vecinos, así que la animación es la misma en las dos.
 */

type FrameSet = { dir: string; frames: number; width: number; height: number };

const WIDE: FrameSet = { dir: "pc", frames: 193, width: 1280, height: 720 };
const TALL: FrameSet = { dir: "cel", frames: 97, width: 480, height: 720 };

const frameSrc = (set: FrameSet, index: number) => `/hero/${set.dir}/${String(index + 1).padStart(4, "0")}.webp`;
const clamp = (v: number) => Math.min(1, Math.max(0, v));

export function ScrollVideo() {
  const t = useT();
  const sectionRef = useRef<HTMLElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [phase, setPhase] = useState<"intro" | "play" | "done">("intro");

  useEffect(() => {
    const section = sectionRef.current;
    const canvas = canvasRef.current;
    if (!section || !canvas) return;
    // La versión vertical solo alcanza si la pantalla es más angosta que el recorte.
    const set = window.innerWidth / window.innerHeight <= TALL.width / TALL.height ? TALL : WIDE;
    const context = canvas.getContext("2d", { alpha: false });
    if (!context) return;
    context.imageSmoothingEnabled = true;
    context.imageSmoothingQuality = "high";

    canvas.width = set.width;
    canvas.height = set.height;

    const images: HTMLImageElement[] = [];
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
    let lastPosition = -1;
    let lastPhase = "";
    let target = 0; // progreso que marca el scroll
    let eased = 0; // progreso suavizado que persigue al target
    let raf = 0;
    let lastGlint = -1;

    const ready = (i: number) => {
      const image = images[i];
      return image && image.complete && image.naturalWidth ? image : null;
    };
    // cuadro cargado más cercano hacia atrás
    const nearest = (index: number) => {
      for (let i = index; i >= 0; i--) {
        const image = ready(i);
        if (image) return image;
      }
      return null;
    };

    const draw = (position: number) => {
      const base = Math.floor(position);
      const fraction = position - base;
      const first = ready(base);
      const second = fraction > 0.001 ? ready(Math.min(base + 1, set.frames - 1)) : null;
      if (first && second) {
        context.globalAlpha = 1;
        context.drawImage(first, 0, 0, canvas.width, canvas.height);
        context.globalAlpha = fraction;
        context.drawImage(second, 0, 0, canvas.width, canvas.height);
        context.globalAlpha = 1;
        return;
      }
      const fallback = first ?? nearest(Math.round(position));
      if (fallback) {
        context.globalAlpha = 1;
        context.drawImage(fallback, 0, 0, canvas.width, canvas.height);
      }
    };

    const readTarget = () => {
      const rect = section.getBoundingClientRect();
      const distance = rect.height - window.innerHeight;
      target = reduce.matches ? 1 : distance > 0 ? clamp(-rect.top / distance) : 1;
    };

    const render = () => {
      const position = eased * (set.frames - 1);
      if (position !== lastPosition) {
        lastPosition = position;
        draw(position);
      }
      const glint = (eased * 2) % 1;
      if (Math.abs(glint - lastGlint) > 0.002) {
        lastGlint = glint;
        section.style.setProperty("--glint", glint.toFixed(3));
        section.style.setProperty("--glint-peak", Math.sin(glint * Math.PI).toFixed(3));
      }
      const next = eased < 0.06 ? "intro" : eased < 0.94 ? "play" : "done";
      if (next !== lastPhase) {
        lastPhase = next;
        setPhase(next);
      }
    };

    const tick = () => {
      raf = 0;
      readTarget();
      if (reduce.matches) {
        eased = target;
      } else {
        const diff = target - eased;
        eased = Math.abs(diff) < 0.0005 ? target : eased + diff * 0.18;
      }
      render();
      if (eased !== target) raf = requestAnimationFrame(tick);
    };
    const schedule = () => {
      if (!raf) raf = requestAnimationFrame(tick);
    };

    // Carga progresiva: primer cuadro ya, el resto en lotes de 8.
    const load = (i: number) => {
      if (images[i]) return;
      const image = new Image();
      image.decoding = "async";
      image.onload = () => {
        lastPosition = -1;
        schedule();
      };
      image.src = frameSrc(set, i);
      images[i] = image;
    };
    // Orden: zancada gruesa primero para que haya cuadros cercanos pronto, luego se rellenan huecos.
    const order: number[] = [];
    const seen = new Set<number>();
    for (const stride of [16, 8, 4, 2, 1]) {
      for (let i = 0; i < set.frames; i += stride) {
        if (!seen.has(i)) {
          seen.add(i);
          order.push(i);
        }
      }
    }
    if (!seen.has(set.frames - 1)) order.push(set.frames - 1);
    load(0);

    let cursor = 1;
    let started = false;
    // Sin scroll solo se baja uno de cada 8 cuadros; el resto, cuando la persona empieza a bajar.
    const coarse = Math.ceil(set.frames / 8);
    let stopped = false;
    let timer = 0;
    const idle = (cb: () => void) => {
      const w = window as Window & { requestIdleCallback?: (cb: () => void) => number };
      if (w.requestIdleCallback) w.requestIdleCallback(cb);
      else timer = window.setTimeout(cb, 120);
    };
    const pump = () => {
      if (stopped) return;
      for (let n = 0; n < 8 && cursor < order.length; n++) load(order[cursor++]);
      if (cursor < order.length && (started || cursor < coarse)) idle(pump);
    };
    const kick = () => {
      if (started) return;
      started = true;
      window.removeEventListener("scroll", kick);
      window.removeEventListener("touchstart", kick);
      pump();
    };
    window.addEventListener("scroll", kick, { passive: true });
    window.addEventListener("touchstart", kick, { passive: true });
    idle(pump);

    schedule();
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    return () => {
      stopped = true;
      clearTimeout(timer);
      window.removeEventListener("scroll", kick);
      window.removeEventListener("touchstart", kick);
      cancelAnimationFrame(raf);
      window.removeEventListener("scroll", schedule);
      window.removeEventListener("resize", schedule);
    };
  }, []);

  return (
    <section
      ref={sectionRef}
      id="inicio"
      className="scroll-video has-video"
      data-phase={phase}
    >
      <div className="scroll-video-stage">
        <canvas ref={canvasRef} className="scroll-video-canvas" aria-hidden="true" />
        <div className="scroll-video-glint" aria-hidden="true" />
        <div className="scroll-video-shade" aria-hidden="true" />

        <div className="hero-copy hero-copy--intro">
          <p className="place">Mods · Tijuana, Baja California</p>
          <h1>{t("El tiempo,")}<br />{t("a tu manera.")}</h1>
          <p className="lede">{t("Mods y relojes seleccionados, con carácter.")}</p>
          <div className="cta-row">
            <a href="#stock" className="btn btn--solid">{t("Ver stock")}</a>
            <a href={whatsappLink(t(GENERAL_MESSAGE))} target="_blank" rel="noreferrer" className="btn btn--line">
              <WhatsApp /> {t("Escríbenos")}
            </a>
          </div>
          <p className="scroll-hint"><ArrowDown size={16} /> {t("Desliza")}</p>
        </div>

        <div className="hero-copy hero-copy--done">
          <h2>{t("Tu próximo reloj")}<br /><em>{t("no pasa desapercibido.")}</em></h2>
          <div className="cta-row">
            <a href="#stock" className="btn btn--solid">{t("Ver stock")}</a>
            <a href={whatsappLink(t(GENERAL_MESSAGE))} target="_blank" rel="noreferrer" className="btn btn--line">
              <WhatsApp /> {t("Escríbenos")}
            </a>
          </div>
        </div>
      </div>
    </section>
  );
}
