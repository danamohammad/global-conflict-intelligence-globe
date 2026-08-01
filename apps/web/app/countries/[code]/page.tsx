"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";

import { api } from "@/lib/api";
import { domainLabel, formatUtc } from "@/lib/format";
import { StatusBadge, SyntheticBadge } from "@/components/StatusBadge";

export default function CountryPage() {
  const params = useParams<{ code: string }>();
  const code = params?.code?.toUpperCase();

  const country = useQuery({
    queryKey: ["country", code],
    queryFn: () => api.getCountry(code!),
    enabled: Boolean(code),
  });

  const events = useQuery({
    queryKey: ["events", "country", code],
    queryFn: () => api.listEvents({ country: code, page_size: 50 }),
    enabled: Boolean(code),
  });

  if (country.isError) {
    return <p className="p-8 text-sm text-ink-muted">No country with that code is registered.</p>;
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <h1 className="text-xl font-semibold">{country.data?.name ?? code}</h1>
      <p className="mt-1 text-xs text-ink-muted">
        {country.data ? `${country.data.iso2} · ${country.data.iso3}` : ""}
      </p>

      <p className="mt-4 max-w-2xl text-sm text-ink-muted">
        Events below were associated with this country during processing, usually from a named place
        in the source text. Association is a best effort, not an authoritative statement about where
        a border lies.
      </p>

      <h2 className="mb-3 mt-6 text-sm font-semibold uppercase tracking-wide text-ink-muted">
        Reported events ({events.data?.total ?? 0})
      </h2>

      {events.isLoading && <p className="text-sm text-ink-muted">Loading…</p>}

      {events.data?.items.length === 0 && (
        <p className="panel p-4 text-sm text-ink-muted">
          No published events are associated with this country.
        </p>
      )}

      <ul className="space-y-2">
        {(events.data?.items ?? []).map((event) => (
          <li key={event.id} className="panel p-3">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <Link href={`/events/${event.id}`} className="text-sm hover:underline">
                {event.title}
              </Link>
              <div className="flex gap-1.5">
                <StatusBadge status={event.status} />
                {event.is_synthetic && <SyntheticBadge />}
              </div>
            </div>
            <p className="mt-1 text-xs text-ink-muted">
              {domainLabel(event.domain)} · {formatUtc(event.event_time)} · confidence{" "}
              {event.confidence_score}/100
            </p>
          </li>
        ))}
      </ul>
    </div>
  );
}
