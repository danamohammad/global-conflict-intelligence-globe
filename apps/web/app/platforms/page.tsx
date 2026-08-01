"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";

import { api } from "@/lib/api";

export default function PlatformsPage() {
  const query = useQuery({ queryKey: ["platforms"], queryFn: api.listPlatforms });

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <h1 className="mb-2 text-xl font-semibold">Military platforms</h1>
      <p className="mb-6 max-w-2xl text-sm text-ink-muted">
        Aircraft, vessels, armoured vehicles and air-defence systems referenced by public reports.
        Entries are informational and source-attributed, and carry no operational guidance. The
        platform never publishes precise live positions of any of these.
      </p>

      {query.isLoading && <p className="text-sm text-ink-muted">Loading…</p>}

      {query.data?.length === 0 && (
        <p className="panel p-4 text-sm text-ink-muted">
          No platform entries in the catalog yet.
        </p>
      )}

      <ul className="grid gap-3 sm:grid-cols-2">
        {(query.data ?? []).map((platform) => (
          <li key={platform.id} className="panel p-4">
            <h2 className="text-sm font-medium">
              <Link href={`/weapons/${platform.id}`} className="hover:underline">
                {platform.name}
              </Link>
            </h2>
            <p className="mt-1 text-xs text-ink-muted">Category: {platform.category}</p>
          </li>
        ))}
      </ul>
    </div>
  );
}
