# -*- coding: utf-8 -*-
"""Authorized external guest-account provider adapter.

This module only calls an operator-configured, documented HTTPS provider API.
It does not implement game registration protocols, proxy rotation, IP rotation,
client impersonation, or retries that bypass provider rate limits.

Expected response contract:
{
  "ok": true,
  "accounts": [
    {
      "uid": "...", "password": "...", "account_id": "...",
      "name": "...", "region": "BD", "jwt_token": "...",
      "server_url": "https://..."
    }
  ]
}
"""
from __future__ import annotations

import ipaddress
import json
import os
import time
from datetime import timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse

import requests


class AuthorizedProviderError(RuntimeError):
    """Base error raised by the configured authorized provider adapter."""


class ProviderNotConfigured(AuthorizedProviderError):
    pass


class ProviderRateLimited(AuthorizedProviderError):
    def __init__(self, retry_after: float):
        self.retry_after = max(1.0, float(retry_after))
        super().__init__(f"Provider rate limited the request; retry after {self.retry_after:.0f}s")


_DATA_DIR = os.path.abspath(os.environ.get("DATA_DIR") or os.path.join(os.path.dirname(__file__), "data"))
_COOLDOWN_FILE = os.path.join(_DATA_DIR, "guest_registration_cooldown.json")


def _callback(callback, message: str) -> None:
    if callback:
        try:
            callback(message)
        except Exception:
            pass


def _retry_after_seconds(value: str | None, default: float = 300.0) -> float:
    if not value:
        return float(default)
    value = str(value).strip()
    try:
        return max(1.0, float(value))
    except ValueError:
        try:
            dt = parsedate_to_datetime(value)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return max(1.0, dt.timestamp() - time.time())
        except Exception:
            return float(default)


def _save_cooldown(seconds: float) -> float:
    os.makedirs(_DATA_DIR, exist_ok=True)
    now = time.time()
    current = 0.0
    try:
        with open(_COOLDOWN_FILE, "r", encoding="utf-8") as f:
            current = float((json.load(f) or {}).get("cooldown_until") or 0.0)
    except Exception:
        pass
    until = max(current, now + max(1.0, float(seconds)))
    temp = _COOLDOWN_FILE + ".tmp"
    with open(temp, "w", encoding="utf-8") as f:
        json.dump({"cooldown_until": until, "recorded_at": now, "source": "authorized_provider_http_429"}, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, _COOLDOWN_FILE)
    return until


def _cooldown_remaining() -> float:
    try:
        with open(_COOLDOWN_FILE, "r", encoding="utf-8") as f:
            until = float((json.load(f) or {}).get("cooldown_until") or 0.0)
        return max(0.0, until - time.time())
    except Exception:
        return 0.0


def _public_https_url(value: str, label: str) -> str:
    parsed = urlparse(str(value or "").strip())
    if parsed.scheme != "https" or not parsed.hostname:
        raise ProviderNotConfigured(f"{label} must be an HTTPS URL")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ProviderNotConfigured(f"{label} must not contain credentials, query strings, or fragments")
    host = parsed.hostname.rstrip(".").lower()
    if host in {"localhost", "localhost.localdomain"} or host.endswith((".local", ".internal")):
        raise ProviderNotConfigured(f"{label} must use a public provider hostname")
    try:
        ip = ipaddress.ip_address(host)
        if not ip.is_global:
            raise ProviderNotConfigured(f"{label} must not point to a private or reserved IP address")
    except ValueError:
        pass
    return parsed.geturl().rstrip("/")


def _read_config() -> tuple[str, str, str, int]:
    base_url = _public_https_url(os.environ.get("GUEST_PROVIDER_BASE_URL", ""), "GUEST_PROVIDER_BASE_URL")
    allowed_host = os.environ.get("GUEST_PROVIDER_ALLOWED_HOST", "").strip().lower().rstrip(".")
    api_key = os.environ.get("GUEST_PROVIDER_API_KEY", "").strip()
    path = os.environ.get("GUEST_PROVIDER_CREATE_PATH", "/v1/guest-accounts").strip()
    timeout = int(os.environ.get("GUEST_PROVIDER_TIMEOUT_SECONDS", "25"))
    host = urlparse(base_url).hostname.lower().rstrip(".")
    if not allowed_host or host != allowed_host:
        raise ProviderNotConfigured("GUEST_PROVIDER_ALLOWED_HOST must exactly match the HTTPS provider hostname")
    if len(api_key) < 20:
        raise ProviderNotConfigured("GUEST_PROVIDER_API_KEY is missing or too short")
    if not path.startswith("/") or ".." in path or "?" in path or "#" in path:
        raise ProviderNotConfigured("GUEST_PROVIDER_CREATE_PATH must be a safe absolute API path")
    timeout = min(60, max(5, timeout))
    return base_url + path, api_key, host, timeout


