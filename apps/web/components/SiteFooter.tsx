import Link from "next/link";

import { HUB_URL, OPERATOR, SIBLING_PLATFORMS } from "@/lib/platforms";

export function SiteFooter() {
  const year = new Date().getUTCFullYear();
  const bazaar = SIBLING_PLATFORMS[0];

  return (
    <footer className="border-t border-surface-border bg-surface-raised py-7 text-xs text-ink-muted">
      <div className="wrap flex flex-col gap-5 sm:flex-row sm:items-start sm:justify-between">
        <div className="max-w-2xl space-y-2">
          <p>
            <strong className="text-ink">Global Conflict Intelligence Globe</strong>{" "}
            aggregates publicly available reports about conflict and security incidents. It
            is a historical and near-real-time record, not an operational system.
          </p>
          <p>
            Events are <strong className="text-ink">reported claims</strong> unless their
            status says otherwise. Location markers carry an accuracy radius; a point is
            not a precise location. Sensitive locations are delayed and coarsened by
            policy.
          </p>
          <p>
            Found an error?{" "}
            <Link href="/corrections" className="underline hover:text-ink">
              See how corrections work
            </Link>
            .
          </p>
        </div>

        <nav aria-label="Footer" className="shrink-0">
          <div className="grid grid-cols-2 gap-x-8 gap-y-1">
            <div>
              <h2 className="mb-1.5 text-[0.85rem] font-semibold uppercase tracking-wide text-ink">
                This platform
              </h2>
              <ul className="space-y-1">
                <li>
                  <Link href="/methodology" className="underline hover:text-ink">
                    Methodology
                  </Link>
                </li>
                <li>
                  <Link href="/sources" className="underline hover:text-ink">
                    Sources
                  </Link>
                </li>
                <li>
                  <Link href="/corrections" className="underline hover:text-ink">
                    Corrections
                  </Link>
                </li>
                <li>
                  <Link href="/status" className="underline hover:text-ink">
                    System status
                  </Link>
                </li>
                <li>
                  <Link href="/api-docs" className="underline hover:text-ink">
                    API
                  </Link>
                </li>
                <li>
                  <Link href="/about" className="underline hover:text-ink">
                    About
                  </Link>
                </li>
              </ul>
            </div>

            <div>
              <h2 className="mb-1.5 text-[0.85rem] font-semibold uppercase tracking-wide text-ink">
                Also by the operator
              </h2>
              <ul className="space-y-1">
                <li>
                  <a href={HUB_URL} className="underline hover:text-ink">
                    dana-edu.pp.ua
                  </a>
                </li>
                <li>
                  <a href={bazaar.href} className="underline hover:text-ink">
                    {bazaar.name} ↗
                  </a>
                </li>
                <li>
                  <a href={OPERATOR.overviewUrl} className="underline hover:text-ink">
                    Platform overview ↗
                  </a>
                </li>
              </ul>
            </div>
          </div>
        </nav>
      </div>

      <div className="wrap mt-5 border-t border-surface-border pt-4">
        <p className="m-0">
          © {year} {OPERATOR.name}. Operated as a neutral public-source record. Source
          material remains the property of its publishers; this platform stores metadata
          and short excerpts, never full reproductions, and links to the original in every
          case.
        </p>
      </div>
    </footer>
  );
}
