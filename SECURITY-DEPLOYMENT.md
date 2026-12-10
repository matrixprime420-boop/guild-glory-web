# Security and deployment notes

## Customer authentication

- New customer passwords use salted PBKDF2-HMAC-SHA256 (310,000 iterations).
- A legacy SHA-256 customer hash is upgraded after a successful login; no plaintext password migration is performed.
- Customer login is rate limited by client IP and account name. The built-in limiter is process-local; use Cloudflare rate limiting for shared/multi-instance deployments.
- Session cookies are HttpOnly, SameSite=Strict, and Secure when the request is HTTPS (or a trusted proxy reports HTTPS). Sessions expire after seven days and are tied to the issuing browser's User-Agent hash. Changing browsers may require signing in again.
- Password change revokes the account's existing sessions and renews only the current browser session.

## Authorization and transport protections

- `/dashboard` requires a session; `/index` is restricted to admin sessions.
- Admin API routes require the owner/admin session. Customer team, clan, and account operations are restricted to the customer who owns the team. Legacy team files are accepted only when the owner mapping is unambiguous.
- General customer stats/team responses are scoped to the signed-in customer's teams and omit backend authentication tokens/secrets. The dedicated squad details view retains the account information this dashboard currently displays to the account owner.
- State-changing browser requests reject cross-site Fetch Metadata and mismatched Origin headers.
- Security headers include `X-Content-Type-Options`, `X-Frame-Options`, Referrer Policy, Permissions Policy, CSP frame/base/form restrictions, and HSTS on HTTPS. Authenticated pages and APIs are no-store.
- The app still needs HTTPS at the edge; use the Cloudflare guide in `cloudflare/README.md`.

## Guest prefix

Admin → Engine Live Tuning → Guest ID Name Prefix is saved in `site_settings.json`. It accepts 2–10 letters/numbers. The next guest generation batch reads the saved value; an already-running batch is not renamed mid-run.

## Push notifications

- Uses HTTPS, the browser Notification API, Push API, root-scope Service Worker, VAPID, and the server-side `pywebpush` library.
- Subscribers must explicitly allow notifications on each device/browser. iPhone/iPad Web Push requires iOS/iPadOS 16.4 or later and the website added to the Home Screen and launched as a web app. Older browsers/devices cannot be forced to support Web Push.
- The admin center refreshes subscriber listings every 2.5 seconds while the admin panel is open. A saved subscription is not proof that the device is currently online or that OS delivery is guaranteed.
- Keep the VAPID key pair persistent across redeploys; see `README.md`.

## Cloudflare

No Cloudflare account credentials or DNS authorization were present, so the zone cannot be connected from this ZIP. Follow `cloudflare/README.md` to proxy DNS, enable Full (strict) HTTPS, add a Managed Challenge WAF rule, and protect the origin.


## Durable data and multi-deploy safety

The application database is `DATA_DIR/matrix_glory.sqlite3`. For production, mount a persistent host volume at `/data` and configure `DATA_DIR=/data` before starting the service. A deploy that replaces source files will then leave application data in the mounted volume. Do not delete or recreate this volume during routine code updates. The first startup imports legacy JSON files and team files where matching new persistent files are absent. SQLite is the primary store; JSON mirrors are retained for compatibility/recovery.

Use one application instance with this SQLite database. SQLite is not a safe shared-write database for multiple horizontally scaled containers over an ordinary mounted filesystem. A multi-instance deployment needs a shared database architecture (for example PostgreSQL) and a corresponding storage migration.

Only enable `TRUST_PROXY_HEADERS=1` behind a trusted reverse proxy that strips and overwrites client-supplied forwarding headers. The recorded client IP is only as accurate as the host/proxy configuration. Older root-level VAPID private-key files are migrated into `DATA_DIR` on first startup when the persistent target key does not already exist. User-Agent plus IP is used for an approximate admin browser-client fingerprint; it does not reveal a hardware device identifier. IP bans block the observed source IP and may affect other users sharing carrier NAT, VPN, office or household networks. Server-side blocking cannot erase assets already cached or downloaded by the browser.

