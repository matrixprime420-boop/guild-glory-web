# Matrix Glory — Cloudflare, domain, SEO and deployment setup

This project includes an owner-only **Website Deployment Center** in the Admin Panel. It can commit selected files/folders to GitHub, trigger a Railway deployment for the exact commit, check Cloudflare zone access, and add a Cloudflare Managed Challenge rule.

The ZIP cannot sign in to your GitHub, Railway, Namefi or Cloudflare accounts. You must create credentials in those services and put them in Railway Variables. Never paste API tokens or secret keys into the website UI, GitHub repository, screenshots, or chat.

## 1. Railway persistent settings and application variables

In Railway, open the `guild-glory-web` service → Variables. Keep your existing application variables and add the following:

```env
# Persistent application data — keep the mounted volume and this path across deploys
DATA_DIR=/data

# GitHub fine-grained personal access token; never commit this value
GITHUB_TOKEN=replace_with_github_token
GITHUB_REPOSITORY=OWNER/REPOSITORY
GITHUB_BRANCH=main

# Railway Public API token
RAILWAY_API_TOKEN=replace_with_railway_token
# Railway normally injects these system variables automatically.
# Add them manually only if they are absent in your service environment:
# RAILWAY_PROJECT_ID=...
# RAILWAY_ENVIRONMENT_ID=...
# RAILWAY_SERVICE_ID=...
RAILWAY_SERVICE_NAME=guild-glory-web

# Cloudflare zone/WAF management
CLOUDFLARE_API_TOKEN=replace_with_cloudflare_api_token
CLOUDFLARE_ZONE_ID=replace_with_cloudflare_zone_id
CLOUDFLARE_DOMAIN=matrix-cheats.xyz

# Cloudflare Turnstile widget keys
TURNSTILE_SITE_KEY=replace_with_turnstile_site_key
TURNSTILE_SECRET_KEY=replace_with_turnstile_secret_key
TURNSTILE_ALLOWED_HOSTNAMES=matrix-cheats.xyz,www.matrix-cheats.xyz
TURNSTILE_REQUIRED=1
```

`TURNSTILE_REQUIRED=1` makes sign-in, sign-up and owner admin login fail closed if the Turnstile keys are missing or invalid. Set it only after both keys are configured and the widget hostname list is correct. If you are still setting up the integration, leave it as `0` temporarily.

Do not change or delete `/data` during a normal code update. The deployment tool blocks `.env`, private keys, SQLite databases, runtime storage folders and common secret files from GitHub uploads.

## 2. GitHub connection and folder uploads

1. In GitHub, create a **fine-grained personal access token** restricted to the one repository that contains this website.
2. Grant repository **Contents: Read and write**. Metadata read is normally included. Do not grant organization or administration permissions unless your organization requires them for repository access.
3. Put the token in `GITHUB_TOKEN` in Railway Variables.
4. For this verified setup, use `GITHUB_REPOSITORY=matrixprime420-boop/guild-glory-web` and `GITHUB_BRANCH=main`.
5. Save Railway Variables and redeploy the service once so the variables become available.
6. Open Admin Panel → **Website Deployment Center**. Use **Check GitHub** to verify access, then browse a repository folder or type its path.
7. Choose files, a folder (supported browsers expose the folder picker), or a ZIP archive. Set the target folder and commit message, then use **Upload & Commit to GitHub**.

Limits: up to 200 files and 35 MB total per batch; 8 MB per individual file. ZIP archives are expanded in memory (not on the server filesystem), and their paths are checked before commit. A selected target path is prepended to each relative upload path. Existing files at the same path are replaced in the new commit. This tool does not delete repository files.

If GitHub branch protection blocks direct pushes, the upload will fail safely. Adjust repository rules for the authorized automation account or use a branch that accepts the commit; do not disable protections for the whole repository without considering your workflow.

## 3. Railway connection and automatic deployment

