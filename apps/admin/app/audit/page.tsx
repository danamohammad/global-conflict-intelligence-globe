"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";

import { adminApi } from "@/lib/api";

export default function AuditPage() {
  const audit = useQuery({ queryKey: ["audit-log"], queryFn: adminApi.auditLog });

  return (
    <div className="space-y-4">
      <h1 className="text-lg font-semibold">Audit trail</h1>
      <p className="max-w-3xl text-sm text-ink-muted">
        Every review action across every event, newest first. Entries are append-only: a correction
        or retraction adds a record rather than rewriting one.
      </p>

      {audit.isLoading && <p className="text-sm text-ink-muted">Loading…</p>}

      {audit.data?.length === 0 && (
        <p className="panel p-4 text-sm text-ink-muted">No actions have been recorded yet.</p>
      )}

      {audit.data && audit.data.length > 0 && (
        <div className="panel overflow-x-auto">
          <table className="table">
            <caption className="sr-only">Audit trail</caption>
            <thead>
              <tr>
                <th scope="col">Time (UTC)</th>
                <th scope="col">Action</th>
                <th scope="col">By</th>
                <th scope="col">Reason</th>
                <th scope="col">Event</th>
              </tr>
            </thead>
            <tbody>
              {audit.data.map((row) => (
                <tr key={`${row.event_id}-${row.version_number}`}>
                  <td className="whitespace-nowrap font-mono text-xs">
                    {row.created_at.slice(0, 19).replace("T", " ")}
                  </td>
                  <td>
                    <span className="badge">{row.action ?? "change"}</span>
                  </td>
                  <td className="text-xs text-ink-muted">{row.changed_by ?? "system"}</td>
                  <td className="max-w-sm text-xs">{row.change_reason ?? "—"}</td>
                  <td>
                    <Link
                      href={`/events/${row.event_id}`}
                      className="font-mono text-xs text-sky-400 underline"
                    >
                      {row.event_id.slice(0, 8)}…
                    </Link>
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
