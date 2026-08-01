# Runs the Conflict Intelligence Globe's Cloudflare Tunnel.
#
# This is a SECOND, INDEPENDENT tunnel. The API Bazaar's payment tunnel (dana-api) is a
# separate process with its own credentials and is never touched by this script — that
# separation is the point: a problem here cannot interrupt a paid call.
#
# Registered to run at logon by scripts/install-tunnel-autostart.ps1.

$ErrorActionPreference = "Stop"

$repo = Split-Path -Parent $PSScriptRoot
$config = Join-Path $repo "infrastructure\cloudflare\config.yml"
$cloudflared = "C:\Program Files (x86)\cloudflared\cloudflared.exe"

if (-not (Test-Path $config)) {
    throw "Tunnel config not found at $config. Copy config.example.yml and fill in the tunnel id."
}
if (-not (Test-Path $cloudflared)) {
    throw "cloudflared not found at $cloudflared."
}

# The containers must be serving before the tunnel starts advertising them, or
# Cloudflare returns 502 to the first visitors after a reboot. Docker Desktop can take
# a while to come up, so wait rather than racing it.
$deadline = (Get-Date).AddMinutes(10)
while ((Get-Date) -lt $deadline) {
    try {
        $response = Invoke-WebRequest -Uri "http://127.0.0.1:8100/api/v1/system/health" `
            -UseBasicParsing -TimeoutSec 5
        if ($response.StatusCode -eq 200) { break }
    } catch {
        Start-Sleep -Seconds 10
    }
}

& $cloudflared tunnel --config $config run gcig-intel
