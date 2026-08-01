import type { EventStatus } from "./types";

/**
 * Presentation helpers.
 *
 * The rules encoded here are editorial, not cosmetic: a status must always
 * carry its label, an accuracy radius must always be stated in human units,
 * and a synthetic fixture must always be marked as such.
 */

export const STATUS_LABELS: Record<EventStatus, string> = {
  DRAFT: "Draft",
  UNCONFIRMED: "Reported, unconfirmed",
  DEVELOPING: "Developing",
  PROBABLE: "Probable",
  CONFIRMED: "Corroborated",
  DISPUTED: "Disputed",
  RETRACTED: "Retracted",
  ARCHIVED: "Archived",
};

export const STATUS_DESCRIPTIONS: Record<EventStatus, string> = {
  DRAFT: "Not yet reviewed or published.",
  UNCONFIRMED: "Reported by at least one source. Not independently corroborated.",
  DEVELOPING: "Reporting is still arriving and details are expected to change.",
  PROBABLE: "Multiple indications point the same way, short of corroboration.",
  CONFIRMED: "Corroborated by independent sources and reviewed by an analyst.",
  DISPUTED: "Sources contradict each other, or a party has denied the claim.",
  RETRACTED: "Withdrawn. Kept visible so the public record of the error remains.",
  ARCHIVED: "Closed with no further updates expected.",
};

/** Tailwind classes per status. Always rendered next to the text label. */
export const STATUS_CLASSES: Record<EventStatus, string> = {
  DRAFT: "bg-slate-700/40 text-slate-300 border-slate-600",
  UNCONFIRMED: "bg-slate-600/30 text-slate-200 border-slate-500",
  DEVELOPING: "bg-amber-500/20 text-amber-200 border-amber-500/60",
  PROBABLE: "bg-sky-500/20 text-sky-200 border-sky-500/60",
  CONFIRMED: "bg-emerald-500/20 text-emerald-200 border-emerald-500/60",
  DISPUTED: "bg-orange-500/20 text-orange-200 border-orange-500/60",
  RETRACTED: "bg-red-500/20 text-red-200 border-red-500/60",
  ARCHIVED: "bg-slate-800/60 text-slate-400 border-slate-700",
};

export const DOMAIN_SYMBOLS: Record<string, string> = {
  airstrike: "▲",
  shelling: "✶",
  drone_activity: "◈",
  ground_engagement: "■",
  naval_incident: "⬟",
  air_defense: "◉",
  cyber_incident: "⬢",
  humanitarian: "✚",
  diplomatic: "◇",
  civil_unrest: "◐",
  unclassified: "○",
};

export function domainSymbol(domain: string): string {
  return DOMAIN_SYMBOLS[domain] ?? DOMAIN_SYMBOLS.unclassified;
}

export function domainLabel(domain: string): string {
  return domain
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

/** Human-readable accuracy radius. "Exact" is never implied by a small number. */
export function formatAccuracy(radiusMetres: number): string {
  if (!radiusMetres) return "Accuracy not recorded";
  if (radiusMetres < 1000) return `±${radiusMetres} m`;
  return `±${Math.round(radiusMetres / 1000)} km`;
}

export const GEOLOCATION_METHOD_LABELS: Record<string, string> = {
  explicit_coordinates: "Coordinates stated in the source",
  gazetteer_city: "Matched to a named place",
  named_place: "Named place found in the text",
  analyst_placed: "Placed by an analyst",
  country_centroid: "Country centre only - not a specific location",
  none: "No location established",
};

export function geolocationLabel(method: string | null): string {
  if (!method) return GEOLOCATION_METHOD_LABELS.none;
  return GEOLOCATION_METHOD_LABELS[method] ?? method;
}

export function formatUtc(iso: string | null | undefined): string {
  if (!iso) return "Unknown";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "Unknown";
  return `${date.toISOString().replace("T", " ").slice(0, 16)} UTC`;
}

export function formatLocal(iso: string | null | undefined): string {
  if (!iso) return "Unknown";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "Unknown";
  return date.toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export function relativeTime(iso: string | null | undefined): string {
  if (!iso) return "unknown time";
  const date = new Date(iso).getTime();
  if (Number.isNaN(date)) return "unknown time";

  const seconds = Math.round((Date.now() - date) / 1000);
  if (seconds < 60) return "just now";
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} h ago`;
  const days = Math.round(hours / 24);
  return `${days} d ago`;
}

/** Confidence band wording. Deliberately avoids implying certainty. */
export function confidenceBand(score: number): string {
  if (score >= 80) return "Strong corroboration";
  if (score >= 60) return "Moderate corroboration";
  if (score >= 40) return "Limited corroboration";
  if (score >= 20) return "Weak corroboration";
  return "Minimal corroboration";
}

export function confidenceBarClass(score: number): string {
  if (score >= 80) return "bg-emerald-500";
  if (score >= 60) return "bg-sky-500";
  if (score >= 40) return "bg-amber-500";
  return "bg-slate-500";
}
