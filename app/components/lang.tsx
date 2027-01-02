"use client";

import { createContext, useContext, useEffect, useState } from "react";
import { pathIn, tr, type Lang } from "../lib/i18n";
import { Close } from "./icons";

const LangContext = createContext<{ lang: Lang; path: string }>({ lang: "es", path: "" });
const PREF = "dl-idioma";

const remember = (lang: Lang) => {
  try {
    localStorage.setItem(PREF, lang);
  } catch {}
};

export function LangProvider({ lang, path, children }: { lang: Lang; path: string; children: React.ReactNode }) {
  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);
  return (
    <LangContext.Provider value={{ lang, path }}>
      <div lang={lang} className="lang-root">
        {children}
      </div>
      {lang === "es" && <EnglishHint path={path} />}
    </LangContext.Provider>
  );
}

export const useLang = () => useContext(LangContext).lang;

export function useT() {
  const { lang } = useContext(LangContext);
  return (text: string, vars?: Record<string, string | number>) => tr(lang, text, vars);
}

/** Cambia de idioma en la misma página y conserva el reloj compartido (?arma=…). */
const go = (lang: Lang, path: string) => {
  remember(lang);
  window.location.assign(`${pathIn(lang, path)}${window.location.search}${window.location.hash}`);
};

export function LangSwitch() {
  const { lang, path } = useContext(LangContext);
  const other: Lang = lang === "en" ? "es" : "en";
  return (
    <a
      className="tool lang-switch"
      href={pathIn(other, path)}
      hrefLang={other}
      lang={other}
      aria-label={other === "en" ? "View in English" : "Ver en español"}
      onClick={(event) => {
        if (event.metaKey || event.ctrlKey || event.shiftKey) return;
        event.preventDefault();
        go(other, path);
      }}
    >
      {other.toUpperCase()}
    </a>
  );
}

/** A quien trae el navegador en inglés se le ofrece la versión en inglés, sin cambiarlo a la fuerza. */
function EnglishHint({ path }: { path: string }) {
  const [show, setShow] = useState(false);
  useEffect(() => {
    const frame = requestAnimationFrame(() => {
      try {
        setShow(/^en\b/i.test(navigator.language) && !localStorage.getItem(PREF));
      } catch {}
    });
    return () => cancelAnimationFrame(frame);
  }, []);
  if (!show) return null;
  return (
    <div className="lang-hint" lang="en" role="region" aria-label="Language">
      <button onClick={() => go("en", path)}>View this site in English</button>
      <button
        className="lang-hint-close"
        aria-label="Keep Spanish"
        onClick={() => {
          remember("es");
          setShow(false);
        }}
      >
        <Close size={16} />
      </button>
    </div>
  );
}
