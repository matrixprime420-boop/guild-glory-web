/* MATRIX GLORY Web Push Service Worker */
"use strict";

// Activate revised worker code immediately and keep existing subscriptions.
self.addEventListener("install", (event) => {
  event.waitUntil(self.skipWaiting());
});
self.addEventListener("activate", (event) => {
  event.waitUntil(clients.claim());
});

self.addEventListener("push", (event) => {
  let payload = {};
  try {
    payload = event.data ? event.data.json() : {};
  } catch (_) {
    payload = { body: event.data ? event.data.text() : "You have a new update." };
  }

  const title = String(payload.title || "MATRIX GLORY").slice(0, 80);
  const options = {
    body: String(payload.body || "You have a new update.").slice(0, 240),
    icon: payload.icon || "/assets/guild-emblem.png",
    badge: payload.badge || "/assets/guild-emblem.png",
    tag: String(payload.tag || "matrix-glory-general").slice(0, 100),
    renotify: false,
    requireInteraction: false,
    silent: false,
    dir: "auto",
    lang: "en",
    timestamp: Number(payload.timestamp || Date.now()),
    data: { url: payload.url || "/dashboard", id: payload.id || "", source: "matrix-cheats.xyz" },
  };
  event.waitUntil(self.registration.showNotification(title, options).catch(() => undefined));
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const requested = event.notification && event.notification.data
    ? String(event.notification.data.url || "/dashboard")
    : "/dashboard";
  const destinationUrl = requested.startsWith("/") && !requested.startsWith("//")
    ? new URL(requested, self.location.origin)
    : new URL("/dashboard", self.location.origin);
  const notificationId = event.notification && event.notification.data
    ? String(event.notification.data.id || "")
    : "";
  if (notificationId) destinationUrl.searchParams.set("push_notification", notificationId);
  const destination = destinationUrl.href;

  event.waitUntil((async () => {
    const windows = await clients.matchAll({ type: "window", includeUncontrolled: true });
    for (const client of windows) {
      if (new URL(client.url).origin === self.location.origin) {
        if ("navigate" in client) await client.navigate(destination);
        return client.focus();
      }
    }
    return clients.openWindow(destination);
  })());
});
