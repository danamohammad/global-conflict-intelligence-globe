"use client";

import { useState } from "react";

import { confidenceBand, confidenceBarClass } from "@/lib/format";

interface Props {
  score: number;
  breakdown?: Record<string, unknown>;
  compact?: boolean;
}

/**
 * Confidence score with its full explanation available inline.
 *
 * The explanation is not optional decoration. A score with no visible reasoning
 * invites readers to treat it as an objective measurement, which it is not.
 */
export function ConfidenceMeter({ score, breakdown, compact = false }: Props) {
  const [expanded, setExpanded] = useState(false);

  const explanation = Array.isArray(breakdown?.explanation)
    ? (breakdown!.explanation as string[])
    : [];
  const penalties = Array.isArray(breakdown?.penalties)
    ? (breakdown!.penalties as { name: string; points: number; description: string }[])
    : [];
  const independence = breakdown?.source_independence as
    | { total_reports?: number; independent_family_count?: number; publisher_hosts?: string[] }
    | undefined;

  return (
    <div className="space-y-2">
      <div className="flex items-center gap-3">
        <div
          className="h-2 flex-1 overflow-hidden rounded-full bg-surface-border"
          role="meter"
          aria-valuenow={score}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label={`Confidence ${score} of 100: ${confidenceBand(score)}`}
        >
          <div
            className={`h-full ${confidenceBarClass(score)}`}
            style={{ width: `${Math.max(score, 2)}%` }}
          />
        </div>
        <span className="whitespace-nowrap font-mono text-sm">{score}/100</span>
      </div>

      <p className="text-xs text-ink-muted">
        {confidenceBand(score)}
        {independence?.independent_family_count !== undefined && (
          <>
            {" · "}
            {independence.independent_family_count} independent source
            {independence.independent_family_count === 1 ? " family" : " families"}
            {independence.total_reports !== undefined &&
              ` from ${independence.total_reports} report${independence.total_reports === 1 ? "" : "s"}`}
          </>
        )}
      </p>

      {!compact && (explanation.length > 0 || penalties.length > 0) && (
        <div>
          <button
            type="button"
            className="text-xs text-sky-400 underline"
            aria-expanded={expanded}
            onClick={() => setExpanded((value) => !value)}
          >
            {expanded ? "Hide" : "Show"} how this score was calculated
          </button>

          {expanded && (
            <div className="mt-2 space-y-3 rounded border border-surface-border bg-surface p-3">
              {explanation.length > 0 && (
                <ul className="space-y-1 text-xs text-ink-muted">
                  {explanation.map((line, index) => (
                    <li key={index}>{line}</li>
                  ))}
                </ul>
              )}

              {penalties.length > 0 && (
                <div>
                  <h4 className="mb-1 text-xs font-semibold uppercase tracking-wide text-ink-muted">
                    Penalties applied
                  </h4>
                  <ul className="space-y-1 text-xs">
                    {penalties.map((penalty) => (
                      <li key={penalty.name} className="text-red-300">
                        −{penalty.points}: {penalty.description}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {independence?.publisher_hosts && independence.publisher_hosts.length > 0 && (
                <p className="text-xs text-ink-muted">
                  Publishers: {independence.publisher_hosts.join(", ")}
                </p>
              )}

              <p className="text-xs text-ink-muted">
                The score ranks reports for human review. It never sets a status on its own, and a
                high score is not a confirmation.
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
