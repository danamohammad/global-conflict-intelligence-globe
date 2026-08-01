"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";

import { api } from "@/lib/api";
import { formatUtc } from "@/lib/format";
import { StatusBadge } from "@/components/StatusBadge";

export default function CorrectionsPage() {
  // Retracted events remain published on purpose, so this is a public record.
  const retracted = useQuery({
    queryKey: ["events", "retracted"],
    queryFn: () => api.listEvents({ status: "RETRACTED", page_size: 50 }),
  });

  const disputed = useQuery({
    queryKey: ["events", "disputed"],
    queryFn: () => api.listEvents({ status: "DISPUTED", page_size: 50 }),
  });

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="mb-2 text-xl font-semibold">Corrections and retractions</h1>

      <div className="prose-doc mb-8">
        <p>
          Getting something wrong is expected in fast-moving reporting. Hiding it afterwards is not
          acceptable. When an event is corrected or withdrawn on this platform:
        </p>
        <ul>
          <li>The old value, the new value, the reason and the reviewer are recorded.</li>
          <li>The correction is published on the event page permanently.</li>
          <li>
            A retracted event <strong>stays visible</strong>, clearly marked as retracted. It is not
            deleted, because deleting it would erase the public record of the error.
          </li>
          <li>The full change history of every event is public.</li>
        </ul>

        <h2>Reporting an error</h2>
        <p>
          If you believe an event is wrong — wrong location, wrong attribution, a weapon
          misidentified, or a report that has since been retracted by its publisher — open the
          event page, note its identifier, and contact the operator of this deployment with the
          detail and any source that supports the correction. Corrections that name a specific
          source can be acted on fastest.
        </p>

        <h2>Takedown requests</h2>
        <p>
          Requests to remove source material are handled under the takedown policy. Source material
          can be removed while the event and its audit trail are preserved, so a takedown never
          silently rewrites history.
        </p>
      </div>

      <section className="mb-8">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-ink-muted">
          Retracted reports ({retracted.data?.total ?? 0})
        </h2>
        {retracted.data?.items.length === 0 && (
          <p className="panel p-4 text-sm text-ink-muted">Nothing has been retracted.</p>
        )}
        <ul className="space-y-2">
          {(retracted.data?.items ?? []).map((event) => (
            <li key={event.id} className="panel p-3">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <Link href={`/events/${event.id}`} className="text-sm hover:underline">
                  {event.title}
                </Link>
                <StatusBadge status={event.status} />
              </div>
              <p className="mt-1 text-xs text-ink-muted">
                Retracted · last updated {formatUtc(event.updated_at)}
              </p>
            </li>
          ))}
        </ul>
      </section>

      <section>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-ink-muted">
          Disputed events ({disputed.data?.total ?? 0})
        </h2>
        {disputed.data?.items.length === 0 && (
          <p className="panel p-4 text-sm text-ink-muted">No events are currently disputed.</p>
        )}
        <ul className="space-y-2">
          {(disputed.data?.items ?? []).map((event) => (
            <li key={event.id} className="panel p-3">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <Link href={`/events/${event.id}`} className="text-sm hover:underline">
                  {event.title}
                </Link>
                <StatusBadge status={event.status} />
              </div>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
