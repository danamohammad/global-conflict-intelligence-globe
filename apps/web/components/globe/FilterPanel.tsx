"use client";

import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";
import { domainLabel } from "@/lib/format";
import { useLocale } from "@/lib/i18n";
import { TIME_PRESETS, useGlobeStore, type TimePreset } from "@/lib/store";

const DOMAINS = [
  "airstrike",
  "shelling",
  "drone_activity",
  "ground_engagement",
  "naval_incident",
  "air_defense",
  "cyber_incident",
  "humanitarian",
  "diplomatic",
  "civil_unrest",
  "unclassified",
];

const STATUSES = [
  "UNCONFIRMED",
  "DEVELOPING",
  "PROBABLE",
  "CONFIRMED",
  "DISPUTED",
  "RETRACTED",
];

export function FilterPanel() {
  const { t } = useLocale();
  const store = useGlobeStore();

  const { data: countries } = useQuery({
    queryKey: ["countries"],
    queryFn: api.listCountries,
    staleTime: 60 * 60_000,
  });

  return (
    <div className="space-y-4 p-4">
      <div>
        <label className="field-label" htmlFor="filter-search">
          {t("filters.search")}
        </label>
        <input
          id="filter-search"
          type="search"
          className="field"
          placeholder="Title or summary text"
          value={store.search}
          onChange={(event) => store.setFilter("search", event.target.value)}
        />
      </div>

      <fieldset>
        <legend className="field-label">{t("filters.timeRange")}</legend>
        <div className="grid grid-cols-2 gap-1">
          {TIME_PRESETS.map((preset) => (
            <button
              key={preset.id}
              type="button"
              aria-pressed={store.timePreset === preset.id}
              onClick={() => store.setTimePreset(preset.id as TimePreset)}
              className={`rounded border px-2 py-1.5 text-xs transition-colors ${
                store.timePreset === preset.id
                  ? "border-sky-500 bg-sky-500/20 text-ink"
                  : "border-surface-border text-ink-muted hover:text-ink"
              }`}
            >
              {preset.label}
            </button>
          ))}
        </div>

        <div className="mt-2 grid grid-cols-2 gap-2">
          <div>
            <label className="field-label" htmlFor="filter-start">
              From (UTC)
            </label>
            <input
              id="filter-start"
              type="datetime-local"
              className="field"
              value={store.customStart?.slice(0, 16) ?? ""}
              onChange={(event) =>
                store.setCustomRange(
                  event.target.value ? new Date(event.target.value).toISOString() : null,
                  store.customEnd
                )
              }
            />
          </div>
          <div>
            <label className="field-label" htmlFor="filter-end">
              To (UTC)
            </label>
            <input
              id="filter-end"
              type="datetime-local"
              className="field"
              value={store.customEnd?.slice(0, 16) ?? ""}
              onChange={(event) =>
                store.setCustomRange(
                  store.customStart,
                  event.target.value ? new Date(event.target.value).toISOString() : null
                )
              }
            />
          </div>
        </div>
      </fieldset>

      <div>
        <label className="field-label" htmlFor="filter-domain">
          {t("filters.domain")}
        </label>
        <select
          id="filter-domain"
          className="field"
          value={store.domain ?? ""}
          onChange={(event) => store.setFilter("domain", event.target.value || null)}
        >
          <option value="">{t("filters.all")}</option>
          {DOMAINS.map((domain) => (
            <option key={domain} value={domain}>
              {domainLabel(domain)}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label className="field-label" htmlFor="filter-status">
          {t("filters.status")}
        </label>
        <select
          id="filter-status"
          className="field"
          value={store.status ?? ""}
          onChange={(event) => store.setFilter("status", event.target.value || null)}
        >
          <option value="">{t("filters.all")}</option>
          {STATUSES.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label className="field-label" htmlFor="filter-country">
          {t("filters.country")}
        </label>
        <select
          id="filter-country"
          className="field"
          value={store.country ?? ""}
          onChange={(event) => store.setFilter("country", event.target.value || null)}
        >
          <option value="">{t("filters.all")}</option>
          {(countries ?? []).map((country) => (
            <option key={country.iso2} value={country.iso2}>
              {country.name}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label className="field-label" htmlFor="filter-confidence">
          {t("filters.minConfidence")}: {store.minConfidence}
        </label>
        <input
          id="filter-confidence"
          type="range"
          min={0}
          max={100}
          step={5}
          value={store.minConfidence}
          onChange={(event) => store.setMinConfidence(Number(event.target.value))}
          className="w-full"
        />
      </div>

      <label className="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          checked={store.includeSynthetic}
          onChange={(event) => store.setIncludeSynthetic(event.target.checked)}
        />
        <span>{t("filters.includeSynthetic")}</span>
      </label>

      <button type="button" className="btn w-full" onClick={store.resetFilters}>
        {t("filters.reset")}
      </button>
    </div>
  );
}
