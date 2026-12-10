# Matrix Glory — connection checklist (your verified production service)

This guide is specific to the Railway project and GitHub repository checked for this deployment.

## 1. Verified existing Railway setup

- Railway project: `Guild Glory Web`
- Project ID: `27bdbcc6-b99d-4521-a007-cba2a756cfad`
- Environment: `production`
- Environment ID: `76e0f239-3d9a-4d26-86f0-a0427a44480c`
- Service: `guild-glory-web`
- Service ID: `c36dd707-a13f-413a-a385-a8b8d48bdcb5`
- Connected GitHub source: `matrixprime420-boop/guild-glory-web`
- Connected branch: `main`
- Container port for `matrix-cheats.xyz`: `8080`
- Existing persistent volume: `guild-glory-persistent-data`, mounted at `/data`, 500 MB
- Existing custom domain: `matrix-cheats.xyz` (Railway reports ownership verified and certificate valid at the time this guide was prepared)

Do not delete or detach the `/data` volume during normal code updates. The app's SQLite database and backup files are stored there.

The following non-secret values have already been entered into the Railway service Variables without triggering a redeploy:

```env
DATA_DIR=/data
GITHUB_REPOSITORY=matrixprime420-boop/guild-glory-web
GITHUB_BRANCH=main
RAILWAY_SERVICE_NAME=guild-glory-web
CLOUDFLARE_DOMAIN=matrix-cheats.xyz
TURNSTILE_ALLOWED_HOSTNAMES=matrix-cheats.xyz,www.matrix-cheats.xyz
```

Railway's injected `RAILWAY_PROJECT_ID`, `RAILWAY_ENVIRONMENT_ID`, and `RAILWAY_SERVICE_ID` are already present in the service environment. Do not manually overwrite them unless Railway stops injecting them.

## 2. The only two integration credentials still needed for the website's Deployment Center

The ChatGPT GitHub and Railway connections are separate from API credentials used by your own website. The Deployment Center runs inside your Railway container, so it needs its own tokens stored as Railway Variables.

### GitHub token

1. Open GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens.
2. Create a token with resource owner `matrixprime420-boop`.
3. Under repository access, choose **Only select repositories** and select `guild-glory-web`.
4. Repository permissions: **Contents: Read and write**. Metadata read is normally automatically granted.
5. Create the token and copy it once.
6. In Railway service Variables, add `GITHUB_TOKEN` with that token as its value.

Do not grant Administration, Actions, organization-wide access, or unrelated repository permissions for this integration. The upload code uses repository content/Git data operations only.

### Railway API token

1. Open the `Guild Glory Web` project in Railway.
2. Open Project Settings → Tokens (wording may vary slightly in the dashboard).
3. Create a **Project token** scoped to the `production` environment. Do not use an account-wide token for this website integration.
4. In Railway service Variables, add `RAILWAY_API_TOKEN` with the project token value.

The integration uses the Railway GraphQL API at `https://backboard.railway.com/graphql/v2` to inspect the configured service and trigger a deployment of a specific Git commit SHA. The project token is limited to the project environment.

## 3. Cloudflare variables and minimum permissions

The Cloudflare and Turnstile variable names were visible in the Railway service Variables when checked, but OAuth access intentionally redacts their values. Keep the values private and verify them in Railway yourself.

For `CLOUDFLARE_API_TOKEN`, use a token restricted to the `matrix-cheats.xyz` zone with:

- Zone → Zone → Read
- Zone → Zone WAF → Read
- Zone → Zone WAF → Edit

The application checks the zone and reads/creates/updates a zone-level custom WAF ruleset. DNS Write is not needed by the app because it does not edit DNS records. Turnstile widget management API permissions are also not needed: create the widget in Cloudflare Dashboard and use its Site Key and Secret Key below.

Add/verify these service variables:

