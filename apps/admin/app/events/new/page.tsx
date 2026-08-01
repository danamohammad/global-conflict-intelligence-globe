"use client";

import { useMutation } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { adminApi } from "@/lib/api";

const DOMAINS = [
  "unclassified",
  "airstrike",
  "shelling",
  "drone_activity",
  "ground_engagement",
  "naval_incident",
  "air_defense",
  "cyber_incident",
  "humanitarian",
  "diplomatic",
  "civil_unrest",
];

export default function NewEventPage() {
  const router = useRouter();
  const [title, setTitle] = useState("");
  const [summary, setSummary] = useState("");
  const [domain, setDomain] = useState("unclassified");
  const [eventTime, setEventTime] = useState("");
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [radius, setRadius] = useState("10000");
  const [sourceUrls, setSourceUrls] = useState("");
  const [isSynthetic, setIsSynthetic] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const create = useMutation({
    mutationFn: () =>
      adminApi.createEvent({
        title,
        summary,
        domain,
        event_time: eventTime ? new Date(eventTime).toISOString() : null,
        latitude: latitude === "" ? null : Number(latitude),
        longitude: longitude === "" ? null : Number(longitude),
        accuracy_radius_m: Number(radius) || 0,
        source_urls: sourceUrls
          .split("\n")
          .map((line) => line.trim())
          .filter(Boolean),
        is_synthetic: isSynthetic,
      }),
    onSuccess: (event) => router.push(`/events/${event.id}`),
    onError: (caught) =>
      setError(caught instanceof Error ? caught.message : "Could not create the event."),
  });

  const valid = title.trim().length >= 3 && summary.trim().length >= 3;

  return (
    <div className="max-w-2xl space-y-4">
      <h1 className="text-lg font-semibold">Create an event manually</h1>
      <p className="text-sm text-ink-muted">
        Manually created events start unpublished with status UNCONFIRMED. They still need approval
        before anything appears publicly.
      </p>

      {error && (
        <p role="alert" className="rounded border border-red-500/50 bg-red-500/10 p-3 text-sm text-red-200">
          {error}
        </p>
      )}

      <form
        className="space-y-4"
        onSubmit={(formEvent) => {
          formEvent.preventDefault();
          create.mutate();
        }}
      >
        <div>
          <label className="field-label" htmlFor="title">
            Title
          </label>
          <input
            id="title"
            className="field"
            required
            value={title}
            onChange={(event) => setTitle(event.target.value)}
          />
        </div>

        <div>
          <label className="field-label" htmlFor="summary">
            Neutral summary
          </label>
          <textarea
            id="summary"
            className="field"
            rows={4}
            required
            value={summary}
            onChange={(event) => setSummary(event.target.value)}
          />
          <p className="mt-1 text-xs text-ink-muted">
            Describe what was reported and who reported it. Do not assert anything the sources do
            not.
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          <div>
            <label className="field-label" htmlFor="domain">
              Event type
            </label>
            <select
              id="domain"
              className="field w-auto"
              value={domain}
              onChange={(event) => setDomain(event.target.value)}
            >
              {DOMAINS.map((value) => (
                <option key={value} value={value}>
                  {value}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="field-label" htmlFor="event-time">
              Event time (UTC)
            </label>
            <input
              id="event-time"
              type="datetime-local"
              className="field w-auto"
              value={eventTime}
              onChange={(event) => setEventTime(event.target.value)}
            />
          </div>
        </div>

        <fieldset className="rounded border border-surface-border p-3">
          <legend className="px-1 text-xs uppercase tracking-wide text-ink-muted">Location</legend>
          <div className="flex flex-wrap gap-3">
            <div>
              <label className="field-label" htmlFor="latitude">
                Latitude
              </label>
              <input
                id="latitude"
                className="field w-32"
                value={latitude}
                onChange={(event) => setLatitude(event.target.value)}
              />
            </div>
            <div>
              <label className="field-label" htmlFor="longitude">
                Longitude
              </label>
              <input
                id="longitude"
                className="field w-32"
                value={longitude}
                onChange={(event) => setLongitude(event.target.value)}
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
                onChange={(event) => setRadius(event.target.value)}
              />
            </div>
          </div>
          <p className="mt-2 text-xs text-ink-muted">
            Leave the coordinates blank if you cannot establish a location. An empty location is
            honest; a guessed one is not.
          </p>
        </fieldset>

        <div>
          <label className="field-label" htmlFor="sources">
            Source URLs (one per line)
          </label>
          <textarea
            id="sources"
            className="field"
            rows={3}
            value={sourceUrls}
            onChange={(event) => setSourceUrls(event.target.value)}
            placeholder="https://example.org/report"
          />
        </div>

        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={isSynthetic}
            onChange={(event) => setIsSynthetic(event.target.checked)}
          />
          <span>Mark as a synthetic test fixture</span>
        </label>

        <button type="submit" className="btn-primary" disabled={!valid || create.isPending}>
          {create.isPending ? "Creating…" : "Create event"}
        </button>
      </form>
    </div>
  );
}
