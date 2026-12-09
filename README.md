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

- The owner email allow-list is fixed in `app.py` to `matrixprime420@gmail.com`; all other email addresses are rejected by the server even if a client changes the form value. Admin access still requires the configured `ADMIN_PASSWORD`. This is an email allow-list plus password, not Google OAuth or a Gmail ownership challenge.
- While the public site is open, user-facing pages poll the no-cache `/api/site/status` endpoint every 1.5 seconds. Turning maintenance on displays a full-page overlay without reloading an already-open dashboard; turning it off removes the overlay. A visitor already on the maintenance page is automatically returned to the same path after maintenance ends. Admin pages/admin APIs remain accessible.
- The maintenance status response sends explicit no-cache headers so browsers and reverse proxies do not reuse stale ON/OFF values.
- Guest-generated nickname prefixes and account-display fallbacks use `MTX` instead of `JXE`.
- WhatsApp and Telegram buttons below the login/sign-up form are shown only when valid HTTPS support URLs have been configured in **Admin → Maintenance & Updates → Public Support Links**.
- Payment submission sends a Web Push alert to subscriptions belonging to the reserved admin account (`__admin__`) only. Sign in to the admin panel on the device that should receive alerts and enable **Payment Alerts**. When a payment is approved or rejected, the customer receives an Inbox item and, where enabled, a browser push notification with the outcome.
