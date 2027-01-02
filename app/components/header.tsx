"use client";

import { useEffect, useRef, useState } from "react";
import { Bag, Close, Menu } from "./icons";
import { readLocal, SAVED_EVENT, SAVED_KEY } from "../lib/saved-builds";
import { LangSwitch, useLang, useT } from "./lang";
import { useStore } from "./store";

const links = [
  { href: "#stock", label: "Stock" },
  { href: "#hechos", label: "Hechos" },
  { href: "#arma", label: "Arma el tuyo" },
  { href: "#guardados", label: "Mis relojes" },
  { href: "#contacto", label: "Contacto" },
];

/** El armador está en todas las páginas con menú: estos enlaces no salen de la página. */
const LOCAL = new Set(["#arma", "#guardados"]);

export function Wordmark({ className = "" }: { className?: string }) {
  return (
    <span className={`wordmark ${className}`}>
      <span>DECANTS</span>
      <b>LEO</b>
    </span>
  );
}

export function Header({ home = "" }: { home?: string }) {
  const t = useT();
  const lang = useLang();
  const { inquiry, openDrawer } = useStore();
  const [menuOpen, setMenuOpen] = useState(false);
  const [musicOn, setMusicOn] = useState(false);
  const [solid, setSolid] = useState(false);
  const [savedCount, setSavedCount] = useState(0);
  const audioRef = useRef<HTMLAudioElement>(null);

  // Cuántos relojes tiene guardados, al día aunque guarde o quite en esta página u otra pestaña.
  useEffect(() => {
    const fromStorage = () => setSavedCount(readLocal()?.length ?? 0);
    const onChange = (event: Event) => setSavedCount((event as CustomEvent<number>).detail);
    const onStorage = (event: StorageEvent) => {
      if (event.key === SAVED_KEY) fromStorage();
    };
    const first = requestAnimationFrame(fromStorage);
    window.addEventListener(SAVED_EVENT, onChange);
    window.addEventListener("storage", onStorage);
    return () => {
      cancelAnimationFrame(first);
      window.removeEventListener(SAVED_EVENT, onChange);
      window.removeEventListener("storage", onStorage);
    };
  }, []);

  useEffect(() => {
    const onScroll = () => setSolid(window.scrollY > 40);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;
    audio.volume = 0.18;
    if (musicOn) audio.play().catch(() => setMusicOn(false));
    else audio.pause();
  }, [musicOn]);

  useEffect(() => {
    const onVisibility = () => {
      const audio = audioRef.current;
      if (!audio) return;
      if (document.hidden) audio.pause();
      else if (musicOn) audio.play().catch(() => undefined);
    };
    document.addEventListener("visibilitychange", onVisibility);
    return () => document.removeEventListener("visibilitychange", onVisibility);
  }, [musicOn]);

  return (
    <header className={`site-header ${solid || menuOpen ? "is-solid" : ""}`}>
      <audio ref={audioRef} src="/audio/deep-techno-ambience.mp3" loop preload="none" />
      <a href={home ? (lang === "en" ? "/en" : "/") : "#inicio"} className="brand-link" aria-label={t("Decants Leo, inicio")}>
        <Wordmark />
      </a>

      <nav className={`nav ${menuOpen ? "is-open" : ""}`} aria-label={t("Principal")}>
        {links.map((link) => (
          <a key={link.href} href={home && !LOCAL.has(link.href) ? `${home}${link.href}` : link.href} onClick={() => setMenuOpen(false)}>
            {t(link.label)}
            {link.href === "#guardados" && savedCount > 0 && <span className="nav-count">{savedCount}</span>}
          </a>
        ))}
      </nav>

      <div className="header-tools">
        <LangSwitch />
        <button
          className={`tool sound ${musicOn ? "is-on" : ""}`}
          onClick={() => setMusicOn((value) => !value)}
          aria-pressed={musicOn}
          aria-label={t(musicOn ? "Pausar música" : "Reproducir música")}
        >
          <span className="sound-bars" aria-hidden="true"><i /><i /><i /><i /></span>
          <span className="sound-label">{t(musicOn ? "Música" : "Sonido")}</span>
        </button>
        <button
          className="tool"
          onClick={openDrawer}
          aria-label={t("Abrir mi selección, {n} piezas", { n: inquiry.length })}
        >
          <Bag />
          {inquiry.length > 0 && <span className="tool-count">{inquiry.length}</span>}
        </button>
        <button
          className="tool menu-toggle"
          onClick={() => setMenuOpen((value) => !value)}
          aria-label={t(menuOpen ? "Cerrar menú" : "Abrir menú")}
          aria-expanded={menuOpen}
        >
          {menuOpen ? <Close /> : <Menu />}
        </button>
      </div>
    </header>
  );
}