1. In Railway, open the existing `guild-glory-web` service and confirm its **Source** is connected to the same GitHub repository and branch configured above. This is a one-time prerequisite; this integration does not silently change Railway's source repository or service settings.
2. In that service's deploy/source settings, disable automatic deploy-on-push if you want the Admin Panel's **Check Update & Redeploy** button to be the only deployment trigger. Otherwise, a GitHub commit may start one automatic deployment and the button may start a second deployment.
3. Create a Railway **Project token** scoped to the `production` environment of `Guild Glory Web` and set it as `RAILWAY_API_TOKEN`. Avoid an account-wide token.
4. Railway usually injects `RAILWAY_PROJECT_ID`, `RAILWAY_ENVIRONMENT_ID`, and `RAILWAY_SERVICE_ID` into the service. Confirm those are present in the service variables/runtime; manually set them only if they are not injected.
5. Redeploy once after adding the variables.
6. In Admin Panel → **Website Deployment Center**, use **Check Railway**. Once connected, use **Check Update & Redeploy**. The app reads the configured GitHub branch HEAD and calls Railway's `serviceInstanceDeployV2` with that exact commit SHA.

The Railway API validates that the commit belongs to the service's connected GitHub repository. A successful API response means a deployment was triggered, not necessarily that the build completed successfully. Watch deployment status/history in the panel and verify the public health URL. A failed build leaves the previous successful Railway deployment serving traffic according to Railway's deployment behavior.

## 4. Activate Cloudflare DNS for matrix-cheats.xyz (Namefi parking-page fix)

The supplied screenshot shows a Namefi domain-parking page. That is a registrar/DNS routing issue; changing Python/HTML alone cannot remove it. The actual Namefi account and Cloudflare zone must be configured by the domain owner.

1. Add `matrix-cheats.xyz` to your Cloudflare account and complete Cloudflare's DNS scan.
2. In Cloudflare, copy the two authoritative nameservers shown for this zone.
3. Sign in to Namefi → domain management → nameserver/DNS settings. Replace the Namefi nameservers with the exact two Cloudflare nameservers. This nameserver change must be performed at the registrar; it cannot be done by this app.
4. Remove only the Namefi parking/forwarding records that point the website to the parking page. Keep unrelated MX, email, domain-verification and other records that you still use.
5. In Railway → `guild-glory-web` → Settings/Networking/Domains, add **both** `matrix-cheats.xyz` and `www.matrix-cheats.xyz` to the same service. Note the exact target hostname Railway provides (often a `*.up.railway.app` hostname, but use the actual value shown for your service).
6. In Cloudflare DNS, create/update the apex `@` CNAME to the exact Railway target (Cloudflare supports CNAME flattening at the apex). Create/update `www` as a CNAME to that same Railway target so Railway receives both configured custom hostnames before the app's `www` → apex redirect runs.
7. Initially set the web records to **DNS only** while Railway verifies the domain and provisions its origin certificate. Do not guess the Railway target. Keep email MX/TXT records as supplied by your mail provider.
8. Once Railway reports the custom domain as verified and HTTPS certificate is ready, enable Cloudflare proxy (orange cloud) for the web records. Set Cloudflare SSL/TLS mode to **Full (strict)**. Full (strict) requires a valid origin certificate matching the hostname; enabling it too early can cause HTTP 526 errors.
9. The app redirects `www.matrix-cheats.xyz` to the canonical `https://matrix-cheats.xyz` host. Make sure both hostnames resolve to the app before enabling the redirect path.
10. Wait for DNS propagation and test `https://matrix-cheats.xyz`, `https://www.matrix-cheats.xyz`, `/robots.txt`, `/sitemap.xml` and `/favicon.ico` from a private browser session.

Do not create a DNS record to a guessed IP. Railway's assigned target hostname is authoritative for this setup. Nameserver activation can take time depending on the registrar and DNS caches.

## 5. Cloudflare API token and Managed Challenge

Create a Cloudflare API token limited to the `matrix-cheats.xyz` zone with:

- **Zone / Zone / Read** (to verify the zone)
- **Zone / Zone WAF / Read** (to inspect the existing custom-rules entrypoint)
- **Zone / Zone WAF / Edit** (to create or update the custom-rules entrypoint)

Restrict the token to the `matrix-cheats.xyz` zone. DNS Write is not required by this app because the deployment integration does not edit DNS records. Turnstile API management permissions are not required: create the widget in Cloudflare Dashboard and configure its Site Key and Secret Key as separate Railway variables.

Set its value as `CLOUDFLARE_API_TOKEN`; set the exact zone identifier as `CLOUDFLARE_ZONE_ID`. The app's Cloudflare action is only enabled once the zone is active. After nameservers are pointed to Cloudflare and the zone is active:

1. Open Admin Panel → Website Deployment Center.
2. Use **Check Cloudflare** to test token and zone access.
3. Use **Apply / Verify Managed Challenge** to create or update the named WAF rule.

