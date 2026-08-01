"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";

import { adminApi } from "@/lib/api";

const STATUSES = [
  "UNCONFIRMED",
  "DEVELOPING",
  "PROBABLE",
  "CONFIRMED",
  "DISPUTED",
  "RETRACTED",
  "ARCHIVED",
];

const CORRECTABLE_FIELDS = ["title", "summary", "domain"];

export default function EventEditorPage() {
  const params = useParams<{ id: string }>();
  const id = params?.id as string;
  const queryClient = useQueryClient();
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const event = useQuery({
    queryKey: ["admin-event", id],
    queryFn: () => adminApi.getEvent(id),
    enabled: Boolean(id),
  });

  const rawReports = useQuery({
    queryKey: ["admin-event", id, "raw"],
    queryFn: () => adminApi.rawReports(id),
    enabled: Boolean(id),
  });

  const weapons = useQuery({
    queryKey: ["admin-event", id, "weapons"],
    queryFn: () => adminApi.eventWeapons(id),
    enabled: Boolean(id),
  });

  const catalog = useQuery({ queryKey: ["weapon-catalog"], queryFn: adminApi.weapons });

  function refresh(note: string) {
    setMessage(note);
    setError(null);
    queryClient.invalidateQueries({ queryKey: ["admin-event", id] });
    queryClient.invalidateQueries({ queryKey: ["review-queue"] });
  }

  function fail(caught: unknown) {
    setError(caught instanceof Error ? caught.message : "Action failed.");
    setMessage(null);
  }

  if (event.isLoading) return <p className="text-sm text-ink-muted">Loading…</p>;
  if (event.isError || !event.data) {
    return <p className="text-sm text-red-300">This event could not be loaded.</p>;
  }

  const data = event.data;

  return (
    <div className="space-y-6">
      <nav className="text-xs text-ink-muted">
        <Link href="/review" className="underline">
          Review queue
        </Link>
        <span aria-hidden="true"> / </span>
        <span>Event editor</span>
      </nav>

      <header>
        <h1 className="text-lg font-semibold">{data.title}</h1>
        <div className="mt-2 flex flex-wrap gap-1.5">
          <span className="badge">{data.status}</span>
          <span className="badge">{data.is_published ? "Published" : "Unpublished"}</span>
          <span className="badge">confidence {data.confidence_score}/100</span>
          <span className="badge">{data.sensitivity_level}</span>
          {data.is_synthetic && (
            <span className="badge border-fuchsia-500/60 text-fuchsia-200">SYNTHETIC</span>
          )}
        </div>
      </header>

      {message && (
        <p role="status" className="rounded border border-sky-500/50 bg-sky-500/10 p-3 text-sm text-sky-200">
          {message}
        </p>
      )}
      {error && (
        <p role="alert" className="rounded border border-red-500/50 bg-red-500/10 p-3 text-sm text-red-200">
          {error}
        </p>
      )}

      <ReviewActions eventId={id} isPublished={data.is_published} onDone={refresh} onError={fail} />

      <StatusSection eventId={id} current={data.status} onDone={refresh} onError={fail} />

      <CorrectionSection eventId={id} event={data} onDone={refresh} onError={fail} />

      <LocationSection eventId={id} event={data} onDone={refresh} onError={fail} />

      <PublicationDelaySection eventId={id} event={data} onDone={refresh} onError={fail} />

      <WeaponSection
        eventId={id}
        associations={weapons.data ?? []}
        catalog={catalog.data ?? []}
        onDone={() => {
          refresh("Weapon association updated.");
          queryClient.invalidateQueries({ queryKey: ["admin-event", id, "weapons"] });
        }}
        onError={fail}
      />

      <section className="panel">
        <h2 className="panel-heading">Raw reports behind this event</h2>
        <ul className="divide-y divide-surface-border">
          {(rawReports.data ?? []).map((report) => (
            <li key={report.id} className="p-3">
              <p className="text-sm">{report.title ?? "Untitled"}</p>
              <p className="text-xs text-ink-muted">
                {report.collector_name} · {report.relevance_label ?? "unclassified"}
                {report.is_synthetic ? " · SYNTHETIC" : ""}
              </p>
              {report.url && (
                <a
                  href={report.url}
                  target="_blank"
                  rel="noopener noreferrer nofollow"
                  className="text-xs text-sky-400 underline"
                >
                  {report.url}
                </a>
              )}
            </li>
          ))}
          {rawReports.data?.length === 0 && (
            <li className="p-3 text-sm text-ink-muted">
              No raw reports — this event was created manually.
            </li>
          )}
        </ul>
      </section>
    </div>
  );
}

