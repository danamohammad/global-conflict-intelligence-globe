import type { Metadata } from "next";

import { EventFeed } from "@/components/EventFeed";

export const metadata: Metadata = {
  title: "Events",
  description: "Browse publicly reported conflict and security events by status, type and time.",
};

export default function EventsPage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <h1 className="mb-2 text-xl font-semibold">Event feed</h1>
      <p className="mb-6 max-w-3xl text-sm text-ink-muted">
        Every entry is a report from public sources. Check the status and confidence before drawing
        any conclusion from it.
      </p>
      <EventFeed />
    </div>
  );
}
