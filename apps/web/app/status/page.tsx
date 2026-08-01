"use client";

import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";
import { formatUtc, relativeTime } from "@/lib/format";

const HEALTH_LABELS: Record<string, { label: string; className: string }> = {
  healthy: { label: "Working", className: "border-emerald-500/60 bg-emerald-500/20 text-emerald-200" },
  error: { label: "Failing", className: "border-red-500/60 bg-red-500/20 text-red-200" },
  disabled: { label: "Disabled", className: "border-surface-border bg-surface text-ink-muted" },
  not_configured: {
    label: "Credentials required",
    className: "border-amber-500/60 bg-amber-500/20 text-amber-200",
  },
  rate_limited: {
    label: "Rate limited",
    className: "border-amber-500/60 bg-amber-500/20 text-amber-200",
  },
};

export default function StatusPage() {
  const collectors = useQuery({
    queryKey: ["collectors"],
    queryFn: api.getCollectors,
    refetchInterval: 30_000,
  });

  const stats = useQuery({
    queryKey: ["statistics"],
    queryFn: api.getStatistics,
    refetchInterval: 30_000,
  });

  const live = useQuery({ queryKey: ["live-status"], queryFn: api.getLiveStatus });

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <h1 className="mb-2 text-xl font-semibold">System status</h1>
      <p className="mb-6 max-w-2xl text-sm text-ink-muted">
        What is actually running right now. A collector listed as disabled or needing credentials is
        contributing nothing — coverage gaps are shown here rather than hidden.
      </p>

      <section className="mb-8">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-ink-muted">
          Data freshness
        </h2>
        <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Stat label="Published events" value={stats.data?.total_published_events ?? "—"} />
          <Stat label="Reports ingested" value={stats.data?.raw_reports_total ?? "—"} />
          <Stat label="Processing backlog" value={stats.data?.raw_reports_unprocessed ?? "—"} />
          <Stat label="Last ingestion" value={relativeTime(stats.data?.last_ingestion_at)} />
        </dl>

        {live.data && (
          <p className="mt-3 rounded border border-surface-border bg-surface p-3 text-xs text-ink-muted">
            {live.data.notice} Sensitive locations are held for at least{" "}
            {live.data.publication_delay_minutes} minutes before publication.
          </p>
        )}
      </section>

      <section>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-ink-muted">
          Collectors
        </h2>

        {collectors.isLoading && <p className="text-sm text-ink-muted">Loading…</p>}

        {collectors.data && (
          <div className="panel overflow-x-auto">
            <table className="w-full text-sm">
              <caption className="sr-only">Collector health</caption>
              <thead>
                <tr className="text-left text-xs uppercase tracking-wide text-ink-muted">
                  <th scope="col" className="px-4 py-2">
                    Collector
                  </th>
                  <th scope="col" className="px-4 py-2">
                    Type
                  </th>
                  <th scope="col" className="px-4 py-2">
                    State
                  </th>
                  <th scope="col" className="px-4 py-2">
                    Last success
                  </th>
                  <th scope="col" className="px-4 py-2">
                    Items collected
                  </th>
                </tr>
              </thead>
              <tbody>
                {collectors.data.map((collector) => {
                  const health =
                    HEALTH_LABELS[collector.health_status] ?? {
                      label: collector.health_status,
                      className: "border-surface-border bg-surface text-ink-muted",
                    };
                  return (
                    <tr key={collector.collector_name} className="border-t border-surface-border">
                      <td className="px-4 py-2 font-medium">{collector.collector_name}</td>
                      <td className="px-4 py-2 text-ink-muted">{collector.source_type}</td>
                      <td className="px-4 py-2">
                        <span className={`badge ${health.className}`}>{health.label}</span>
                      </td>
                      <td className="px-4 py-2 text-xs text-ink-muted">
                        {collector.last_success_at ? formatUtc(collector.last_success_at) : "Never"}
                      </td>
                      <td className="px-4 py-2 font-mono text-xs">
                        {collector.items_collected_total}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        <p className="mt-3 text-xs text-ink-muted">
          Collectors requiring credentials stay listed rather than disappearing, so the difference
          between &ldquo;nothing happened&rdquo; and &ldquo;we are not looking&rdquo; is always
          visible.
        </p>
      </section>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="panel p-3">
      <dt className="text-xs uppercase tracking-wide text-ink-muted">{label}</dt>
      <dd className="mt-1 font-mono text-lg">{value}</dd>
    </div>
  );
}
