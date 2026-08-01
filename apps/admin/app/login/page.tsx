"use client";

import { useQuery } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { adminApi, setToken } from "@/lib/api";

const MIN_PASSWORD_LENGTH = 12;

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const setupStatus = useQuery({
    queryKey: ["setup-status"],
    queryFn: adminApi.setupStatus,
    retry: false,
  });

  const needsSetup = setupStatus.data?.needs_setup ?? false;

  async function handleSubmit(formEvent: React.FormEvent) {
    formEvent.preventDefault();
    setError(null);

    if (needsSetup) {
      if (password.length < MIN_PASSWORD_LENGTH) {
        setError(`Choose a password of at least ${MIN_PASSWORD_LENGTH} characters.`);
        return;
      }
      if (password !== confirmPassword) {
        setError("The two passwords do not match.");
        return;
      }
    }

    setBusy(true);
    try {
      const result = needsSetup
        ? await adminApi.setup(email, password)
        : await adminApi.login(email, password);
      setToken(result.access_token);
      router.replace("/");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Sign in failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <h1 className="text-lg font-semibold">
        {needsSetup ? "Create the first administrator" : "Sign in"}
      </h1>

      {setupStatus.isError && (
        <p className="mt-3 rounded border border-red-500/50 bg-red-500/10 p-3 text-sm text-red-200">
          The API could not be reached. Check that it is running before signing in.
        </p>
      )}

      {needsSetup && (
        <p className="mt-3 rounded border border-sky-500/50 bg-sky-500/10 p-3 text-xs text-sky-200">
          No administrator exists yet. This platform ships with no default account and no default
          password, so the first one is created here. This form works exactly once.
        </p>
      )}

      <form onSubmit={handleSubmit} className="mt-6 space-y-4">
        <div>
          <label className="field-label" htmlFor="email">
            Email
          </label>
          <input
            id="email"
            type="email"
            autoComplete="username"
            required
            className="field"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        </div>

        <div>
          <label className="field-label" htmlFor="password">
            Password
          </label>
          <input
            id="password"
            type="password"
            autoComplete={needsSetup ? "new-password" : "current-password"}
            required
            minLength={needsSetup ? MIN_PASSWORD_LENGTH : undefined}
            className="field"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
          {needsSetup && (
            <p className="mt-1 text-xs text-ink-muted">
              At least {MIN_PASSWORD_LENGTH} characters. Stored hashed with Argon2.
            </p>
          )}
        </div>

        {needsSetup && (
          <div>
            <label className="field-label" htmlFor="confirm-password">
              Confirm password
            </label>
            <input
              id="confirm-password"
              type="password"
              autoComplete="new-password"
              required
              className="field"
              value={confirmPassword}
              onChange={(event) => setConfirmPassword(event.target.value)}
            />
          </div>
        )}

        {error && (
          <p role="alert" className="rounded border border-red-500/50 bg-red-500/10 p-3 text-sm text-red-200">
            {error}
          </p>
        )}

        <button type="submit" className="btn-primary w-full" disabled={busy}>
          {busy ? "Working…" : needsSetup ? "Create administrator" : "Sign in"}
        </button>
      </form>

      <p className="mt-6 text-xs text-ink-muted">
        Sign-in attempts are rate limited and failures are logged. For an internet-facing
        deployment, put Cloudflare Access in front of this hostname as well.
      </p>
    </div>
  );
}
