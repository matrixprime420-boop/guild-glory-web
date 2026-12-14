# -*- coding: utf-8 -*-
"""Encrypted, region-separated account inventory for administrative record keeping.

This module deliberately performs offline schema validation only. It does not
contact a game service, create sessions, sign in accounts, or feed launch workers.
"""
from __future__ import annotations

import json
import os
import re
import threading
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

HEADER = "MATRIX-REGION-INVENTORY-V1\n"
MAX_PER_REGION = 100
MAX_FILE_BYTES = 1_500_000
FIELDS = (
    "uid", "password", "account_id", "name", "open_id", "access_token",
    "region", "online_status", "bio_status", "created_at", "credit",
)
SECRET_FIELDS = {"password", "access_token"}
REGION_ALIASES = {
    "BD": "BD", "BANGLADESH": "BD",
    "IND": "IND", "IN": "IND", "INDIA": "IND",
    "ID": "ID", "INDONESIA": "ID",
    "ME": "ME", "MIDDLE EAST": "ME",
    "PK": "PK", "PAKISTAN": "PK",
    "VN": "VN", "VIETNAM": "VN",
    "TH": "TH", "THAILAND": "TH",
    "BR": "BR", "BRAZIL": "BR",
    "NA": "NA", "NORTH AMERICA": "NA",
}


class InventoryError(ValueError):
    pass


