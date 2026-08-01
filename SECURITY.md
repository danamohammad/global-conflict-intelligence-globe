# Security

## Reporting a vulnerability

Report security issues privately to the operator of the deployment you are testing. Do not open a
public issue for an unpatched vulnerability. Include reproduction steps and the impact you
believe it has; a proof of concept against your own local instance is ideal.

Please do not test against a deployment you do not operate without written permission.

## Controls implemented

**Authentication and access**
- Passwords hashed with Argon2 (`passlib[argon2]`).
- No default account and no default password. The first administrator is created through a
  one-time setup endpoint that refuses to run once any user exists.
- JWT bearer tokens with a configurable expiry; the admin UI stores them in `sessionStorage` so
  they do not survive the tab closing.
- Login is rate limited far more aggressively than read endpoints (10 attempts / 5 minutes by
  default), and failures return one identical error so accounts cannot be enumerated.
- Role-based checks on destructive administrative endpoints.

**Request handling**
- All database access goes through parameterised SQLAlchemy queries. No string-formatted SQL.
- Request bodies and query parameters are validated by Pydantic with explicit bounds
  (coordinate ranges, page sizes, confidence ranges, delay limits).
- Validation errors never echo the submitted value back.
- Unhandled exceptions return a generic message; stack traces go to the log, never the response.
- Security headers on every response: `X-Content-Type-Options`, `X-Frame-Options`,
  `Referrer-Policy`, `Permissions-Policy`, a restrictive `Content-Security-Policy`, and HSTS when
  `APP_ENV=production`.
- CORS is restricted to the configured frontend origins with an explicit method and header
  allowlist.
- Public endpoints are rate limited per client address, shared across replicas through Redis
  when available.

**Outbound requests (SSRF)**

Every collector URL passes through `app/core/ssrf_guard.py` before a request is made. It rejects:

- loopback (`127.0.0.0/8`, `::1`), link-local, private and reserved ranges
- the cloud metadata address `169.254.169.254`
- multicast and unspecified addresses
- any scheme other than `http` and `https`
- hostnames that resolve to any of the above, and hostnames that fail to resolve

**Content handling**
- All ingested HTML is stripped with `bleach` before storage or processing. Feed content is never
  rendered as markup.
- Frontends escape all interpolated content; no `dangerouslySetInnerHTML` is used anywhere.
- Outbound links to source material carry `rel="noopener noreferrer nofollow"`.

**Containers and data**
- Backend containers run as a non-root user (uid 10001); frontends run as `node`.
- Multi-stage builds keep compilers and headers out of runtime images.
- PostgreSQL and Redis are never published to the host and are reachable only on the internal
  compose network.
- Dependencies are pinned to exact versions, with Dependabot configured for updates.
- `.gitignore` and `.dockerignore` both exclude `.env`, session files, tokens, tunnel credentials
  and database dumps, so secrets cannot reach a commit or an image layer.

**Audit**
- Every administrative state change writes an append-only version snapshot recording the actor,
  the action and the stated reason.
- Corrections and retractions add records rather than rewriting them.

## Known limitations

Stated plainly, because a security document that only lists strengths is not useful:

- **The rate limiter degrades to per-process counting** when Redis is unreachable. It still
  limits a single replica, but is not a distributed guarantee in that state.
- **JWTs cannot be revoked before expiry.** Deactivating a user blocks new requests at the next
  token check, but an already-issued token remains valid until it expires. Keep
  `JWT_EXPIRE_MINUTES` short for internet-facing deployments.
- **There is no CSRF token**, because the admin API is authenticated by an `Authorization` header
  rather than a cookie, so cross-site requests cannot carry credentials. Switching to cookie
  authentication would require adding CSRF protection.
- **Redis has no password in the default compose file.** This is safe only because it is not
  published to the host. Set `--requirepass` before exposing it anywhere.
- **The default `.env` values are placeholders.** `docker compose` refuses to start without a
  real `JWT_SECRET`, but `POSTGRES_PASSWORD` has a weak development default; change it.
- **Backups are not encrypted automatically.** `scripts/backup.sh` produces a plain compressed
  dump and prints instructions for encrypting it. Off-device copies must be encrypted first.
- **No multi-factor authentication.** For internet-facing deployments, put Cloudflare Access in
  front of the admin hostname and let it enforce MFA.
- **Dependency scanning runs in CI**, but a vulnerability disclosed between runs will not be
  caught until the next scheduled scan.

## Safety controls

Distinct from security, and equally load-bearing. See [docs/safety-policy.md](docs/safety-policy.md)
for the prohibited-capability list, coordinate coarsening, publication delays and the sensitive
platform suppression rules.
