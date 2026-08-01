import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="border-t border-surface-border bg-surface-raised px-4 py-6 text-xs text-ink-muted">
      <div className="mx-auto flex max-w-[1800px] flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="max-w-2xl space-y-2">
          <p>
            <strong className="text-ink">Global Conflict Intelligence Globe</strong> aggregates
            publicly available reports about conflict and security incidents. It is a historical and
            near-real-time record, not an operational system.
          </p>
          <p>
            Events are <strong className="text-ink">reported claims</strong> unless their status says
            otherwise. Location markers carry an accuracy radius; a point is not a precise location.
            Sensitive locations are delayed and coarsened by policy.
          </p>
          <p>
            Found an error?{" "}
            <Link href="/corrections" className="underline hover:text-ink">
              See how corrections work
            </Link>
            .
          </p>
        </div>

        <nav aria-label="Footer">
          <ul className="grid grid-cols-2 gap-x-6 gap-y-1">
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
        </nav>
      </div>
    </footer>
  );
}