function useReason() {
  const [reason, setReason] = useState("");
  const valid = reason.trim().length >= 3;
  return { reason, setReason, valid };
}

function ReasonInput({
  id,
  reason,
  setReason,
  placeholder,
}: {
  id: string;
  reason: string;
  setReason: (value: string) => void;
  placeholder: string;
}) {
  return (
    <div className="min-w-[240px] flex-1">
      <label className="field-label" htmlFor={id}>
        Reason (recorded permanently)
      </label>
      <input
        id={id}
        className="field"
        value={reason}
        onChange={(event) => setReason(event.target.value)}
        placeholder={placeholder}
      />
    </div>
  );
}

function ReviewActions({
  eventId,
  isPublished,
  onDone,
  onError,
}: {
  eventId: string;
  isPublished: boolean;
  onDone: (note: string) => void;
  onError: (error: unknown) => void;
}) {
  const { reason, setReason, valid } = useReason();

  const approve = useMutation({
    mutationFn: () => adminApi.approve(eventId, reason),
    onSuccess: () => onDone("Approved and published."),
    onError,
  });
  const retract = useMutation({
    mutationFn: () => adminApi.retract(eventId, reason),
    onSuccess: () => onDone("Retracted. The event stays visible, marked RETRACTED."),
    onError,
  });
  const unpublish = useMutation({
    mutationFn: () => adminApi.unpublish(eventId, reason),
    onSuccess: () => onDone("Unpublished."),
    onError,
  });
  const reject = useMutation({
    mutationFn: () => adminApi.reject(eventId, reason),
    onSuccess: () => onDone("Rejected and archived."),
    onError,
  });

  return (
    <section className="panel p-4">
      <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-ink-muted">
        Review actions
      </h2>
      <div className="flex flex-wrap items-end gap-2">
        <ReasonInput
          id="review-reason"
          reason={reason}
          setReason={setReason}
          placeholder="Why are you taking this action?"
        />
        {!isPublished && (
          <button type="button" className="btn-primary" disabled={!valid} onClick={() => approve.mutate()}>
            Approve &amp; publish
          </button>
        )}
        {isPublished && (
          <button type="button" className="btn" disabled={!valid} onClick={() => unpublish.mutate()}>
            Unpublish
          </button>
        )}
        <button type="button" className="btn-danger" disabled={!valid} onClick={() => retract.mutate()}>
          Retract
        </button>
        <button type="button" className="btn" disabled={!valid} onClick={() => reject.mutate()}>
          Reject &amp; archive
        </button>
      </div>
      <p className="mt-2 text-xs text-ink-muted">
        Retracting keeps the event public and marked RETRACTED, so the record of the error stays
        visible. Rejecting archives a candidate that was never published.
      </p>
    </section>
  );
}

function StatusSection({
  eventId,
  current,
  onDone,
  onError,
}: {
  eventId: string;
  current: string;
  onDone: (note: string) => void;
  onError: (error: unknown) => void;
}) {
  const [target, setTarget] = useState(current);
  const { reason, setReason, valid } = useReason();

  const change = useMutation({
    mutationFn: () => adminApi.changeStatus(eventId, target, reason),
    onSuccess: () => onDone(`Status changed to ${target}.`),
    onError,
  });

  return (
    <section className="panel p-4">
      <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-ink-muted">Status</h2>
      <div className="flex flex-wrap items-end gap-2">
        <div>
          <label className="field-label" htmlFor="status-target">
            New status
          </label>
          <select
            id="status-target"
            className="field w-auto"
            value={target}
            onChange={(event) => setTarget(event.target.value)}
          >
            {STATUSES.map((status) => (
              <option key={status} value={status}>
                {status}
              </option>
            ))}
          </select>
        </div>
        <ReasonInput
          id="status-reason"
          reason={reason}
          setReason={setReason}
          placeholder="Evidence supporting this change"
        />
        <button
          type="button"
          className="btn-primary"
          disabled={!valid || target === current}
          onClick={() => change.mutate()}
        >
          Change status
        </button>
      </div>
      <p className="mt-2 text-xs text-ink-muted">
        Only transitions allowed by the status machine are accepted; a retracted event cannot be
        promoted back to confirmed.
      </p>
    </section>
  );
}