```env
CLOUDFLARE_API_TOKEN=YOUR_NEW_ROTATED_ZONE_SCOPED_TOKEN
CLOUDFLARE_ZONE_ID=YOUR_MATRIX_CHEATS_ZONE_ID
CLOUDFLARE_DOMAIN=matrix-cheats.xyz
TURNSTILE_SITE_KEY=YOUR_TURNSTILE_SITE_KEY
TURNSTILE_SECRET_KEY=YOUR_TURNSTILE_SECRET_KEY
TURNSTILE_ALLOWED_HOSTNAMES=matrix-cheats.xyz,www.matrix-cheats.xyz
TURNSTILE_REQUIRED=1
```

Important: an earlier Cloudflare API token was pasted into the chat. Treat it as compromised: revoke it in Cloudflare and replace the Railway `CLOUDFLARE_API_TOKEN` value with a newly created token. Never paste API tokens or Turnstile Secret Keys into chat, GitHub, source files, screenshots, or the Admin Panel.

`TURNSTILE_REQUIRED=1` makes registration, customer sign-in, and owner admin sign-in fail closed if the widget keys are missing, invalid, expired, or rejected by Cloudflare. Only keep it enabled after checking both key values and the hostname list. The selected Cloudflare widget mode should be **Managed**.

## 4. Activate / verify Cloudflare edge protection

1. Confirm the Cloudflare zone for `matrix-cheats.xyz` is **Active**. If it is pending, update the domain nameservers at Namefi to the two nameservers Cloudflare assigned to the zone. Do not guess nameservers.
2. In Cloudflare DNS, use the exact Railway target returned by the Railway domain settings. The apex custom domain currently reports `mtmsmvjy.up.railway.app` as its CNAME target; use the current value displayed in Railway if it changes.
3. Confirm the DNS record and certificate status before enabling the Cloudflare proxy or Full (strict).
4. Once the project source is deployed and the required variables are present, open Admin Panel → Website Deployment Center → **Check Cloudflare**.
5. If the zone check succeeds and the zone is active, click **Apply / Verify Managed Challenge** once. The app creates or updates the named rule. Do not create a duplicate rule manually.

The Managed Challenge rule challenges requests for `matrix-cheats.xyz` and `www.matrix-cheats.xyz` but exempts Cloudflare-verified bots. It is not a guarantee against every attack; keep application rate limits and account protections enabled.

## 5. GitHub → Railway deployment workflow

Railway already has the `guild-glory-web` service source connected to `matrixprime420-boop/guild-glory-web` branch `main`.

Recommended workflow for the Admin Panel's explicit two-step process:

1. In Railway service settings, check the source/deploy trigger. If GitHub auto-deploy-on-push is enabled, disable it only if you want the separate **Check Update & Redeploy** action to be the sole deployment trigger.
2. Admin Panel → Website Deployment Center → Check GitHub.
3. Browse to the destination folder or enter the repository path.
4. Select files, a folder, or a ZIP; inspect the target path and commit message.
5. Click **Upload & Commit to GitHub**.
6. Click **Check Update & Redeploy** to deploy that exact commit to the already-connected Railway service.
7. Watch Deployment Activity until Railway reports SUCCESS, then test the site.

If you prefer automatic deploy-on-push, leave it enabled and wait for Railway to deploy the GitHub commit; do not also click the manual redeploy button for the same commit, or you may create a duplicate deployment.

## 6. This ZIP is not yet the live GitHub source

The repository's currently connected `main` branch was inspected before preparing this package. Its latest commit did not yet contain the Deployment Center module (`deployment_integrations.py`) that is included in this ZIP. Therefore the website's new Deployment Center will not appear on the live site until the updated ZIP's project files are committed to the repository root and deployed.

When publishing manually, extract the ZIP and upload the *contents* of the `guild-glory-web-main` folder into the root of `matrixprime420-boop/guild-glory-web` on branch `main`. Preserve the `assets/`, `templates/`, and `cloudflare/` folder structure. Do not upload the outer folder as a nested directory, and do not upload runtime data, `.env`, database, backup, or private key files.

Once the code is live and the two integration tokens above are configured, the Admin Panel's Website Deployment Center can perform subsequent folder/file/ZIP uploads and deploy updates.
