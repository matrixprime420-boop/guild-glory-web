# Saved Guest Account Pool

Engine Settings supports a maximum of 20 guest-account ID/password pairs. When **Use saved accounts for user launches** is enabled, the web launch pipeline signs in to four unused saved accounts for a squad. When disabled, the existing automatic guest-account generator remains unchanged.

## Required Railway variable

Generate one Fernet key locally:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Add the output to Railway as `SAVED_ACCOUNTS_ENCRYPTION_KEY`. Keep this value permanent and secret. Do not rotate it unless you first decrypt/re-encrypt the existing `accounts.txt` pool; changing or losing it makes the current pool unreadable.

## Storage and privacy

Credentials are stored in the persistent `DATA_DIR` volume as `accounts.txt`, but the file contents are Fernet-encrypted. The account-pool API returns account IDs and a boolean indicating that a password is stored; it never returns passwords. A blank password in the edit form preserves the currently saved password for that same ID. The file is written atomically with restrictive file permissions. Important: after an account is used by a launch, the existing application also writes runtime/session material to its current team and `token_cache.json` storage formats. Those legacy runtime records were not redesigned or encrypted by this feature, so protect the Railway volume and backups accordingly. This change specifically encrypts the new account-pool `accounts.txt` file.

## Admin setup

1. Add `SAVED_ACCOUNTS_ENCRYPTION_KEY` in Railway Variables and redeploy. Use the generated Fernet key above; never use the example placeholder.
2. Open Admin Panel → Engine Settings → **Add / Manage Accounts**.
3. Add up to 20 account IDs and passwords, then choose **Save Encrypted Pool**.
4. Turn on **Use saved accounts for user launches** and choose **Apply Settings Live**. At least four valid saved entries are required.
5. To return to automatic generation, turn the option off and apply settings.

## Launch behavior

- Maximum configured accounts: 20.
- A launch always requires four accounts.
- Accounts already running in workers are treated as in-use and are not selected for another launch. As each worker remains active, its account stays reserved; a 20-account pool therefore does not imply unlimited simultaneous squads.
- Saved-account mode requires four unused entries before the credit debit occurs.
- The server signs in to each selected account before storing the squad and scheduling workers. If fewer than four accounts can sign in, the launch fails and the existing server-side refund verification flow is used.
- Disable saved-account mode to return to the existing auto-generation behavior.

Use only accounts you own or are authorized to operate.
