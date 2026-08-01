"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { api } from "@/lib/api";

const INTERVALS = ["hour", "day", "week"] as const;

export default function TimelinePage() {
  const [interval, setInterval] = useState<(typeof INTERVALS)[number]>("day");

  const query = useQuery({
    queryKey: ["timeline", interval],
    queryFn: () => api.getTimeline({ interval }),
  });

  const buckets = query.data?.buckets ?? [];
  const maximum = Math.max(1, ...buckets.map((bucket) => bucket.count));

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <h1 className="mb-2 text-xl font-semibold">Timeline</h1>
      <p className="mb-6 max-w-2xl text-sm text-ink-muted">
        Published events over time. Bar height reflects how many events were <em>reported</em> in
        each period, which is a measure of reporting volume and platform coverage — not of how much
        actually happened.
      </p>

      <div className="mb-4 flex gap-1" role="group" aria-label="Bucket size">
        {INTERVALS.map((value) => (
          <button
            key={value}
            type="button"
            aria-pressed={interval === value}
            onClick={() => setInterval(value)}
            className={`rounded border px-3 py-1.5 text-xs ${
              interval === value
                ? "border-sky-500 bg-sky-500/20 text-ink"
                : "border-surface-border text-ink-muted hover:text-ink"
            }`}
          >
            Per {value}
          </button>
        ))}
      </div>

      {query.isLoading && <p className="text-sm text-ink-muted">Loading…</p>}

      {buckets.length === 0 && !query.isLoading && (
        <p className="panel p-4 text-sm text-ink-muted">
          No timestamped published events yet.
        </p>
      )}

      {buckets.length > 0 && (
        <div className="panel overflow-x-auto p-4">
          <table className="w-full text-sm">
            <caption className="sr-only">Event counts per {interval}</caption>
            <thead>
              <tr className="text-left text-xs uppercase tracking-wide text-ink-muted">
                <th scope="col" className="pb-2">
                  Period start (UTC)
                </th>
                <th scope="col" className="pb-2">
                  Events
                </th>
                <th scope="col" className="pb-2">
                  Relative volume
                </th>
              </tr>
            </thead>
            <tbody>
              {buckets.map((bucket) => (
                <tr key={bucket.bucket_start} className="border-t border-surface-border">
                  <td className="py-1.5 font-mono text-xs">
                    {bucket.bucket_start.slice(0, 16).replace("T", " ")}
                  </td>
                  <td className="py-1.5 font-mono">{bucket.count}</td>
                  <td className="py-1.5">
                    <div
                      className="h-2 rounded bg-sky-500"
                      style={{ width: `${(bucket.count / maximum) * 100}%`, minWidth: "2px" }}
                      aria-hidden="true"
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
