# Contributing

## Before you start

Read [docs/safety-policy.md](docs/safety-policy.md). It lists capabilities that will not be added
to this project regardless of how a request is framed. If a change requires any of them, it will be
declined.

## Development setup

```bash
cp .env.example .env
docker compose up --build -d
```

For backend work without Docker:

```bash
python -m venv .venv
.venv/bin/pip install -r apps/api/requirements.txt \
                      -r workers/processing/requirements.txt \
                      -r workers/collectors/requirements.txt \
                      pytest
.venv/bin/python -m pytest tests/unit -q
```

Unit tests need no database — the pure logic modules are deliberately dependency-light.

## Running tests

```bash
python -m pytest tests/unit -q          # backend unit
python -m pytest tests/integration -q   # needs postgres + redis
cd apps/web && npm test                 # frontend
```

## Code standards

**Python** — Ruff for lint and formatting, 100-column lines, type hints on public functions,
`from __future__ import annotations` at the top of every module.

**TypeScript** — strict mode, no `any` in application code, ESLint via `next lint`. API responses
are validated with Zod at the boundary rather than cast.

**Comments** explain *why*, not *what*. A comment restating the code is noise; a comment explaining
why a threshold is 0.55, or why retracted events stay visible, is the point.

## Things that are load-bearing

Change these deliberately, and update their tests rather than adjusting the tests to fit:

- `app/core/queries.py::public_visibility_clause` — the single public visibility gate. Every read
  path composes it. Adding a path that does not is a safety bug.
- `app/core/coarsening.py` — coordinate coarsening for sensitive locations.
- `app/core/confidence.py` — the published scoring components and penalties.
- `app/core/source_independence.py` — what stops copied reporting counting as corroboration.
- `app/core/status_machine.py` — allowed status transitions.
- `app/core/ssrf_guard.py` — outbound request filtering.

## Pull requests

1. Branch from `main`.
2. Keep the change focused. A PR that mixes a safety change with a refactor is hard to review
   properly.
3. Add or update tests. New logic without tests will be asked for them.
4. Run `python -m pytest tests/unit -q` and the frontend build locally before pushing.
5. In the description, state what changed and why. If it touches anything in the list above, say
   so explicitly.

CI runs lint, type checks, unit tests, integration tests, both frontend builds, all three Docker
builds and a secret scan.

## Never commit

- `.env` or any real credential
- Telegram session files, tokens or cookies
- Cloudflare tunnel credentials (`infrastructure/cloudflare/config.yml` or `*.json`)
- Database dumps

All of these are git-ignored. If one slips through, treat the credential as compromised and rotate
it — removing the commit is not enough.

## Data contributions

Seed data must be conservative:

- Weapon catalog entries need a real citation, or the field stays empty. Never estimate a
  specification to fill a blank.
- Synthetic fixtures must be labelled `SYNTHETIC` in the title and set `is_synthetic`.
- Never present placeholder or demonstration data as live intelligence.

## Reporting security issues

See [SECURITY.md](SECURITY.md). Do not open a public issue for an unpatched vulnerability.
