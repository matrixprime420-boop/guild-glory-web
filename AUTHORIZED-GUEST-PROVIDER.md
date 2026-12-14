# Authorized Guest Provider Integration

The site includes an optional adapter for an external provider that is explicitly authorized to issue the account credentials needed by this application. The adapter is disabled by default and does not include or modify any game registration protocol.

## Enable only after provider confirmation

Configure these as Railway Variables (never commit a real API key):

```env
GUEST_PROVIDER_MODE=authorized_api
GUEST_PROVIDER_BASE_URL=https://api.your-authorized-provider.example
GUEST_PROVIDER_ALLOWED_HOST=api.your-authorized-provider.example
GUEST_PROVIDER_API_KEY=YOUR_PRIVATE_PROVIDER_KEY
GUEST_PROVIDER_CREATE_PATH=/v1/guest-accounts
GUEST_PROVIDER_TIMEOUT_SECONDS=25
DATA_DIR=/data
```

`GUEST_PROVIDER_ALLOWED_HOST` must exactly match the hostname in the HTTPS base URL. The adapter rejects HTTP, private/local hosts, redirects, host mismatches, URL credentials, query strings and fragments. TLS verification is always enabled. Environment proxy variables are not inherited. API keys are sent only in the Authorization header and are never written to logs.

## API request contract

The site sends one HTTPS POST request to `BASE_URL + CREATE_PATH`:

```json
{
  "count": 4,
  "region": "BD",
  "prefix": "MTX",
  "active_mode": true
}
```

The provider must return exactly the requested number of fully initialized accounts:

```json
{
  "ok": true,
  "accounts": [
    {
      "uid": "provider-account-uid",
      "password": "provider-issued-password",
      "account_id": "provider-game-account-id",
      "name": "MTX_ACCOUNT",
      "region": "BD",
      "jwt_token": "provider-issued-valid-token",
      "server_url": "https://public-authorized-game-service.example"
    }
  ]
}
```

Each account requires `uid`, `password`, `jwt_token` (or `token`) and a public HTTPS `server_url`. Optional fields: `functional_addrs`, `informational_addrs`, `server_time`, `aes_ak`, `iv_i`, `access_token`, `level`, and `exp`. The account `region` must match the requested region. A partial batch or duplicate UID is rejected; the site will not launch an incomplete squad.

## Rate limits and failures

- HTTP 429 is not retried. The adapter honors `Retry-After` (seconds or HTTP date) and persists the cooldown in `DATA_DIR/guest_registration_cooldown.json`.
- HTTP redirects are rejected. Configure the final HTTPS URL instead.
- HTTP 4xx/5xx, network errors, malformed JSON, invalid credentials shape, wrong region and partial batches fail closed.
- The adapter never rotates IPs/proxies, spoofs client identities, or switches to another provider after an error.
- If generation fails, the existing launch pipeline handles the failure state and idempotent credit refund.

## Default behavior

`GUEST_PROVIDER_MODE=existing` remains the default and preserves the previously installed generator behavior. Do not set `authorized_api` until the authorized provider gives you a production API endpoint, key and confirms this response contract. No provider endpoint or credentials are bundled in this repository.
