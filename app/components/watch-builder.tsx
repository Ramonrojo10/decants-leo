"use client";

/* eslint-disable @next/next/no-img-element */

import { useEffect, useRef, useState } from "react";
import {
  CLASSES,
  DEFAULT_PARTS,
  comboNoteOf,
  STEPS,
  decodeBuild,
  defaultBuild,
  encodeBuild,
  GMT_VERSIONS,
  gmtVersionOf,
  layersOf,
  movementInfoOf,
  noteOf,
  optionOf,
  optionsFor,
  thumbOf,
  withGmtVersion,
  withPart,
  type Build,
  type ClassId,
  type StepId,
} from "../data/builder";
import { whatsappLink, SITE_URL } from "../lib/site";
import { track } from "../lib/track";
import { ArrowUpRight, Check, WhatsApp } from "./icons";

type RenderState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "done"; imageUrl: string; key: string }
  /** La IA no respondió: se muestra el reloj armado con sus piezas. */
  | { status: "fallback"; imageUrl: string; key: string }
  | { status: "error"; message: string };

/** Junta las capas reales en una sola imagen (recorte de 1000 x 1000 centrado en la esfera). */
async function composeImage(build: Build) {
  const size = 1000;
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext("2d")!;
  ctx.fillStyle = "#0b0b0b";
  ctx.fillRect(0, 0, size, size);
  for (const { src } of layersOf(build)) {
    const img = new Image();
    img.src = src;
    await img.decode();
    // el lienzo mide 1000 x 2000 y la esfera está en el centro
    ctx.drawImage(img, 0, -size / 2, size, size * 2);
  }
  return canvas.toDataURL("image/jpeg", 0.9);
}

