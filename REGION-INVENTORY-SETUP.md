# Region Account Inventory

The Engine Settings page includes a region-separated, encrypted account inventory for administrative record keeping. Each region is stored separately in the persistent `DATA_DIR` volume, for example:

- `account_bd.json.enc`
- `account_ind.json.enc`
- `account_id.json.enc`
- `account_me.json.enc`

Each region supports up to 100 records. Imports accept a JSON array, a single account object, or an object containing an `accounts` array. Select the target region before importing. Every row must have a `uid` and `password`; `account_id` may be omitted and will default to `uid`. If a row contains a region, it must match the selected region. Duplicate `uid` and `account_id` values are rejected.

## Encryption

The inventory reuses `SAVED_ACCOUNTS_ENCRYPTION_KEY`, which must be a valid Fernet key configured as a hosting environment secret. The encryption key must remain stable. Changing or losing the key makes the stored encrypted inventories unreadable. File permissions are restricted where supported, writes are atomic, and plaintext inventory files are not written to disk.

## Admin usage

1. Set `SAVED_ACCOUNTS_ENCRYPTION_KEY` in Railway Variables and redeploy.
2. Open Admin Panel → Engine Settings → Region Account Inventory.
3. Select the target region, choose a JSON file and run **Validate JSON**.
4. Choose Merge to preserve existing records or Replace to overwrite only that region, then Import JSON.
5. Use Export JSON only when you need a plaintext backup. Exported files contain passwords/tokens and must be kept private.
6. Add individual records manually or delete individual records from the displayed list.

## Validation and safety boundary

**Validate JSON** performs offline format and field validation only. It does not attempt a real account sign-in, test credentials against an external game service, create sessions, rotate accounts, join guilds, or feed any launch worker. The inventory API is restricted to authenticated admin sessions. Passwords and access tokens are masked from list responses and are only included in an explicit administrator-triggered export.

The pre-existing 20-entry `accounts.txt` setting and launch behavior are preserved separately. This region inventory is not connected to game-login or automated gameplay workflows.

## Storage diagnostics

In Admin Panel → Engine Settings → Region Account Inventory, use **Run Storage Diagnostics** to inspect the storage directory, the Fernet key configuration, the encrypted `accounts.txt` saved guest pool, and each encrypted region inventory file. The diagnostics output contains counts, filenames, encryption/readability state, and safe error descriptions only; it never returns passwords or access tokens.

The diagnostic checks file readability and decryption. It does **not** test credentials against the external game service and cannot identify an account ban, wrong game password, service outage, device challenge, or region-side authentication rejection. A successful storage diagnostic is not proof that a game account can sign in.

The legacy launch setting `use_saved_accounts` selects only the separate encrypted `accounts.txt` pool. Region JSON inventory is a separate administrative archive and does not feed a game login or launch worker. If the saved-account mode is enabled while `accounts.txt` is missing, empty, unreadable, or encrypted with a different key, diagnostics reports that storage/configuration failure. Keep the original `SAVED_ACCOUNTS_ENCRYPTION_KEY` unchanged; do not generate a replacement when encrypted files already exist.
