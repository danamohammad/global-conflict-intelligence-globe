"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";

import { api, exportUrl, type QueryParams } from "@/lib/api";
import { domainLabel, domainSymbol, formatAccuracy, formatUtc } from "@/lib/format";

import { ConfidenceMeter } from "./ConfidenceMeter";
import { StatusBadge, SyntheticBadge } from "./StatusBadge";

const VIEWS: { id: string; label: string; params: QueryParams }[] = [
  { id: "latest", label: "Latest", params: { sort: "created_at_desc" } },
  { id: "confidence", label: "Highest confidence", params: { sort: "confidence_desc" } },
  { id: "developing", label: "Developing", params: { status: "DEVELOPING" } },
  { id: "confirmed", label: "Corroborated", params: { status: "CONFIRMED" } },
  { id: "disputed", label: "Disputed", params: { status: "DISPUTED" } },
  { id: "retracted", label: "Retracted", params: { status: "RETRACTED" } },
  { id: "air", label: "Air and missile", params: { domain: "airstrike" } },
  { id: "drone", label: "Drone activity", params: { domain: "drone_activity" } },
  { id: "ground", label: "Ground operations", params: { domain: "ground_engagement" } },
  { id: "maritime", label: "Maritime", params: { domain: "naval_incident" } },
  { id: "humanitarian", label: "Humanitarian impact", params: { domain: "humanitarian" } },
];

const PAGE_SIZE = 25;

export function EventFeed() {
  const [view, setView] = useState(VIEWS[0]);
  const [page, setPage] = useState(1);

  const params = { ...view.params, page, page_size: PAGE_SIZE };
  const query = useQuery({
    queryKey: ["events", params],
    queryFn: () => api.listEvents(params),
  });

  const totalPages = query.data ? Math.max(1, Math.ceil(query.data.total / PAGE_SIZE)) : 1;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <nav aria-label="Event views" className="flex flex-wrap gap-1">
          {VIEWS.map((item) => (
            <button
              key={item.id}
              type="button"
              aria-pressed={view.id === item.id}
              onClick={() => {
                setView(item);
                setPage(1);
              }}
              className={`rounded border px-3 py-1.5 text-xs transition-colors ${
                view.id === item.id
                  ? "border-sky-500 bg-sky-500/20 text-ink"
                  : "border-surface-border text-ink-muted hover:text-ink"
              }`}
            >
              {item.label}
            </button>
          ))}
        </nav>

        <div className="ms-auto flex gap-2 text-xs">
          <a className="underline hover:text-ink" href={exportUrl("json", view.params)}>
            JSON
          </a>
          <a className="underline hover:text-ink" href={exportUrl("csv", view.params)}>
            CSV
          </a>
          <a className="underline hover:text-ink" href={exportUrl("geojson", view.params)}>
            GeoJSON
          </a>
          <a className="underline hover:text-ink" href={exportUrl("kml", view.params)}>
            KML
          </a>
        </div>
      </div>

      {query.isLoading && (
        <p className="text-sm text-ink-muted" role="status">
          Loading events…
        </p>
      )}

      {query.isError && (
        <div className="panel p-4 text-sm">
          <p className="text-red-300">Events could not be loaded.</p>
          <button type="button" className="btn mt-2" onClick={() => query.refetch()}>
            Try again
          </button>
        </div>
      )}

      {query.data && query.data.items.length === 0 && (
        <p className="panel p-4 text-sm text-ink-muted">
          No events match this view yet. Events appear once an analyst has approved them.
        </p>
      )}

      <ul className="space-y-3">
        {(query.data?.items ?? []).map((event) => (
          <li key={event.id} className="panel p-4">
            <div className="mb-2 flex flex-wrap items-start justify-between gap-2">
              <h2 className="text-sm font-medium leading-snug">
                <Link href={`/events/${event.id}`} className="hover:underline">
                  {event.title}
                </Link>
              </h2>
              <div className="flex flex-wrap items-center gap-1.5">
                <StatusBadge status={event.status} />
                {event.is_synthetic && <SyntheticBadge />}
              </div>
            </div>

            <p className="mb-3 line-clamp-2 text-sm text-ink-muted">{event.summary}</p>

            <div className="mb-3 max-w-sm">
              <ConfidenceMeter
                score={event.confidence_score}
                breakdown={event.confidence_breakdown}
                compact
              />
            </div>

            <p className="text-xs text-ink-muted">
              <span aria-hidden="true">{domainSymbol(event.domain)}</span>{" "}
              {domainLabel(event.domain)} · {formatUtc(event.event_time)} ·{" "}
              {event.latitude !== null
                ? `${event.latitude.toFixed(2)}, ${event.longitude?.toFixed(2)} ${formatAccuracy(event.accuracy_radius_m)}`
                : "Location not established"}
            </p>
          </li>
        ))}
      </ul>

      {query.data && query.data.total > PAGE_SIZE && (
        <nav className="flex items-center justify-between" aria-label="Pagination">
          <button
            type="button"
            className="btn"
            disabled={page <= 1}
            onClick={() => setPage((value) => value - 1)}
          >
            Previous
          </button>
          <span className="text-xs text-ink-muted">
            Page {page} of {totalPages} · {query.data.total} events
          </span>
          <button
            type="button"
            className="btn"
            disabled={page >= totalPages}
            onClick={() => setPage((value) => value + 1)}
          >
            Next
          </button>
        </nav>
      )}
    </div>
  );
}
