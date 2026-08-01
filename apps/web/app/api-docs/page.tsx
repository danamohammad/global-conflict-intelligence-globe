import type { Metadata } from "next";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") ?? "http://localhost:8000";

export const metadata: Metadata = {
  title: "API",
  description: "Documented, versioned public API for conflict event data.",
};

const ENDPOINTS: { method: string; path: string; description: string }[] = [
  { method: "GET", path: "/api/v1/events", description: "List published events with full filtering" },
  { method: "GET", path: "/api/v1/events/{id}", description: "Single event" },
  { method: "GET", path: "/api/v1/events/{id}/sources", description: "Sources attached to an event" },
  {
    method: "GET",
    path: "/api/v1/events/{id}/source-graph",
    description: "Independent source families and detected copy relationships",
  },
  { method: "GET", path: "/api/v1/events/{id}/claims", description: "Claims with attribution preserved" },
  { method: "GET", path: "/api/v1/events/{id}/weapons", description: "Candidate weapon identifications" },
  { method: "GET", path: "/api/v1/events/{id}/evidence", description: "Supporting and contradicting evidence" },
  { method: "GET", path: "/api/v1/events/{id}/history", description: "Full change history" },
  { method: "GET", path: "/api/v1/events/{id}/corrections", description: "Public correction log" },
  { method: "GET", path: "/api/v1/geo/events", description: "Compact viewport payload" },
  { method: "GET", path: "/api/v1/geo/geojson", description: "GeoJSON FeatureCollection" },
  { method: "GET", path: "/api/v1/geo/clusters", description: "Server-side clusters for a zoom level" },
  { method: "GET", path: "/api/v1/geo/heatmap", description: "Binned event density" },
  { method: "GET", path: "/api/v1/geo/czml", description: "CZML for Cesium time-dynamic playback" },
  { method: "GET", path: "/api/v1/weapons", description: "Weapon catalog" },
  { method: "GET", path: "/api/v1/platforms", description: "Platform catalog" },
  { method: "GET", path: "/api/v1/actors", description: "Actor registry" },
  { method: "GET", path: "/api/v1/countries", description: "Country reference data" },
  { method: "GET", path: "/api/v1/sources", description: "Registered source outlets" },
  { method: "GET", path: "/api/v1/system/statistics", description: "Coverage statistics" },
  { method: "GET", path: "/api/v1/system/timeline", description: "Event counts bucketed over time" },
  { method: "GET", path: "/api/v1/system/collectors", description: "Collector health" },
  { method: "GET", path: "/api/v1/system/health", description: "Liveness probe" },
  { method: "GET", path: "/api/v1/system/readiness", description: "Readiness probe" },
  { method: "GET", path: "/api/v1/export/{json|geojson|csv|kml}", description: "Data export" },
  { method: "WS", path: "/api/v1/live", description: "Live update stream (WebSocket)" },
  { method: "GET", path: "/api/v1/live/sse", description: "Live update stream (Server-Sent Events)" },
];

export default function ApiDocsPage() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <h1 className="mb-2 text-xl font-semibold">API</h1>
      <p className="mb-6 max-w-2xl text-sm text-ink-muted">
        A versioned, read-only public API under <code className="font-mono">/api/v1</code>. Full
        interactive OpenAPI documentation is served by the API itself.
      </p>

      <div className="mb-8 flex flex-wrap gap-3">
        <a className="btn-primary" href={`${API_BASE_URL}/docs`} target="_blank" rel="noreferrer">
          Open interactive API docs ↗
        </a>
        <a className="btn" href={`${API_BASE_URL}/openapi.json`} target="_blank" rel="noreferrer">
          OpenAPI schema ↗
        </a>
      </div>

      <div className="mb-8 rounded border border-amber-500/40 bg-amber-500/10 p-4 text-sm text-amber-200">
        <h2 className="mb-2 font-semibold">If you consume this data, preserve these fields</h2>
        <ul className="space-y-1 text-xs">
          <li>
            <strong>status</strong> and <strong>confidence_score</strong> — an event is a reported
            claim unless its status says otherwise. Displaying an event without them misrepresents
            it.
          </li>
          <li>
            <strong>accuracy_radius_m</strong> — the real location uncertainty. A coordinate pair
            without it implies precision that does not exist.
          </li>
          <li>
            <strong>is_synthetic</strong> — synthetic test fixtures must never be presented as real
            reports.
          </li>
        </ul>
      </div>

      <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-ink-muted">
        Endpoints
      </h2>
      <div className="panel overflow-x-auto">
        <table className="w-full text-sm">
          <caption className="sr-only">Public API endpoints</caption>
          <thead>
            <tr className="text-left text-xs uppercase tracking-wide text-ink-muted">
              <th scope="col" className="px-4 py-2">
                Method
              </th>
              <th scope="col" className="px-4 py-2">
                Path
              </th>
              <th scope="col" className="px-4 py-2">
                Description
              </th>
            </tr>
          </thead>
          <tbody>
            {ENDPOINTS.map((endpoint) => (
              <tr key={endpoint.path} className="border-t border-surface-border">
                <td className="px-4 py-2 font-mono text-xs">{endpoint.method}</td>
                <td className="px-4 py-2 font-mono text-xs">{endpoint.path}</td>
                <td className="px-4 py-2 text-ink-muted">{endpoint.description}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2 className="mb-3 mt-8 text-sm font-semibold uppercase tracking-wide text-ink-muted">
        Filtering
      </h2>
      <p className="mb-2 text-sm text-ink-muted">
        List and geo endpoints accept: bounding box (<code>min_lat</code>, <code>max_lat</code>,{" "}
        <code>min_lon</code>, <code>max_lon</code>), radius (<code>center_lat</code>,{" "}
        <code>center_lon</code>, <code>radius_km</code>), <code>country</code>, <code>domain</code>,{" "}
        <code>status</code>, <code>weapon_id</code>, <code>weapon_category</code>,{" "}
        <code>min_confidence</code>, <code>max_confidence</code>, <code>start_date</code>,{" "}
        <code>end_date</code>, <code>search</code>, <code>include_synthetic</code>,{" "}
        <code>sort</code>, <code>page</code> and <code>page_size</code>.
      </p>

      <h2 className="mb-3 mt-8 text-sm font-semibold uppercase tracking-wide text-ink-muted">
        Rate limits
      </h2>
      <p className="text-sm text-ink-muted">
        Public endpoints are rate limited per client address. Exceeding the limit returns HTTP 429
        with a <code>Retry-After</code> header. Please cache responses rather than polling tightly;
        the underlying data only changes as fast as the collectors run.
      </p>
    </div>
  );
}
