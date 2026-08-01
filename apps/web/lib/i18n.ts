"use client";

import { useSyncExternalStore } from "react";

import ar from "../locales/ar.json";
import ckb from "../locales/ckb.json";
import en from "../locales/en.json";
import fa from "../locales/fa.json";

/**
 * Translation scaffolding.
 *
 * English is complete and is the fallback for every key. Arabic, Kurdish
 * Sorani and Persian ship with the navigation structure translated and the
 * rest intentionally missing: a missing key falls back to English and is
 * reported by `translationCoverage`, so partial coverage is visible rather
 * than silently papered over.
 */

export const LOCALES = {
  en: { name: "English", nativeName: "English", dir: "ltr" as const, messages: en },
  ar: { name: "Arabic", nativeName: "العربية", dir: "rtl" as const, messages: ar },
  ckb: { name: "Kurdish (Sorani)", nativeName: "کوردیی ناوەندی", dir: "rtl" as const, messages: ckb },
  fa: { name: "Persian", nativeName: "فارسی", dir: "rtl" as const, messages: fa },
};

export type LocaleCode = keyof typeof LOCALES;

const STORAGE_KEY = "gcig.locale";

let currentLocale: LocaleCode = "en";
const listeners = new Set<() => void>();

function notify() {
  listeners.forEach((listener) => listener());
}

export function setLocale(locale: LocaleCode) {
  currentLocale = locale;
  if (typeof window !== "undefined") {
    window.localStorage.setItem(STORAGE_KEY, locale);
    document.documentElement.lang = locale;
    document.documentElement.dir = LOCALES[locale].dir;
  }
  notify();
}

export function initLocale() {
  if (typeof window === "undefined") return;
  const stored = window.localStorage.getItem(STORAGE_KEY) as LocaleCode | null;
  if (stored && stored in LOCALES) setLocale(stored);
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function getSnapshot(): LocaleCode {
  return currentLocale;
}

/** Server render always uses English so markup matches the initial HTML. */
function getServerSnapshot(): LocaleCode {
  return "en";
}

export function useLocale() {
  const locale = useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);

  const t = (key: string): string => {
    const messages = LOCALES[locale].messages as Record<string, string>;
    const fallback = LOCALES.en.messages as Record<string, string>;
    return messages[key] ?? fallback[key] ?? key;
  };

  return { locale, dir: LOCALES[locale].dir, t, setLocale };
}

/** Fraction of English keys present in each locale, shown on the about page. */
export function translationCoverage(): Record<LocaleCode, number> {
  const englishKeys = Object.keys(LOCALES.en.messages);
  const coverage = {} as Record<LocaleCode, number>;
  for (const code of Object.keys(LOCALES) as LocaleCode[]) {
    const messages = LOCALES[code].messages as Record<string, string>;
    const present = englishKeys.filter((key) => key in messages).length;
    coverage[code] = englishKeys.length ? present / englishKeys.length : 0;
  }
  return coverage;
}
