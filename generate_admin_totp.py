#!/usr/bin/env python3
"""Generate a base32 TOTP secret for MATRIX GLORY owner admin login."""
import base64
import secrets

secret = base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")
print("ADMIN_TOTP_SECRET=" + secret)
print()
print("Add this secret to Google Authenticator / Aegis / 2FAS as a Time-based code.")
print("Account name: MATRIX GLORY Admin")
print("Issuer: MATRIX GLORY")
print("Digits: 6 | Period: 30 seconds | Algorithm: SHA1")
print("Provisioning URI (for QR-code generators):")
print("otpauth://totp/MATRIX%20GLORY%20Admin?secret=" + secret + "&issuer=MATRIX%20GLORY&algorithm=SHA1&digits=6&period=30")
print("Keep this secret private. Do not upload it to GitHub.")
