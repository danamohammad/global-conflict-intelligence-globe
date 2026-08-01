import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Methodology",
  description:
    "How reports are collected, how sources are evaluated, how confidence is calculated, and what the platform deliberately does not do.",
};

export default function MethodologyPage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="text-xl font-semibold">Methodology</h1>
      <p className="mt-2 text-sm text-ink-muted">
        This page describes exactly how an event on this platform comes to exist and what its
        labels mean. It is linked from every event page, because a confidence score without its
        method is just a number that invites over-trust.
      </p>

      <div className="prose-doc mt-6">
        <h2>1. How reports are collected</h2>
        <p>
          Reports are gathered from lawful public sources: RSS and Atom feeds from news
          organisations, the GDELT public article index, and manual entry by analysts. Additional
          connectors exist for public social and structured-data sources; each is disabled until its
          credentials and licence terms have been reviewed, and its live state is shown on the{" "}
          <Link href="/status">status page</Link>.
        </p>
        <p>
          Collectors respect rate limits, use conditional requests where the publisher supports
          them, and do not bypass paywalls, access controls or platform protections. We store the
          title, URL, publisher, timestamp, a short excerpt and a content hash — not full article
          text.
        </p>

        <h2>2. How reports become events</h2>
        <p>Each report passes through a fixed sequence of stages:</p>
        <ul>
          <li>Text is sanitised and normalised, including Arabic-script and digit folding.</li>
          <li>
            A deterministic keyword classifier decides whether the report is conflict-relevant.
            Irrelevant reports stop here.
          </li>
          <li>
            Entities and claims are extracted: places, weapon mentions, casualty and damage claims,
            attribution phrases, hedging language, denials and retractions.
          </li>
          <li>The report is assigned an event type from the published taxonomy.</li>
          <li>It is geolocated, with an explicit accuracy radius (see below).</li>
          <li>
            It is clustered with existing events that match on time, place, type and text
            similarity, or a new event is created.
          </li>
          <li>The event&rsquo;s confidence score is recalculated from all its reports.</li>
        </ul>
        <p>
          All of this runs on deterministic rules and dictionaries by default. No language model is
          required, and no model output alone can mark an event confirmed.
        </p>

        <h2>3. How copied reporting is detected</h2>
        <p>
          Counting articles overstates corroboration: one wire story republished by twenty outlets
          is one source, not twenty. Reports attached to an event are grouped into{" "}
          <strong>independent source families</strong> by publisher host and by near-duplicate text
          detection (word-shingle overlap and identical headlines). Reports in the same family count
          once.
        </p>
        <p>
          Each event page shows the resulting graph, so you can see which reports the platform
          treated as copies and disagree with it if you think it is wrong.
        </p>

        <h2>4. How confidence is calculated</h2>
        <p>The 0–100 score is a weighted sum of components, minus explicit penalties:</p>
        <ul>
          <li>Independent source diversity — 30%</li>
          <li>Geographic evidence quality — 20%</li>
          <li>Temporal consistency between reports — 15%</li>
          <li>Media evidence — 10%</li>
          <li>Sensor corroboration — 10%</li>
          <li>Official acknowledgement — 10%</li>
          <li>Analyst review — 5%</li>
        </ul>
        <p>
          Penalties are subtracted for named problems: a single anonymous source, circular
          reporting, heavy hedging, a public denial, a retracted or satirical source, casualty
          figures with no attribution, location or timestamp inconsistency, reused or suspected
          synthetic media, and contradictory sensor data.
        </p>
        <p>
          Every event page lists the exact components, weights and penalties that produced its
          score. <strong>The score never sets an event&rsquo;s status.</strong> It ranks what a human
          reviewer should look at first.
        </p>

        <h2>5. Reported versus confirmed</h2>
        <p>Status is a separate, human-set judgement:</p>
        <ul>
          <li>
            <strong>Reported, unconfirmed</strong> — at least one source said this. Nothing more.
          </li>
          <li>
            <strong>Developing</strong> — reporting is still arriving; details will change.
          </li>
          <li>
            <strong>Probable</strong> — several indications agree, short of corroboration.
          </li>
          <li>
            <strong>Corroborated</strong> — independent sources agree and an analyst has reviewed it.
          </li>
          <li>
            <strong>Disputed</strong> — sources contradict each other, or a party has denied it.
          </li>
          <li>
            <strong>Retracted</strong> — withdrawn, and kept visible so the error stays on the
            record.
          </li>
        </ul>
        <p>
          A government, military, activist or media statement is always shown as that statement,
          attributed to whoever made it. The platform does not convert a claim into an
          unattributed fact.
        </p>

        <h2>6. Location uncertainty</h2>
        <p>
          Every located event carries an accuracy radius, and the map draws it. Resolution order,
          from most to least precise:
        </p>
        <ul>
          <li>Coordinates stated explicitly in the source (±500 m)</li>
          <li>A named place matched to the gazetteer (±10 km)</li>
          <li>An administrative area (±50 km)</li>
          <li>A country centroid (±250 km) — a last resort, not a location</li>
        </ul>
        <p>
          A vague phrase is never resolved to a falsely exact point; the radius widens instead. When
          nothing can be matched, the event has no coordinates at all. Coordinates are never
          fabricated.
        </p>

        <h2>7. Weapon identification uncertainty</h2>
        <p>
          Weapon associations are produced by matching source wording against a catalog of names and
          aliases. They are <strong>candidates</strong>, each with the phrase that triggered them.
          The platform does not upgrade a candidate to a confirmed identification, and an
          unidentified weapon stays unidentified rather than being guessed.
        </p>
        <p>
          Catalog specifications are source-reported. Where publications disagree, both figures are
          kept — never averaged — and no unpublished performance is calculated.
        </p>

        <h2>8. Limits of sensor and tracking data</h2>
        <ul>
          <li>
            <strong>Thermal anomalies</strong> indicate heat, not attacks. Satellites pass
            infrequently, report with delay, and see fires of every kind. A hotspot is only ever
            supporting evidence, never proof.
          </li>
          <li>
            <strong>AIS (maritime)</strong> can be switched off, delayed, spoofed or simply out of
            receiver range. Absence of a vessel means nothing.
          </li>
          <li>
            <strong>ADS-B (aviation)</strong> coverage is incomplete and skewed to where receivers
            are. An unidentified aircraft is not evidence of a military aircraft.
          </li>
        </ul>

        <h2>9. Publication delays and coarsening</h2>
        <p>
          Where a report may describe an active military platform position, the location is snapped
          to a coarse grid and publication is delayed by at least 60 minutes. Heading, speed and any
          notion of predicted course are never published. This is a deliberate reduction in
          precision and timeliness, applied because the alternative could contribute to harm.
        </p>

        <h2>10. Corrections and retractions</h2>
        <p>
          Corrections are recorded with the old value, the new value, the reason and who made the
          change, and they stay public permanently. Retracted events remain visible and clearly
          marked rather than being deleted — see <Link href="/corrections">Corrections</Link>.
        </p>

        <h2>11. What this platform will not do</h2>
        <ul>
          <li>No targeting, strike planning, or trajectory, apogee or interception calculations.</li>
          <li>No prediction of where any platform will travel next.</li>
          <li>No tracking of individual people.</li>
          <li>
            No precise live positions of concealed or active military aircraft, vessels or vehicles.
          </li>
          <li>
            No weapon fabrication information, and no guidance on evading radar, air defence or
            surveillance.
          </li>
          <li>No identification of private individuals or private homes from media.</li>
        </ul>

        <h2>12. Reporting an error</h2>
        <p>
          If an event is wrong, see <Link href="/corrections">Corrections</Link> for how to report
          it and what happens next.
        </p>
      </div>
    </div>
  );
}
