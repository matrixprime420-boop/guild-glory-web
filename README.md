# JXE-GLORY-V2

## Native Browser Push Notifications (Free)

This project includes a native Web Push system using the browser Push API, a root-scope Service Worker (`/sw.js`), VAPID authentication, and persistent SQLite storage with JSON compatibility mirrors. It does not require Firebase Cloud Messaging, OneSignal, or a paid notification provider. Browser push delivery itself is free; it still uses your web host's CPU/network quota.

### How users enable it

1. Open the dashboard over HTTPS in Chrome (or another supported browser).
2. Tap **Inbox** beside the credits balance.
3. Tap **Enable Notifications** and choose **Allow** in the browser permission prompt.
4. The browser subscription is saved against that logged-in username and device.

### How admin sends a push

1. Sign in to `/admin-panel`.
2. Open **Push Center** in the admin navigation.
3. Choose **All Users** or **Specific User**, write a title/message, and press **Send Push Notification**.
4. The message is also stored in the user's dashboard Inbox. Push delivery counts are shown in the admin history.

### Install dependencies

The deployment build must install `requirements.txt`:

```bash
pip install -r requirements.txt
```

### Keep VAPID keys stable across redeploys (recommended on Railway)

The application stores its generated `vapid_private.pem` inside `DATA_DIR`. On a persistent volume, this key stays stable. Some free hosting instances use an ephemeral filesystem, so the generated key may disappear on redeploy; changing the VAPID key invalidates old browser subscriptions. To keep the key stable:

1. Run `python generate_vapid_keys.py` locally once.
2. Copy the complete contents of the generated `vapid_private.pem` file.
3. Add these Railway environment variables:
   - `VAPID_PRIVATE_KEY` = complete PEM contents, including the BEGIN/END lines.
   - `VAPID_PUBLIC_KEY` = the public key printed by the generator.
   - `VAPID_SUBJECT` = `mailto:admin@matrix-cheats.xyz` (or a real contact email on your domain).
4. Keep `vapid_private.pem` private; never commit it to a public repository.

`VAPID_PRIVATE_KEY` and `VAPID_PUBLIC_KEY` must belong to the same key pair. If they do not match, the push key endpoint will report a configuration error.

### Browser and delivery notes

- HTTPS is required (except for localhost development).
- A user must grant notification permission; blocking notifications in browser settings prevents delivery.
- Users can enable multiple devices. Removing a browser subscription removes that device from the server.
- Expired push endpoints (HTTP 404/410) are automatically removed after a send attempt.
- Android Chrome can receive notifications when the dashboard tab is closed. Delivery still depends on the browser/device's notification settings, connectivity, and power management.
- On iPhone/iPad, web push support depends on the installed web-app and OS/browser requirements.
- This implementation sends same-site paths only (for example `/dashboard`) when a user taps a push notification.

## Admin Control Room (latest update)

The admin area is organized into separate navigation pages instead of one long scrolling panel:

- **Overview**: live counters plus an approved-USDT revenue chart for the last seven days. Revenue uses approved payment records; credit usage is not labelled as revenue.
- **All Users**: search/manage customer accounts, set or add/deduct a custom credit amount, reset passwords, and apply permanent or temporary bans. A ban invalidates the user's active login session; banned users are rejected by the login and authenticated-user APIs.
- **Payments & Revenue**: review pending payment requests and approved transactions.
- **Live Squads, Support Inbox, Push Center, Coupons, Notices, Engine Settings, Live Logs, and Launch History**: each is its own navigation page with a page-level refresh control.
- **Maintenance & Updates**: maintenance mode blocks public website pages and user APIs while keeping admin pages/admin APIs reachable. The update announcement is displayed as a dismissible banner on user-facing pages.
- **Database & System Reset**: requires the exact phrase `RESET ALL DATA`. Before clearing customer accounts, squad/team records, bot account/token/device data, glory and clan history, coupons, payment/support/push records, and audit/presence activity, the server creates a timestamped backup ZIP in `DATA_DIR/backups/`. Owner admin authentication, operational payment/region settings, maintenance/update settings, and VAPID configuration are preserved. Customer/visitor history, audit/presence records, IP blocks, failed-admin-login blocks, known admin browser clients, and launch history are cleared. The admin page provides an authenticated download link for the backup.

### Custom credits

From **All Users**, choose a customer and enter a whole-number adjustment. Positive amounts add credits; negative amounts deduct credits (with a confirmation prompt). Each adjustment is kept within JavaScript's exact safe-integer range so balances remain accurately representable in the dashboard.

### Push notification management

