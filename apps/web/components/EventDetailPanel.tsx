"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";

import { api } from "@/lib/api";
import {
  domainLabel,
  domainSymbol,
  formatAccuracy,
  formatLocal,
  formatUtc,
  geolocationLabel,
} from "@/lib/format";
import type { ConflictEvent } from "@/lib/types";

import { ConfidenceMeter } from "./ConfidenceMeter";
import { StatusBadge, SyntheticBadge } from "./StatusBadge";

const TABS = [
  "Overview",
  "Sources",
  "Weapons",
  "Evidence",
  "Claims",
  "Timeline",
  "Corrections",
] as const;

type Tab = (typeof TABS)[number];

export function EventDetailPanel({
  eventId,
  onClose,
}: {
  eventId: string;
  onClose?: () => void;
}) {
  const [tab, setTab] = useState<Tab>("Overview");

  const eventQuery = useQuery({
    queryKey: ["event", eventId],
    queryFn: () => api.getEvent(eventId),
  });

  if (eventQuery.isLoading) {
    return (
      <div className="p-4 text-sm text-ink-muted" role="status">
        Loading event…
      </div>
    );
  }

  if (eventQuery.isError || !eventQuery.data) {
    return (
      <div className="p-4 text-sm text-red-300">
        This event could not be loaded. It may have been unpublished.
      </div>
    );
  }

  const event = eventQuery.data;

  return (
    <div className="flex h-full flex-col">
      <header className="border-b border-surface-border p-4">
        <div className="mb-2 flex items-start justify-between gap-2">
          <h2 className="text-base font-semibold leading-snug">{event.title}</h2>
          {onClose && (
            <button
              type="button"
              className="btn shrink-0 px-2 py-1"
              onClick={onClose}
              aria-label="Close event details"
            >
              ✕
            </button>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <StatusBadge status={event.status} />
          {event.is_synthetic && <SyntheticBadge />}
          <span className="badge border-surface-border bg-surface text-ink-muted">
            <span aria-hidden="true">{domainSymbol(event.domain)}</span>
            {domainLabel(event.domain)}
          </span>
        </div>

        {event.status === "RETRACTED" && (
          <p className="mt-3 rounded border border-red-500/50 bg-red-500/10 p-2 text-xs text-red-200">
            This report has been retracted. It stays visible so the public record of the error
            remains. See the Corrections tab for what changed and why.
          </p>
        )}

        {event.is_synthetic && (
          <p className="mt-3 rounded border border-fuchsia-500/50 bg-fuchsia-500/10 p-2 text-xs text-fuchsia-200">
            Synthetic test fixture. This is fabricated data used to exercise the pipeline. It is not
            a real report and makes no real-world claim.
          </p>
        )}
      </header>

      <nav aria-label="Event detail sections" className="border-b border-surface-border">
        <ul className="flex overflow-x-auto">
          {TABS.map((name) => (
            <li key={name}>
              <button
                type="button"
                onClick={() => setTab(name)}
                aria-current={tab === name ? "true" : undefined}
                className={`whitespace-nowrap border-b-2 px-3 py-2 text-xs transition-colors ${
                  tab === name
                    ? "border-sky-500 text-ink"
                    : "border-transparent text-ink-muted hover:text-ink"
                }`}
              >
                {name}
              </button>
            </li>
          ))}
        </ul>
      </nav>

      <div className="flex-1 overflow-y-auto p-4">
        {tab === "Overview" && <OverviewTab event={event} />}
        {tab === "Sources" && <SourcesTab eventId={eventId} />}
        {tab === "Weapons" && <WeaponsTab eventId={eventId} />}
        {tab === "Evidence" && <EvidenceTab eventId={eventId} />}
        {tab === "Claims" && <ClaimsTab eventId={eventId} />}
        {tab === "Timeline" && <HistoryTab eventId={eventId} />}
        {tab === "Corrections" && <CorrectionsTab eventId={eventId} />}
      </div>

      <footer className="border-t border-surface-border p-3 text-xs text-ink-muted">
        <Link href="/methodology" className="underline hover:text-ink">
          How this event was assessed
        </Link>
        {" · "}
        <Link href={`/events/${eventId}`} className="underline hover:text-ink">
          Full page
        </Link>
      </footer>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <dt className="text-xs uppercase tracking-wide text-ink-muted">{label}</dt>
      <dd className="text-sm">{children}</dd>
    </div>
  );
}

function OverviewTab({ event }: { event: ConflictEvent }) {
  return (
    <div className="space-y-4">
      <ConfidenceMeter score={event.confidence_score} breakdown={event.confidence_breakdown} />

      <p className="text-sm leading-relaxed">{event.summary}</p>

      <dl className="grid grid-cols-2 gap-3">
        <Field label="Event time (UTC)">{formatUtc(event.event_time)}</Field>
        <Field label="Your local time">{formatLocal(event.event_time)}</Field>
        <Field label="First detected">{formatUtc(event.created_at)}</Field>
        <Field label="Last updated">{formatUtc(event.updated_at)}</Field>

        <Field label="Location">
          {event.latitude !== null && event.longitude !== null
            ? `${event.latitude.toFixed(4)}, ${event.longitude.toFixed(4)}`
            : "Not established"}
        </Field>
        <Field label="Location accuracy">{formatAccuracy(event.accuracy_radius_m)}</Field>

        <div className="col-span-2">
          <dt className="text-xs uppercase tracking-wide text-ink-muted">How it was located</dt>
          <dd className="text-sm">{geolocationLabel(event.geolocation_method)}</dd>
        </div>

        <Field label="Sensitivity">{event.sensitivity_level}</Field>
        <Field label="Publication delay">
          {event.publish_after ? formatUtc(event.publish_after) : "None applied"}
        </Field>
      </dl>

      {event.accuracy_radius_m >= 50_000 && (
        <p className="rounded border border-amber-500/40 bg-amber-500/10 p-2 text-xs text-amber-200">
          This location is approximate to within {formatAccuracy(event.accuracy_radius_m)}. The
          marker shows a region, not a specific place.
        </p>
      )}
    </div>
  );
}

function SourcesTab({ eventId }: { eventId: string }) {
  const graph = useQuery({
    queryKey: ["event", eventId, "source-graph"],
    queryFn: () => api.getEventSourceGraph(eventId),
  });

  if (graph.isLoading) return <p className="text-sm text-ink-muted">Loading sources…</p>;
  if (!graph.data) return <p className="text-sm text-ink-muted">No sources recorded.</p>;

  const { nodes, edges, total_reports, independent_family_count } = graph.data;

  return (
    <div className="space-y-4">
      <div className="rounded border border-surface-border bg-surface p-3">
        <p className="text-sm">
          <strong>{independent_family_count}</strong> independent source
          {independent_family_count === 1 ? " family" : " families"} across{" "}
          <strong>{total_reports}</strong> report{total_reports === 1 ? "" : "s"}.
        </p>
        <p className="mt-1 text-xs text-ink-muted">
          Confidence counts independent families, not article count. Ten outlets running the same
          wire copy count once.
        </p>
      </div>

      <ul className="space-y-2">
        {nodes.map((node) => (
          <li key={node.report_id} className="rounded border border-surface-border p-2">
            <p className="text-sm">{node.title ?? "Untitled report"}</p>
            <p className="text-xs text-ink-muted">{node.publisher_host ?? "Unknown publisher"}</p>
            {node.url && !node.url.startsWith("synthetic://") && (
              <a
                href={node.url}
                target="_blank"
                rel="noopener noreferrer nofollow"
                className="text-xs text-sky-400 underline"
              >
                Open original source ↗
              </a>
            )}
          </li>
        ))}
      </ul>

      {edges.length > 0 && (
        <div>
          <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-ink-muted">
            Detected relationships
          </h3>
          <ul className="space-y-1 text-xs text-ink-muted">
            {edges.map((edge, index) => (
              <li key={index}>
                {edge.relationship.replace(/_/g, " ").toLowerCase()} (similarity{" "}
                {edge.similarity.toFixed(2)})
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

function WeaponsTab({ eventId }: { eventId: string }) {
  const weapons = useQuery({
    queryKey: ["event", eventId, "weapons"],
    queryFn: () => api.getEventWeapons(eventId),
  });

  if (weapons.isLoading) return <p className="text-sm text-ink-muted">Loading…</p>;
  if (!weapons.data?.length) {
    return (
      <p className="text-sm text-ink-muted">
        No weapon system has been identified for this event. An unidentified weapon is left
        unidentified rather than guessed.
      </p>
    );
  }

  return (
    <div className="space-y-3">
      <p className="rounded border border-amber-500/40 bg-amber-500/10 p-2 text-xs text-amber-200">
        These are <strong>candidate</strong> identifications drawn from source wording. None is a
        confirmed identification.
      </p>

      {weapons.data.map((weapon) => (
        <div key={weapon.association_id} className="rounded border border-surface-border p-3">
          <div className="flex items-start justify-between gap-2">
            <Link href={`/weapons/${weapon.weapon_id}`} className="text-sm font-medium underline">
              {weapon.name}
            </Link>
            <span className="badge border-surface-border bg-surface text-ink-muted">
              {weapon.identification_status.replace(/_/g, " ").toLowerCase()}
            </span>
          </div>
          <p className="mt-1 text-xs text-ink-muted">
            Category: {weapon.category} · match confidence {(weapon.confidence * 100).toFixed(0)}%
          </p>
          {weapon.mention_text && (
            <p className="mt-1 text-xs text-ink-muted">
              Triggered by the phrase “{weapon.mention_text}”
            </p>
          )}
          {weapon.source_citation && (
            <p className="mt-2 text-xs text-ink-muted">{weapon.source_citation}</p>
          )}
        </div>
      ))}

      <p className="text-xs text-ink-muted">{weapons.data[0].specifications_disclaimer}</p>
    </div>
  );
}

function EvidenceTab({ eventId }: { eventId: string }) {
  const evidence = useQuery({
    queryKey: ["event", eventId, "evidence"],
    queryFn: () => api.getEventEvidence(eventId),
  });

  if (evidence.isLoading) return <p className="text-sm text-ink-muted">Loading…</p>;
  if (!evidence.data) return <p className="text-sm text-ink-muted">No evidence recorded.</p>;

  const data = evidence.data;

  return (
    <div className="space-y-4">
      <section>
        <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-ink-muted">
          Supporting reports ({data.supporting.length})
        </h3>
        <ul className="space-y-1 text-sm">
          {data.supporting.map((item, index) => (
            <li key={index} className="rounded border border-surface-border p-2 text-xs">
              {String((item as { title?: string }).title ?? "Untitled")}
            </li>
          ))}
          {data.supporting.length === 0 && (
            <li className="text-xs text-ink-muted">None recorded.</li>
          )}
        </ul>
      </section>

      <section>
        <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-ink-muted">
          Contradicting reports ({data.contradicting.length})
        </h3>
        <ul className="space-y-1 text-sm">
          {data.contradicting.map((item, index) => (
            <li
              key={index}
              className="rounded border border-orange-500/40 bg-orange-500/10 p-2 text-xs"
            >
              {String((item as { title?: string }).title ?? "Untitled")}
            </li>
          ))}
          {data.contradicting.length === 0 && (
            <li className="text-xs text-ink-muted">None recorded.</li>
          )}
        </ul>
      </section>

      <section>
        <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-ink-muted">
          Media and sensor evidence
        </h3>
        <p className="text-xs text-ink-muted">
          No media is stored or republished by this platform. Only source URLs and metadata are
          retained. See the source policy for why.
        </p>
      </section>
    </div>
  );
}

function ClaimsTab({ eventId }: { eventId: string }) {
  const claims = useQuery({
    queryKey: ["event", eventId, "claims"],
    queryFn: () => api.getEventClaims(eventId),
  });

  if (claims.isLoading) return <p className="text-sm text-ink-muted">Loading…</p>;
  if (!claims.data?.length) {
    return <p className="text-sm text-ink-muted">No specific claims were extracted.</p>;
  }

  return (
    <div className="space-y-2">
      <p className="text-xs text-ink-muted">
        Each line is a claim <em>as stated by a source</em>, with its attribution preserved. Nothing
        here is presented as an established fact.
      </p>
      {claims.data.map((claim, index) => (
        <div key={index} className="rounded border border-surface-border p-2">
          <p className="text-xs uppercase tracking-wide text-ink-muted">
            {claim.claim_type.replace(/_/g, " ").toLowerCase()}
          </p>
          <p className="text-sm">{claim.text}</p>
          <p className="text-xs text-ink-muted">
            Attributed to: {claim.attributed_to ?? "no named source"}
          </p>
        </div>
      ))}
    </div>
  );
}

function HistoryTab({ eventId }: { eventId: string }) {
  const history = useQuery({
    queryKey: ["event", eventId, "history"],
    queryFn: () => api.getEventHistory(eventId),
  });

  if (history.isLoading) return <p className="text-sm text-ink-muted">Loading…</p>;
  if (!history.data?.length) {
    return <p className="text-sm text-ink-muted">No changes recorded since creation.</p>;
  }

  return (
    <ol className="space-y-2">
      {history.data.map((version) => (
        <li key={version.id} className="rounded border border-surface-border p-2">
          <p className="text-xs text-ink-muted">{formatUtc(version.created_at)}</p>
          <p className="text-sm">
            {String((version.snapshot as { action?: string }).action ?? "change")} by{" "}
            {version.changed_by ?? "system"}
          </p>
          {version.change_reason && (
            <p className="text-xs text-ink-muted">Reason: {version.change_reason}</p>
          )}
        </li>
      ))}
    </ol>
  );
}

function CorrectionsTab({ eventId }: { eventId: string }) {
  const corrections = useQuery({
    queryKey: ["event", eventId, "corrections"],
    queryFn: () => api.getEventCorrections(eventId),
  });

  if (corrections.isLoading) return <p className="text-sm text-ink-muted">Loading…</p>;
  if (!corrections.data?.length) {
    return <p className="text-sm text-ink-muted">No corrections have been issued.</p>;
  }

  return (
    <ol className="space-y-2">
      {corrections.data.map((correction) => (
        <li key={correction.id} className="rounded border border-surface-border p-2">
          <p className="text-xs text-ink-muted">{formatUtc(correction.created_at)}</p>
          <p className="text-sm font-medium">{correction.field_name}</p>
          <p className="text-xs text-ink-muted line-through">{correction.old_value}</p>
          <p className="text-xs">{correction.new_value}</p>
          <p className="mt-1 text-xs text-ink-muted">Reason: {correction.reason}</p>
        </li>
      ))}
    </ol>
  );
}
