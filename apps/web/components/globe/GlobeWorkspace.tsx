"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import dynamic from "next/dynamic";
import { useCallback, useMemo, useState } from "react";

import { api, exportUrl } from "@/lib/api";
import { formatAccuracy, formatUtc, relativeTime } from "@/lib/format";
import { useLiveUpdates, type LiveMessage } from "@/lib/live";
import { filtersToParams, useGlobeStore } from "@/lib/store";

import { EventDetailPanel } from "../EventDetailPanel";
import { StatusBadge, SyntheticBadge } from "../StatusBadge";
import { FilterPanel } from "./FilterPanel";
import { LayerManager } from "./LayerManager";
import { TimelineBar } from "./TimelineBar";
import { detectWebGL } from "./useCesium";

// Cesium touches `window` at import time, so it must never render on the server.
const CesiumGlobe = dynamic(
  () => import("./CesiumGlobe").then((module) => module.CesiumGlobe),
  { ssr: false }
);

export function GlobeWorkspace() {
  const store = useGlobeStore();
  const queryClient = useQueryClient();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [webglAvailable] = useState(() => detectWebGL());

  const params = useMemo(
    () => filtersToParams(useGlobeStore.getState()),
    // Recompute whenever any filter or the viewport changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [
      store.timePreset,
      store.customStart,
      store.customEnd,
      store.domain,
      store.status,
      store.country,
      store.minConfidence,
      store.search,
      store.includeSynthetic,
      store.viewport,
    ]
  );

  const eventsQuery = useQuery({
    queryKey: ["geo-events", params],
    queryFn: () => api.getViewportEvents({ ...params, limit: store.reducedPerformance ? 500 : 2000 }),
  });

  const zoom = store.viewport?.zoom ?? 2;
  const clustersEnabled = store.layers.clusters && zoom <= 4;

  const clustersQuery = useQuery({
    queryKey: ["geo-clusters", params, zoom],
    queryFn: () => api.getClusters({ ...params, zoom }),
    enabled: clustersEnabled,
  });

  const liveStatusQuery = useQuery({
    queryKey: ["live-status"],
    queryFn: api.getLiveStatus,
    refetchInterval: 60_000,
  });

  const handleLiveMessage = useCallback(
    (message: LiveMessage) => {
      // Both a new event and a reconnection mean "our view may be stale".
      // Refetching is cheaper and more honest than patching local state.
      if (
        message.type === "connection.resynchronise" ||
        message.type.startsWith("event.")
      ) {
        queryClient.invalidateQueries({ queryKey: ["geo-events"] });
        queryClient.invalidateQueries({ queryKey: ["geo-clusters"] });
        if (message.event_id) {
          queryClient.invalidateQueries({ queryKey: ["event", message.event_id] });
        }
      }
    },
    [queryClient]
  );

  const live = useLiveUpdates(store.liveEnabled, handleLiveMessage);

  const events = eventsQuery.data?.items ?? [];
  const truncated =
    eventsQuery.data && eventsQuery.data.returned >= eventsQuery.data.limit;

  return (
    <div className="flex h-[calc(100vh-8rem)] flex-col">
      {/* Status strip */}
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 border-b border-surface-border bg-surface-raised px-4 py-1.5 text-xs">
        <span className="flex items-center gap-1.5">
          <span
            aria-hidden="true"
            className={`inline-block h-2 w-2 rounded-full ${
              live.state === "open" ? "bg-emerald-400" : "bg-amber-400"
            }`}
          />
          {live.state === "open" ? "Live updates connected" : "Live updates reconnecting"}
        </span>

        <span className="text-ink-muted">
          Last ingestion: {relativeTime(liveStatusQuery.data?.last_ingestion_at)}
        </span>

        <span className="text-ink-muted">
          Publication delay policy: {liveStatusQuery.data?.publication_delay_minutes ?? 60} min for
          sensitive locations
        </span>

        <span className="text-ink-muted">
          {events.length} {events.length === 1 ? "event" : "events"} in view
        </span>

        <div className="ms-auto flex items-center gap-2">
          <a className="underline hover:text-ink" href={exportUrl("geojson", params)}>
            GeoJSON
          </a>
          <a className="underline hover:text-ink" href={exportUrl("csv", params)}>
            CSV
          </a>
          <button
            type="button"
            className="btn px-2 py-0.5 lg:hidden"
            onClick={() => setSidebarOpen((open) => !open)}
            aria-expanded={sidebarOpen}
          >
            Filters
          </button>
        </div>
      </div>

      {truncated && (
        <p className="border-b border-amber-500/40 bg-amber-500/10 px-4 py-1 text-xs text-amber-200">
          Showing the first {eventsQuery.data?.limit} events for this view. Zoom in or narrow the
          time range to see the rest — this is a partial view, not the full picture.
        </p>
      )}

      <div className="flex min-h-0 flex-1">
        {/* Left drawer */}
        <aside
          className={`w-72 shrink-0 overflow-y-auto border-e border-surface-border bg-surface-raised lg:block ${
            sidebarOpen ? "absolute inset-y-0 start-0 z-30 block" : "hidden"
          }`}
          aria-label="Filters and layers"
        >
          <FilterPanel />
          <div className="border-t border-surface-border" />
          <LayerManager />
        </aside>

        {/* Globe */}
        <div className="relative min-w-0 flex-1">
          {webglAvailable ? (
            <CesiumGlobe
              events={events}
              clusters={clustersQuery.data ?? []}
              showClusters={clustersEnabled}
              showUncertainty={store.layers.uncertainty}
              sceneMode={store.sceneMode}
              reducedPerformance={store.reducedPerformance}
              selectedEventId={store.selectedEventId}
              onSelectEvent={store.selectEvent}
              onViewportChange={store.setViewport}
            />
          ) : (
            <WebGLFallback />
          )}
        </div>

        {/* Right detail panel */}
        <aside
          className="hidden w-96 shrink-0 overflow-hidden border-s border-surface-border bg-surface-raised xl:block"
          aria-label="Event details"
        >
          {store.selectedEventId ? (
            <EventDetailPanel
              eventId={store.selectedEventId}
              onClose={() => store.selectEvent(null)}
            />
          ) : (
            <EventTicker onSelect={store.selectEvent} />
          )}
        </aside>
      </div>

      <TimelineBar
        events={events}
        selectedEventId={store.selectedEventId}
        onSelectEvent={store.selectEvent}
      />

      {/* Mobile detail sheet */}
      {store.selectedEventId && (
        <div className="fixed inset-x-0 bottom-0 z-40 max-h-[70vh] overflow-hidden rounded-t-xl border-t border-surface-border bg-surface-raised xl:hidden">
          <EventDetailPanel
            eventId={store.selectedEventId}
            onClose={() => store.selectEvent(null)}
          />
        </div>
      )}
    </div>
  );
}

