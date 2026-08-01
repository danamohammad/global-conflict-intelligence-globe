"use client";

import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";
import { domainLabel, relativeTime } from "@/lib/format";

export function HomeStatistics() {
  const query = useQuery({ queryKey: ["statistics"], queryFn: api.getStatistics });

  if (query.isLoading) {
    return (
      <p className="text-sm text-ink-muted" role="status">
        Loading coverage figures…
      </p>
    );
  }

  if (query.isError || !query.data) {
    return (
      <p className="text-sm text-ink-muted">
        Coverage figures are unavailable — the API could not be reached.
      </p>
    );
  }

  const stats = query.data;
  const topDomains = Object.entries(stats.by_domain)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 4);

  return (
    <div className="space-y-4">
      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Stat label="Published events" value={stats.total_published_events} />
        <Stat label="Reports ingested" value={stats.raw_reports_total} />
        <Stat label="Awaiting processing" value={stats.raw_reports_unprocessed} />
        <Stat label="Synthetic fixtures" value={stats.synthetic_events} />
      </dl>

      {topDomains.length > 0 && (
        <div>
          <h3 className="mb-1 text-xs uppercase tracking-wide text-ink-muted">By event type</h3>
          <ul className="flex flex-wrap gap-2 text-xs">
            {topDomains.map(([domain, count]) => (
              <li key={domain} className="rounded border border-surface-border px-2 py-1">
                {domainLabel(domain)}: {count}
              </li>
            ))}
          </ul>
        </div>
      )}

      <p className="text-xs text-ink-muted">
        Last ingestion {relativeTime(stats.last_ingestion_at)}.{" "}
        {stats.synthetic_events > 0 && (
          <>
            {stats.synthetic_events} of these events are synthetic test fixtures and are labelled as
            such everywhere they appear.
          </>
        )}
      </p>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="panel p-3">
      <dt className="text-xs uppercase tracking-wide text-ink-muted">{label}</dt>
      <dd className="mt-1 font-mono text-xl">{value.toLocaleString()}</dd>
    </div>
  );
}
