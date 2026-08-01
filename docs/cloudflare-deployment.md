# Publishing through Cloudflare Tunnel

Cloudflare Tunnel publishes the HTTP services from a laptop without opening a single
inbound router port. The connector makes an **outbound** connection to Cloudflare;
nothing listens on the public internet from your side.

**Nothing here happens automatically.** The tunnel profile is opt-in and requires your
own Cloudflare authentication.

## This is a second, separate tunnel

`dana-edu.pp.ua` already has a tunnel carrying `api.dana-edu.pp.ua`, which takes real
payments. **Do not add the globe's hostnames to it.**

| | Existing tunnel | This tunnel |
| --- | --- | --- |
| Carries | `api.dana-edu.pp.ua` | `intel.dana-edu.pp.ua`, `intel-api.dana-edu.pp.ua` |
| Config lives in | the API Bazaar repository | this repository |
| Restarting it | drops live paid calls | drops nothing that takes money |

Two reasons, both practical:

1. **Applying an ingress change means restarting `cloudflared`.** On the payment tunnel
   that interrupts calls that are mid-flight and already paid for.
2. **One tunnel is one failure domain.** A hung asset request or a bad deploy on the
   globe should not be able to reach a payment endpoint.

Tunnels are free. Use two.

## Hostnames

```text
intel.dana-edu.pp.ua          → web    (public globe)
intel-api.dana-edu.pp.ua      → api    (public read-only API)
intel-admin.dana-edu.pp.ua    → admin  (only behind Cloudflare Access)
```

### Why `intel-api` and not `api.intel`

Cloudflare's free Universal SSL certificate covers exactly two names:

```text
dana-edu.pp.ua
*.dana-edu.pp.ua
```

A wildcard matches **one** label. So `intel.dana-edu.pp.ua` is covered, but
`api.intel.dana-edu.pp.ua` is two levels deep and has no certificate at all — it fails
the TLS handshake before any request is made, with `alert number 40`. DNS resolves
perfectly, which makes it look like an application fault; it is not.

Multi-level wildcards require paid Advanced Certificate Manager. Keeping every hostname
to a single label avoids the cost entirely, which is why these are `intel-api` and
`intel-admin` rather than `api.intel` and `admin.intel`.

If you ever add another hostname here, keep it single-label for the same reason.

The overview page for the platform stays on the hub at `dana-edu.pp.ua/intel`, served by
Cloudflare Pages. That is deliberate: it keeps describing the platform, its methodology
and its limits even while this laptop is off.

## Never use a Global API Key

A Cloudflare Global API Key is account-wide and cannot be scoped. Use one of:

1. **A tunnel connector token** (recommended) — created in the Zero Trust dashboard,
   scoped to one tunnel.
2. **Interactive `cloudflared` login** — browser-based, writes a credentials file
   locally.

## Option 1: connector token (compose profile)

1. Cloudflare Zero Trust → **Networks → Tunnels → Create a tunnel**.
2. Name it something distinct from the payment tunnel, e.g. `gcig-intel`.
3. Copy the connector token into `.env`:

   ```env
   CLOUDFLARE_TUNNEL_TOKEN=<token>
   ```

4. In the dashboard, add public hostnames routing to the internal service names:

   | Hostname | Service |
   | --- | --- |
   | `intel.dana-edu.pp.ua` | `http://web:3000` |
   | `intel-api.dana-edu.pp.ua` | `http://api:8000` |

   Note the API's **internal** port is 8000 even though it is published on the host as
   `8100` — the tunnel reaches it over the compose network, not through the host
   mapping.

5. Start it:

   ```bash
   docker compose --profile tunnel up -d
   ```

DNS records are created for you when you add the hostnames.

## Option 2: interactive login

```bash
cloudflared tunnel login
cloudflared tunnel create gcig-intel
cloudflared tunnel route dns gcig-intel intel.dana-edu.pp.ua
cloudflared tunnel route dns gcig-intel intel-api.dana-edu.pp.ua

cp infrastructure/cloudflare/config.example.yml infrastructure/cloudflare/config.yml
# edit: set the tunnel UUID and the credentials path

cloudflared tunnel --config infrastructure/cloudflare/config.yml run gcig-intel
```

`config.yml` and `*.json` credentials in that directory are git-ignored and
docker-ignored. Only the example file is committed.

## Rebuild the frontends for the real origins

`NEXT_PUBLIC_*` values are baked in at build time. Setting them in `.env` and restarting
is **not** enough — the containers must be rebuilt.

```env
NEXT_PUBLIC_API_BASE_URL=https://intel-api.dana-edu.pp.ua
NEXT_PUBLIC_WS_URL=wss://intel-api.dana-edu.pp.ua/api/v1/live
CORS_ORIGINS=https://intel.dana-edu.pp.ua,https://intel-admin.dana-edu.pp.ua
APP_ENV=production
```

```bash
docker compose build web admin
docker compose up -d
```

Note `wss://`, not `ws://`, once TLS terminates at Cloudflare.

## Protect the admin hostname

Put Cloudflare Access in front of `intel-admin.dana-edu.pp.ua`:

1. Zero Trust → **Access → Applications → Add an application → Self-hosted**.
2. Set the domain to the admin hostname.
3. Add a policy allowing only your email address, and require MFA.

Only then uncomment the admin ingress entry. The application has its own
authentication, but Access adds a second independent gate and enforces MFA, which the
app does not implement itself.

## What stays private

The tunnel publishes only `web` and `api`. PostgreSQL and Redis have no `ports:` mapping
and are reachable only on the internal compose network — they are not exposed by the
tunnel and must not be added to it.

## Rate limiting at the edge

The API rate-limits per client address, but doing it again at Cloudflare stops abusive
traffic before it reaches the laptop:

- `intel-api.dana-edu.pp.ua/api/v1/*` — 300 requests / minute per IP
- `intel-api.dana-edu.pp.ua/api/v1/admin/login` — 10 requests / 5 minutes per IP

## Flip the status on the hub

The hub and the `/intel` page read the platform's status from
`src/lib/platforms.ts` in the API Bazaar repository. While it is
`"in-development"`, both pages say so plainly.

Change it to `"live"` **last** — after the tunnel is serving, the API answers publicly,
and the globe renders from the real origin. A page claiming a platform is live when it
is not reachable is worse than one that admits it is not open yet.

```ts
status: "live",
```

Then rebuild and redeploy the static site.

## If the tunnel is unavailable

The stack keeps running locally. Everything remains reachable at
`http://localhost:3000`, `:3001` and `:8100` regardless of tunnel state, so a Cloudflare
outage does not stop collection, processing or review — only public access.

The `/intel` overview page on the hub is on Cloudflare Pages and is unaffected either
way, so the platform keeps being describable even when it is not reachable.

To fall back deliberately, `docker compose stop cloudflared`.

## Verifying

```bash
curl -fsS https://intel-api.dana-edu.pp.ua/api/v1/system/health
curl -fsS https://intel-api.dana-edu.pp.ua/api/v1/system/readiness
```

Then confirm, in a browser:

1. `intel.dana-edu.pp.ua` renders the globe and the header links back to
   `dana-edu.pp.ua`.
2. `dana-edu.pp.ua/intel` links forward to the globe.
3. `intel-admin.dana-edu.pp.ua` prompts for Cloudflare Access **before** showing the
   sign-in page.
4. `api.dana-edu.pp.ua/health` still answers — the payment tunnel was never touched.
