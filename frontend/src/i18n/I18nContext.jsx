import React, { createContext, useContext, useEffect, useState } from "react";
import { translations } from "./translations";

const I18nContext = createContext({
  lang: "en",
  setLang: () => {},
  t: translations.en,
});

const DEVANAGARI_LINK_ID = "sparkers-noto-devanagari";

function ensureDevanagariFont() {
  if (document.getElementById(DEVANAGARI_LINK_ID)) return;
  const link = document.createElement("link");
  link.id = DEVANAGARI_LINK_ID;
  link.rel = "stylesheet";
  link.href =
    "https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;500;600&display=swap";
  document.head.appendChild(link);
}

export function I18nProvider({ children }) {
  const [lang, setLangState] = useState(() => {
    const saved = localStorage.getItem("sparkers_lang");
    return saved === "hi" ? "hi" : "en";
  });

  useEffect(() => {
    document.documentElement.setAttribute("lang", lang);
    localStorage.setItem("sparkers_lang", lang);
    if (lang === "hi") {
      ensureDevanagariFont();
    }
  }, [lang]);

  const value = {
    lang,
    setLang: (next) => setLangState(next === "hi" ? "hi" : "en"),
    t: translations[lang] || translations.en,
  };

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n() {
  return useContext(I18nContext);
}