From **Push Center**, choose **All Users** or **Specific User**. A selected user's Inbox receives the announcement even when they have no browser subscription; actual OS/browser push is delivered only to active subscribed devices. Individual history entries can be deleted, or the admin can clear all push history and the related Inbox messages.

### Deployment note

After uploading the updated files, redeploy the service so the new backend routes and `requirements.txt` dependencies are active. Keep the VAPID private key persistent using the environment-variable method above. The browser UI requires HTTPS for Push permission.

## Current owner/admin and live-maintenance update

- The admin login no longer asks for a Gmail address. It requires the configured admin password plus an owner-only six-digit TOTP Authenticator code. Passwords are stored using salted PBKDF2-SHA256; three failed password/security-code attempts permanently block the client IP. See the latest Owner Admin Authentication Hardening section below.
- While the public site is open, user-facing pages poll the no-cache `/api/site/status` endpoint every 1.5 seconds. Turning maintenance on displays a full-page overlay without reloading an already-open dashboard; turning it off removes the overlay. A visitor already on the maintenance page is automatically returned to the same path after maintenance ends. Admin pages/admin APIs remain accessible.
- The maintenance status response sends explicit no-cache headers so browsers and reverse proxies do not reuse stale ON/OFF values.
- Guest-generated nickname prefixes and account-display fallbacks use `MTX` instead of `JXE`.
- WhatsApp and Telegram buttons below the login/sign-up form are shown only when valid HTTPS support URLs have been configured in **Admin → Maintenance & Updates → Public Support Links**.
- Payment submission sends a Web Push alert to subscriptions belonging to the reserved admin account (`__admin__`) only. Sign in to the admin panel on the device that should receive alerts and enable **Payment Alerts**. When a payment is approved or rejected, the customer receives an Inbox item and, where enabled, a browser push notification with the outcome.


## Owner admin authentication hardening (latest)

The admin unlock page no longer asks for Gmail. It uses the configured owner password plus a six-digit TOTP code from the owner's authenticator app. This second factor is required because a password-only login cannot prevent access by someone who already knows or steals that password.

### One-time owner authenticator setup

1. Run `python generate_admin_totp.py` on a trusted computer.
2. Copy the printed `ADMIN_TOTP_SECRET` value into Railway → Variables. Do not commit the secret to GitHub.
3. Add the same key in Google Authenticator, Aegis or 2FAS as a time-based six-digit code (SHA1, 30-second period).
4. Keep a secure offline copy of the secret. If it is lost, owner login will need the environment variable to be restored.

The initial admin password is bootstrapped from the existing `ADMIN_PASSWORD` Railway variable. If that variable is not configured, the legacy development default `MATRIX` is used only for the first bootstrap; change it immediately from Admin → Security. After first initialization, `admin_security.json` becomes authoritative and the old environment password is no longer accepted after a password change.

### Change password

Open Admin → Security. Enter the current password, a new password, confirmation, and a fresh authenticator code. Each six-digit code is accepted only once; if you just used the current code to sign in, wait for the next 30-second code before changing the password. New passwords must be at least 12 characters and include uppercase, lowercase, a number and a symbol. The app stores a salted PBKDF2-SHA256 hash (420,000 rounds), revokes every other admin session, and renews only the current session. Admin sessions expire after six hours.

**Persistence requirement:** `admin_security.json` and `admin_login_guard.json` are now stored under `DATA_DIR` and mirrored in SQLite. Attach a persistent Railway Volume at `/data` and set `DATA_DIR=/data`; otherwise a fresh ephemeral deployment can lose the whole database, admin security record, and push key. Back up the persistent volume securely; live data and secrets are not included in the source ZIP.

### Permanent IP protection

Three incorrect admin password or authenticator attempts permanently block that client IP across all site routes. An approved admin can review/release blocks from Admin → Security → Permanent IP Blocks, but must log in from a different non-blocked network to do so. Behind Railway or another trusted reverse proxy, set `TRUST_PROXY_HEADERS=1` so the app uses the proxy-provided client address; do not enable this when untrusted clients can directly supply forwarding headers. Permanent IP blocking can affect shared/mobile carrier IPs, so use this protection carefully.

### Push-notification warning on Chrome Android

The service worker now provides consistent notification metadata and non-interruptive display options. However, Chrome's **Possible spam** warning is generated by Chrome's own notification-abuse detection; website JavaScript cannot force-disable or override it. Chrome's help says a recipient can choose **Show notification → Always show → Mark as safe to Chrome** after a warning. Site owners should also review Search Console's Security Issues report and Google Safe Browsing site status, remove unwanted/deceptive content or unexpected redirects, and request review if Google reports a site issue. Keep pushes relevant and low-frequency. Admin payment alerts remain routed only to the `__admin__` subscription; sign in on the target device and enable **Payment Alerts** there.


