#!/usr/bin/env python3
"""Generate a stable VAPID key pair for MATRIX GLORY Web Push."""
from pathlib import Path
import base64
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

ROOT = Path(__file__).resolve().parent
private_path = ROOT / "vapid_private.pem"
key = ec.generate_private_key(ec.SECP256R1())
private_pem = key.private_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption(),
)
public_raw = key.public_key().public_bytes(
    encoding=serialization.Encoding.X962,
    format=serialization.PublicFormat.UncompressedPoint,
)
public_key = base64.urlsafe_b64encode(public_raw).decode("ascii").rstrip("=")
private_path.write_bytes(private_pem)
try:
    private_path.chmod(0o600)
except OSError:
    pass
print("Created:", private_path)
print("\nRailway Variables:")
print("VAPID_PUBLIC_KEY=" + public_key)
print("VAPID_SUBJECT=mailto:admin@matrix-cheats.xyz")
print("\nSet VAPID_PRIVATE_KEY to the FULL contents of vapid_private.pem (including BEGIN/END lines).")
print("Keep the private key secret. Do not commit vapid_private.pem to GitHub.")
