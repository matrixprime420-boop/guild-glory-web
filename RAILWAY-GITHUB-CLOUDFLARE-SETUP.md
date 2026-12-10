# Matrix Glory — GitHub, Namefi, Railway Auto Deploy and Cloudflare setup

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
CLOUDFLARE_DOMAIN=matrix-cheats.xyz
TURNSTILE_ALLOWED_HOSTNAMES=matrix-cheats.xyz,www.matrix-cheats.xyz
```

Railway's injected `RAILWAY_PROJECT_ID`, `RAILWAY_ENVIRONMENT_ID`, and `RAILWAY_SERVICE_ID` are already present in the service environment. Do not manually overwrite them unless Railway stops injecting them.

## 2. GitHub token and Namefi API key (no Railway API token needed)

### GitHub fine-grained token

1. Open GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens.
2. Create a token with resource owner `matrixprime420-boop`.
3. Under repository access, choose **Only select repositories** and select `guild-glory-web`.
4. Repository permissions: **Contents: Read and write**. Metadata read is normally automatically granted.
5. Create the token and copy it once.
6. In Railway service Variables, set `GITHUB_TOKEN` to that token.

Do not grant Administration, Actions, organization-wide access, or unrelated repository permissions. The upload uses repository Contents/Git data operations only.

### Namefi API key for Check Domain

1. Open your Namefi account and create/copy an API key from its API Keys page.
2. In Railway → `guild-glory-web` → Variables, set `NAMEFI_API_KEY` to the key and `NAMEFI_DOMAIN=matrix-cheats.xyz`.
3. Admin Panel → Website Deployment Center → **Check Domain** performs a read-only domain parking check and (when available) summarizes A/AAAA/CNAME records.

The Namefi API key is sent only from the server to Namefi using the `x-api-key` header. The domain check does not create, update, or delete DNS records. Namefi's public production API documents DNS and parking checks; see the Namefi DNS Operations guide: https://docs.namefi.io/docs/03-getting-started/05-dns-operations.

### Railway Auto Deploy (no Railway API token)

Railway already has `guild-glory-web` connected to `matrixprime420-boop/guild-glory-web` branch `main`. Keep the source connection and enable **Auto Deploy** for that branch in the Railway service's Source settings.

When the Admin Panel creates a GitHub commit, Railway automatically starts its build/deployment. This website's Deployment Center deliberately does not call the Railway API, does not ask for `RAILWAY_API_TOKEN`, and does not display a direct Railway deployment status. Use the GitHub Deployment panel to confirm the new commit, and Railway's Deployments tab to see build success/failure.

Do not disconnect the GitHub source or change the `/data` volume. If Auto Deploy is enabled, do not also manually redeploy the same commit; that can create duplicate deployments.

## 3. Cloudflare variables and minimum permissions

The Cloudflare and Turnstile variable names were visible in the Railway service Variables when checked, but OAuth access intentionally redacts their values. Keep the values private and verify them in Railway yourself.

For `CLOUDFLARE_API_TOKEN`, use a token restricted to the `matrix-cheats.xyz` zone with:

- Zone → Zone → Read
- Zone → Zone WAF → Read
- Zone → Zone WAF → Edit

The application checks the zone and reads/creates/updates a zone-level custom WAF ruleset. DNS Write is not needed by the app because it does not edit DNS records. Turnstile widget management API permissions are also not needed: create the widget in Cloudflare Dashboard and use its Site Key and Secret Key below.

Add/verify these service variables:

```env
NAMEFI_API_KEY=YOUR_NAMEFI_API_KEY
NAMEFI_DOMAIN=matrix-cheats.xyz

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

## 5. GitHub → Railway Auto Deploy workflow

1. In Railway service Settings → Source, keep `matrixprime420-boop/guild-glory-web` and branch `main` connected.
2. Enable **Auto Deploy** for `main`.
3. Admin Panel → Website Deployment Center → Check GitHub.
4. Browse the repository folder or enter the target path.
5. Select files, a complete folder, or a ZIP; inspect the target path and commit message.
6. Click **Save Files to GitHub**. The panel creates one commit and reports the commit SHA/link.
7. Railway automatically builds and deploys that commit. Open Railway → Deployments to confirm the actual build result.

There is no `RAILWAY_API_TOKEN` variable and no Railway redeploy/status button in this Admin Panel. The GitHub Deployment panel only verifies the saved repository commit; it does not claim the Railway build is successful. Railway's Deployments tab remains the authoritative build status.

## 6. This ZIP is not yet the live GitHub source

The repository's currently connected `main` branch was inspected before preparing this package. Its latest commit did not yet contain the Deployment Center module (`deployment_integrations.py`) that is included in this ZIP. Therefore the website's new Deployment Center will not appear on the live site until the updated ZIP's project files are committed to the repository root and deployed.

When publishing manually, extract the ZIP and upload the *contents* of the `guild-glory-web-main` folder into the root of `matrixprime420-boop/guild-glory-web` on branch `main`. Preserve the `assets/`, `templates/`, and `cloudflare/` folder structure. Do not upload the outer folder as a nested directory, and do not upload runtime data, `.env`, database, backup, or private key files.

Once the code is live and the two integration tokens above are configured, the Admin Panel's Website Deployment Center can perform subsequent folder/file/ZIP uploads and deploy updates.
