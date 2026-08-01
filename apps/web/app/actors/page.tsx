"use client";

import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";

export default function ActorsPage() {
  const query = useQuery({ queryKey: ["actors"], queryFn: api.listActors });

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="mb-2 text-xl font-semibold">Actor registry</h1>
      <p className="mb-6 max-w-2xl text-sm text-ink-muted">
        Categories of actor referenced in reporting, with the alias forms used to recognise them in
        source text. Actors are recorded as <em>reported</em> participants; naming an actor here is
        not an attribution of responsibility for any event.
      </p>

      {query.isLoading && <p className="text-sm text-ink-muted">Loading…</p>}

      {query.data?.length === 0 && (
        <p className="panel p-4 text-sm text-ink-muted">No actors are registered yet.</p>
      )}

      <ul className="space-y-2">
        {(query.data ?? []).map((actor) => (
          <li key={actor.id} className="panel p-3">
            <h2 className="text-sm font-medium">{actor.name}</h2>
            <p className="text-xs text-ink-muted">Type: {actor.actor_type.replace(/_/g, " ")}</p>
            {actor.aliases.length > 0 && (
              <p className="mt-1 text-xs text-ink-muted">Recognised as: {actor.aliases.join(", ")}</p>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
