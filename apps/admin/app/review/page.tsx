"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";

import { adminApi } from "@/lib/api";

export default function ReviewQueuePage() {
  const queryClient = useQueryClient();
  const [reasons, setReasons] = useState<Record<string, string>>({});
  const [message, setMessage] = useState<string | null>(null);

  const queue = useQuery({ queryKey: ["review-queue"], queryFn: adminApi.reviewQueue });

  const act = useMutation({
    mutationFn: async ({
      id,
      action,
      reason,
    }: {
      id: string;
      action: "approve" | "reject";
      reason: string;
    }) =>
      action === "approve"
        ? adminApi.approve(id, reason)
        : adminApi.reject(id, reason),
    onSuccess: (_data, variables) => {
      setMessage(
        variables.action === "approve"
          ? "Event approved and published."
          : "Event rejected and archived."
      );
      queryClient.invalidateQueries({ queryKey: ["review-queue"] });
      queryClient.invalidateQueries({ queryKey: ["statistics"] });
    },
    onError: (error) => setMessage(error instanceof Error ? error.message : "Action failed."),
  });

  return (
    <div className="space-y-4">
      <h1 className="text-lg font-semibold">Review queue</h1>
      <p className="max-w-3xl text-sm text-ink-muted">
        Unpublished candidates, highest confidence first. Approving publishes the event with status
        CONFIRMED; the safety publication delay still applies to sensitive locations. A reason is
        required and is recorded permanently.
      </p>

      {message && (
        <p role="status" className="rounded border border-sky-500/50 bg-sky-500/10 p-3 text-sm text-sky-200">
          {message}
        </p>
      )}

      {queue.isLoading && <p className="text-sm text-ink-muted">Loading…</p>}

      {queue.data?.length === 0 && (
        <p className="panel p-4 text-sm text-ink-muted">The queue is empty.</p>
      )}

      <ul className="space-y-3">
        {(queue.data ?? []).map((event) => {
          const reason = reasons[event.id] ?? "";
          const explanation = Array.isArray(
            (event.confidence_breakdown as { explanation?: string[] })?.explanation
          )
            ? (event.confidence_breakdown as { explanation: string[] }).explanation
            : [];

          return (
            <li key={event.id} className="panel p-4">
              <div className="mb-2 flex flex-wrap items-start justify-between gap-2">
                <h2 className="text-sm font-medium">
                  <Link href={`/events/${event.id}`} className="hover:underline">
                    {event.title}
                  </Link>
                </h2>
                <div className="flex flex-wrap gap-1.5">
                  <span className="badge">{event.status}</span>
                  <span className="badge">confidence {event.confidence_score}/100</span>
                  {event.is_synthetic && (
                    <span className="badge border-fuchsia-500/60 text-fuchsia-200">SYNTHETIC</span>
                  )}
                </div>
              </div>

              <p className="mb-2 line-clamp-3 text-sm text-ink-muted">{event.summary}</p>

              <p className="mb-3 text-xs text-ink-muted">
                {event.domain} ·{" "}
                {event.latitude !== null
                  ? `${event.latitude.toFixed(3)}, ${event.longitude?.toFixed(3)} ±${event.accuracy_radius_m} m (${event.geolocation_method})`
                  : "No location established"}
              </p>

              {explanation.length > 0 && (
                <details className="mb-3">
                  <summary className="cursor-pointer text-xs text-sky-400">
                    Why this score
                  </summary>
                  <ul className="mt-1 space-y-0.5 text-xs text-ink-muted">
                    {explanation.map((line, index) => (
                      <li key={index}>{line}</li>
                    ))}
                  </ul>
                </details>
              )}

              <div className="flex flex-wrap items-end gap-2">
                <div className="min-w-[240px] flex-1">
                  <label className="field-label" htmlFor={`reason-${event.id}`}>
                    Reason (required, recorded publicly)
                  </label>
                  <input
                    id={`reason-${event.id}`}
                    className="field"
                    value={reason}
                    onChange={(changeEvent) =>
                      setReasons((current) => ({ ...current, [event.id]: changeEvent.target.value }))
                    }
                    placeholder="e.g. corroborated by two independent outlets"
                  />
                </div>
                <button
                  type="button"
                  className="btn-primary"
                  disabled={reason.trim().length < 3 || act.isPending}
                  onClick={() => act.mutate({ id: event.id, action: "approve", reason })}
                >
                  Approve &amp; publish
                </button>
                <button
                  type="button"
                  className="btn-danger"
                  disabled={reason.trim().length < 3 || act.isPending}
                  onClick={() => act.mutate({ id: event.id, action: "reject", reason })}
                >
                  Reject
                </button>
                <Link href={`/events/${event.id}`} className="btn">
                  Open editor
                </Link>
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
