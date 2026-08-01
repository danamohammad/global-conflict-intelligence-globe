# Publishing through Cloudflare Tunnel

Cloudflare Tunnel publishes the HTTP services from a laptop without opening a single inbound
router port. The connector makes an **outbound** connection to Cloudflare; nothing listens on the
public internet from your side.

**Nothing here happens automatically.** The tunnel profile is opt-in and requires your own
Cloudflare authentication.

## Suggested hostnames

```text
intel.<your-domain>          → web    (public globe)
api.intel.<your-domain>      → api    (public API)
admin.intel.<your-domain>    → admin  (private dashboard)
status.intel.<your-domain>   → web    (status page)
```

## Never use a Global API Key

A Cloudflare Global API Key is account-wide and cannot be scoped. Use one of:

1. **A tunnel connector token** (recommended) — created in the Zero Trust dashboard, scoped to one
   tunnel.
2. **Interactive `cloudflared` login** — browser-based, writes a credentials file locally.

## Option 1: connector token (compose profile)

1. Cloudflare Zero Trust dashboard → **Networks → Tunnels → Create a tunnel**.
2. Name it, then copy the connector token.
3. Put it in `.env`:

   ```env
   CLOUDFLARE_TUNNEL_TOKEN=<token>
   ```

4. In the dashboard, add public hostnames routing to the internal service names:

   | Hostname | Service |
   | --- | --- |
   | `intel.<domain>` | `http://web:3000` |
   | `api.intel.<domain>` | `http://api:8000` |
   | `admin.intel.<domain>` | `http://admin:3000` |
   | `status.intel.<domain>` | `http://web:3000` |

5. Start it:

   ```bash
   docker compose --profile tunnel up -d
   ```

DNS records are created for you when you add the hostnames.

## Option 2: interactive login

```bash
cloudflared tunnel login
cloudflared tunnel create gcig
cloudflared tunnel route dns gcig intel.<your-domain>
cloudflared tunnel route dns gcig api.intel.<your-domain>
cloudflared tunnel route dns gcig admin.intel.<your-domain>

cp infrastructure/cloudflare/config.example.yml infrastructure/cloudflare/config.yml
# edit: set the tunnel UUID, credentials path and your hostnames

cloudflared tunnel --config infrastructure/cloudflare/config.yml run gcig
```

`config.yml` and `*.json` credentials in that directory are git-ignored and docker-ignored. Only
the example file is committed.

## Rebuild the frontends for the real origins

`NEXT_PUBLIC_*` values are baked in at build time. Before going live:

```env
NEXT_PUBLIC_API_BASE_URL=https://api.intel.<your-domain>
NEXT_PUBLIC_WS_URL=wss://api.intel.<your-domain>/api/v1/live
CORS_ORIGINS=https://intel.<your-domain>,https://admin.intel.<your-domain>
APP_ENV=production
```

```bash
docker compose build web admin
docker compose up -d
```

Note `wss://`, not `ws://`, once TLS terminates at Cloudflare.

## Protect the admin hostname

Put Cloudflare Access in front of `admin.intel.<your-domain>`:

1. Zero Trust → **Access → Applications → Add an application → Self-hosted**.
2. Set the domain to the admin hostname.
3. Add a policy allowing only your email address, and require MFA.

The application has its own authentication, but Access adds a second independent gate and lets you
enforce MFA, which the app does not implement itself.

## What stays private

The tunnel publishes only `web`, `api` and `admin`. PostgreSQL and Redis have no `ports:` mapping
and are reachable only on the internal compose network — they are not exposed by the tunnel and
must not be added to it.

## Rate limiting at the edge

The API rate-limits per client address, but doing it again at Cloudflare stops abusive traffic
before it reaches the laptop. Suggested WAF rate-limiting rules:

- `api.intel.<domain>/api/v1/*` — 300 requests / minute per IP
- `api.intel.<domain>/api/v1/admin/login` — 10 requests / 5 minutes per IP

## If the tunnel is unavailable

The stack keeps running locally. Everything remains reachable at `http://localhost:3000`,
`:3001` and `:8000` regardless of tunnel state, so a Cloudflare outage does not stop collection,
processing or review — only public access.

To fall back deliberately, `docker compose stop cloudflared`.

## Verifying

```bash
curl -fsS https://api.intel.<your-domain>/api/v1/system/health
curl -fsS https://api.intel.<your-domain>/api/v1/system/readiness
```

Then confirm the admin hostname prompts for Cloudflare Access *before* showing the sign-in page.