/** Newest published events, shown when nothing is selected. */
function EventTicker({ onSelect }: { onSelect: (id: string) => void }) {
  const query = useQuery({
    queryKey: ["latest-events"],
    queryFn: () => api.listEvents({ page_size: 25, sort: "created_at_desc" }),
    refetchInterval: 60_000,
  });

  return (
    <div className="flex h-full flex-col">
      <h2 className="panel-heading">Latest events</h2>
      <ul className="flex-1 divide-y divide-surface-border overflow-y-auto">
        {(query.data?.items ?? []).map((event) => (
          <li key={event.id}>
            <button
              type="button"
              onClick={() => onSelect(event.id)}
              className="w-full p-3 text-start transition-colors hover:bg-surface"
            >
              <p className="mb-1 text-sm leading-snug">{event.title}</p>
              <div className="flex flex-wrap items-center gap-1.5">
                <StatusBadge status={event.status} />
                {event.is_synthetic && <SyntheticBadge />}
              </div>
              <p className="mt-1 text-xs text-ink-muted">
                {formatUtc(event.event_time)} · confidence {event.confidence_score}/100 ·{" "}
                {formatAccuracy(event.accuracy_radius_m)}
              </p>
            </button>
          </li>
        ))}
        {query.data?.items.length === 0 && (
          <li className="p-4 text-sm text-ink-muted">
            No published events yet. Events appear here once an analyst approves them.
          </li>
        )}
      </ul>
    </div>
  );
}

/** Text-equivalent view when 3D rendering is unavailable. */
function WebGLFallback() {
  const query = useQuery({
    queryKey: ["fallback-events"],
    queryFn: () => api.listEvents({ page_size: 50 }),
  });

  return (
    <div className="h-full overflow-y-auto p-4">
      <div className="mb-4 rounded border border-amber-500/40 bg-amber-500/10 p-3 text-sm text-amber-200">
        <p className="font-medium">3D rendering is not available on this device.</p>
        <p className="mt-1 text-xs">
          WebGL could not be initialised, so the globe cannot be drawn. The same events are listed
          below with their locations, statuses and accuracy radii.
        </p>
      </div>

      <ul className="space-y-2">
        {(query.data?.items ?? []).map((event) => (
          <li key={event.id} className="panel p-3">
            <p className="text-sm">{event.title}</p>
            <div className="mt-1 flex flex-wrap items-center gap-1.5">
              <StatusBadge status={event.status} />
              {event.is_synthetic && <SyntheticBadge />}
            </div>
            <p className="mt-1 text-xs text-ink-muted">
              {event.latitude !== null
                ? `${event.latitude.toFixed(3)}, ${event.longitude?.toFixed(3)} (${formatAccuracy(event.accuracy_radius_m)})`
                : "Location not established"}{" "}
              · {formatUtc(event.event_time)}
            </p>
          </li>
        ))}
      </ul>
    </div>
  );
}
