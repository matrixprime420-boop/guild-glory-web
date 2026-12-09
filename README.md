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
