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

## December 2026 — verified squad launches, refunds and real progress

- A customer launch debits one credit and writes the customer launch history plus an independent SQLite `launch_history` row inside one `BEGIN IMMEDIATE` transaction. The launch ID is the idempotency key.
- The generator progress counter only increments on its explicit successful `Created` callback, and the returned account objects are independently checked for four distinct UIDs, passwords and auth tokens. A progress label such as `Account 4/4` is not treated as an account-creation success.
- The group file is read back through the app storage layer and directly from SQLite. The customer launch row, independent history row and saved team are read back again before the client receives a completed status.
- A failed or interrupted launch is eligible for an automatic one-credit refund only after the server validates the matching customer record, independent launch record, owner, launch ID, one-credit debit snapshots, and absence of a committed completed team. Refunds are recorded in `launch_refunds` with a unique launch ID and committed in the same transaction as the credit restoration, so a retry cannot issue the same refund twice. An unfinished/orphan team entry is removed with the refund. If the service process restarts while a launch is still marked `started`, startup recovery sends it through the same transactional checks because its in-memory worker tasks no longer exist.
- The browser is only a display/refresh client; client-supplied status never authorizes a refund. After the server reports the final result, the dashboard reloads the authenticated balance and launch history from the server. If the required server records do not agree, the system does not guess or refund; it reports that verification needs administrator review.
- The live status endpoint returns the matching generator's successful account callbacks during creation, then switches to the persisted server record for final counts. Duplicate UIDs cannot inflate the progress counter. The dashboard's Connect / Accounts / Group Ready indicators use the server's independent stage statuses. Launch History `BOTS CREATED` is the number of generated account IDs, not the requested squad size.

## December 2026 — custom application 404 page

The standalone `templates/404.html` page is returned for application-level unknown routes and missing static/template files. Admin → Website Maintenance & Update System has an **Enable Premium 404 Page** switch; save the settings to enable the branded page or disable it and return a plain HTTP 404 response. API paths continue to return JSON 404 responses. The response remains HTTP status `404` and includes `noindex` headers.

This handler can only run when the application process receives the request. It cannot replace browser/provider errors when DNS does not resolve, the hosting platform is down, TLS fails before the app is reached, or the process is not running. No website can prevent a visitor with browser developer tools or network access from inspecting content that has already been delivered.

## December 2026 — coupon redemption limits

Admin → Coupons → Create Coupons now includes **Maximum Redemptions**. Enter `1` for one total redemption, a positive number for that many total redemptions, or `0` for unlimited total redemptions. Independently, a specific coupon may be redeemed at most once by each account, once from each public IP address, and once from each saved first-party browser/device cookie. HMAC-SHA256 hashes with a server-only persistent pepper are stored instead of raw IP/device identifiers; SQLite uniqueness constraints and a write transaction prevent parallel redemption races.

The browser/device cookie is HttpOnly and SameSite=Lax. The IP check requires correct client-IP forwarding from the trusted host proxy; on Railway/Cloudflare, keep `TRUST_PROXY_HEADERS=1` only when the proxy overwrites forwarding headers. This is strong abuse friction, not proof of a person's civil identity: a user who changes networks/VPNs and clears browser data may evade anonymous IP/cookie limits. Conversely, unrelated users sharing one public IP (household, office, school or mobile-carrier NAT) may share that coupon's IP limit. Strict one-human enforcement requires verified identity such as phone/email verification or a stronger external identity provider.

## December 2026 — SQL injection review

Application SQL values are passed through SQLite parameter placeholders (`?`) rather than interpolated into SQL text. The few dynamic query fragments build only placeholder counts or fixed, application-authored filter clauses; all values remain bound parameters. User-controlled sort, table, column and SQL-fragment names are not accepted. Keep this rule for future changes: never put usernames, coupon codes, IPs, search terms, IDs, or other request values directly into SQL strings. This reduces SQL-injection risk substantially, but it is not a blanket guarantee against unrelated authentication, authorization, host, dependency or application vulnerabilities.

## Verification performed for this source update

Python syntax compilation (`py_compile`) and Node.js syntax checks of all inline scripts in the dashboard, admin page and 404 page passed. A full live application smoke test could not be run in the editing environment because several project dependencies are not installed in the sandbox (`Crypto`/`pycryptodome`, `protobuf_decoder`, `google_play_scraper` and `pywebpush`). They are declared in `requirements.txt`. Run `pip install -r requirements.txt`, then verify the live Railway deployment, guest-provider credentials/limits, persistent database volume and application health before enabling customer launches.

## Owner-only admin route visibility and dashboard 404 lock

The application returns the themed 404 response for `/admin-panel` and JSON 404 responses for `/api/admin/*` unless the request originates from the configured owner network. Set Railway `OWNER_ADMIN_IP` to the owner's current stable public IP (default: `103.79.182.35`), and list any additional fixed owner IPs in `OWNER_ADMIN_IPS` as a comma-separated value. This gate applies before serving the admin login HTML or accepting admin-login requests; the existing admin password + TOTP check remains required after the network gate. Unapproved VPN/proxy exit IPs are denied by default. This is an owner IP allow-list, not a VPN reputation detector. `TRUST_PROXY_HEADERS=1` must be used only behind a trusted Railway/Cloudflare proxy that overwrites client forwarding headers.

Admin → Website Maintenance & Update System has two independent switches. **Enable Premium 404 for Missing Pages** controls branded responses for missing application routes, templates and static files. **Hide User Dashboard with 404** returns the branded 404 for `/dashboard` and `/index`; it defaults to OFF so an upgrade does not accidentally hide the public site. Owner admin access remains a separate route and network policy.
