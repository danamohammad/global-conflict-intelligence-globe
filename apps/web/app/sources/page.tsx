"use client";

import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";

export default function SourcesPage() {
  const query = useQuery({ queryKey: ["sources"], queryFn: api.listSources });

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <h1 className="mb-2 text-xl font-semibold">Sources</h1>
      <p className="mb-6 max-w-2xl text-sm text-ink-muted">
        Outlets and feeds this platform reads. Listing a source is not an endorsement of it: a
        source&rsquo;s reliability tier affects how its reports are weighed, and reports from any
        source still have to survive corroboration checks.
      </p>

      <div className="mb-6 panel p-4 text-sm">
        <h2 className="mb-2 font-semibold">What is stored</h2>
        <ul className="space-y-1 text-ink-muted">
          <li>Title, URL, publisher, author where available, and publication date</li>
          <li>A short excerpt and a content hash — never full article text</li>
          <li>The structured claims extracted from the report</li>
        </ul>
        <p className="mt-2 text-ink-muted">
          Full copyrighted articles are not stored or republished. Original sources are always
          linked so readers can go to the publisher directly.
        </p>
      </div>

      {query.isLoading && <p className="text-sm text-ink-muted">Loading…</p>}

      {query.data?.length === 0 && (
        <p className="panel p-4 text-sm text-ink-muted">No sources are registered yet.</p>
      )}

      {query.data && query.data.length > 0 && (
        <div className="panel overflow-x-auto">
          <table className="w-full text-sm">
            <caption className="sr-only">Registered sources</caption>
            <thead>
              <tr className="text-left text-xs uppercase tracking-wide text-ink-muted">
                <th scope="col" className="px-4 py-2">
                  Name
                </th>
                <th scope="col" className="px-4 py-2">
                  Type
                </th>
                <th scope="col" className="px-4 py-2">
                  Reliability tier
                </th>
                <th scope="col" className="px-4 py-2">
                  Status
                </th>
              </tr>
            </thead>
            <tbody>
              {query.data.map((source) => (
                <tr key={source.id} className="border-t border-surface-border">
                  <td className="px-4 py-2">
                    {source.url ? (
                      <a
                        href={source.url}
                        target="_blank"
                        rel="noopener noreferrer nofollow"
                        className="underline"
                      >
                        {source.name}
                      </a>
                    ) : (
                      source.name
                    )}
                  </td>
                  <td className="px-4 py-2 text-ink-muted">{source.source_type}</td>
                  <td className="px-4 py-2 text-ink-muted">
                    {source.reliability_tier ?? "unrated"}
                  </td>
                  <td className="px-4 py-2 text-ink-muted">
                    {source.is_active ? "Active" : "Paused"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
