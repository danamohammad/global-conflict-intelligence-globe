"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { adminApi } from "@/lib/api";

export default function SourcesPage() {
  const queryClient = useQueryClient();

  const sources = useQuery({ queryKey: ["admin-sources"], queryFn: adminApi.sources });

  const toggle = useMutation({
    mutationFn: (id: string) => adminApi.toggleSource(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-sources"] }),
  });

  return (
    <div className="space-y-4">
      <h1 className="text-lg font-semibold">Sources</h1>
      <p className="max-w-3xl text-sm text-ink-muted">
        Registered outlets and feeds. Pausing a source stops new reports being attributed to it;
        existing events and their audit trail are untouched.
      </p>

      {sources.isLoading && <p className="text-sm text-ink-muted">Loading…</p>}

      {sources.data && (
        <div className="panel overflow-x-auto">
          <table className="table">
            <caption className="sr-only">Registered sources</caption>
            <thead>
              <tr>
                <th scope="col">Name</th>
                <th scope="col">Type</th>
                <th scope="col">Reliability</th>
                <th scope="col">URL</th>
                <th scope="col">State</th>
                <th scope="col">Actions</th>
              </tr>
            </thead>
            <tbody>
              {sources.data.map((source) => (
                <tr key={source.id}>
                  <td className="font-medium">{source.name}</td>
                  <td className="text-ink-muted">{source.source_type}</td>
                  <td className="text-ink-muted">{source.reliability_tier ?? "unrated"}</td>
                  <td className="max-w-xs truncate text-xs text-ink-muted">{source.url ?? "—"}</td>
                  <td>
                    <span
                      className={`badge ${
                        source.is_active ? "border-emerald-500/60 text-emerald-200" : "text-ink-muted"
                      }`}
                    >
                      {source.is_active ? "Active" : "Paused"}
                    </span>
                  </td>
                  <td>
                    <button
                      type="button"
                      className="btn px-2 py-1 text-xs"
                      onClick={() => toggle.mutate(source.id)}
                    >
                      {source.is_active ? "Pause" : "Resume"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <p className="text-xs text-ink-muted">
        The RSS collector reads its feed list from data/seeds/sources.json. Sources registered there
        appear here after the next seed load.
      </p>
    </div>
  );
}
