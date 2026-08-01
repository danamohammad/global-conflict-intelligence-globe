"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { adminApi } from "@/lib/api";

export default function CollectorsPage() {
  const queryClient = useQueryClient();

  const collectors = useQuery({
    queryKey: ["collectors"],
    queryFn: adminApi.collectors,
    refetchInterval: 15_000,
  });

  const reset = useMutation({
    mutationFn: (name: string) => adminApi.resetCheckpoint(name),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["collectors"] }),
  });

  return (
    <div className="space-y-4">
      <h1 className="text-lg font-semibold">Collector health</h1>
      <p className="max-w-3xl text-sm text-ink-muted">
        Collectors are enabled through environment variables and restart with the worker. A
        collector with no credentials stays listed as not configured rather than disappearing, so a
        coverage gap is always visible.
      </p>

      {collectors.isLoading && <p className="text-sm text-ink-muted">Loading…</p>}

      {collectors.data?.length === 0 && (
        <p className="panel p-4 text-sm text-ink-muted">
          No collector has run yet. Checkpoints appear after the first worker cycle.
        </p>
      )}

      {collectors.data && collectors.data.length > 0 && (
        <div className="panel overflow-x-auto">
          <table className="table">
            <caption className="sr-only">Collector health</caption>
            <thead>
              <tr>
                <th scope="col">Collector</th>
                <th scope="col">Type</th>
                <th scope="col">Health</th>
                <th scope="col">Last success</th>
                <th scope="col">Items</th>
                <th scope="col">Last error</th>
                <th scope="col">Actions</th>
              </tr>
            </thead>
            <tbody>
              {collectors.data.map((collector) => (
                <tr key={collector.collector_name}>
                  <td className="font-medium">{collector.collector_name}</td>
                  <td className="text-ink-muted">{collector.source_type}</td>
                  <td>
                    <span
                      className={`badge ${
                        collector.health_status === "healthy"
                          ? "border-emerald-500/60 text-emerald-200"
                          : collector.health_status === "error"
                            ? "border-red-500/60 text-red-200"
                            : "text-ink-muted"
                      }`}
                    >
                      {collector.health_status}
                    </span>
                  </td>
                  <td className="text-xs text-ink-muted">
                    {collector.last_success_at ?? "never"}
                  </td>
                  <td className="font-mono">{collector.items_collected_total}</td>
                  <td className="max-w-xs text-xs text-red-300">{collector.last_error ?? "—"}</td>
                  <td>
                    <button
                      type="button"
                      className="btn px-2 py-1 text-xs"
                      onClick={() => reset.mutate(collector.collector_name)}
                    >
                      Reset checkpoint
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="panel p-4 text-sm">
        <h2 className="mb-2 font-semibold">Running a collector now</h2>
        <p className="text-ink-muted">
          Collectors run on their own schedule inside the worker container. To force a cycle from
          the host:
        </p>
        <pre className="mt-2 overflow-x-auto rounded bg-surface p-3 text-xs">
          docker compose exec collector-worker python run.py once
        </pre>
        <p className="mt-2 text-ink-muted">Then process what was collected:</p>
        <pre className="mt-2 overflow-x-auto rounded bg-surface p-3 text-xs">
          docker compose exec processing-worker python run.py once
        </pre>
      </div>
    </div>
  );
}