The rule applies a Cloudflare Managed Challenge to requests for the apex and `www` hostnames, excluding Cloudflare-verified bots (`cf.client.bot`). It is an edge-level challenge, so a first-time visitor may see Cloudflare verification before the app loads. Do not add a second duplicate rule manually. You can review or disable the rule in Cloudflare WAF Custom Rules by its description: **Matrix Glory - Managed Challenge - Admin Deployment Center**.

Managed Challenge is not a guarantee against every DDoS or application-layer abuse. Keep Railway/app rate limits, secure authentication and monitoring in place. For especially sensitive endpoints, create suitable Cloudflare rate-limiting rules in the dashboard after verifying your Cloudflare plan supports the desired rule/action. Avoid rules that challenge or block `/api/` in ways that break app requests after a visitor has passed the site challenge.

## 6. Turnstile human verification

1. In Cloudflare Dashboard → Turnstile, create a Managed widget.
2. Add these allowed hostnames: `matrix-cheats.xyz` and `www.matrix-cheats.xyz`.
3. Copy its **Site Key** to `TURNSTILE_SITE_KEY` and **Secret Key** to `TURNSTILE_SECRET_KEY` in Railway Variables.
4. Set `TURNSTILE_ALLOWED_HOSTNAMES=matrix-cheats.xyz,www.matrix-cheats.xyz` and `TURNSTILE_REQUIRED=1`.
5. Redeploy `guild-glory-web` and test customer sign-in, sign-up and owner admin login.

The site key is public and is rendered in the browser. The secret key is only used by the server. The server calls Cloudflare Siteverify and validates success, hostname and the `auth` action. The widget mode should be **Managed**. The app does not need a Cloudflare Account Turnstile API permission because the widget is created in the dashboard; only its two widget keys are used at runtime. Turnstile tokens are short-lived and single-use; after a failed attempt the form resets the widget and requests a fresh token. If Cloudflare verification is down while `TURNSTILE_REQUIRED=1`, authentication fails closed.

## 7. Google Search, favicon and sitemap

The app now serves:

- `https://matrix-cheats.xyz/robots.txt`
- `https://matrix-cheats.xyz/sitemap.xml`
- `https://matrix-cheats.xyz/favicon.ico`
- A 48×48 PNG favicon and 180×180 Apple touch icon
- A canonical URL, title, meta description, Open Graph/Twitter metadata and WebSite JSON-LD on the public home page

After DNS and HTTPS work correctly:

1. Add `matrix-cheats.xyz` as a Domain property in Google Search Console and verify it using the DNS TXT record Google provides. Add the TXT record in Cloudflare DNS without removing other TXT records.
2. Use URL Inspection for `https://matrix-cheats.xyz/` and request indexing after Google can fetch the page normally.
3. Submit `https://matrix-cheats.xyz/sitemap.xml` in Search Console.
4. Confirm Google's live test can fetch the homepage, favicon, stylesheet and required resources. Cloudflare's Managed Challenge rule explicitly excludes verified bots, but confirm the actual WAF/security events if Google cannot crawl.
5. Allow time for Google to recrawl. Search-result titles, snippets and favicons are selected by Google and are not guaranteed to update immediately or display exactly the supplied metadata.

The site cannot guarantee that Google will show a particular favicon or exact snippet. A parked-domain page, inaccessible DNS, robots/noindex directives, or a challenge presented to Googlebot can prevent the desired result.

## 8. What this ZIP cannot do without your accounts

- It cannot change Namefi nameservers, delete Namefi parking records, or inspect your registrar account.
- It cannot invent Railway's generated public domain or your Cloudflare zone ID.
- It cannot create tokens inside your accounts or see credentials you have not configured.
- It cannot guarantee that a GitHub commit builds successfully; that depends on the repository, Railway build settings and runtime configuration.
- It cannot guarantee Google ranking, a specific snippet, or a favicon display.

Once the environment variables and one-time DNS/Railway source connection are set, routine file upload and GitHub commit + Railway deploy can be initiated from the website's Admin Panel.


## 9. Verified Railway project details

For the exact project, production environment, service IDs, GitHub repository, persistent volume mount and missing website-level token variables, see [`../RAILWAY-GITHUB-CLOUDFLARE-SETUP.md`](../RAILWAY-GITHUB-CLOUDFLARE-SETUP.md). That guide also notes that the current GitHub `main` branch must receive this ZIP's project files before the new Deployment Center becomes available on the live website.