class RegionAccountInventory:
    def __init__(self, data_dir: str, allowed_regions: dict[str, str] | None = None,
                 key_env: str = "SAVED_ACCOUNTS_ENCRYPTION_KEY"):
        self.data_dir = os.path.abspath(data_dir)
        self.allowed_regions = set((allowed_regions or {k: k for k in REGION_ALIASES}).keys())
        self.key_env = key_env
        self._lock = threading.RLock()
        os.makedirs(self.data_dir, exist_ok=True)

    def _region(self, value: Any) -> str:
        raw = str(value or "").strip().upper()
        code = REGION_ALIASES.get(raw, raw)
        if code not in self.allowed_regions:
            raise InventoryError("Unsupported region. Choose a region enabled by this application.")
        return code

    def _cipher(self) -> Fernet:
        key = str(os.environ.get(self.key_env) or "").strip()
        if not key:
            raise InventoryError(f"{self.key_env} is not configured on the hosting environment")
        try:
            return Fernet(key.encode("ascii"))
        except Exception as exc:
            raise InventoryError(f"{self.key_env} is invalid; use a valid Fernet key") from exc

    def _path(self, region: str) -> str:
        return os.path.join(self.data_dir, f"account_{region.lower()}.json.enc")

    @staticmethod
    def _clean_scalar(value: Any, field: str, max_len: int, required: bool = False) -> str:
        if value is None:
            result = ""
        elif isinstance(value, (str, int, float)) and not isinstance(value, bool):
            result = str(value).strip()
        else:
            raise InventoryError(f"{field} must be text")
        if len(result) > max_len or any(ch in result for ch in "\x00\r\n"):
            raise InventoryError(f"{field} is too long or contains invalid characters")
        if required and not result:
            raise InventoryError(f"{field} is required")
        return result

    def normalize_record(self, item: Any, region: str) -> dict[str, str]:
        region = self._region(region)
        if not isinstance(item, dict):
            raise InventoryError("Each account entry must be a JSON object")
        unknown = set(item) - set(FIELDS)
        if unknown:
            # Reject unknown keys rather than silently persisting arbitrary data.
            raise InventoryError("Unsupported field(s): " + ", ".join(sorted(str(x) for x in unknown)[:8]))
        source_region = str(item.get("region") or region).strip().upper()
        if REGION_ALIASES.get(source_region, source_region) != region:
            raise InventoryError(f"Account region {source_region} does not match selected region {region}")
        clean = {
            "uid": self._clean_scalar(item.get("uid"), "uid", 128, True),
            "password": self._clean_scalar(item.get("password"), "password", 512, True),
            "account_id": self._clean_scalar(item.get("account_id") or item.get("uid"), "account_id", 128, True),
            "name": self._clean_scalar(item.get("name"), "name", 100),
            "open_id": self._clean_scalar(item.get("open_id"), "open_id", 256),
            "access_token": self._clean_scalar(item.get("access_token"), "access_token", 8192),
            "region": region,
            "online_status": self._clean_scalar(item.get("online_status"), "online_status", 120),
            "bio_status": self._clean_scalar(item.get("bio_status"), "bio_status", 80),
            "created_at": self._clean_scalar(item.get("created_at"), "created_at", 64),
            "credit": self._clean_scalar(item.get("credit"), "credit", 120),
        }
        if not re.fullmatch(r"[A-Za-z0-9_.@-]{1,128}", clean["uid"]):
            raise InventoryError("uid must contain only letters, numbers, dot, underscore, @ or hyphen")
        if not re.fullmatch(r"[A-Za-z0-9_.@-]{1,128}", clean["account_id"]):
            raise InventoryError("account_id must contain only letters, numbers, dot, underscore, @ or hyphen")
        return clean

    @staticmethod
    def parse_document(document: Any) -> list[dict]:
        if isinstance(document, list):
            rows = document
        elif isinstance(document, dict) and isinstance(document.get("accounts"), list):
            rows = document["accounts"]
        elif isinstance(document, dict) and ("uid" in document or "account_id" in document):
            rows = [document]
        else:
            raise InventoryError("JSON must be an account object, a list of accounts, or an object with an accounts array")
        if len(rows) > MAX_PER_REGION:
            raise InventoryError(f"A region can contain at most {MAX_PER_REGION} accounts")
        return rows

    def load(self, region: str) -> list[dict[str, str]]:
        region = self._region(region)
        path = self._path(region)
        with self._lock:
            cipher = self._cipher()
            if not os.path.exists(path):
                return []
            try:
                raw = Path(path).read_text(encoding="utf-8")
            except OSError as exc:
                raise InventoryError("Could not read encrypted region inventory") from exc
            if not raw.startswith(HEADER):
                raise InventoryError(f"{os.path.basename(path)} has an unsupported format")
            try:
                payload = cipher.decrypt(raw[len(HEADER):].strip().encode("ascii"))
                rows = json.loads(payload.decode("utf-8"))
            except InvalidToken as exc:
                raise InventoryError("Inventory decryption failed; verify that the encryption key has not changed") from exc
            except Exception as exc:
                raise InventoryError("Encrypted inventory is damaged or invalid") from exc
            if not isinstance(rows, list) or len(rows) > MAX_PER_REGION:
                raise InventoryError("Encrypted inventory has an invalid structure")
            normalized = [self.normalize_record(row, region) for row in rows]
            self._check_duplicates(normalized)
            return normalized

    @staticmethod
    def _check_duplicates(rows: list[dict[str, str]]) -> None:
        seen_uid, seen_account = set(), set()
        for row in rows:
            uid = row["uid"].casefold()
            aid = row["account_id"].casefold()
            if uid in seen_uid:
                raise InventoryError(f"Duplicate uid: {row['uid']}")
            if aid in seen_account:
                raise InventoryError(f"Duplicate account_id: {row['account_id']}")
            seen_uid.add(uid)
            seen_account.add(aid)

    def save(self, region: str, rows: list[dict[str, str]]) -> None:
        region = self._region(region)
        if not isinstance(rows, list) or len(rows) > MAX_PER_REGION:
            raise InventoryError(f"A region can contain at most {MAX_PER_REGION} accounts")
        cleaned = [self.normalize_record(row, region) for row in rows]
        self._check_duplicates(cleaned)
        cipher = self._cipher()
        encrypted = cipher.encrypt(json.dumps(cleaned, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).decode("ascii")
        path = self._path(region)
        temp = path + ".tmp"
        with self._lock:
            try:
                fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    handle.write(HEADER + encrypted + "\n")
                    handle.flush()
                    os.fsync(handle.fileno())
                try:
                    os.chmod(temp, 0o600)
                except OSError:
                    pass
                os.replace(temp, path)
                try:
                    os.chmod(path, 0o600)
                except OSError:
                    pass
            finally:
                try:
                    if os.path.exists(temp):
                        os.remove(temp)
                except OSError:
                    pass

    def import_rows(self, region: str, document: Any, mode: str = "merge") -> dict[str, Any]:
        region = self._region(region)
        incoming_raw = self.parse_document(document)
        incoming = [self.normalize_record(row, region) for row in incoming_raw]
        self._check_duplicates(incoming)
        mode = str(mode or "merge").lower()
        if mode not in ("merge", "replace"):
            raise InventoryError("Import mode must be merge or replace")
        current = self.load(region)
        if mode == "replace":
            result = incoming
        else:
            existing_uid = {row["uid"].casefold() for row in current}
            existing_account = {row["account_id"].casefold() for row in current}
            conflicts = [row["uid"] for row in incoming if row["uid"].casefold() in existing_uid or row["account_id"].casefold() in existing_account]
            if conflicts:
                raise InventoryError("Merge contains existing account IDs: " + ", ".join(conflicts[:8]) + ". Use replace or remove duplicates first.")
            result = current + incoming
        if len(result) > MAX_PER_REGION:
            raise InventoryError(f"Import would exceed the {MAX_PER_REGION}-account limit for {region}")
        self.save(region, result)
        return {"region": region, "imported": len(incoming), "total": len(result), "mode": mode}

    def add(self, region: str, item: Any) -> dict[str, Any]:
        region = self._region(region)
        current = self.load(region)
        if len(current) >= MAX_PER_REGION:
            raise InventoryError(f"{region} already has {MAX_PER_REGION} accounts")
        row = self.normalize_record(item, region)
        self._check_duplicates(current + [row])
        current.append(row)
        self.save(region, current)
        return {"region": region, "total": len(current), "uid": row["uid"]}

    def delete(self, region: str, uid: str) -> dict[str, Any]:
        region = self._region(region)
        target = str(uid or "").strip().casefold()
        if not target:
            raise InventoryError("uid is required")
        rows = self.load(region)
        kept = [row for row in rows if row["uid"].casefold() != target]
        if len(kept) == len(rows):
            raise InventoryError("Account not found")
        self.save(region, kept)
        return {"region": region, "total": len(kept)}

    def clear(self, region: str) -> dict[str, Any]:
        region = self._region(region)
        self.save(region, [])
        return {"region": region, "total": 0}

    def summary(self) -> list[dict[str, Any]]:
        result = []
        for region in sorted(self.allowed_regions):
            try:
                rows = self.load(region)
                result.append({"region": region, "count": len(rows), "max_accounts": MAX_PER_REGION,
                               "file": os.path.basename(self._path(region)), "status": "ready"})
            except Exception as exc:
                result.append({"region": region, "count": 0, "max_accounts": MAX_PER_REGION,
                               "file": os.path.basename(self._path(region)), "status": "error", "error": str(exc)})
        return result

    def diagnostics(self) -> dict[str, Any]:
        """Return administrator-safe storage diagnostics without revealing secrets."""
        root = self.data_dir
        result: dict[str, Any] = {
            "data_dir": os.path.basename(root.rstrip(os.sep)) or root,
            "data_dir_exists": os.path.isdir(root),
            "data_dir_writable": os.path.isdir(root) and os.access(root, os.W_OK),
            "encryption_key_configured": bool(str(os.environ.get(self.key_env) or "").strip()),
            "encryption_key_valid": False,
            "max_accounts_per_region": MAX_PER_REGION,
            "regions": [],
        }
        try:
            self._cipher()
            result["encryption_key_valid"] = True
        except InventoryError as exc:
            result["encryption_error"] = str(exc)

        for region in sorted(self.allowed_regions):
            path = self._path(region)
            entry: dict[str, Any] = {
                "region": region,
                "file": os.path.basename(path),
                "exists": os.path.isfile(path),
                "status": "missing",
                "count": 0,
                "max_accounts": MAX_PER_REGION,
            }
            if entry["exists"]:
                try:
                    stat = os.stat(path)
                    entry["size_bytes"] = int(stat.st_size)
                    entry["modified_at"] = int(stat.st_mtime)
                    entry["mode"] = oct(stat.st_mode & 0o777)
                    rows = self.load(region)
                    entry["count"] = len(rows)
                    entry["status"] = "ready"
                    entry["secrets_encrypted"] = True
                except InventoryError as exc:
                    entry["status"] = "error"
                    entry["error"] = str(exc)
                except OSError:
                    entry["status"] = "error"
                    entry["error"] = "Could not inspect the encrypted inventory file"
                except Exception:
                    entry["status"] = "error"
                    entry["error"] = "Unexpected inventory diagnostic failure"
            result["regions"].append(entry)

        errors = [r for r in result["regions"] if r["status"] == "error"]
        if not result["data_dir_exists"] or not result["data_dir_writable"]:
            result["status"] = "error"
            result["error"] = "Storage directory is missing or not writable"
        elif not result["encryption_key_valid"]:
            result["status"] = "error"
        elif errors:
            result["status"] = "error"
        else:
            result["status"] = "ready"
        return result

    def safe_rows(self, region: str) -> list[dict[str, Any]]:
        rows = self.load(region)
        return [{"uid": r["uid"], "account_id": r["account_id"], "name": r["name"],
                 "region": r["region"], "online_status": r["online_status"],
                 "bio_status": r["bio_status"], "created_at": r["created_at"],
                 "credit": r["credit"], "password_set": bool(r["password"]),
                 "access_token_set": bool(r["access_token"])} for r in rows]

    def export_document(self, region: str) -> dict[str, Any]:
        region = self._region(region)
        return {"region": region, "accounts": self.load(region)}

    def validate_document(self, region: str, document: Any) -> dict[str, Any]:
        region = self._region(region)
        rows = self.parse_document(document)
        good, errors = [], []
        seen_uid, seen_account = set(), set()
        for index, raw in enumerate(rows, 1):
            try:
                row = self.normalize_record(raw, region)
                if row["uid"].casefold() in seen_uid or row["account_id"].casefold() in seen_account:
                    raise InventoryError("Duplicate uid or account_id in file")
                seen_uid.add(row["uid"].casefold())
                seen_account.add(row["account_id"].casefold())
                good.append(row)
            except InventoryError as exc:
                errors.append({"row": index, "error": str(exc)})
        return {"region": region, "total": len(rows), "valid": len(good), "invalid": len(errors),
                "errors": errors[:25], "validation": "offline_schema_only"}