function CorrectionSection({
  eventId,
  event,
  onDone,
  onError,
}: {
  eventId: string;
  event: { title: string; summary: string; domain: string };
  onDone: (note: string) => void;
  onError: (error: unknown) => void;
}) {
  const [field, setField] = useState<"title" | "summary" | "domain">("title");
  const [value, setValue] = useState(event.title);
  const { reason, setReason, valid } = useReason();

  const correct = useMutation({
    mutationFn: () => adminApi.correct(eventId, field, value, reason),
    onSuccess: () => onDone("Correction applied and published to the correction log."),
    onError,
  });

  return (
    <section className="panel p-4">
      <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-ink-muted">
        Issue a correction
      </h2>
      <div className="space-y-2">
        <div className="flex flex-wrap gap-2">
          <div>
            <label className="field-label" htmlFor="correct-field">
              Field
            </label>
            <select
              id="correct-field"
              className="field w-auto"
              value={field}
              onChange={(changeEvent) => {
                const next = changeEvent.target.value as "title" | "summary" | "domain";
                setField(next);
                setValue(event[next]);
              }}
            >
              {CORRECTABLE_FIELDS.map((name) => (
                <option key={name} value={name}>
                  {name}
                </option>
              ))}
            </select>
          </div>
          <div className="min-w-[240px] flex-1">
            <label className="field-label" htmlFor="correct-value">
              Corrected value
            </label>
            <textarea
              id="correct-value"
              className="field"
              rows={field === "summary" ? 4 : 1}
              value={value}
              onChange={(changeEvent) => setValue(changeEvent.target.value)}
            />
          </div>
        </div>
        <div className="flex flex-wrap items-end gap-2">
          <ReasonInput
            id="correct-reason"
            reason={reason}
            setReason={setReason}
            placeholder="What was wrong and how do you know?"
          />
          <button
            type="button"
            className="btn-primary"
            disabled={!valid || !value.trim()}
            onClick={() => correct.mutate()}
          >
            Publish correction
          </button>
        </div>
      </div>
      <p className="mt-2 text-xs text-ink-muted">
        The old value, the new value, your reason and your account are published on the event page
        permanently.
      </p>
    </section>
  );
}

function LocationSection({
  eventId,
  event,
  onDone,
  onError,
}: {
  eventId: string;
  event: {
    latitude: number | null;
    longitude: number | null;
    accuracy_radius_m: number;
    geolocation_method: string | null;
    sensitivity_level: string;
  };
  onDone: (note: string) => void;
  onError: (error: unknown) => void;
}) {
  const [latitude, setLatitude] = useState(String(event.latitude ?? ""));
  const [longitude, setLongitude] = useState(String(event.longitude ?? ""));
  const [radius, setRadius] = useState(String(event.accuracy_radius_m || 10000));
  const { reason, setReason, valid } = useReason();

  const update = useMutation({
    mutationFn: () =>
      adminApi.setLocation(eventId, Number(latitude), Number(longitude), Number(radius), reason),
    onSuccess: () => onDone("Location updated."),
    onError,
  });

  const numbersValid =
    latitude !== "" &&
    longitude !== "" &&
    Math.abs(Number(latitude)) <= 90 &&
    Math.abs(Number(longitude)) <= 180 &&
    Number(radius) >= 0;

  return (
    <section className="panel p-4">
      <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-ink-muted">
        Location and uncertainty
      </h2>
      <p className="mb-3 text-xs text-ink-muted">
        Current: {event.latitude ?? "none"}, {event.longitude ?? "none"} ±
        {event.accuracy_radius_m} m ({event.geolocation_method ?? "none"})
      </p>

      <div className="flex flex-wrap items-end gap-2">
        <div>
          <label className="field-label" htmlFor="lat">
            Latitude
          </label>
          <input
            id="lat"
            className="field w-32"
            value={latitude}
            onChange={(changeEvent) => setLatitude(changeEvent.target.value)}
          />
        </div>
        <div>
          <label className="field-label" htmlFor="lon">
            Longitude
          </label>
          <input
            id="lon"
            className="field w-32"
            value={longitude}
            onChange={(changeEvent) => setLongitude(changeEvent.target.value)}
          />
        </div>
        <div>
          <label className="field-label" htmlFor="radius">
            Uncertainty radius (m)
          </label>
          <input
            id="radius"
            type="number"
            min={0}
            className="field w-40"
            value={radius}
            onChange={(changeEvent) => setRadius(changeEvent.target.value)}
          />
        </div>
        <ReasonInput
          id="location-reason"
          reason={reason}
          setReason={setReason}
          placeholder="How was this location established?"
        />
        <button
          type="button"
          className="btn-primary"
          disabled={!valid || !numbersValid}
          onClick={() => update.mutate()}
        >
          Update location
        </button>
      </div>

      {event.sensitivity_level !== "STANDARD" && (
        <p className="mt-2 rounded border border-amber-500/40 bg-amber-500/10 p-2 text-xs text-amber-200">
          This event is {event.sensitivity_level}. Coordinates you enter will be snapped to the
          policy grid and the radius widened accordingly — you cannot publish a more precise
          location than policy allows.
        </p>
      )}

      <p className="mt-2 text-xs text-ink-muted">
        Set the radius to what you can actually justify. A tight radius on a vague source is worse
        than no location at all.
      </p>
    </section>
  );
}

