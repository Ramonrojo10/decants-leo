"use client";

/* eslint-disable @next/next/no-img-element */

import { decodeBuild, layersOf, optionOf, type Build } from "../data/builder";
import { WhatsApp } from "./icons";
import { useT } from "./lang";

export function SavedBuilds({
  codes,
  current,
  removed,
  loaded,
  nameOf,
  sendLinkOf,
  onOpen,
  onRemove,
  onUndo,
}: {
  codes: string[];
  current: string;
  removed: boolean;
  loaded: boolean;
  nameOf: (build: Build) => string;
  sendLinkOf: (build: Build) => string;
  onOpen: (build: Build) => void;
  onRemove: (code: string) => void;
  onUndo: () => void;
}) {
  const t = useT();
  return (
    <section className="saved" id="guardados" aria-labelledby="saved-title">
      <h3 id="saved-title">
        {t("Mis relojes")} {codes.length > 0 && <span>{codes.length}</span>}
      </h3>
      <p>
        {t(
          codes.length || !loaded
            ? "Se quedan en este navegador para cuando regreses."
            : "Todavía no guardas ninguno. Arma tu reloj y, en el Resumen, toca «Guardar reloj».",
        )}
      </p>
      {removed && (
        <p className="saved-undo" role="status">
          {t("Reloj quitado.")} <button onClick={onUndo}>{t("Deshacer")}</button>
        </p>
      )}
      {codes.length > 0 && <ul>
        {codes.map((code) => {
          const build = decodeBuild(code);
          if (!build) return null;
          const name = nameOf(build).replace(/^Clase | build$/, "");
          const dial = t(optionOf(build.cls, "dial", build.parts.dial!).name);
          const box = t(optionOf(build.cls, "case", build.parts.case!).name);
          return (
            <li key={code} className={code === current ? "is-current" : ""}>
              <button className="saved-open" onClick={() => onOpen(build)} aria-label={t("Abrir {name}", { name: `${name}, ${dial}, ${box}` })}>
                <span className="saved-watch">
                  {layersOf(build).map(({ src }, i) => (
                    <img key={i} src={src} alt="" loading="lazy" decoding="async" />
                  ))}
                </span>
                <b>{name}</b>
                <span className="saved-parts">
                  {dial}
                  <br />
                  {box}
                </span>
              </button>
              <div className="saved-actions">
                <a href={sendLinkOf(build)} target="_blank" rel="noreferrer" aria-label={`${t("Enviar a Leo")}: ${name}, ${dial}`}>
                  <WhatsApp /> {t("Enviar")}
                </a>
                <button onClick={() => onRemove(code)} aria-label={t("Quitar {name}", { name: `${name}, ${dial}` })}>
                  {t("Quitar")}
                </button>
              </div>
            </li>
          );
        })}
      </ul>}
    </section>
  );
}
