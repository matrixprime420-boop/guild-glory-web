# JXE-GLORY-V2

## Native Browser Push Notifications (Free)

This project includes a native Web Push system using the browser Push API, a root-scope Service Worker (`/sw.js`), VAPID authentication, and the existing JSON storage. It does not require Firebase Cloud Messaging, OneSignal, or a paid notification provider. Browser push delivery itself is free; it still uses your web host's CPU/network quota.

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

The application can auto-generate a local `vapid_private.pem` file on first use. That works on a persistent filesystem. Some free hosting instances use an ephemeral filesystem, so the generated key may disappear on redeploy; changing the VAPID key invalidates old browser subscriptions. To keep the key stable:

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
- **Database & System Reset**: requires the exact phrase `RESET ALL DATA`. Before clearing customer accounts, squad/team records, bot account/token/device data, glory and clan history, coupons, payment/support/push records, and in-memory activity logs, the server creates a timestamped backup ZIP in `backups/`. Admin access, operational payment/region settings, maintenance/update settings, and VAPID configuration are preserved. The admin page provides an authenticated download link for the backup.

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

**Persistence requirement:** `admin_security.json` and `admin_login_guard.json` must survive redeploys. Attach a persistent Railway Volume to the application directory (the same directory that stores the JSON application data), otherwise a fresh ephemeral deployment may recreate the bootstrap password record and reset permanent IP blocks. Back up these files securely; neither is included in the ZIP.

### Permanent IP protection

Three incorrect admin password or authenticator attempts permanently block that client IP across all site routes. An approved admin can review/release blocks from Admin → Security → Permanent IP Blocks, but must log in from a different non-blocked network to do so. Behind Railway or another trusted reverse proxy, set `TRUST_PROXY_HEADERS=1` so the app uses the proxy-provided client address; do not enable this when untrusted clients can directly supply forwarding headers. Permanent IP blocking can affect shared/mobile carrier IPs, so use this protection carefully.

### Push-notification warning on Chrome Android

The service worker now provides consistent notification metadata and non-interruptive display options. However, Chrome's **Possible spam** warning is generated by Chrome's own notification-abuse detection; website JavaScript cannot force-disable or override it. Chrome's help says a recipient can choose **Show notification → Always show → Mark as safe to Chrome** after a warning. Site owners should also review Search Console's Security Issues report and Google Safe Browsing site status, remove unwanted/deceptive content or unexpected redirects, and request review if Google reports a site issue. Keep pushes relevant and low-frequency. Admin payment alerts remain routed only to the `__admin__` subscription; sign in on the target device and enable **Payment Alerts** there.


## Security and dashboard update (December 2026)

- Customer passwords use salted PBKDF2-SHA256 (310,000 rounds). Existing SHA-256 customer password records are upgraded after a successful login.
- User session cookies are HttpOnly, SameSite=Strict and Secure on HTTPS deployments. User sessions now receive a fixed creation time and expire after seven days.
- Customer-facing stats and team responses require authentication, are scoped to the signed-in user's recorded squads, and omit stored game tokens/passwords from the general team and stats endpoints. Squad credential export is restricted to the owning account (or admin).
- Internal account-management APIs and the live console page require an owner/admin session.
- Baseline browser security headers, same-origin CSP, and no-cache headers for HTML/API responses are enabled. The CSP permits inline scripts because the current templates still contain inline application code; a nonce-based CSP would require a separate template refactor.
- User login is rate-limited to eight failed attempts per client IP in a rolling 15-minute window. This in-memory limit resets when the process restarts.
- Admin Push Center shows a live roster of accounts with active browser subscriptions; it refreshes with the existing live panel poll.
- Newly generated customer coupons use the `MTX-XXXXXXXX` format.
- User dashboard uses a premium smoky graphite/stone background treatment.

### Important source-code limitation

HTML, CSS, JavaScript, and all other assets delivered to a browser can be inspected by that browser's owner. Minification or obfuscation only makes inspection harder; it is not encryption and cannot make client code impossible to recover. Keep passwords, API keys, VAPID private keys, game credentials, and privileged logic on the server; do not place secrets in templates or JavaScript. Deploy only over HTTPS and store persistent secrets in the host's environment/secret manager.

### Web Push compatibility

Web Push is not available in every browser/OS combination. It requires HTTPS (except localhost), browser support for Push API/Service Workers, and an explicit user permission grant. Users can enable or disable their own device from the dashboard Inbox.

### Additional customer security notes

- Direct requests for `/dashboard` are redirected to `/login` when there is no valid session. The clan-info and history APIs now require a session and restrict customer results to squads recorded as belonging to that account.
- The general stats endpoint filters account records and launch-progress details to the current customer's squads; internal account-management and raw engine-state endpoints remain admin-only.
- Customer password changes require at least 12 characters with uppercase, lowercase, a number and a symbol. A successful password change revokes the user's existing sessions and issues one new session to the current browser.
- The Push Center roster refreshes on the admin panel's near-live polling loop. It reports saved browser subscriptions and registered device counts; it cannot prove that a device is currently online or that the operating system will display a notification. Invalid endpoints are removed when a push send reports them expired.