function PublicationDelaySection({
  eventId,
  event,
  onDone,
  onError,
}: {
  eventId: string;
  event: { publish_after: string | null };
  onDone: (note: string) => void;
  onError: (error: unknown) => void;
}) {
  const [minutes, setMinutes] = useState("60");
  const { reason, setReason, valid } = useReason();

  const update = useMutation({
    mutationFn: () => adminApi.setPublicationDelay(eventId, Number(minutes), reason),
    onSuccess: () => onDone("Publication delay updated."),
    onError,
  });

  return (
    <section className="panel p-4">
      <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-ink-muted">
        Publication delay
      </h2>
      <p className="mb-3 text-xs text-ink-muted">
        Currently held until: {event.publish_after ?? "no delay applied"}
      </p>
      <div className="flex flex-wrap items-end gap-2">
        <div>
          <label className="field-label" htmlFor="delay-minutes">
            Hold for (minutes)
          </label>
          <input
            id="delay-minutes"
            type="number"
            min={0}
            max={10080}
            className="field w-32"
            value={minutes}
            onChange={(changeEvent) => setMinutes(changeEvent.target.value)}
          />
        </div>
        <ReasonInput
          id="delay-reason"
          reason={reason}
          setReason={setReason}
          placeholder="Why this delay?"
        />
        <button type="button" className="btn-primary" disabled={!valid} onClick={() => update.mutate()}>
          Set delay
        </button>
      </div>
    </section>
  );
}

function WeaponSection({
  eventId,
  associations,
  catalog,
  onDone,
  onError,
}: {
  eventId: string;
  associations: {
    association_id: string;
    weapon_id: string;
    name: string;
    confidence: number;
    identification_status: string;
    mention_text: string | null;
  }[];
  catalog: { id: string; name: string; category: string }[];
  onDone: () => void;
  onError: (error: unknown) => void;
}) {
  const [weaponId, setWeaponId] = useState("");
  const [confidence, setConfidence] = useState("0.5");

  const associate = useMutation({
    mutationFn: () => adminApi.associateWeapon(eventId, weaponId, Number(confidence)),
    onSuccess: onDone,
    onError,
  });

  const remove = useMutation({
    mutationFn: (associationId: string) => adminApi.removeWeapon(eventId, associationId),
    onSuccess: onDone,
    onError,
  });

  return (
    <section className="panel p-4">
      <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-ink-muted">
        Weapon candidates
      </h2>

      <ul className="mb-3 space-y-2">
        {associations.map((association) => (
          <li
            key={association.association_id}
            className="flex items-center justify-between gap-2 rounded border border-surface-border p-2"
          >
            <div>
              <p className="text-sm">{association.name}</p>
              <p className="text-xs text-ink-muted">
                {association.identification_status.replace(/_/g, " ").toLowerCase()} ·{" "}
                {(association.confidence * 100).toFixed(0)}%
                {association.mention_text ? ` · matched “${association.mention_text}”` : ""}
              </p>
            </div>
            <button
              type="button"
              className="btn px-2 py-1 text-xs"
              onClick={() => remove.mutate(association.association_id)}
            >
              Remove
            </button>
          </li>
        ))}
        {associations.length === 0 && (
          <li className="text-sm text-ink-muted">No weapon candidates associated.</li>
        )}
      </ul>

      <div className="flex flex-wrap items-end gap-2">
        <div className="min-w-[240px] flex-1">
          <label className="field-label" htmlFor="weapon-select">
            Add a candidate from the catalog
          </label>
          <select
            id="weapon-select"
            className="field"
            value={weaponId}
            onChange={(event) => setWeaponId(event.target.value)}
          >
            <option value="">Select a system…</option>
            {catalog.map((weapon) => (
              <option key={weapon.id} value={weapon.id}>
                {weapon.name} ({weapon.category})
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="field-label" htmlFor="weapon-confidence">
            Confidence (max 0.9)
          </label>
          <input
            id="weapon-confidence"
            type="number"
            min={0}
            max={0.9}
            step={0.05}
            className="field w-28"
            value={confidence}
            onChange={(event) => setConfidence(event.target.value)}
          />
        </div>
        <button
          type="button"
          className="btn-primary"
          disabled={!weaponId}
          onClick={() => associate.mutate()}
        >
          Associate
        </button>
      </div>

      <p className="mt-2 text-xs text-ink-muted">
        Confidence is capped below 1.0 by design: an association is always a candidate
        identification, never a confirmation.
      </p>
    </section>
  );
}
