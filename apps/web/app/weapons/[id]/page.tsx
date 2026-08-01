"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";

import { api } from "@/lib/api";

export default function WeaponDetailPage() {
  const params = useParams<{ id: string }>();
  const id = params?.id;

  const query = useQuery({
    queryKey: ["weapon", id],
    queryFn: () => api.getWeapon(id!),
    enabled: Boolean(id),
  });

  if (query.isLoading) {
    return <p className="p-8 text-sm text-ink-muted">Loading…</p>;
  }

  if (query.isError || !query.data) {
    return <p className="p-8 text-sm text-ink-muted">This catalog entry could not be found.</p>;
  }

  const weapon = query.data;

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <nav className="mb-4 text-xs text-ink-muted" aria-label="Breadcrumb">
        <Link href="/weapons" className="underline hover:text-ink">
          Weapon catalog
        </Link>
        <span aria-hidden="true"> / </span>
        <span>{weapon.name}</span>
      </nav>

      <h1 className="text-xl font-semibold">{weapon.name}</h1>

      <dl className="mt-4 grid grid-cols-2 gap-3">
        <div>
          <dt className="text-xs uppercase tracking-wide text-ink-muted">Category</dt>
          <dd className="text-sm">{weapon.category}</dd>
        </div>
        <div>
          <dt className="text-xs uppercase tracking-wide text-ink-muted">Country of origin</dt>
          <dd className="text-sm">{weapon.origin_country ?? "Not recorded"}</dd>
        </div>
        <div>
          <dt className="text-xs uppercase tracking-wide text-ink-muted">Known aliases</dt>
          <dd className="text-sm">
            {weapon.aliases.length > 0 ? weapon.aliases.join(", ") : "None recorded"}
          </dd>
        </div>
        <div>
          <dt className="text-xs uppercase tracking-wide text-ink-muted">Events referencing it</dt>
          <dd className="text-sm">{weapon.event_count}</dd>
        </div>
      </dl>

      <section className="mt-6">
        <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-ink-muted">
          Source
        </h2>
        {weapon.source_citation ? (
          <p className="text-sm">{weapon.source_citation}</p>
        ) : (
          <p className="text-sm italic text-ink-muted">
            No public citation has been recorded for this entry. Nothing has been estimated to fill
            the gap.
          </p>
        )}
        {weapon.notes && <p className="mt-2 text-sm text-ink-muted">{weapon.notes}</p>}
      </section>

      <section className="mt-6">
        <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-ink-muted">
          Technical data
        </h2>
        <p className="text-sm text-ink-muted">
          Technical specification fields are populated only from attributed public sources. Where no
          such source exists, the field stays empty. The platform does not calculate unpublished
          performance figures, and does not publish fabrication, employment or countermeasure
          information.
        </p>
        <p className="mt-2 rounded border border-surface-border bg-surface p-3 text-xs text-ink-muted">
          {weapon.specifications_disclaimer}
        </p>
      </section>

      <p className="mt-6 text-sm">
        <Link href={`/events?weapon_id=${weapon.id}`} className="underline">
          See events where this system was reported
        </Link>
      </p>
    </div>
  );
}
