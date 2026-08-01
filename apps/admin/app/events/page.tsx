"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";

import { adminApi } from "@/lib/api";

const STATUSES = [
  "",
  "UNCONFIRMED",
  "DEVELOPING",
  "PROBABLE",
  "CONFIRMED",
  "DISPUTED",
  "RETRACTED",
  "ARCHIVED",
];

export default function AllEventsPage() {
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  const params = new URLSearchParams();
  if (status) params.set("status", status);
  if (search) params.set("search", search);
  params.set("page", String(page));
  params.set("page_size", "50");

  const query = useQuery({
    queryKey: ["admin-events", status, search, page],
    queryFn: () => adminApi.listEvents(`?${params.toString()}`),
  });

  return (
    <div className="space-y-4">
      <h1 className="text-lg font-semibold">All events</h1>
      <p className="text-sm text-ink-muted">
        Includes unpublished and archived events, which are not visible on the public site.
      </p>

      <div className="flex flex-wrap gap-3">
        <div>
          <label className="field-label" htmlFor="status-filter">
            Status
          </label>
          <select
            id="status-filter"
            className="field w-auto"
            value={status}
            onChange={(event) => {
              setStatus(event.target.value);
              setPage(1);
            }}
          >
            {STATUSES.map((value) => (
              <option key={value} value={value}>
                {value || "All"}
              </option>
            ))}
          </select>
        </div>
        <div className="min-w-[240px] flex-1">
          <label className="field-label" htmlFor="search-filter">
            Search
          </label>
          <input
            id="search-filter"
            type="search"
            className="field"
            value={search}
            onChange={(event) => {
              setSearch(event.target.value);
              setPage(1);
            }}
          />
        </div>
      </div>

      {query.isLoading && <p className="text-sm text-ink-muted">Loading…</p>}

      {query.data && (
        <div className="panel overflow-x-auto">
          <table className="table">
            <caption className="sr-only">All events</caption>
            <thead>
              <tr>
                <th scope="col">Title</th>
                <th scope="col">Status</th>
                <th scope="col">Published</th>
                <th scope="col">Confidence</th>
                <th scope="col">Location</th>
              </tr>
            </thead>
            <tbody>
              {query.data.items.map((event) => (
                <tr key={event.id}>
                  <td>
                    <Link href={`/events/${event.id}`} className="hover:underline">
                      {event.title}
                    </Link>
                    {event.is_synthetic && (
                      <span className="ms-2 badge border-fuchsia-500/60 text-fuchsia-200">
                        SYNTHETIC
                      </span>
                    )}
                  </td>
                  <td className="text-ink-muted">{event.status}</td>
                  <td className="text-ink-muted">{event.is_published ? "Yes" : "No"}</td>
                  <td className="font-mono">{event.confidence_score}</td>
                  <td className="text-xs text-ink-muted">
                    {event.latitude !== null
                      ? `${event.latitude.toFixed(2)}, ${event.longitude?.toFixed(2)} ±${event.accuracy_radius_m} m`
                      : "None"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {query.data && query.data.total > 50 && (
        <nav className="flex items-center justify-between" aria-label="Pagination">
          <button type="button" className="btn" disabled={page <= 1} onClick={() => setPage(page - 1)}>
            Previous
          </button>
          <span className="text-xs text-ink-muted">
            Page {page} · {query.data.total} events
          </span>
          <button
            type="button"
            className="btn"
            disabled={page * 50 >= query.data.total}
            onClick={() => setPage(page + 1)}
          >
            Next
          </button>
        </nav>
      )}
    </div>
  );
}
