"use client";

import Link from "next/link";
import { useParams } from "next/navigation";

import { EventDetailPanel } from "@/components/EventDetailPanel";

export default function EventPage() {
  const params = useParams<{ id: string }>();
  const id = params?.id;

  if (!id) {
    return <p className="p-8 text-sm text-ink-muted">No event specified.</p>;
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <nav className="mb-4 text-xs text-ink-muted" aria-label="Breadcrumb">
        <Link href="/events" className="underline hover:text-ink">
          Events
        </Link>
        <span aria-hidden="true"> / </span>
        <span>Event detail</span>
      </nav>

      <div className="panel overflow-hidden">
        <EventDetailPanel eventId={id} />
      </div>

      <p className="mt-4 text-xs text-ink-muted">
        Something wrong with this record?{" "}
        <Link href="/corrections" className="underline">
          How to report an error
        </Link>
      </p>
    </div>
  );
}
