"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

import { LOCALES, useLocale, type LocaleCode } from "@/lib/i18n";
import { HUB_URL, OPERATOR, SIBLING_PLATFORMS } from "@/lib/platforms";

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
      <div className="wrap flex items-center gap-4 py-3">
        {/* The operator's name links to the hub, matching dana-edu.pp.ua's own header,
            so the two properties read as one place rather than two websites. */}
        <a
          href={HUB_URL}
          className="text-[1.05rem] font-bold tracking-tight text-ink hover:no-underline"
        >
          {OPERATOR.shortName}
        </a>

        <nav aria-label="Platforms" className="hidden sm:block">
          <ul className="flex gap-0.5 rounded-lg border border-surface-border bg-surface p-[3px] text-sm">
            {SIBLING_PLATFORMS.map((platform) => {
              const current = platform.key === "intel";
              return (
                <li key={platform.key}>
                  <a
                    href={platform.href}
                    aria-current={current ? "page" : undefined}
                    className={`block whitespace-nowrap rounded-md px-3 py-1 transition-colors ${
                      current
                        ? "bg-surface-sunken text-ink shadow-[inset_0_0_0_1px_var(--line)]"
                        : "text-ink-muted hover:text-ink"
                    }`}
                  >
                    {platform.shortName}
                  </a>
                </li>
              );
            })}
          </ul>
        </nav>

        <nav aria-label="Primary" className="ms-auto hidden xl:block">
          <ul className="flex flex-wrap items-center gap-1">
            {NAV_ITEMS.map((item) => {
              const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    aria-current={active ? "page" : undefined}
                    className={`rounded px-2.5 py-1.5 text-sm transition-colors ${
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

        <div className="ms-auto flex items-center gap-2 xl:ms-0">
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
            className="btn px-2 py-1 xl:hidden"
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
        <nav
          id="mobile-nav"
          aria-label="Primary (mobile)"
          className="border-t border-surface-border xl:hidden"
        >
          <ul className="wrap grid grid-cols-2 gap-1 py-2">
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
            <li className="col-span-2 mt-1 border-t border-surface-border pt-2">
              <a
                href={SIBLING_PLATFORMS[0].href}
                className="block rounded px-3 py-2 text-sm text-ink-muted hover:bg-surface-border hover:text-ink"
              >
                {SIBLING_PLATFORMS[0].name} ↗
              </a>
            </li>
          </ul>
        </nav>
      )}

      {/* Shown on every page, not buried in an about section. */}
      <p className="border-t border-surface-border bg-surface py-1.5 text-center text-xs text-ink-muted">
        {t("notice.reportedNotConfirmed")}{" "}
        <Link href="/methodology" className="underline hover:text-ink">
          {t("nav.methodology")}
        </Link>
      </p>
    </header>
  );
}
