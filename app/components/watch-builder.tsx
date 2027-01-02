"use client";

/* eslint-disable @next/next/no-img-element */

import { Fragment, useEffect, useRef, useState } from "react";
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
import { DEPOSIT_NOTE, PRICE_AROUND, PRICE_NOTE, whatsappLink, SITE_URL } from "../lib/site";
import { track } from "../lib/track";
import { cleanSaved, readBackup, readLocal, SAVED_KEY, SAVED_MAX, writeBackup, writeLocal } from "../lib/saved-builds";
import { ArrowUpRight, Check, WhatsApp } from "./icons";
import { pathIn, tr, type Lang } from "../lib/i18n";
import { useLang, useT } from "./lang";
import { SavedBuilds } from "./saved-builds";

type RenderState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "done"; imageUrl: string; key: string }
  /** La IA no respondió: se muestra el reloj armado con sus piezas. */
  | { status: "fallback"; imageUrl: string; key: string }
  | { status: "error"; message: string };

const nameOf = (build: Build) =>
  build.cls === "gmt"
    ? GMT_VERSIONS.find((v) => v.id === gmtVersionOf(build))!.label
    : CLASSES.find((c) => c.id === build.cls)!.name;

const linesOf = (build: Build, lang: Lang) => [
  ...STEPS[build.cls].map((s) => `${tr(lang, s.label)}: ${tr(lang, optionOf(build.cls, s.id, build.parts[s.id]!).name)}`),
  `${tr(lang, "Movimiento")}: ${tr(lang, movementInfoOf(build).spec)}`,
];

const shareUrlOf = (build: Build, lang: Lang) => {
  // Dirección fija: el enlace ya se pinta desde el servidor, donde no existe window.
  const url = new URL(pathIn(lang, ""), SITE_URL);
  url.searchParams.set("arma", encodeBuild(build));
  url.hash = "arma";
  return url.toString();
};

