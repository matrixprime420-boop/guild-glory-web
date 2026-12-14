# MATRIX GLORY – implementation notes

This package retains the original project files and adds the requested launch, 404, history, security, avatar and coupon improvements.

## Launch verification and refund

- One credit is deducted together with a durable customer launch record and an independent `launch_history` row in a single SQLite transaction.
- The generator only increments the live counter after an explicit successful account result containing a UID, password and token. Duplicate UIDs do not inflate the counter.
- Four unique usable account records, the persisted team JSON, the independent SQLite team row, four live worker tasks, the ready team record, and a final customer/history/team read-back are checked before a launch is shown as ready.
- A failed launch is refunded only by the server. The owner, customer launch record, independent history record, one-credit debit snapshots and absence of a committed complete team are verified inside `BEGIN IMMEDIATE`. The unique `launch_refunds.launch_id` ledger prevents a second refund. The balance and history update occur in the same transaction.
- On server restart, old `started` launches are rechecked through the same refund transaction because their in-memory worker tasks no longer exist. If any check fails, the credit is not moved and the launch remains available for administrator review.
- The browser only displays the server result; browser state cannot authorize or trigger the refund.

## Live progress and history

The launch status API is owner-scoped and returns no-cache data. During generation it uses the matching in-memory generator progress; terminal states use durable database history and a server-side team read-back. User and admin history display the actual account count, including zero and partial results.

## Premium 404 page

`templates/404.html` is served for application-level missing routes and missing static/template files. The administrator can enable or disable it in Admin Panel → Site Controls. API misses remain JSON 404 responses. A hosting outage, DNS failure, dead Railway service, or CDN/network failure occurs before this application can respond; no application-owned HTML page can be served in those cases. Browser copy/selection blocking is a deterrent only and cannot prevent source inspection, screenshots, devtools or external copying.

## Coupons

Each coupon supports a maximum redemption count (`0` means unlimited). Redemptions are serialized in SQLite and tracked by coupon + account, IP hash and first-party browser/device cookie hash. A unique constraint and transaction prevent simultaneous over-redemption. This is abuse reduction, not a proof of one-human-one-use: VPNs, a new device/browser profile, cookie clearing, new network/IP or separate identities can bypass some signals; shared Wi-Fi/mobile-carrier IPs can also cause false positives. Strong cross-device identity needs a verified phone/email or an external identity provider.

## SQL injection and admin authentication

Database queries use bound SQLite parameters; where optional SQL fragments are assembled, the identifiers/operators are fixed application constants and all user-controlled values remain bound parameters. Admin password verification uses PBKDF2-HMAC-SHA256 and constant-time comparison, with TOTP replay checks and login throttling. No static code review can certify a website as fully immune to SQL injection or other vulnerabilities; deploy behind HTTPS, keep dependencies updated, use strong owner secrets, and run a separate dynamic security test before production.

## Deployment

Use the existing project start command and install dependencies from `requirements.txt`. Persist the configured data directory / SQLite file and backup directory on a Railway Volume or equivalent persistent disk; otherwise user accounts, coupons and launch history can be lost when an ephemeral container is replaced. Do not commit production secrets or live user data to GitHub.
