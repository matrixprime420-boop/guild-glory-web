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
