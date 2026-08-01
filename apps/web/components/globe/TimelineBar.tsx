"use client";

import { useEffect, useRef, useState } from "react";

import { formatUtc } from "@/lib/format";
import type { MapEvent } from "@/lib/types";

interface Props {
  events: MapEvent[];
  onSelectEvent: (id: string) => void;
  selectedEventId: string | null;
}

const SPEEDS = [1, 2, 5, 10];

/**
 * Historical playback across the events currently in view.
 *
 * Playback walks the loaded set in time order rather than animating a clock:
 * with an event stream this sparse, stepping event-by-event is both clearer to
 * read and honest about the fact that nothing is being interpolated between
 * observations.
 */
export function TimelineBar({ events, onSelectEvent, selectedEventId }: Props) {
  const ordered = [...events]
    .filter((event) => event.event_time)
    .sort(
      (a, b) => new Date(a.event_time!).getTime() - new Date(b.event_time!).getTime()
    );

  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(2);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // Keep the scrubber in range when the filtered set changes underneath it.
  useEffect(() => {
    setIndex((current) => Math.min(current, Math.max(ordered.length - 1, 0)));
  }, [ordered.length]);

  useEffect(() => {
    if (!playing || ordered.length === 0) return;

    timerRef.current = setInterval(() => {
      setIndex((current) => {
        const next = current + 1;
        if (next >= ordered.length) {
          setPlaying(false);
          return current;
        }
        onSelectEvent(ordered[next].id);
        return next;
      });
    }, 1200 / speed);

    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [playing, speed, ordered, onSelectEvent]);

  if (ordered.length === 0) {
    return (
      <div className="border-t border-surface-border bg-surface-raised px-4 py-2 text-xs text-ink-muted">
        No timestamped events in the current view.
      </div>
    );
  }

  const current = ordered[Math.min(index, ordered.length - 1)];

  const step = (delta: number) => {
    const next = Math.max(0, Math.min(ordered.length - 1, index + delta));
    setIndex(next);
    onSelectEvent(ordered[next].id);
  };

  return (
    <div className="border-t border-surface-border bg-surface-raised px-4 py-2">
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-1">
          <button
            type="button"
            className="btn px-2 py-1"
            onClick={() => step(-1)}
            disabled={index === 0}
            aria-label="Previous event"
          >
            ◀
          </button>
          <button
            type="button"
            className="btn px-3 py-1"
            onClick={() => setPlaying((value) => !value)}
            aria-label={playing ? "Pause playback" : "Play through events in time order"}
          >
            {playing ? "❚❚ Pause" : "▶ Play"}
          </button>
          <button
            type="button"
            className="btn px-2 py-1"
            onClick={() => step(1)}
            disabled={index >= ordered.length - 1}
            aria-label="Next event"
          >
            ▶
          </button>
        </div>

        <label className="flex items-center gap-2 text-xs text-ink-muted">
          <span>Speed</span>
          <select
            className="field w-auto py-0.5 text-xs"
            value={speed}
            onChange={(event) => setSpeed(Number(event.target.value))}
          >
            {SPEEDS.map((value) => (
              <option key={value} value={value}>
                {value}×
              </option>
            ))}
          </select>
        </label>

        <div className="flex min-w-[220px] flex-1 items-center gap-2">
          <label className="sr-only" htmlFor="timeline-scrubber">
            Timeline position
          </label>
          <input
            id="timeline-scrubber"
            type="range"
            min={0}
            max={ordered.length - 1}
            value={Math.min(index, ordered.length - 1)}
            onChange={(event) => {
              const next = Number(event.target.value);
              setIndex(next);
              onSelectEvent(ordered[next].id);
            }}
            className="w-full"
            aria-valuetext={formatUtc(current.event_time)}
          />
          <span className="whitespace-nowrap font-mono text-xs text-ink-muted">
            {index + 1}/{ordered.length}
          </span>
        </div>

        <p className="whitespace-nowrap text-xs text-ink-muted" aria-live="polite">
          {formatUtc(current.event_time)}
          {selectedEventId === current.id ? " · selected" : ""}
        </p>
      </div>
    </div>
  );
}