export function WatchBuilder({ initialClass = "gmt" }: { initialClass?: ClassId }) {
  const stageRef = useRef<HTMLDivElement>(null);
  const watchRef = useRef<HTMLDivElement>(null);
  const [build, setBuild] = useState<Build>(() => defaultBuild(initialClass));
  const [active, setActive] = useState(0);
  const [assembled, setAssembled] = useState(false);
  const [lastChanged, setLastChanged] = useState<StepId | null>(null);
  const [copied, setCopied] = useState(false);
  const [render, setRender] = useState<RenderState>({ status: "idle" });

  // Restaura un armado compartido (?arma=…) y arma el reloj al verlo.
  useEffect(() => {
    const shared = decodeBuild(new URLSearchParams(window.location.search).get("arma"));
    if (shared) setBuild(shared);

    const stage = stageRef.current;
    if (!stage) return;
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setAssembled(true);
          observer.disconnect();
        }
      },
      { threshold: 0.15 },
    );
    observer.observe(stage);
    return () => observer.disconnect();
  }, []);

  // Inclinación 3D sutil que sigue al puntero (solo con mouse).
  useEffect(() => {
    const stage = stageRef.current;
    const watch = watchRef.current;
    if (!stage || !watch || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const onMove = (event: PointerEvent) => {
      if (event.pointerType !== "mouse") return;
      const rect = stage.getBoundingClientRect();
      const x = (event.clientX - rect.left) / rect.width - 0.5;
      const y = (event.clientY - rect.top) / rect.height - 0.5;
      watch.style.setProperty("--ry", `${x * 10}deg`);
      watch.style.setProperty("--rx", `${10 - y * 8}deg`);
    };
    const onLeave = () => {
      watch.style.removeProperty("--ry");
      watch.style.removeProperty("--rx");
    };
    stage.addEventListener("pointermove", onMove);
    stage.addEventListener("pointerleave", onLeave);
    return () => {
      stage.removeEventListener("pointermove", onMove);
      stage.removeEventListener("pointerleave", onLeave);
    };
  }, []);

  // En móvil, al cambiar de paso o de clase el panel cambia de alto: se recoloca
  // justo debajo del escenario fijo para que la página no salte.
  const mounted = useRef(false);
  useEffect(() => {
    if (!mounted.current) {
      mounted.current = true;
      return;
    }
    if (!window.matchMedia("(max-width: 900px)").matches) return;
    const panel = document.querySelector<HTMLElement>(".builder-panel");
    const stage = stageRef.current;
    if (!panel || !stage) return;
    const line = 76 + stage.offsetHeight + 8;
    const top = panel.getBoundingClientRect().top;
    if (top >= line && top <= window.innerHeight * 0.6) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    window.scrollTo({ top: top + window.scrollY - line, behavior: reduce ? "auto" : "smooth" });
  }, [active, build.cls]);

  const steps = STEPS[build.cls];
  const SUMMARY = steps.length;

  // Barra "Enviar a Leo" fija en móvil: solo mientras el armador está en pantalla.
  const [inView, setInView] = useState(false);
  useEffect(() => {
    const el = document.getElementById("arma");
    if (!el || typeof IntersectionObserver === "undefined") return;
    const io = new IntersectionObserver(([e]) => setInView(e.isIntersecting));
    io.observe(el);
    return () => io.disconnect();
  }, []);

  // Contador: una vez por visita, si empezaron a armar y si llegaron al resumen.
  const counted = useRef({ start: false, summary: false });
  const countStart = () => {
    if (counted.current.start) return;
    counted.current.start = true;
    track("armador");
  };
  useEffect(() => {
    if (active !== SUMMARY || counted.current.summary) return;
    counted.current.summary = true;
    track("armador_resumen");
  }, [active, SUMMARY]);
  const version = build.cls === "gmt" ? gmtVersionOf(build) : null;
  const className = version ? GMT_VERSIONS.find((v) => v.id === version)!.label : CLASSES.find((c) => c.id === build.cls)!.name;

  // Elegir una pieza no cambia de paso: solo se avanza con "Siguiente" o tocando el paso (lo pidió Leo).
  const choose = (step: StepId, id: string) => {
    countStart();
    setBuild((current) => withPart(current, step, id));
    setLastChanged(step);
  };

  const chooseClass = (cls: ClassId) => {
    if (cls === build.cls) return;
    countStart();
    setBuild(defaultBuild(cls));
    setActive(0);
    setLastChanged(null);
    setRender({ status: "idle" });
  };

  const shareUrl = () => {
    // Dirección fija: el enlace ya se pinta desde el servidor, donde no existe window.
    const url = new URL("/", SITE_URL);
    url.searchParams.set("arma", encodeBuild(build));
    url.hash = "arma";
    return url.toString();
  };

  const movement = movementInfoOf(build);
  const summaryLines = [
    ...steps.map((s) => `${s.label}: ${optionOf(build.cls, s.id, build.parts[s.id]!).name}`),
    `Movimiento: ${movement.spec}`,
  ];
  const sendLink = () =>
    whatsappLink(
      `Hola Decants Leo. Quiero armar este Mod (${className}):\n${summaryLines.join(
        "\n",
      )}\n¿Me confirman disponibilidad y precio?\n${shareUrl()}`,
    );

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(shareUrl());
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {}
  };

  const requestRender = async () => {
    const key = encodeBuild(build);
    setRender({ status: "loading" });
    let image: string;
    try {
      image = await composeImage(build);
    } catch {
      setRender({ status: "error", message: "No se pudo generar la vista. Intenta de nuevo." });
      return;
    }
    // Si la foto realista falla (saldo, conexión, espera), el cliente igual ve su reloj armado.
    const fallback = () => setRender({ status: "fallback", imageUrl: image, key });
    try {
      const response = await fetch("/api/render", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          build: key,
          parts: [
            { step: "Clase", name: className, detail: "Piezas de Leo" },
            ...steps.map((s) => {
              const option = optionOf(build.cls, s.id, build.parts[s.id]!);
              return { step: s.label, name: option.name, detail: option.detail };
            }),
          ],
          image,
        }),
      });
      const data = (await response.json().catch(() => null)) as { imageUrl?: string } | null;
      if (!response.ok || !data?.imageUrl) return fallback();
      setRender({ status: "done", imageUrl: data.imageUrl, key });
    } catch {
      fallback();
    }
  };

  const step = steps[active];
  const layers = layersOf(build);
  const renderIsCurrent = (render.status === "done" || render.status === "fallback") && render.key === encodeBuild(build);
  const showsRender = renderIsCurrent && active === SUMMARY;

  // En móvil el escenario fijo taparía la imagen: se suelta y se lleva la vista a ella.
  const renderRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!showsRender || !window.matchMedia("(max-width: 900px)").matches) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const el = renderRef.current;
    if (el) window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 92, behavior: reduce ? "auto" : "smooth" });
  }, [showsRender]);

  return (
    <section className={`builder ${showsRender ? "has-render" : ""}`} id="arma" aria-labelledby="arma-title">
      <div className="builder-head">
        <h2 id="arma-title">Arma tu Mod</h2>
        <p>
          Elige cada pieza y mira cómo queda. Leo lo arma a mano y te confirma componentes y
          precio antes de empezar.
        </p>
        <p className="builder-proto">{noteOf(build.cls)}</p>
      </div>

      <div className="builder-class" role="radiogroup" aria-label="Clase de reloj">
        {CLASSES.map((c) => (
          <button
            key={c.id}
            role="radio"
            aria-checked={build.cls === c.id}
            className={build.cls === c.id ? "is-active" : ""}
            onClick={() => chooseClass(c.id)}
          >
            {c.label}
          </button>
        ))}
      </div>

      {version && (
        <div className="builder-version" role="radiogroup" aria-label="Versión">
          {GMT_VERSIONS.map((v) => (
            <button
              key={v.id}
              role="radio"
              aria-checked={version === v.id}
              className={version === v.id ? "is-active" : ""}
              onClick={() => {
                countStart();
                setBuild((current) => withGmtVersion(current, v.id));
                setLastChanged("dial");
              }}
            >
              <b>{v.label}</b>
              <span>{v.detail}</span>
            </button>
          ))}
        </div>
      )}

      <div className="builder-body">
        <div
          ref={stageRef}
          className={`builder-stage ${assembled ? "is-assembled" : ""} ${step?.id === "bracelet" || step?.id === "strap" ? "is-strap-step" : ""}`}
        >
          <div className="builder-scene">
            <div ref={watchRef} className="builder-watch" role="img" aria-label={`Reloj armado: ${summaryLines.join(", ")}`}>
              {layers.map(({ slot, src }, depth) => (
                <img
                  key={`${build.cls}-${depth}-${src}`}
                  src={src}
                  alt=""
                  draggable={false}
                  decoding="async"
                  className={`builder-layer builder-layer--${slot} ${lastChanged === slot ? "is-fresh" : ""}`}
                  style={{ "--depth": depth } as React.CSSProperties}
                />
              ))}
            </div>
          </div>
          <p className="builder-family">
            {className} · {movement.family}
            <span>{noteOf(build.cls)}</span>
          </p>
        </div>

        <div className="builder-panel">
          <ol className="builder-steps" aria-label="Pasos">
            {steps.map((s, i) => (
              <li key={s.id}>
                <button
                  className={i === active ? "is-active" : i < active ? "is-done" : ""}
                  onClick={() => setActive(i)}
                  aria-current={i === active ? "step" : undefined}
                >
                  <span>{i + 1}</span>
                  {s.label}
                </button>
              </li>
            ))}
            <li>
              <button
                className={active === SUMMARY ? "is-active" : ""}
                onClick={() => setActive(SUMMARY)}
                aria-current={active === SUMMARY ? "step" : undefined}
              >
                <span>
                  <Check size={14} />
                </span>
                Resumen
              </button>
            </li>
          </ol>

          {active < SUMMARY ? (
            <div className="builder-options" key={step.id}>
              <h3>{step.question}</h3>
              {(step.id === "case" || step.id === "dial") && comboNoteOf(build.cls) && (
                <p className="builder-combo-note">{comboNoteOf(build.cls)}</p>
              )}
              <div className="option-grid" role="radiogroup" aria-label={step.label}>
                {optionsFor(build, step).map((option) => {
                  const selected = build.parts[step.id] === option.id;
                  return (
                    <button
                      key={option.id}
                      role="radio"
                      aria-checked={selected}
                      className={`option ${selected ? "is-selected" : ""}`}
                      title={option.detail}
                      onClick={() => choose(step.id, option.id)}
                    >
                      <span className={`option-thumb option-thumb--${step.id}`}>
                        {step.id === "case" && (
                          <img src={thumbOf(build.cls, "dial", withPart({ cls: build.cls, parts: DEFAULT_PARTS[build.cls] }, "case", option.id).parts.dial!)} alt="" loading="lazy" decoding="async" />
                        )}
                        <img src={thumbOf(build.cls, step.id, option.id)} alt="" loading="lazy" decoding="async" />
                      </span>
                      <span className="option-text">
                        <b>{option.name}</b>
                      </span>
                      {selected && <Check size={16} className="option-check" />}
                    </button>
                  );
                })}
              </div>
              <div className="builder-nav builder-nav--bar">
                <button className="btn btn--line" onClick={() => setActive(Math.max(0, active - 1))} disabled={active === 0}>
                  Anterior
                </button>
                <button className="btn btn--solid" onClick={() => {
                    countStart();
                    setActive(active + 1);
                  }}>
                  {active === SUMMARY - 1 ? "Resumen" : "Siguiente"}
                </button>
                <a className="btn btn--line builder-send" href={sendLink()} target="_blank" rel="noreferrer">
                  <WhatsApp /> Enviar a Leo
                </a>
              </div>
            </div>
          ) : (
            <div className="builder-options builder-summary" key="summary">
              <h3>Tu reloj</h3>
              <dl className="spec-table">
                <div>
                  <dt>Clase</dt>
                  <dd>
                    <button onClick={() => setActive(0)}>{className}</button>
                  </dd>
                </div>
                {steps.map((s) => (
                  <div key={s.id}>
                    <dt>{s.label}</dt>
                    <dd>
                      <button onClick={() => setActive(steps.indexOf(s))}>{optionOf(build.cls, s.id, build.parts[s.id]!).name}</button>
                    </dd>
                  </div>
                ))}
                <div>
                  <dt>Movimiento</dt>
                  <dd>{movement.spec}</dd>
                </div>
                <div>
                  <dt>Precio</dt>
                  <dd>Se confirma con Leo</dd>
                </div>
              </dl>

              <div className="builder-render" ref={renderRef}>
                {renderIsCurrent && (render.status === "done" || render.status === "fallback") ? (
                  <figure>
                    <img
                      src={render.imageUrl}
                      alt={render.status === "done" ? "Vista realista de tu reloj" : "Tu reloj armado"}
                    />
                    <figcaption>
                      {render.status === "done"
                        ? "Vista realista generada con IA a partir de tus piezas. Leo confirma el resultado final."
                        : "Así queda tu reloj con las piezas que elegiste. La foto realista no está disponible por ahora; envíaselo a Leo y te confirma el resultado final."}
                    </figcaption>
                  </figure>
                ) : (
                  <button className="btn btn--line" onClick={requestRender} disabled={render.status === "loading"}>
                    {render.status === "loading" ? "Generando tu reloj…" : "Ver mi reloj realista"}
                  </button>
                )}
                {render.status === "error" && <p className="builder-render-error">{render.message}</p>}
              </div>

              <div className="builder-nav">
                <a className="btn btn--solid builder-send-inline" href={sendLink()} target="_blank" rel="noreferrer">
                  <WhatsApp /> Enviar a Leo
                </a>
                <button className="btn btn--line" onClick={copy}>
                  {copied ? "Enlace copiado" : "Copiar enlace"} {!copied && <ArrowUpRight />}
                </button>
              </div>
              <button
                className="builder-reset"
                onClick={() => {
                  setBuild(defaultBuild(build.cls));
                  setActive(0);
                  setLastChanged(null);
                  setRender({ status: "idle" });
                }}
              >
                Empezar de nuevo
              </button>
            </div>
          )}
        </div>
      </div>
      {active === SUMMARY && (
        <div className={`builder-sendbar${inView ? " is-visible" : ""}`}>
          <a className="btn btn--solid" href={sendLink()} target="_blank" rel="noreferrer">
            <WhatsApp /> Enviar a Leo
          </a>
        </div>
      )}
    </section>
  );
}