## Audit and notification notes

Audit events and per-browser user-presence records are stored persistently in SQLite. An account is online when at least one signed-in browser was last observed within 90 seconds. Browser push permission survives normal content updates only when the same HTTPS origin and VAPID key are retained and the user has not cleared/revoked the browser permission. Chrome's Possible spam warning is controlled by Chrome and cannot be disabled by site code.

## Visitor IP display and owner exclusion

The admin Audit Logs, Visitor Activity, All Users and Security views omit the configured owner address `103.79.182.35`. Additional owner addresses can be added with the comma-separated `OWNER_ADMIN_IPS` environment variable. Public visitor IPs are enriched with approximate city/region/country information through `ipwho.is`, with `ipapi.co` as an HTTPS fallback; results are cached in SQLite. City-level IP geolocation is an estimate and can be inaccurate for mobile carriers, VPNs, proxies or shared networks.

Visitor presence is refreshed from the browser while the page remains active. The admin views poll data in the background, so no manual page reload is required. Browser push permission and each browser's push subscription are separate: the application reuses existing subscriptions after deployments, but browser site settings can still revoke permission or subscriptions.

### Multi-browser visitor presence and IP location

Visitor presence is stored per browser using a random first-party `mg_device` cookie (HttpOnly, SameSite=Lax, one-year lifetime). The same customer account can therefore be ONLINE from more than one browser/device at once; the All Users view shows ONLINE when at least one browser heartbeat was received in the last 90 seconds. Existing rows from the former single-row `user_presence` table are migrated into `user_presence_devices` on startup. Old last-login timestamps and saved login IPs remain available as fallbacks for older accounts.

Approximate public-IP location lookup uses `ipwho.is` first and `ipapi.co` as an HTTPS fallback, with results cached in SQLite. Private/reserved IPs are labelled as such. City-level location is an estimate, not GPS, and can be wrong for VPNs, proxies, mobile carriers or shared networks. If the host is behind a trusted reverse proxy, set `TRUST_PROXY_HEADERS=1` only when that proxy overwrites incoming forwarding headers; never enable it when clients can submit spoofed `X-Forwarded-For` values directly.

## GitHub, Railway and Cloudflare Deployment Center

The owner-only Deployment Center keeps all credentials in Railway process environment variables. Never enter tokens into the browser UI, save them in the repository, or include them in an uploaded ZIP. GitHub uploads are limited to 200 files / 35 MB total / 8 MB per file; ZIPs are expanded in memory and runtime databases, persistent data, backups, `.env` files, private keys and common secret files are rejected. Git commits do not force-push; concurrent branch changes are rejected safely.

Railway must already be connected to the same GitHub repository and branch. The app calls Railway `serviceInstanceDeployV2` with the exact commit SHA from GitHub. A trigger response is not proof that the build completed; verify the deployment's final status and public health route.

Cloudflare Managed Challenge is only applied after the configured zone reports `active`; it challenges the apex and `www` hosts and excludes Cloudflare-verified bots. Turnstile tokens are validated server-side via Siteverify, checked against configured hostnames and the `auth` action, and reset after failed attempts. Set `TURNSTILE_REQUIRED=1` after both Site Key and Secret Key are configured to make authentication fail closed if the keys are later missing. Refer to `cloudflare/README.md` for the required permissions and one-time registrar/DNS steps.

The application adds canonical/SEO metadata, `robots.txt`, `sitemap.xml`, favicon assets and a `www` → apex redirect. These application files cannot fix Namefi parking by themselves: nameservers and website DNS records must be changed at the registrar/Cloudflare, and Google must recrawl the live public origin. Search snippets and favicon display are ultimately selected by Google and cannot be guaranteed by site code.
