"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

import { LOCALES, useLocale, type LocaleCode } from "@/lib/i18n";

const NAV_ITEMS = [
  { href: "/globe", key: "nav.globe" },
  { href: "/events", key: "nav.events" },
  { href: "/timeline", key: "nav.timeline" },
  { href: "/weapons", key: "nav.weapons" },
  { href: "/sources", key: "nav.sources" },
  { href: "/corrections", key: "nav.corrections" },
  { href: "/methodology", key: "nav.methodology" },
  { href: "/status", key: "nav.status" },
];

export function SiteHeader() {
  const pathname = usePathname();
  const { t, locale, setLocale } = useLocale();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <header className="border-b border-surface-border bg-surface-raised">
      <div className="mx-auto flex max-w-[1800px] items-center gap-4 px-4 py-3">
        <Link href="/" className="flex items-center gap-2 font-semibold">
          <span aria-hidden="true" className="text-lg">
            ◍
          </span>
          <span className="hidden sm:inline">{t("app.title")}</span>
          <span className="sm:hidden">GCIG</span>
        </Link>

        <nav aria-label="Primary" className="hidden flex-1 lg:block">
          <ul className="flex flex-wrap items-center gap-1">
            {NAV_ITEMS.map((item) => {
              const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    aria-current={active ? "page" : undefined}
                    className={`rounded px-3 py-1.5 text-sm transition-colors ${
                      active
                        ? "bg-surface-border text-ink"
                        : "text-ink-muted hover:bg-surface-border hover:text-ink"
                    }`}
                  >
                    {t(item.key)}
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>

        <div className="ms-auto flex items-center gap-2 lg:ms-0">
          <label className="sr-only" htmlFor="locale-select">
            {t("common.language")}
          </label>
          <select
            id="locale-select"
            value={locale}
            onChange={(event) => setLocale(event.target.value as LocaleCode)}
            className="field w-auto py-1 text-xs"
          >
            {(Object.keys(LOCALES) as LocaleCode[]).map((code) => (
              <option key={code} value={code}>
                {LOCALES[code].nativeName}
              </option>
            ))}
          </select>

          <button
            type="button"
            className="btn px-2 py-1 lg:hidden"
            aria-expanded={mobileOpen}
            aria-controls="mobile-nav"
            onClick={() => setMobileOpen((open) => !open)}
          >
            <span className="sr-only">Toggle navigation</span>
            <span aria-hidden="true">☰</span>
          </button>
        </div>
      </div>

      {mobileOpen && (
        <nav id="mobile-nav" aria-label="Primary (mobile)" className="border-t border-surface-border lg:hidden">
          <ul className="grid grid-cols-2 gap-1 p-2">
            {NAV_ITEMS.concat([{ href: "/about", key: "nav.about" }]).map((item) => (
              <li key={item.href}>
                <Link
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className="block rounded px-3 py-2 text-sm text-ink-muted hover:bg-surface-border hover:text-ink"
                >
                  {t(item.key)}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      )}

      {/* Shown on every page, not buried in an about section. */}
      <p className="border-t border-surface-border bg-surface px-4 py-1.5 text-center text-xs text-ink-muted">
        {t("notice.reportedNotConfirmed")}{" "}
        <Link href="/methodology" className="underline hover:text-ink">
          {t("nav.methodology")}
        </Link>
      </p>
    </header>
  );
}
