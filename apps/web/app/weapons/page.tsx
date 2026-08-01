"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";

import { api } from "@/lib/api";

export default function WeaponsPage() {
  const [search, setSearch] = useState("");

  const query = useQuery({
    queryKey: ["weapons", search],
    queryFn: () => api.listWeapons(search ? { search } : undefined),
  });

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <h1 className="mb-2 text-xl font-semibold">Weapon and platform catalog</h1>

      <div className="mb-6 rounded border border-amber-500/40 bg-amber-500/10 p-3 text-sm text-amber-200">
        <p className="font-medium">This catalog is informational and source-based.</p>
        <p className="mt-1 text-xs">
          It records what public sources have published, with the citation attached. Where sources
          disagree, both values are kept rather than averaged. It contains no fabrication or
          assembly information, no employment guidance, and no analysis of how to defeat any
          system. Fields with no reliable public source are left empty rather than estimated.
        </p>
      </div>

      <div className="mb-4">
        <label className="field-label" htmlFor="weapon-search">
          Search the catalog
        </label>
        <input
          id="weapon-search"
          type="search"
          className="field max-w-sm"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="System name"
        />
      </div>

      {query.isLoading && <p className="text-sm text-ink-muted">Loading catalog…</p>}

      {query.data?.length === 0 && (
        <p className="panel p-4 text-sm text-ink-muted">No catalog entries match that search.</p>
      )}

      <ul className="grid gap-3 sm:grid-cols-2">
        {(query.data ?? []).map((weapon) => (
          <li key={weapon.id} className="panel p-4">
            <h2 className="text-sm font-medium">
              <Link href={`/weapons/${weapon.id}`} className="hover:underline">
                {weapon.name}
              </Link>
            </h2>
            <p className="mt-1 text-xs text-ink-muted">Category: {weapon.category}</p>
            {weapon.source_citation ? (
              <p className="mt-2 line-clamp-3 text-xs text-ink-muted">{weapon.source_citation}</p>
            ) : (
              <p className="mt-2 text-xs italic text-ink-muted">No public citation recorded yet.</p>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