## Persistent database, audit and security system (December 2026)

### Required host configuration — do this before relying on durable data

This release stores application data in `matrix_glory.sqlite3` (SQLite WAL mode) inside `DATA_DIR`. On Railway or another container host:

1. Create/attach a **persistent volume mounted at `/data`**.
2. Set the environment variable `DATA_DIR=/data`.
3. Keep the service at **one application instance** while using this SQLite file. Do not attach the same SQLite file to multiple concurrently writing replicas. For multi-instance deployments, use a shared database service such as PostgreSQL and migrate the storage layer first.
4. Deploy code updates without deleting the mounted volume. Never remove `/data` unless you intend to remove the site's saved data.
5. Set `TRUST_PROXY_HEADERS=1` only when the app is behind your trusted host proxy (for Railway, the platform proxy is expected); leave it disabled if clients can reach the app directly and spoof forwarding headers.

The app imports legacy root-level JSON files and team files into `DATA_DIR` during initialization when the target does not already exist, then imports those JSON records into SQLite. The database becomes the authoritative store. JSON files remain compatibility/recovery mirrors. Bot-worker account, device, glory, token and team file changes also sync into the same SQLite key/value store. The source ZIP intentionally does **not** contain production user records, admin secrets, VAPID private keys, or a live database.

`DATA_DIR` is deliberately outside the application source folder so replacing application files does not replace the database. A source ZIP alone cannot guarantee persistence on a host whose filesystem is ephemeral: the mounted volume and `DATA_DIR` setting are mandatory.

### What the admin observability/security pages show

- **Audit Logs** persist page visits, sign-in/registration, admin logins, IP blocks, successful API actions, launch outcomes, settings changes and database resets. Search/filter and **Load Older Events** read back older records; recent activity refreshes while the page is open.
- **Visitor presence** records the most recently observed customer IP, browser/user-agent, last page and last-seen timestamp. The Online indicator means a signed-in browser sent a heartbeat within the last 75 seconds. Visible pages send a heartbeat approximately every 12 seconds; backgrounded or closed browsers age to Offline. This is HTTP heartbeat presence, not a guaranteed WebSocket signal.
- **Admin access alerts** notify the reserved `__admin__` account when an unauthenticated browser opens the admin login page from a new IP/User-Agent fingerprint; alerts are throttled per fingerprint. A successful admin login from an unseen client also triggers an alert if the page-visit alert did not already fire. Security displays recent login-page visits plus recognized successful admin clients. This is a browser/network fingerprint, not a hardware serial number or guaranteed physical-device identity.
- **IP blocks** are enforced by the server before route handling, so a blocked source IP receives a 404 response for public pages, admin pages, static resources and APIs. An admin can unblock the IP from Security. IP bans can also affect unrelated people behind the same household, office, VPN or mobile-carrier NAT address.
- A server cannot erase HTML, JavaScript, images or other source that has already been downloaded or cached by a visitor's browser. The block prevents future server access; it cannot remotely remove already-delivered source from the device.

### Scheduled maintenance and announcements

The maintenance start/end timestamps are saved in the database and checked on the server for every relevant request. The schedule therefore takes effect and ends at the configured times even if the admin panel is closed. An open page also polls the site status so the overlay changes without a manual refresh. Set both date/time values and ensure the host's system clock is synchronized.

Announcement types include update, discount, benefit, warning and information. A browser dismisses a specific announcement ID; publishing changed content creates a new ID so users can see the new message.

### Notification behavior and limitations

A browser's notification permission belongs to its browser profile and site origin. Keeping the same HTTPS domain and VAPID key lets an already-granted permission and subscription continue after front-end updates; on startup the dashboard resynchronizes an existing subscription without asking for permission again. The browser may still require the user to re-enable notifications after clearing site data, changing browser/profile/device, revoking permission, changing origin, or changing the VAPID key.

The dashboard Inbox stores messages even when the browser push service is unavailable. Actual system notifications depend on browser permission, active subscriptions, OS settings, connectivity and push-service delivery. Chrome's **Possible spam** classification is browser-controlled and cannot be overridden by website code. Keep messages relevant and low frequency; use the Inbox as the durable in-site notification record.

### Database reset

