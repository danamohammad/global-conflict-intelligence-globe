"use client";

import Link from "next/link";

import { LOCALES, translationCoverage, type LocaleCode } from "@/lib/i18n";

export default function AboutPage() {
  const coverage = translationCoverage();

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="text-xl font-semibold">About</h1>

      <div className="prose-doc mt-4">
        <p>
          The Global Conflict Intelligence Globe collects publicly available reports about military,
          conflict and security incidents, turns them into structured geographic events, and shows
          them on an interactive 3D Earth with the uncertainty attached.
        </p>
        <p>
          It is built around one idea: a report is not a fact. Most of the interface exists to keep
          that distinction visible — statuses, confidence explanations, source-independence graphs
          and accuracy radii are all there so a reader can see how much is actually known.
        </p>

        <h2>Scope</h2>
        <p>
          The platform is global. It supports land, air, maritime, space, cyber and multi-domain
          events for every country and non-state actor. It is not built around any particular
          conflict or country; the default map region is a configuration value, nothing more.
        </p>

        <h2>What it deliberately does not do</h2>
        <p>
          This is a historical and near-real-time public-source record, not an operational system.
          It contains no target recommendations, strike planning, ballistic or interception
          calculations, weapon construction information, or guidance for evading detection. It does
          not track individuals, does not publish precise live positions of active military
          platforms, and does not predict where anything will go next.
        </p>
        <p>
          Where a report might describe an active military position, the location is coarsened to a
          grid and held for at least an hour before publication. That is a deliberate loss of
          precision and timeliness.
        </p>

        <h2>Data and licensing</h2>
        <p>
          Source titles, URLs, publishers, timestamps and short excerpts are stored — never full
          copyrighted articles. Every event links back to its original sources. Exports carry
          attribution, status, confidence and accuracy so the data cannot be silently stripped of
          its caveats.
        </p>

        <h2>Language support</h2>
        <p>
          The interface is complete in English. Arabic, Kurdish Sorani and Persian have the
          navigation and core safety notices translated, with right-to-left layout support. Any
          untranslated string falls back to English rather than showing a blank.
        </p>
        <table>
          <thead>
            <tr>
              <th>Language</th>
              <th>Coverage</th>
            </tr>
          </thead>
          <tbody>
            {(Object.keys(LOCALES) as LocaleCode[]).map((code) => (
              <tr key={code}>
                <td>
                  {LOCALES[code].name} ({LOCALES[code].nativeName})
                </td>
                <td>{Math.round(coverage[code] * 100)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p>
          Source text is preserved in its original language and is never overwritten by a
          translation.
        </p>

        <h2>Accessibility</h2>
        <p>
          Status is always conveyed by a text label and a symbol, never by colour alone. The globe
          has a text-equivalent list view, which is also what loads automatically when a device
          cannot run WebGL. Controls are keyboard reachable with visible focus, and there is a
          reduce-motion setting alongside the layer controls.
        </p>

        <h2>Further reading</h2>
        <ul>
          <li>
            <Link href="/methodology">Methodology</Link> — how events are built and scored
          </li>
          <li>
            <Link href="/sources">Sources</Link> — what is collected and what is stored
          </li>
          <li>
            <Link href="/corrections">Corrections</Link> — how errors are handled
          </li>
          <li>
            <Link href="/status">Status</Link> — what is actually running
          </li>
          <li>
            <Link href="/api-docs">API</Link> — programmatic access
          </li>
        </ul>
      </div>
    </div>
  );
}
