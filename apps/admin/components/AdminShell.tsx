"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { adminApi, clearToken, getToken } from "@/lib/api";

const NAV = [
  { href: "/", label: "Overview" },
  { href: "/review", label: "Review queue" },
  { href: "/events", label: "All events" },
  { href: "/events/new", label: "New event" },
  { href: "/collectors", label: "Collectors" },
  { href: "/sources", label: "Sources" },
  { href: "/audit", label: "Audit trail" },
];

export function AdminShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [checked, setChecked] = useState(false);
  const [signedIn, setSignedIn] = useState(false);

  useEffect(() => {
    const token = getToken();
    setSignedIn(Boolean(token));
    setChecked(true);
    if (!token && pathname !== "/login") {
      router.replace("/login");
    }
  }, [pathname, router]);

  const me = useQuery({
    queryKey: ["me"],
    queryFn: adminApi.me,
    enabled: signedIn && pathname !== "/login",
    retry: false,
  });

  if (pathname === "/login") {
    return <main className="mx-auto max-w-md px-4 py-16">{children}</main>;
  }

  if (!checked) {
    return <p className="p-8 text-sm text-ink-muted">Checking session…</p>;
  }

  if (!signedIn) {
    return <p className="p-8 text-sm text-ink-muted">Redirecting to sign in…</p>;
  }

  return (
    <div className="flex min-h-screen">
      <aside className="w-56 shrink-0 border-e border-surface-border bg-surface-raised">
        <div className="border-b border-surface-border px-4 py-4">
          <p className="text-sm font-semibold">GCIG Admin</p>
          <p className="mt-1 text-xs text-ink-muted">
            {me.data ? `${me.data.email} · ${me.data.role}` : "Signed in"}
          </p>
        </div>

        <nav aria-label="Admin sections" className="p-2">
          <ul className="space-y-1">
            {NAV.map((item) => {
              const active =
                item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    aria-current={active ? "page" : undefined}
                    className={`block rounded px-3 py-2 text-sm transition-colors ${
                      active
                        ? "bg-surface-border text-ink"
                        : "text-ink-muted hover:bg-surface-border hover:text-ink"
                    }`}
                  >
                    {item.label}
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>

        <div className="p-2">
          <button
            type="button"
            className="btn w-full"
            onClick={() => {
              clearToken();
              router.replace("/login");
            }}
          >
            Sign out
          </button>
        </div>

        <p className="px-4 py-4 text-xs text-ink-muted">
          Every action here is written to the audit trail with your account and the reason you give.
        </p>
      </aside>

      <main className="min-w-0 flex-1 px-6 py-6">{children}</main>
    </div>
  );
}