The admin's **Reset All Database** action asks for the exact confirmation `RESET ALL DATA`, creates a pre-reset backup ZIP in `DATA_DIR/backups/`, then clears customer accounts, account/team data, glory and clan history, coupons, payment/support records, push subscriptions/inbox/history, audit logs and visitor presence. Owner authentication, core site settings, maintenance/announcement settings, and the VAPID key are retained. Customer and visitor audit/presence/history, IP blocks, failed-login blocks, and known admin-browser records are cleared. Keep a separate off-host copy of backups for disaster recovery.

### Owner IP visibility and visitor location

The admin dashboard excludes owner IP `103.79.182.35` from visitor/audit/security IP lists. Set `OWNER_ADMIN_IPS` to a comma-separated list if the owner uses additional fixed addresses. Visitor city, region and country labels are approximate IP geolocation estimates cached in SQLite.

## Website Deployment Center (GitHub + Namefi + Cloudflare)

The owner-only Admin Panel now includes a **Website Deployment Center**. It can browse a configured GitHub repository, upload multiple files/folders or a ZIP archive into a selected repository path, and create one Git commit. With Railway Auto Deploy enabled for the connected `main` branch, Railway builds and deploys that commit automatically. The panel also performs a read-only Namefi parking/DNS check, checks Cloudflare zone access, and can create/update the Managed Challenge WAF rule.

All service tokens are server-side environment variables only. The UI never accepts or displays raw secrets. Configure `GITHUB_TOKEN`, `GITHUB_REPOSITORY`, `GITHUB_BRANCH`, `NAMEFI_API_KEY`, `NAMEFI_DOMAIN`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ZONE_ID`, and the two Turnstile keys in Railway Variables. The Admin Panel does not require `RAILWAY_API_TOKEN`: GitHub commits trigger Railway Auto Deploy on the connected branch. See `DEPLOYMENT-VARIABLES.example` for the complete checklist.

**Setup guides:** see [`RAILWAY-GITHUB-CLOUDFLARE-SETUP.md`](RAILWAY-GITHUB-CLOUDFLARE-SETUP.md) for the verified `Guild Glory Web` project/service IDs, existing `/data` volume, GitHub and Namefi API key setup, Cloudflare variables, and the required initial source publish. See [`cloudflare/README.md`](cloudflare/README.md) for Cloudflare nameservers/DNS + WAF + Turnstile, Namefi parking-page remediation, and Google Search Console/SEO/favicon steps.

The integration requires a one-time Railway Source connection to the same GitHub repository/branch and Railway Auto Deploy enabled for that branch. The Admin Panel commits files to GitHub; Railway automatically builds the new commit. The panel also offers a read-only Namefi domain/parking check and Cloudflare WAF/Turnstile controls. It does not change Namefi nameservers or DNS records.

## December 2026 source update

This source package includes verified 4-account squad launch accounting/refunds, launch-ID-specific live progress, accurate partial account counts in launch history, the standalone admin-toggleable Matrix 404 page, a gold customer avatar initial, and coupon total-redemption caps with per-account/IP/browser-device anti-reuse checks. Review [`SECURITY-DEPLOYMENT.md`](SECURITY-DEPLOYMENT.md) for the refund verification rules, 404 hosting boundary, coupon limitations, SQL parameterization review and deployment notes.

### Owner-only admin visibility

The `/admin-panel` page and every `/api/admin/*` endpoint are hidden behind the owner public-IP allow-list. The default owner address is `103.79.182.35`; override it with Railway variable `OWNER_ADMIN_IP`, and add any additional fixed owner public addresses through comma-separated `OWNER_ADMIN_IPS`. Keep `TRUST_PROXY_HEADERS=1` only behind Railway/Cloudflare's trusted proxy so the application reads the real visitor IP. Unapproved VPN/proxy exit IPs receive the themed 404 response. IP allow-listing is network access control, not a VPN reputation detector; do not add public VPN exit addresses to the owner allow-list.

In Admin → Website Maintenance & Update System, **Enable Premium 404 Page** controls branded responses for missing pages/files. **Hide User Dashboard with 404** is a separate, OFF-by-default switch that returns the branded 404 for `/dashboard` and `/index` while leaving owner admin access independent.

**Owner network allowlist:** set Railway `OWNER_ADMIN_IP` to the owner's current stable public IP. Optional additional owner IPs can be listed comma-separated in `OWNER_ADMIN_IPS`. Keep `TRUST_PROXY_HEADERS=1` only when deployed behind Railway/Cloudflare's trusted proxy. Any IP not on the allowlist receives a 404 for `/admin-panel` and `/api/admin/*`; VPN/proxy exits are not trusted unless explicitly allowlisted.