const sendLinkOf = (build: Build, lang: Lang) =>
  whatsappLink(
    [
      tr(lang, "Hola Decants Leo. Quiero armar este Mod ({name}):", { name: tr(lang, nameOf(build)) }),
      ...linesOf(build, lang),
      tr(lang, "¿Me confirman disponibilidad y precio?"),
      shareUrlOf(build, lang),
    ].join("\n"),
  );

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
  const t = useT();
  const lang = useLang();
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
  const className = nameOf(build);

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

  const movement = movementInfoOf(build);
  const summaryLines = linesOf(build, lang);
  const sendLink = () => sendLinkOf(build, lang);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(shareUrlOf(build, lang));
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

  // Relojes guardados: en este navegador, con respaldo en cookie (ver lib/saved-builds).
  const [saved, setSaved] = useState<string[]>([]);
  const [savedLoaded, setSavedLoaded] = useState(false);
  const [undo, setUndo] = useState<string[] | null>(null);
  useEffect(() => {
    let alive = true;
    const local = readLocal();
    Promise.resolve(local ?? readBackup()).then((codes) => {
      if (!alive) return;
      setSavedLoaded(true);
      // si ya guardó algo mientras llegaba el respaldo, se conservan los dos
      setSaved((now) => {
        const next = cleanSaved([...now, ...codes]);
        if (local === null && next.length) {
          writeLocal(next);
          if (now.length) writeBackup(next);
        }
        return next;
      });
    });
    const onStorage = (event: StorageEvent) => {
      if (event.key === SAVED_KEY) setSaved(readLocal() ?? []);
    };
    window.addEventListener("storage", onStorage);
    return () => {
      alive = false;
      window.removeEventListener("storage", onStorage);
    };
  }, []);
  const persist = (codes: string[]) => {
    setSaved(codes);
    writeLocal(codes);
    writeBackup(codes);
  };
  const code = encodeBuild(build);
  const isSaved = saved.includes(code);
  const isFull = !isSaved && saved.length >= SAVED_MAX;
  const saveBuild = () => {
    if (isSaved || isFull) return;
    setUndo(null);
    persist([code, ...saved]);
  };
  const removeSaved = (target: string) => {
    setUndo(saved);
    persist(saved.filter((c) => c !== target));
  };
  const scrollToEl = (selector: string) => {
    const el = document.querySelector(selector);
    if (!el) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 92, behavior: reduce ? "auto" : "smooth" });
  };
  const openSaved = (target: Build) => {
    setBuild(target);
    setActive(STEPS[target.cls].length);
    setLastChanged(null);
    setRender({ status: "idle" });
    setTimeout(() => scrollToEl(".builder-body"), 60);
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
        <h2 id="arma-title">{t("Arma tu Mod")}</h2>
        <div className="text-lines">
          <p>{t("Elige cada pieza y mira cómo queda.")}</p>
          <p>{t("Leo lo arma a mano y te confirma componentes y precio antes de empezar.")}</p>
          {lang === "es" && (
            <p className="price-line">
              <b>{t(PRICE_AROUND)}</b>
              <span>{t(PRICE_NOTE)}</span>
            </p>
          )}
          {lang === "es" && <p>{t(DEPOSIT_NOTE)}</p>}
        </div>
        <p className="builder-proto">{t(noteOf(build.cls))}</p>
      </div>

      <div className="builder-class" role="radiogroup" aria-label={t("Clase de reloj")}>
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

      {saved.length > 0 && (
        <button className="saved-jump" onClick={() => scrollToEl("#guardados")}>
          {t("Mis relojes")} ({saved.length})
        </button>
      )}

      {version && (
        <div className="builder-version" role="radiogroup" aria-label={t("Versión")}>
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
              <span>{t(v.detail)}</span>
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
            <div ref={watchRef} className="builder-watch" role="img" aria-label={t("Reloj armado: {parts}", { parts: summaryLines.join(", ") })}>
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
            {t(className)} · {t(movement.family)}
            <span>{t(noteOf(build.cls))}</span>
          </p>
        </div>

        <div className="builder-panel">
          <ol className="builder-steps" aria-label={t("Pasos")}>
            {steps.map((s, i) => (
              <li key={s.id}>
                <button
                  className={i === active ? "is-active" : i < active ? "is-done" : ""}
                  onClick={() => setActive(i)}
                  aria-current={i === active ? "step" : undefined}
                >
                  <span>{i + 1}</span>
                  {t(s.label)}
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
                {t("Resumen")}
              </button>
            </li>
          </ol>

          {active < SUMMARY ? (
            <div className="builder-options" key={step.id}>
              <h3>{t(step.question)}</h3>
              {(step.id === "case" || step.id === "dial") && comboNoteOf(build) && (
                <p className="builder-combo-note">{t(comboNoteOf(build)!)}</p>
              )}
              <div className="option-grid" role="radiogroup" aria-label={t(step.label)}>
                {optionsFor(build, step).map((option, i, all) => {
                  const selected = build.parts[step.id] === option.id;
                  return (
                    <Fragment key={option.id}>
                    {option.group && option.group !== all[i - 1]?.group && <p className="option-group">{option.group}</p>}
                    <button
                      role="radio"
                      aria-checked={selected}
                      className={`option ${selected ? "is-selected" : ""}`}
                      title={t(option.detail)}
                      onClick={() => choose(step.id, option.id)}
                    >
                      <span className={`option-thumb option-thumb--${step.id}`}>
                        {step.id === "case" && (
                          <img src={thumbOf(build.cls, "dial", withPart({ cls: build.cls, parts: DEFAULT_PARTS[build.cls] }, "case", option.id).parts.dial!)} alt="" loading="lazy" decoding="async" />
                        )}
                        <img src={thumbOf(build.cls, step.id, option.id)} alt="" loading="lazy" decoding="async" />
                      </span>
                      <span className="option-text">
                        <b>{t(option.name)}</b>
                      </span>
                      {selected && <Check size={16} className="option-check" />}
                    </button>
                    </Fragment>
                  );
                })}
              </div>
              <div className="builder-nav builder-nav--bar">
                <button className="btn btn--line" onClick={() => setActive(Math.max(0, active - 1))} disabled={active === 0}>
                  {t("Anterior")}
                </button>
                <button className="btn btn--solid" onClick={() => {
                    countStart();
                    setActive(active + 1);
                  }}>
                  {t(active === SUMMARY - 1 ? "Resumen" : "Siguiente")}
                </button>
                <a className="btn btn--line builder-send" href={sendLink()} target="_blank" rel="noreferrer">
                  <WhatsApp /> {t("Enviar a Leo")}
                </a>
              </div>
            </div>
          ) : (
            <div className="builder-options builder-summary" key="summary">
              <h3>{t("Tu reloj")}</h3>
              <dl className="spec-table">
                <div>
                  <dt>{t("Clase")}</dt>
                  <dd>
                    <button onClick={() => setActive(0)}>{t(className)}</button>
                  </dd>
                </div>
                {steps.map((s) => (
                  <div key={s.id}>
                    <dt>{t(s.label)}</dt>
                    <dd>
                      <button onClick={() => setActive(steps.indexOf(s))}>{t(optionOf(build.cls, s.id, build.parts[s.id]!).name)}</button>
                    </dd>
                  </div>
                ))}
                <div>
                  <dt>{t("Movimiento")}</dt>
                  <dd>{t(movement.spec)}</dd>
                </div>
                {lang === "es" && (
                  <div>
                    <dt>{t("Precio")}</dt>
                    <dd>{t("Se confirma con Leo")}</dd>
                  </div>
                )}
              </dl>

              <div className="builder-render" ref={renderRef}>
                {renderIsCurrent && (render.status === "done" || render.status === "fallback") ? (
                  <figure>
                    <img
                      src={render.imageUrl}
                      alt={t(render.status === "done" ? "Vista realista de tu reloj" : "Tu reloj armado")}
                    />
                    <figcaption>
                      {t(render.status === "done"
                        ? "Vista realista generada con IA a partir de tus piezas. Leo confirma el resultado final."
                        : "Así queda tu reloj con las piezas que elegiste. La foto realista no está disponible por ahora; envíaselo a Leo y te confirma el resultado final.")}
                    </figcaption>
                  </figure>
                ) : (
                  <button className="btn btn--line" onClick={requestRender} disabled={render.status === "loading"}>
                    {t(render.status === "loading" ? "Generando tu reloj…" : "Ver mi reloj realista")}
                  </button>
                )}
                {render.status === "error" && <p className="builder-render-error">{t(render.message)}</p>}
              </div>

              <div className="builder-nav">
                <a className="btn btn--solid builder-send-inline" href={sendLink()} target="_blank" rel="noreferrer">
                  <WhatsApp /> {t("Enviar a Leo")}
                </a>
                <button className="btn btn--line" onClick={saveBuild} disabled={isFull} aria-live="polite">
                  {isSaved ? (
                    <>
                      <Check size={16} /> {t("Guardado")}
                    </>
                  ) : (
                    t("Guardar reloj")
                  )}
                </button>
                <button className="btn btn--line" onClick={copy}>
                  {t(copied ? "Enlace copiado" : "Copiar enlace")} {!copied && <ArrowUpRight />}
                </button>
              </div>
              {isFull && <p className="saved-full">{t("Ya tienes {n} relojes guardados. Quita uno para guardar este.", { n: SAVED_MAX })}</p>}
              <button
                className="builder-reset"
                onClick={() => {
                  setBuild(defaultBuild(build.cls));
                  setActive(0);
                  setLastChanged(null);
                  setRender({ status: "idle" });
                }}
              >
                {t(isSaved ? "Armar otro reloj" : "Empezar de nuevo")}
              </button>
            </div>
          )}
        </div>
      </div>
      <SavedBuilds
        codes={saved}
        current={code}
        removed={undo !== null}
        loaded={savedLoaded}
        nameOf={(target) => t(nameOf(target))}
        sendLinkOf={(target) => sendLinkOf(target, lang)}
        onOpen={openSaved}
        onRemove={removeSaved}
        onUndo={() => {
          if (undo) persist(undo);
          setUndo(null);
        }}
      />
      {active === SUMMARY && (
        <div className={`builder-sendbar${inView ? " is-visible" : ""}`}>
          <a className="btn btn--solid" href={sendLink()} target="_blank" rel="noreferrer">
            <WhatsApp /> {t("Enviar a Leo")}
          </a>
        </div>
      )}
    </section>
  );
}
