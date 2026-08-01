import Link from "next/link";

import { HomeStatistics } from "@/components/HomeStatistics";

export default function HomePage() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-10">
      <section className="mb-10">
        <h1 className="text-2xl font-semibold sm:text-3xl">
          Global Conflict Intelligence Globe
        </h1>
        <p className="mt-3 max-w-3xl text-sm leading-relaxed text-ink-muted">
          A public-source record of reported military, conflict and security incidents, placed on an
          interactive 3D Earth. Every event carries the evidence behind it: which sources reported
          it, how many of those sources were genuinely independent, how precisely it could be
          located, and what the platform still does not know.
        </p>

        <div className="mt-6 flex flex-wrap gap-3">
          <Link href="/globe" className="btn-primary">
            Open the globe
          </Link>
          <Link href="/events" className="btn">
            Browse events
          </Link>
          <Link href="/methodology" className="btn">
            How this works
          </Link>
        </div>
      </section>

      <section className="mb-10">
        <h2 className="mb-3 text-lg font-semibold">Current coverage</h2>
        <HomeStatistics />
      </section>

      <section className="mb-10 grid gap-4 sm:grid-cols-3">
        <Card
          title="Reported is not confirmed"
          body="Most reports are one account of an event. Each one keeps its status and a confidence score with a full, readable explanation of how that score was reached."
        />
        <Card
          title="Copies are not corroboration"
          body="Reports are grouped into independent source families. Twenty outlets republishing one wire story count as one source, not twenty."
        />
        <Card
          title="Uncertainty is shown, not hidden"
          body="Every location carries an accuracy radius. When a report only narrows things down to a country, the map says so instead of dropping a precise pin."
        />
      </section>

      <section className="panel p-4">
        <h2 className="mb-2 text-base font-semibold">What this platform is not</h2>
        <ul className="space-y-1 text-sm text-ink-muted">
          <li>
            It is not an operational or targeting system, and contains no strike planning, trajectory
            or interception calculations.
          </li>
          <li>
            It does not track individual people, and does not publish precise live positions of
            military aircraft, vessels or vehicles.
          </li>
          <li>
            It does not predict where anything will go next. It records what public sources have
            already reported.
          </li>
        </ul>
        <p className="mt-3 text-sm">
          <Link href="/about" className="underline">
            Read the full scope and safety policy
          </Link>
        </p>
      </section>
    </div>
  );
}

function Card({ title, body }: { title: string; body: string }) {
  return (
    <div className="panel p-4">
      <h3 className="mb-2 text-sm font-semibold">{title}</h3>
      <p className="text-sm text-ink-muted">{body}</p>
    </div>
  );
}
