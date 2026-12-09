# Cloudflare protection setup for matrix-cheats.xyz

This project is prepared to run behind Cloudflare, but no Cloudflare Zone ID, API token, DNS access, or account connection was supplied. Therefore this ZIP does **not** claim that Cloudflare is already connected. The zone owner must apply the steps below in the Cloudflare dashboard.

## 1. Put DNS behind Cloudflare

1. Add `matrix-cheats.xyz` to the Cloudflare account and complete the registrar nameserver change.
2. In **DNS → Records**, point the apex and `www` records to the hosting provider's actual origin target. Turn on the orange-cloud **Proxied** setting for the website hostname. Do not guess the origin IP; use the host's assigned target.
3. In **SSL/TLS → Overview**, select **Full (strict)** after the origin has a valid certificate. Enable **Always Use HTTPS** and Automatic HTTPS Rewrites.
4. Keep the origin hostname/IP private where the host supports it. At the origin firewall, allow inbound web traffic only from Cloudflare's published IP ranges when practical. Refresh that allowlist from Cloudflare's official IP-range page as it changes.

## 2. Automatic visitor verification

In **Security → WAF → Custom rules**, create a rule:

- Name: `Protect matrix-cheats.xyz with Managed Challenge`
- Expression: `(http.host eq "matrix-cheats.xyz")`
- Action: **Managed Challenge**

If `www.matrix-cheats.xyz` is also used, add it to the expression: `(http.host in {"matrix-cheats.xyz" "www.matrix-cheats.xyz"})`. Put this rule above any broader Skip/Allow rules. Cloudflare challenges visitors automatically and remembers successful clearance for the configured clearance lifetime; it does not need to display a challenge on every page view. Test from a private browser session before enabling stricter rules for all visitors.

Also enable Cloudflare's **Managed Rules** for the zone. Consider separate rate-limit rules for `/api/auth/login`, `/api/auth/register`, and `/api/admin/login`; tune them to avoid locking out legitimate users behind shared mobile carrier IPs.

## 3. Trust proxy headers safely

Set this app environment variable only after the origin is reachable through a trusted proxy and direct-origin access is blocked/restricted:

```env
TRUST_PROXY_HEADERS=1
```

The app uses forwarded HTTPS indicators for the `Secure` session cookie only when this flag is enabled. Do not enable it on a publicly reachable direct-origin server, because clients could forge forwarded headers.

## 4. Validate

- Open the site in a private window: Cloudflare should show a Managed Challenge when its risk engine decides verification is required.
- Confirm the site redirects to HTTPS and the browser session cookie is `Secure`, `HttpOnly`, and `SameSite=Strict`.
- Confirm static assets, `/sw.js`, login, dashboard, and push subscribe/unsubscribe work after a successful challenge.
- Check Cloudflare **Security → Events** for blocks/challenges and adjust false positives.

## Important limitation

Cloudflare cannot be connected from the source code alone. The DNS zone, nameserver change, WAF rule, SSL mode, origin firewall, and API credentials belong to the domain owner. Never place a Cloudflare Global API Key or API token in the ZIP, browser JavaScript, or source repository.
