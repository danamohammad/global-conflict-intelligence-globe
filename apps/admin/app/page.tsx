"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";

import { adminApi } from "@/lib/api";

export default function OverviewPage() {
  const stats = useQuery({ queryKey: ["statistics"], queryFn: adminApi.statistics });
  const queue = useQuery({ queryKey: ["review-queue"], queryFn: adminApi.reviewQueue });
  const collectors = useQuery({ queryKey: ["collectors"], queryFn: adminApi.collectors });

  const failing = (collectors.data ?? []).filter((c) => c.health_status === "error");

  return (
    <div className="space-y-6">
      <h1 className="text-lg font-semibold">Overview</h1>

      <dl className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="Awaiting review" value={queue.data?.length ?? "—"} highlight />
        <Stat label="Published events" value={stats.data?.total_published_events ?? "—"} />
        <Stat label="Reports ingested" value={stats.data?.raw_reports_total ?? "—"} />
        <Stat label="Processing backlog" value={stats.data?.raw_reports_unprocessed ?? "—"} />
      </dl>

      {failing.length > 0 && (
        <div className="rounded border border-red-500/50 bg-red-500/10 p-4 text-sm text-red-200">
          <p className="font-medium">
            {failing.length} collector{failing.length === 1 ? " is" : "s are"} failing
          </p>
          <ul className="mt-1 space-y-0.5 text-xs">
            {failing.map((collector) => (
              <li key={collector.collector_name}>
                {collector.collector_name}: {collector.last_error ?? "unknown error"}
              </li>
            ))}
          </ul>
          <Link href="/collectors" className="mt-2 inline-block text-xs underline">
            Open collector health
          </Link>
        </div>
      )}

      <section className="panel">
        <h2 className="panel-heading">Next in the review queue</h2>
        {queue.isLoading && <p className="p-4 text-sm text-ink-muted">Loading…</p>}
        {queue.data?.length === 0 && (
          <p className="p-4 text-sm text-ink-muted">
            Nothing is waiting. New event candidates appear here as the pipeline creates them.
          </p>
        )}
        <ul className="divide-y divide-surface-border">
          {(queue.data ?? []).slice(0, 8).map((event) => (
            <li key={event.id} className="flex items-start justify-between gap-4 p-3">
              <div className="min-w-0">
                <Link href={`/events/${event.id}`} className="text-sm hover:underline">
                  {event.title}
                </Link>
                <p className="mt-0.5 text-xs text-ink-muted">
                  {event.domain} · confidence {event.confidence_score}/100 ·{" "}
                  {event.is_synthetic ? "SYNTHETIC · " : ""}
                  {event.status}
                </p>
              </div>
              <Link href={`/events/${event.id}`} className="btn shrink-0 px-2 py-1 text-xs">
                Review
              </Link>
            </li>
          ))}
        </ul>
      </section>

      <p className="text-xs text-ink-muted">
        Publication is a human decision. Nothing here is published automatically, and the confidence
        score never sets an event&rsquo;s status by itself.
      </p>
    </div>
  );
}

function Stat({
  label,
  value,
  highlight = false,
}: {
  label: string;
  value: string | number;
  highlight?: boolean;
}) {
  return (
    <div className={`panel p-3 ${highlight ? "border-sky-500/60" : ""}`}>
      <dt className="text-xs uppercase tracking-wide text-ink-muted">{label}</dt>
      <dd className="mt-1 font-mono text-2xl">{value}</dd>
    </div>
  );
}