def _validate_account(item: object, region: str) -> dict:
    if not isinstance(item, dict):
        raise AuthorizedProviderError("Provider response contains an invalid account record")
    uid = str(item.get("uid") or "").strip()
    password = str(item.get("password") or "")
    token = str(item.get("jwt_token") or item.get("token") or "").strip()
    server_url = _public_https_url(str(item.get("server_url") or ""), "account server_url")
    account_region = str(item.get("region") or region).upper()
    if not uid or not password or not token:
        raise AuthorizedProviderError("Provider account is missing uid, password, or JWT token")
    if account_region != region.upper():
        raise AuthorizedProviderError("Provider returned an account for the wrong region")
    account_id = str(item.get("account_id") or uid)
    name = str(item.get("name") or item.get("nickname") or f"MTX_{uid[-4:]}")[:48]
    return {
        "uid": uid,
        "password": password,
        "account_id": account_id,
        "name": name,
        "nickname": name,
        "region": account_region,
        "jwt_token": token,
        "token": token,
        "server_url": server_url,
        "functional_addrs": str(item.get("functional_addrs") or ""),
        "informational_addrs": str(item.get("informational_addrs") or ""),
        "server_time": int(item.get("server_time") or time.time()),
        "aes_ak": item.get("aes_ak") or "",
        "iv_i": item.get("iv_i") or "",
        "access_token": item.get("access_token"),
        "level": int(item.get("level") or 1),
        "exp": int(item.get("exp") or 0),
    }


def generate_accounts(count: int, region: str, prefix: str, active_mode: bool = True, callback=None) -> list[dict]:
    """Request a complete batch from an explicitly configured authorized provider.

    No retries are performed. HTTP 429 persists Retry-After and stops the launch.
    The endpoint must return the exact requested number of fully usable accounts.
    """
    remaining = _cooldown_remaining()
    if remaining > 0:
        _callback(callback, f"[UPSTREAM_RATE_LIMITED] Authorized provider cooldown active; retry_after={int(remaining + 0.99)}s. No request sent.")
        raise ProviderRateLimited(remaining)

    endpoint, api_key, _host, timeout = _read_config()
    payload = {
        "count": int(count),
        "region": str(region).upper(),
        "prefix": str(prefix),
        "active_mode": bool(active_mode),
    }
    session = requests.Session()
    # Do not inherit proxy variables or follow redirects; TLS verification stays enabled.
    session.trust_env = False
    try:
        response = session.post(
            endpoint,
            json=payload,
            headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json", "Content-Type": "application/json", "User-Agent": "MatrixGlory-AuthorizedProvider/1.0"},
            timeout=(5, timeout),
            verify=True,
            allow_redirects=False,
        )
    except requests.RequestException as exc:
        raise AuthorizedProviderError(f"Authorized guest provider connection failed: {type(exc).__name__}") from None
    finally:
        session.close()

    if response.status_code == 429:
        wait = _retry_after_seconds(response.headers.get("Retry-After"))
        _save_cooldown(wait)
        _callback(callback, f"[UPSTREAM_RATE_LIMITED] Authorized provider returned HTTP 429; retry_after={int(wait + 0.99)}s. No automatic retry or proxy rotation will be attempted.")
        raise ProviderRateLimited(wait)
    if response.is_redirect:
        raise AuthorizedProviderError("Authorized provider redirects are not allowed; configure the final HTTPS API URL")
    if response.status_code < 200 or response.status_code >= 300:
        raise AuthorizedProviderError(f"Authorized provider returned HTTP {response.status_code}")
    try:
        data = response.json()
    except ValueError:
        raise AuthorizedProviderError("Authorized provider returned invalid JSON") from None
    if not isinstance(data, dict) or data.get("ok") is not True or not isinstance(data.get("accounts"), list):
        raise AuthorizedProviderError("Provider response must contain ok=true and an accounts array")
    raw_accounts = data["accounts"]
    if len(raw_accounts) != int(count):
        raise AuthorizedProviderError(f"Provider returned {len(raw_accounts)}/{count} accounts; an exact complete batch is required")
    accounts = [_validate_account(item, region) for item in raw_accounts]
    uids = [item["uid"] for item in accounts]
    if len(set(uids)) != len(uids):
        raise AuthorizedProviderError("Provider returned duplicate account UIDs")
    for index, account in enumerate(accounts, 1):
        _callback(callback, f"[OK] [Account {index}/{count}] Created: {account['name']} | UID: {account['uid']} | Status: authorized-provider")
    return accounts
