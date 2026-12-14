# -*- coding: utf-8 -*-
# ==============================================================================
#  JXE BR RANK GLORY — Master Web System & Core Automation
#  Brand: JXE | Mode: Battle Royale (BR Rank Glory) | Architecture: AIOHTTP Web
# ==============================================================================

import asyncio
import base64
import hashlib
import hmac
import itertools
import ipaddress
import importlib.util
import io
import json
import os
import random
import re
import secrets
import shutil
import zipfile
import sqlite3
import socket
import ssl
import string
import struct
import sys
import time
import traceback
import uuid
import warnings
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
else:
    try:
        import resource
        _soft_fd, _hard_fd = resource.getrlimit(resource.RLIMIT_NOFILE)
        _target_fd = min(65535, _hard_fd) if _hard_fd and _hard_fd > 0 else 65535
        if _soft_fd < _target_fd:
            resource.setrlimit(resource.RLIMIT_NOFILE, (_target_fd, _hard_fd))
    except Exception:
        pass
    try:
        import uvloop
        uvloop.install()
    except Exception:
        pass

warnings.filterwarnings("ignore")
try:
    import urllib3
    urllib3.disable_warnings()
except Exception:
    pass

import aiohttp
import aiohttp.web
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from cryptography.fernet import Fernet, InvalidToken
import httpx
from protobuf_decoder.protobuf_decoder import Parser

import JXEFF_pb2
import JXETeam_pb2
import thunderFF_pb2
import StartMatch_pb2
import reqClan_pb2
import infoClan_pb2
from message_ids import MESSAGE_ID_TO_NAME
import deployment_integrations as deployment_integrations

# Configure durable storage before importing helper modules that define file paths.
_PRE_IMPORT_CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR_EXPLICIT = bool(os.environ.get("DATA_DIR"))
_PRE_IMPORT_DATA_DIR = os.path.abspath(os.environ.get("DATA_DIR") or ("/data" if os.path.isdir("/data") and os.access("/data", os.W_OK) else os.path.join(_PRE_IMPORT_CURRENT_DIR, "data")))
os.environ.setdefault("DATA_DIR", _PRE_IMPORT_DATA_DIR)
from guest_generator import AccountGenerator, build_login_and_data_payloads
from region_account_inventory import RegionAccountInventory, InventoryError, MAX_PER_REGION as REGION_INVENTORY_MAX

# ==================== CONFIGURATION ====================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
# Keep mutable data outside the source tree. On Railway, attach a Volume at /data
# and set DATA_DIR=/data. Updates to application files then leave the database intact.
_default_data_dir = "/data" if os.path.isdir("/data") and os.access("/data", os.W_OK) else os.path.join(CURRENT_DIR, "data")
DATA_DIR = os.path.abspath(os.environ.get("DATA_DIR") or _default_data_dir)
LEGACY_DATA_DIR = CURRENT_DIR
DATABASE_FILE = os.path.join(DATA_DIR, "matrix_glory.sqlite3")
WEB_HOST = "0.0.0.0"
WEB_PORT = int(os.environ.get("PORT", 20000))

ACCOUNTS_FILE = os.path.join(DATA_DIR, "accounts.json")
SAVED_GUEST_ACCOUNTS_FILE = os.path.join(DATA_DIR, "accounts.txt")
MAX_SAVED_GUEST_ACCOUNTS = 20
SAVED_GUEST_ACCOUNTS_HEADER = "MATRIX-ENCRYPTED-ACCOUNTS-V1\n"
_SAVED_GUEST_ACCOUNTS_LOCK = __import__("threading").RLock()
TOKEN_CACHE_FILE = os.path.join(DATA_DIR, "token_cache.json")
DEVICES_FILE = os.path.join(DATA_DIR, "devices.json")
GLORY_FILE = os.path.join(DATA_DIR, "glory.json")
CLAN_HISTORY_FILE = os.path.join(DATA_DIR, "clan_history.json")
USERS_FILE = os.path.join(DATA_DIR, "users.json")
COUPONS_FILE = os.path.join(DATA_DIR, "coupons.json")
NOTICES_FILE = os.path.join(DATA_DIR, "notices.json")
SITE_SETTINGS_FILE = os.path.join(DATA_DIR, "site_settings.json")
PAYMENTS_FILE = os.path.join(DATA_DIR, "payments.json")
SUPPORT_TICKETS_FILE = os.path.join(DATA_DIR, "support_tickets.json")
PUSH_SUBSCRIPTIONS_FILE = os.path.join(DATA_DIR, "push_subscriptions.json")
USER_NOTIFICATIONS_FILE = os.path.join(DATA_DIR, "user_notifications.json")
PUSH_HISTORY_FILE = os.path.join(DATA_DIR, "push_history.json")
SITE_CONTROLS_FILE = os.path.join(DATA_DIR, "site_controls.json")
BACKUPS_DIR = os.path.join(DATA_DIR, "backups")
VAPID_PRIVATE_KEY_FILE = os.path.join(DATA_DIR, "vapid_private.pem")
ADMIN_SECURITY_FILE = os.path.join(DATA_DIR, "admin_security.json")
ADMIN_LOGIN_GUARD_FILE = os.path.join(DATA_DIR, "admin_login_guard.json")
_RAILWAY_PROXY_ENV = any(os.environ.get(name) for name in ("RAILWAY_ENVIRONMENT", "RAILWAY_PROJECT_ID", "RAILWAY_SERVICE_ID", "RAILWAY_PUBLIC_DOMAIN"))
TRUST_PROXY_HEADERS = str(os.environ.get("TRUST_PROXY_HEADERS", "1" if _RAILWAY_PROXY_ENV else "0")).strip().lower() in ("1", "true", "yes", "on")
ADMIN_PASSWORD_ITERATIONS = 420000
ADMIN_SESSION_MAX_AGE = 6 * 60 * 60
OWNER_ADMIN_IP = os.environ.get("OWNER_ADMIN_IP", "103.79.182.35").strip()
REGION_OPTIONS = {
    "BD": "BD - Bangladesh",
    "IND": "IND - India",
    "ID": "ID - Indonesia",
    "ME": "ME - Middle East",
    "PK": "PK - Pakistan",
    "VN": "VN - Vietnam",
    "TH": "TH - Thailand",
    "BR": "BR - Brazil",
    "NA": "NA - North America",
}
REGION_ACCOUNT_INVENTORY = RegionAccountInventory(DATA_DIR, allowed_regions=REGION_OPTIONS)
TEAMS_DIR = os.path.join(DATA_DIR, "teams")
TEMPLATES_DIR = os.path.join(CURRENT_DIR, "templates")
ASSETS_DIR = os.path.join(CURRENT_DIR, "assets")

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(BACKUPS_DIR, exist_ok=True)
os.makedirs(TEAMS_DIR, exist_ok=True)
os.makedirs(TEMPLATES_DIR, exist_ok=True)
os.makedirs(ASSETS_DIR, exist_ok=True)

TOKEN_CACHE_TTL = 21600
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "MATRIX")
# Owner admin login is password + TOTP protected. Gmail is not requested.

# Battle Royale Configuration (Strictly BR Mode)
BR_MODE_ID = 1
BR_MAP_ID = 1

TEAM_MODE = True
TEAM_SIZE = 4
TEAM_BOTS = 4
START_MATCH_INTERVAL = 0.15
NEW_MATCH_DELAY = 0.05
MAX_MATCH_DURATION = 1500
MATCH_IDLE_TIMEOUT = 30.0

TEAM_PEER_WAIT_TIMEOUT = 10.0
TEAM_CREATE_WAIT = 0.2
TEAM_INVITE_CYCLE_WAIT = 0.2
TEAM_INVITE_MAX_TIME = 30.0
TEAM_HEARTBEAT_INTERVAL = 0.8
TEAM_IDLE_ITERS_TEAM = 120
TEAM_MEMBER_START_DELAY = 0.15
TEAM_FINAL_WAIT = 0.1
TEAM_READY_DELAY = 0.1

# AES & Keystreams
AES_KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
AES_IV = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])
KEYSTREAM = bytes([
    0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
    0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30
])

HEX_KEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
API_KEY = HEX_KEY.encode()

REGION_LANG = {
    "ME": "ar", "IND": "hi", "ID": "id", "VN": "vi", "TH": "th", "BD": "bn",
    "PK": "ur", "TW": "zh", "RU": "ru", "SAC": "es", "BR": "pt", "NA": "en",
    "SG": "en", "US": "en"
}

REGION_CLIENT_URLS = {
    "IND": "https://clientbp.freefireind.in",
    "BR": "https://client.us.freefiremobile.com",
    "US": "https://client.us.freefiremobile.com",
    "NA": "https://client.us.freefiremobile.com",
    "SAC": "https://client.us.freefiremobile.com",
}


def _default_client_url(region: str = "BD") -> str:
    return REGION_CLIENT_URLS.get(str(region or "BD").upper(), "https://clientbp.ppmainecoonghj.com")


def _normalize_server_url(url: Optional[str], region: str = "BD") -> str:
    reg = str(region or "BD").upper()
    u = str(url or "").strip().rstrip("/")
    if reg == "IND":
        if not u or "client.ind.freefiremobile.com" in u or "ppmainecoonghj.com" in u:
            return "https://clientbp.freefireind.in"
    return u or _default_client_url(reg)


_sessions: Dict[str, dict] = {}
_team_states: Dict[str, dict] = {}
_global_match_counter: Dict[str, int] = {}
_global_match_lock = asyncio.Lock()


# ==================== TERMINAL OUTPUT & LOGGING ====================
class Colors:
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    RESET = "\033[0m"


def print_colored(text: str, color: str = Colors.WHITE):
    print(f"{color}{text}{Colors.RESET}", flush=True)


def print_success(text: str):
    print_colored(f"[JXE OK] {text}", Colors.GREEN)


def print_error(text: str):
    print_colored(f"[JXE ERR] {text}", Colors.RED)


def print_warning(text: str):
    print_colored(f"[JXE WARN] {text}", Colors.YELLOW)


def print_info(text: str):
    print_colored(f"[JXE INFO] {text}", Colors.CYAN)


# ==================== BOT STATE ====================
class BotState:
    def __init__(self):
        self.accounts: Dict[str, dict] = {}
        self.account_credentials: Dict[str, dict] = {}
        self.account_workers: Dict[str, asyncio.Task] = {}
        self.auth_to_game_id: Dict[str, str] = {}
        self.game_to_auth_id: Dict[str, str] = {}
        self.writers: Dict[str, list] = {}
        self.logs: List[dict] = []
        self.total_matches = 0
        self.matches_started = 0
        self.total_exp_gained = 0
        self.create_progress: List[str] = []
        self.creating = False
        self.create_meta: Dict[str, Any] = {
            "active": False,
            "step": 0,
            "done": 0,
            "total": 4,
            "region": "BD",
            "clan_id": "",
            "started_at": 0.0,
            "stage_text": "Idle",
        }
        self.start_time = time.time()
        self.paused: set = set()
        self.on_match_complete_cb = None

    def log(self, msg: str, level: str = "info"):
        try:
            t = datetime.now().strftime("%H:%M:%S")
            self.logs.append({"t": time.time(), "time": t, "message": str(msg), "level": level})
            if len(self.logs) > 600:
                self.logs = self.logs[-600:]
            lvl = (level or "info").lower()
            color = Colors.CYAN if lvl == "info" else (Colors.GREEN if lvl in ("success", "ok") else (Colors.RED if lvl == "error" else Colors.YELLOW))
            print_colored(f"[{t}] [JXE-{lvl.upper()}] {msg}", color)
        except Exception:
            pass

    def _resolve_uid(self, uid: Any) -> str:
        s = str(uid)
        if s in self.accounts:
            return s
        mapped = self.auth_to_game_id.get(s)
        if mapped and mapped in self.accounts:
            return mapped
        mapped2 = self.game_to_auth_id.get(s)
        if mapped2 and mapped2 in self.accounts:
            return mapped2
        return mapped or s

    def get_account(self, uid: Any) -> dict:
        if not uid:
            return {}
        return self.accounts.get(self._resolve_uid(uid), {})

    def register_account(self, uid, nickname, region="BD", level=1, exp=0,
                         likes=0, token=None, auth_uid=None, group_id=None, clan_id=None):
        uid = str(uid)
        auth_s = str(auth_uid) if auth_uid else None
        existing = dict(self.accounts.get(uid, {}))
        if auth_s and auth_s != uid and auth_s in self.accounts:
            old_rec = self.accounts.pop(auth_s)
            for k, v in old_rec.items():
                existing.setdefault(k, v)
        if auth_s:
            self.auth_to_game_id[auth_s] = uid
            self.game_to_auth_id[uid] = auth_s
            if auth_s in self.paused:
                self.paused.add(uid)
        prev_status = existing.get("status")
        cur_status = prev_status if prev_status in ("PAUSED", "IN_MATCH", "SEARCHING", "IN_TEAM") else "ONLINE"
        # Match counters survive reconnects and deployments.  Keep both legacy
        # counter fields in sync and merge the auth/game UID aliases.
        match_count = max(
            int(existing.get("matches", 0) or 0),
            int(existing.get("matches_played", 0) or 0),
            _get_persisted_bot_match_count(uid, auth_s, existing.get("auth_uid")),
        )
        self.accounts[uid] = {
            "uid": uid,
            "account_id": uid,
            "nickname": nickname,
            "region": region,
            "level": level,
            "exp": exp,
            "likes": likes,
            "token": token or existing.get("token"),
            "auth_uid": auth_s or existing.get("auth_uid"),
            "group_id": group_id or existing.get("group_id"),
            "clan_id": clan_id or existing.get("clan_id"),
            "status": cur_status,
            "current_exp": exp,
            "initial_exp": existing.get("initial_exp", exp),
            "gained_exp": existing.get("gained_exp", 0),
            "matches": match_count,
            "matches_played": match_count,
            "active_matches": existing.get("active_matches", 0),
            "last_match_time": existing.get("last_match_time", "Ready"),
            "is_paused": (cur_status == "PAUSED"),
            "updated_at": time.time(),
        }

    def update_status(self, uid, status, matches=None):
        key = self._resolve_uid(uid)
        if key in self.accounts:
            self.accounts[key]["status"] = status
            if matches is not None:
                self.accounts[key]["active_matches"] = int(matches)
            self.accounts[key]["is_paused"] = (status == "PAUSED")
            self.accounts[key]["updated_at"] = time.time()

    def update_exp(self, uid, exp, level=None):
        key = self._resolve_uid(uid)
        if key in self.accounts:
            a = self.accounts[key]
            old = a.get("current_exp", 0)
            if exp > old:
                diff = exp - old
                a["gained_exp"] = a.get("gained_exp", 0) + diff
                self.total_exp_gained += diff
            a["current_exp"] = exp
            a["exp"] = exp
            if level:
                a["level"] = level
            a["updated_at"] = time.time()

    def increment_match(self, uid):
        self.total_matches += 1
        source_uid = str(uid or "")
        key = self._resolve_uid(source_uid)
        account = self.accounts.get(key, {})
        aliases = (source_uid, key, account.get("auth_uid"), self.game_to_auth_id.get(key))
        current = max(
            int(account.get("matches", 0) or 0),
            int(account.get("matches_played", 0) or 0),
            _get_persisted_bot_match_count(*aliases),
        )
        m = current + 1
        _save_persisted_bot_match_count(key or source_uid, m)
        if key in self.accounts:
            self.accounts[key]["matches"] = m
            self.accounts[key]["matches_played"] = m
            self.accounts[key]["last_match_time"] = datetime.now().strftime("%H:%M:%S")
            self.accounts[key]["updated_at"] = time.time()

    def increment_match_started(self):
        self.matches_started += 1

    def is_paused(self, uid: str) -> bool:
        s = str(uid)
        key = self._resolve_uid(s)
        alt = self.game_to_auth_id.get(key)
        return (s in self.paused) or (key in self.paused) or (bool(alt) and alt in self.paused)

    def toggle_pause(self, uid: str, state: Optional[bool] = None) -> bool:
        s = str(uid)
        key = self._resolve_uid(s)
        alt = self.game_to_auth_id.get(key)
        if state is None:
            state = not self.is_paused(s)
        targets = {x for x in (s, key, alt) if x}
        if state:
            self.paused.update(targets)
            self.update_status(key, "PAUSED")
        else:
            self.paused.difference_update(targets)
            self.update_status(key, "ONLINE")
        return state

    def register_writer(self, uid, w):
        self.writers.setdefault(str(uid), []).append(w)

    def unregister_writer(self, uid, w):
        try:
            self.writers.get(str(uid), []).remove(w)
        except Exception:
            pass

    def close_writers_for_account(self, uid):
        for w in list(self.writers.get(str(uid), [])):
            try:
                w.close()
            except Exception:
                pass
        self.writers[str(uid)] = []


bot_state = BotState()

import br_engine
br_engine.set_bot_state(bot_state)


# ==================== GLORY PERSISTENCE ====================
_glory_memo: Optional[int] = None


def _load_glory() -> int:
    global _glory_memo
    if _glory_memo is not None:
        return _glory_memo
    data = _load_json_file(GLORY_FILE, {})
    try:
        _glory_memo = int(data.get("glory", 0)) if isinstance(data, dict) else 0
    except (TypeError, ValueError):
        _glory_memo = 0
    return _glory_memo


def _save_glory(n: int) -> None:
    global _glory_memo
    _glory_memo = int(n)
    _save_json_file(GLORY_FILE, {"glory": int(n), "updated_at": datetime.now().isoformat()})


async def add_glory(n: int = 1) -> int:
    cur = _load_glory()
    new_val = cur + n
    _save_glory(new_val)
    bot_state.log(f"[GLORY] Updated: {cur} -> {new_val} (+{n})", "success")
    return new_val


# ==================== MATCH COUNTERS ====================
async def _inc_match(uid: str) -> int:
    async with _global_match_lock:
        val = _global_match_counter.get(str(uid), 0) + 1
        _global_match_counter[str(uid)] = val
        return val


async def _dec_match(uid: str) -> int:
    async with _global_match_lock:
        val = max(0, _global_match_counter.get(str(uid), 0) - 1)
        _global_match_counter[str(uid)] = val
        return val


async def _get_match_count(uid: str) -> int:
    async with _global_match_lock:
        return _global_match_counter.get(str(uid), 0)


async def _get_total_match_count() -> int:
    async with _global_match_lock:
        return sum(_global_match_counter.values())


# ==================== USERS & COUPONS ====================
def load_users() -> dict:
    """Load customer accounts from the persistent SQLite-backed JSON store."""
    data = _load_json_file(USERS_FILE, {})
    if not isinstance(data, dict):
        return {}
    # Remove the obsolete pseudo-admin customer row so its legacy SHA-256
    # password hash cannot remain as an alternate/weak credential artifact.
    legacy_admin = data.get("admin")
    if isinstance(legacy_admin, dict) and legacy_admin.get("is_admin"):
        data.pop("admin", None)
        save_users(data)
    return data


def save_users(users: dict):
    _save_json_file(USERS_FILE, users if isinstance(users, dict) else {})


def load_coupons() -> dict:
    data = _load_json_file(COUPONS_FILE, None)
    if isinstance(data, dict):
        return data
    default_coupons = {
        "MTX-PRO-GLORY": {"credits": 500, "created": time.time(), "used_by": None},
        "MTX-WELCOME": {"credits": 50, "created": time.time(), "used_by": None},
    }
    save_coupons(default_coupons)
    return default_coupons


def save_coupons(coupons: dict):
    _save_json_file(COUPONS_FILE, coupons if isinstance(coupons, dict) else {})


def _coupon_identity_pepper() -> bytes:
    """Return a durable server-only pepper used to hash coupon IP/device identifiers."""
    with _db_connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT secret_value FROM app_secrets WHERE secret_key=?", ("coupon_identity_pepper",)).fetchone()
        if row and row["secret_value"]:
            value = str(row["secret_value"])
        else:
            value = secrets.token_urlsafe(48)
            conn.execute("INSERT INTO app_secrets(secret_key,secret_value,updated_at) VALUES(?,?,?)",
                         ("coupon_identity_pepper", value, time.time()))
    return value.encode("utf-8")


def _coupon_identity_hash(kind: str, value: str) -> Optional[str]:
    clean = str(value or "").strip()
    if not clean or clean.lower() == "unknown":
        return None
    return hmac.new(_coupon_identity_pepper(), (str(kind) + "|" + clean).encode("utf-8"), hashlib.sha256).hexdigest()


def _redeem_coupon_atomic(code: str, username: str, ip_hash: Optional[str], device_hash: str) -> dict:
    """Enforce coupon use count and identity limits in one SQLite write transaction."""
    username = str(username or "").strip().lower()
    code = str(code or "").strip().upper()
    device_hash = str(device_hash or "").strip()
    if not code or not username or not device_hash:
        return {"ok": False, "error": "Invalid coupon redemption identity"}
    users_copy = None
    coupons_copy = None
    try:
        with _db_connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            users_row = conn.execute("SELECT value_json FROM kv_store WHERE key=?", (_storage_key(USERS_FILE),)).fetchone()
            coupons_row = conn.execute("SELECT value_json FROM kv_store WHERE key=?", (_storage_key(COUPONS_FILE),)).fetchone()
            if not users_row or not coupons_row:
                conn.rollback()
                return {"ok": False, "error": "Coupon or customer account was not found"}
            users_copy = json.loads(users_row["value_json"])
            coupons_copy = json.loads(coupons_row["value_json"])
            user = users_copy.get(username) if isinstance(users_copy, dict) else None
            coupon = coupons_copy.get(code) if isinstance(coupons_copy, dict) else None
            if not isinstance(user, dict) or user.get("is_admin"):
                conn.rollback()
                return {"ok": False, "error": "Customer account not found"}
            if not isinstance(coupon, dict):
                conn.rollback()
                return {"ok": False, "error": "Invalid or expired coupon"}
            # Coupons from older releases remain single-use by default.
            max_uses = max(0, int(coupon.get("max_uses", 1) or 0))
            cached_used_count = max(0, int(coupon.get("used_count", 1 if coupon.get("used_by") else 0) or 0))
            ledger_row = conn.execute("SELECT COUNT(*) AS redemption_count FROM coupon_redemptions WHERE coupon_code=?", (code,)).fetchone()
            ledger_used_count = int(ledger_row["redemption_count"] or 0) if ledger_row else 0
            used_count = max(cached_used_count, ledger_used_count)
            credits = int(coupon.get("credits", 0) or 0)
            if credits < 1 or credits > 1_000_000_000:
                conn.rollback()
                return {"ok": False, "error": "This coupon has invalid credit data"}
            if max_uses > 0 and used_count >= max_uses:
                conn.rollback()
                return {"ok": False, "error": "This coupon has reached its redemption limit"}
            if coupon.get("used_by") and "max_uses" not in coupon and used_count:
                conn.rollback()
                return {"ok": False, "error": "Invalid or expired coupon"}
            if conn.execute("SELECT 1 FROM coupon_redemptions WHERE coupon_code=? AND username=?", (code, username)).fetchone():
                conn.rollback()
                return {"ok": False, "error": "This account has already redeemed this coupon"}
            if ip_hash and conn.execute("SELECT 1 FROM coupon_redemptions WHERE coupon_code=? AND ip_hash=?", (code, ip_hash)).fetchone():
                conn.rollback()
                return {"ok": False, "error": "This coupon has already been redeemed from this network IP"}
            if conn.execute("SELECT 1 FROM coupon_redemptions WHERE coupon_code=? AND device_hash=?", (code, device_hash)).fetchone():
                conn.rollback()
                return {"ok": False, "error": "This browser/device has already redeemed this coupon"}
            now = time.time()
            try:
                conn.execute(
                    "INSERT INTO coupon_redemptions(coupon_code,username,ip_hash,device_hash,redeemed_at) VALUES(?,?,?,?,?)",
                    (code, username, ip_hash, device_hash, now),
                )
            except sqlite3.IntegrityError:
                conn.rollback()
                return {"ok": False, "error": "This coupon has already been redeemed from this account, network or device"}
            used_count += 1
            coupon["max_uses"] = max_uses
            coupon["used_count"] = used_count
            coupon["used_by"] = coupon.get("used_by") or username  # legacy UI compatibility
            coupon["used_at"] = now
            coupon["last_used_by"] = username
            user["credits"] = int(user.get("credits", 0) or 0) + credits
            _write_json_row(conn, USERS_FILE, users_copy)
            _write_json_row(conn, COUPONS_FILE, coupons_copy)
            new_balance = int(user["credits"])
        _refresh_json_mirror(USERS_FILE, users_copy)
        _refresh_json_mirror(COUPONS_FILE, coupons_copy)
        remaining = None if max_uses == 0 else max(0, max_uses - used_count)
        return {"ok": True, "credits_added": credits, "new_balance": new_balance,
                "used_count": used_count, "max_uses": max_uses, "remaining_uses": remaining}
    except Exception as exc:
        bot_state.log(f"[WARN] Coupon redemption transaction failed: {exc}", "warning")
        return {"ok": False, "error": "Coupon redemption could not be completed safely. Please retry."}


_COUPON_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

def _generate_premium_coupon_code(existing: Optional[dict] = None) -> str:
    """Generate a branded, high-entropy redeem code with readable grouped blocks."""
    existing = existing if isinstance(existing, dict) else {}
    for _ in range(100):
        blocks = ["".join(secrets.choice(_COUPON_CODE_ALPHABET) for _ in range(4)) for _ in range(4)]
        code = "MTX-GLORY-" + "-".join(blocks)
        if code not in existing:
            return code
    raise RuntimeError("Could not allocate a unique coupon code")


def _storage_key(path: str) -> str:
    absolute = os.path.abspath(path)
    try:
        return os.path.relpath(absolute, DATA_DIR).replace(os.sep, "/")
    except ValueError:
        return os.path.basename(absolute)


def _db_connect():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DATABASE_FILE, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=30000")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA synchronous=FULL")
    return conn


def _get_persisted_bot_match_count(*uids) -> int:
    """Read the highest saved match count for a bot's game/auth UID aliases."""
    aliases = list(dict.fromkeys(str(value).strip() for value in uids if value not in (None, "") and str(value).strip()))
    if not aliases:
        return 0
    try:
        placeholders = ",".join("?" for _ in aliases)
        with _db_connect() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS bot_match_counters (uid TEXT PRIMARY KEY, matches_played INTEGER NOT NULL DEFAULT 0, updated_at REAL NOT NULL)")
            row = conn.execute(f"SELECT MAX(matches_played) AS n FROM bot_match_counters WHERE uid IN ({placeholders})", aliases).fetchone()
        return max(0, int((row["n"] if row else 0) or 0))
    except Exception:
        return 0


def _save_persisted_bot_match_count(uid, matches_played: int) -> None:
    """Persist one canonical UID counter; SQLite UPSERT prevents lost increments."""
    key = str(uid or "").strip()
    if not key:
        return
    count = max(0, int(matches_played or 0))
    try:
        with _db_connect() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS bot_match_counters (uid TEXT PRIMARY KEY, matches_played INTEGER NOT NULL DEFAULT 0, updated_at REAL NOT NULL)")
            conn.execute(
                "INSERT INTO bot_match_counters(uid,matches_played,updated_at) VALUES(?,?,?) "
                "ON CONFLICT(uid) DO UPDATE SET matches_played=MAX(bot_match_counters.matches_played,excluded.matches_played),updated_at=excluded.updated_at",
                (key, count, time.time()),
            )
    except Exception:
        pass


def _storage_init() -> None:
    """Create the durable store and import JSON files from older releases once."""
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(BACKUPS_DIR, exist_ok=True)
    os.makedirs(TEAMS_DIR, exist_ok=True)
    with _db_connect() as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=FULL")
        conn.execute("CREATE TABLE IF NOT EXISTS kv_store (key TEXT PRIMARY KEY, value_json TEXT NOT NULL, updated_at REAL NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS bot_match_counters (uid TEXT PRIMARY KEY, matches_played INTEGER NOT NULL DEFAULT 0, updated_at REAL NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, occurred_at REAL NOT NULL, actor TEXT NOT NULL, category TEXT NOT NULL, action TEXT NOT NULL, ip TEXT NOT NULL, user_agent TEXT NOT NULL, path TEXT NOT NULL, method TEXT NOT NULL, details_json TEXT NOT NULL)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_time ON audit_logs(occurred_at DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_actor ON audit_logs(actor, occurred_at DESC)")
        # Keep legacy single-row presence for migration compatibility, while the
        # device table tracks each browser independently for the same account.
        conn.execute("CREATE TABLE IF NOT EXISTS user_presence (username TEXT PRIMARY KEY, ip TEXT NOT NULL DEFAULT '', user_agent TEXT NOT NULL DEFAULT '', first_seen REAL NOT NULL, last_seen REAL NOT NULL, last_path TEXT NOT NULL DEFAULT '')")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_presence_seen ON user_presence(last_seen DESC)")
        conn.execute("CREATE TABLE IF NOT EXISTS user_presence_devices (device_key TEXT PRIMARY KEY, username TEXT NOT NULL, ip TEXT NOT NULL DEFAULT '', user_agent TEXT NOT NULL DEFAULT '', first_seen REAL NOT NULL, last_seen REAL NOT NULL, last_path TEXT NOT NULL DEFAULT '')")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_presence_devices_seen ON user_presence_devices(last_seen DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_presence_devices_user ON user_presence_devices(username,last_seen DESC)")
        # One-time/idempotent migration of existing last-seen rows into the new
        # per-browser table. A legacy key is replaced by a random first-party
        # browser cookie the next time that browser sends a heartbeat.
        for legacy in conn.execute("SELECT username,ip,user_agent,first_seen,last_seen,last_path FROM user_presence").fetchall():
            material = "|".join((str(legacy["username"] or ""), str(legacy["ip"] or ""), str(legacy["user_agent"] or "")))
            legacy_key = "legacy-" + hashlib.sha256(material.encode("utf-8", errors="ignore")).hexdigest()
            conn.execute("INSERT OR IGNORE INTO user_presence_devices(device_key,username,ip,user_agent,first_seen,last_seen,last_path) VALUES(?,?,?,?,?,?,?)", (legacy_key, legacy["username"], legacy["ip"], legacy["user_agent"], legacy["first_seen"], legacy["last_seen"], legacy["last_path"]))
        conn.execute("CREATE TABLE IF NOT EXISTS ip_bans (ip TEXT PRIMARY KEY, reason TEXT NOT NULL, banned_at REAL NOT NULL, banned_by TEXT NOT NULL, username TEXT NOT NULL DEFAULT '', user_agent TEXT NOT NULL DEFAULT '')")
        # First-party browser-device blocks survive code updates and are checked before every route.
        conn.execute("CREATE TABLE IF NOT EXISTS device_bans (device_key TEXT PRIMARY KEY, username TEXT NOT NULL DEFAULT '', ip TEXT NOT NULL DEFAULT '', reason TEXT NOT NULL, banned_at REAL NOT NULL, banned_by TEXT NOT NULL, user_agent TEXT NOT NULL DEFAULT '')")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_device_bans_user ON device_bans(username,banned_at DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_device_bans_ip ON device_bans(ip)")
        conn.execute("CREATE TABLE IF NOT EXISTS known_admin_clients (client_key TEXT PRIMARY KEY, first_seen REAL NOT NULL, last_seen REAL NOT NULL, ip TEXT NOT NULL, user_agent TEXT NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS admin_login_page_alerts (client_key TEXT PRIMARY KEY, first_seen REAL NOT NULL, last_seen REAL NOT NULL, last_alert_at REAL NOT NULL, visit_count INTEGER NOT NULL DEFAULT 1, ip TEXT NOT NULL, user_agent TEXT NOT NULL)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_admin_page_alerts_seen ON admin_login_page_alerts(last_seen DESC)")
        conn.execute("CREATE TABLE IF NOT EXISTS ip_geo_cache (ip TEXT PRIMARY KEY, geo_json TEXT NOT NULL, updated_at REAL NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS launch_history (record_key TEXT PRIMARY KEY, username TEXT NOT NULL, launch_at REAL NOT NULL, updated_at REAL NOT NULL, record_json TEXT NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS launch_refunds (launch_id TEXT PRIMARY KEY, username TEXT NOT NULL, amount INTEGER NOT NULL, refunded_at REAL NOT NULL, verification_json TEXT NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS coupon_redemptions (id INTEGER PRIMARY KEY AUTOINCREMENT, coupon_code TEXT NOT NULL, username TEXT NOT NULL, ip_hash TEXT, device_hash TEXT NOT NULL, redeemed_at REAL NOT NULL, UNIQUE(coupon_code, username), UNIQUE(coupon_code, ip_hash), UNIQUE(coupon_code, device_hash))")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_coupon_redemptions_code ON coupon_redemptions(coupon_code, redeemed_at DESC)")
        conn.execute("CREATE TABLE IF NOT EXISTS app_secrets (secret_key TEXT PRIMARY KEY, secret_value TEXT NOT NULL, updated_at REAL NOT NULL)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_launch_history_time ON launch_history(launch_at DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_launch_history_user ON launch_history(username, launch_at DESC)")
        conn.execute("CREATE TABLE IF NOT EXISTS deployment_history (id INTEGER PRIMARY KEY AUTOINCREMENT, occurred_at REAL NOT NULL, kind TEXT NOT NULL, status TEXT NOT NULL, summary TEXT NOT NULL, details_json TEXT NOT NULL)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_deployment_history_time ON deployment_history(occurred_at DESC)")

    # Copy old source-root JSON data and team files into the new persistent folder.
    known_files = ["accounts.json", "token_cache.json", "devices.json", "glory.json", "clan_state.json", "clan_history.json", "users.json", "coupons.json", "notices.json", "site_settings.json", "payments.json", "support_tickets.json", "push_subscriptions.json", "user_notifications.json", "push_history.json", "site_controls.json", "admin_security.json", "admin_login_guard.json"]
    for filename in known_files:
        old_path = os.path.join(LEGACY_DATA_DIR, filename)
        new_path = os.path.join(DATA_DIR, filename)
        if os.path.abspath(old_path) != os.path.abspath(new_path) and os.path.isfile(old_path) and not os.path.isfile(new_path):
            try:
                shutil.copy2(old_path, new_path)
            except OSError:
                pass
    for key_file in ("vapid_private.pem", "vapid_private_env.pem"):
        old_key = os.path.join(LEGACY_DATA_DIR, key_file)
        new_key = os.path.join(DATA_DIR, key_file)
        if os.path.abspath(old_key) != os.path.abspath(new_key) and os.path.isfile(old_key) and not os.path.isfile(new_key):
            try:
                shutil.copy2(old_key, new_key)
                os.chmod(new_key, 0o600)
            except OSError:
                pass
    old_teams = os.path.join(LEGACY_DATA_DIR, "teams")
    if os.path.abspath(old_teams) != os.path.abspath(TEAMS_DIR) and os.path.isdir(old_teams):
        for root, _, names in os.walk(old_teams):
            for name in names:
                if not name.endswith(".json"):
                    continue
                source = os.path.join(root, name)
                rel = os.path.relpath(source, old_teams)
                target = os.path.join(TEAMS_DIR, rel)
                if not os.path.exists(target):
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    try:
                        shutil.copy2(source, target)
                    except OSError:
                        pass

    # Import files already in DATA_DIR into the database without overwriting newer rows.
    candidates = []
    for name in known_files:
        candidate = os.path.join(DATA_DIR, name)
        if os.path.isfile(candidate):
            candidates.append(candidate)
    for root, _, names in os.walk(TEAMS_DIR):
        for name in names:
            if name.endswith(".json"):
                candidates.append(os.path.join(root, name))
    with _db_connect() as conn:
        for candidate in candidates:
            key = _storage_key(candidate)
            if conn.execute("SELECT 1 FROM kv_store WHERE key=?", (key,)).fetchone():
                continue
            try:
                raw = Path(candidate).read_text(encoding="utf-8")
                json.loads(raw)
                conn.execute("INSERT OR IGNORE INTO kv_store(key,value_json,updated_at) VALUES(?,?,?)", (key, raw, time.time()))
            except Exception:
                # Keep the source file for manual recovery; never replace it with empty data.
                continue

    # Preserve pre-database launch history independently from customer account records.
    try:
        with _db_connect() as conn:
            users_row = conn.execute("SELECT value_json FROM kv_store WHERE key=?", ("users.json",)).fetchone()
            legacy_users = json.loads(users_row["value_json"]) if users_row else {}
            if isinstance(legacy_users, dict):
                for username, user_record in legacy_users.items():
                    for index, launch in enumerate((user_record or {}).get("guilds", []) if isinstance(user_record, dict) else []):
                        if not isinstance(launch, dict):
                            continue
                        launch_copy = dict(launch)
                        launch_copy.setdefault("username", str(username))
                        launch_id = str(launch_copy.get("launch_id") or "")
                        identity = launch_id or ("legacy-" + hashlib.sha256((str(username) + "|" + str(index) + "|" + json.dumps(launch_copy, sort_keys=True, default=str)).encode("utf-8")).hexdigest()[:32])
                        payload = json.dumps(launch_copy, ensure_ascii=False, default=_json_storage_default)
                        conn.execute("INSERT OR IGNORE INTO launch_history(record_key,username,launch_at,updated_at,record_json) VALUES(?,?,?,?,?)", (identity, str(username)[:80], float(launch_copy.get("at") or 0), time.time(), payload))
    except Exception:
        pass


def _load_json_file(path: str, default):
    """Read a JSON object from SQLite, importing a legacy mirror on first access."""
    key = _storage_key(path)
    try:
        with _db_connect() as conn:
            row = conn.execute("SELECT value_json FROM kv_store WHERE key=?", (key,)).fetchone()
        if row:
            value = json.loads(row["value_json"])
            return value if isinstance(value, type(default)) or default is None else default
    except (sqlite3.Error, ValueError, TypeError):
        pass

    candidates = [path]
    legacy_path = os.path.join(LEGACY_DATA_DIR, key.replace("/", os.sep))
    if os.path.abspath(legacy_path) not in {os.path.abspath(x) for x in candidates}:
        candidates.append(legacy_path)
    for candidate in candidates:
        try:
            with open(candidate, "r", encoding="utf-8") as f:
                value = json.load(f)
            if default is not None and not isinstance(value, type(default)):
                return default
            _db_store_json(key, value)
            return value
        except (OSError, ValueError, TypeError):
            continue
    return default


def _json_storage_default(obj):
    serializer = globals().get("_json_serializer")
    if serializer:
        return serializer(obj)
    if isinstance(obj, (bytes, bytearray)):
        return {"__bytes__": bytes(obj).hex()}
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def _db_store_json(key: str, value) -> None:
    payload = json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=_json_storage_default)
    with _db_connect() as conn:
        conn.execute("INSERT INTO kv_store(key,value_json,updated_at) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json,updated_at=excluded.updated_at", (key, payload, time.time()))


def _save_json_file(path: str, value) -> None:
    """Commit to SQLite first, then atomically refresh a compatibility JSON mirror."""
    key = _storage_key(path)
    _db_store_json(key, value)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        temp_path = path + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(value, f, indent=2, ensure_ascii=False, default=_json_storage_default)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_path, path)
    except OSError:
        # SQLite remains authoritative even when the optional JSON mirror cannot be written.
        pass


def _refresh_json_mirror(path: str, value) -> None:
    """Refresh a compatibility JSON file after its SQLite transaction commits."""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        temp_path = path + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as handle:
            json.dump(value, handle, indent=2, ensure_ascii=False, default=_json_storage_default)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
    except OSError:
        pass


def _json_payload(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=_json_storage_default)


def _write_json_row(conn, path: str, value) -> None:
    key = _storage_key(path)
    conn.execute(
        "INSERT INTO kv_store(key,value_json,updated_at) VALUES(?,?,?) "
        "ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json,updated_at=excluded.updated_at",
        (key, _json_payload(value), time.time()),
    )


def _delete_json_file(path: str) -> None:
    key = _storage_key(path)
    try:
        with _db_connect() as conn:
            conn.execute("DELETE FROM kv_store WHERE key=?", (key,))
    except sqlite3.Error:
        pass
    try:
        os.remove(path)
    except OSError:
        pass


def _audit_event(action: str, request=None, actor: Optional[str] = None, category: str = "activity", details: Optional[dict] = None) -> None:
    try:
        session = _current_user(request) if request is not None else None
        who = str(actor or (session.get("username") if session else "anonymous"))[:80]
        ip = _get_client_ip(request) if request is not None else "system"
        if request is not None and _is_owner_ip(ip):
            return
        ua = str(request.headers.get("User-Agent", "") if request is not None else "")[:500]
        path = str(request.path if request is not None else "")[:300]
        method = str(request.method if request is not None else "")[:12]
        payload = json.dumps(details or {}, ensure_ascii=False, default=_json_storage_default)
        with _db_connect() as conn:
            conn.execute("INSERT INTO audit_logs(occurred_at,actor,category,action,ip,user_agent,path,method,details_json) VALUES(?,?,?,?,?,?,?,?,?)", (time.time(), who, str(category)[:40], str(action)[:120], ip, ua, path, method, payload))
    except Exception:
        pass


PRESENCE_DEVICE_COOKIE = "mg_device"
PRESENCE_DEVICE_COOKIE_MAX_AGE = 365 * 24 * 60 * 60
PRESENCE_ONLINE_WINDOW_SECONDS = 75


def _presence_legacy_key(username: str, ip: str, user_agent: str) -> str:
    material = "|".join((str(username or ""), str(ip or ""), str(user_agent or "")))
    return "legacy-" + hashlib.sha256(material.encode("utf-8", errors="ignore")).hexdigest()


def _valid_presence_device_key(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9_-]{20,100}", str(value or "")))


def _presence_cookie_key(request) -> Optional[str]:
    value = str(request.cookies.get(PRESENCE_DEVICE_COOKIE) or "")
    return value if _valid_presence_device_key(value) else None


def _set_presence_device_cookie(response, request, device_key: str) -> None:
    forwarded_proto = str(request.headers.get("X-Forwarded-Proto", "")).split(",", 1)[0].strip().lower()
    secure = bool(request.secure or (TRUST_PROXY_HEADERS and forwarded_proto == "https"))
    response.set_cookie(PRESENCE_DEVICE_COOKIE, device_key, max_age=PRESENCE_DEVICE_COOKIE_MAX_AGE,
                        httponly=True, secure=secure, samesite="Lax", path="/")


def _record_presence_for_device(username: str, request, device_key: str) -> None:
    if not username or username == "__admin__" or not _valid_presence_device_key(device_key):
        return
    now = time.time()
    ip = _get_client_ip(request)
    if _is_owner_ip(ip):
        return
    ua = str(request.headers.get("User-Agent", "") or "")[:500]
    path = str(request.path or "")[:300]
    if path == "/api/presence/heartbeat":
        referer = str(request.headers.get("Referer") or "")
        try:
            referer_path = urlparse(referer).path
            if referer_path and referer_path.startswith("/") and not referer_path.startswith("//"):
                path = referer_path[:300]
        except Exception:
            pass
    legacy_key = _presence_legacy_key(username, ip, ua)
    try:
        with _db_connect() as conn:
            legacy = conn.execute("SELECT first_seen FROM user_presence_devices WHERE device_key=?", (legacy_key,)).fetchone()
            first_seen = float(legacy["first_seen"] or now) if legacy else now
            conn.execute("INSERT INTO user_presence_devices(device_key,username,ip,user_agent,first_seen,last_seen,last_path) VALUES(?,?,?,?,?,?,?) "
                         "ON CONFLICT(device_key) DO UPDATE SET username=excluded.username,ip=excluded.ip,user_agent=excluded.user_agent,last_seen=excluded.last_seen,last_path=excluded.last_path",
                         (device_key, username, ip, ua, first_seen, now, path))
            if legacy_key != device_key:
                conn.execute("DELETE FROM user_presence_devices WHERE device_key=?", (legacy_key,))
            # Bound stale telemetry retention without affecting user/account data.
            if int(now) % 997 < 20:
                conn.execute("DELETE FROM user_presence_devices WHERE last_seen<?", (now - 180 * 86400,))
    except sqlite3.Error:
        pass


def _record_presence(username: str, request) -> None:
    if not username or username == "__admin__":
        return
    ip = _get_client_ip(request)
    ua = str(request.headers.get("User-Agent", "") or "")[:500]
    device_key = _presence_cookie_key(request) or _presence_legacy_key(username, ip, ua)
    _record_presence_for_device(username, request, device_key)

def _is_site_ip_banned(ip: str) -> bool:
    if not ip or ip == "unknown" or _is_owner_ip(ip):
        return False
    try:
        with _db_connect() as conn:
            return conn.execute("SELECT 1 FROM ip_bans WHERE ip=?", (ip,)).fetchone() is not None
    except sqlite3.Error:
        return False


def _is_device_banned(device_key: Optional[str]) -> bool:
    """Check a first-party browser identifier; this complements rather than replaces account/IP blocks."""
    if not device_key or not _valid_presence_device_key(str(device_key)):
        return False
    try:
        with _db_connect() as conn:
            return conn.execute("SELECT 1 FROM device_bans WHERE device_key=?", (str(device_key),)).fetchone() is not None
    except sqlite3.Error:
        return False


def _device_ban_count(username: str) -> int:
    try:
        with _db_connect() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM device_bans WHERE username=?", (str(username),)).fetchone()[0])
    except sqlite3.Error:
        return 0


def _owner_ip_addresses() -> set[str]:
    """IP addresses belonging to the owner; excluded from visitor intelligence."""
    values = {OWNER_ADMIN_IP}
    values.update(x.strip() for x in str(os.environ.get("OWNER_ADMIN_IPS", "")).split(",") if x.strip())
    normalized = set()
    for value in values:
        try:
            normalized.add(str(ipaddress.ip_address(value)))
        except ValueError:
            continue
    return normalized


def _is_owner_ip(ip: str) -> bool:
    try:
        return str(ipaddress.ip_address(str(ip))) in _owner_ip_addresses()
    except ValueError:
        return False


def _record_anonymous_presence(request) -> None:
    ip = _get_client_ip(request)
    if not ip or ip == "unknown" or _is_owner_ip(ip):
        return
    ua = str(request.headers.get("User-Agent", "") or "")[:500]
    visitor_key = hashlib.sha256((ip + "|" + ua).encode("utf-8", errors="ignore")).hexdigest()[:12].upper()
    presence_name = "visitor:" + visitor_key
    device_key = _presence_cookie_key(request) or _presence_legacy_key(presence_name, ip, ua)
    _record_presence_for_device(presence_name, request, device_key)


async def _enrich_ip_locations(records: list[dict], max_lookups: int = 30) -> list[dict]:
    """Attach cached approximate country/region/city details to IP-bearing rows."""
    ip_values = []
    seen = set()
    for record in records:
        ip = str(record.get("ip") or "").strip()
        if ip and ip not in seen and not _is_owner_ip(ip):
            seen.add(ip)
            ip_values.append(ip)
    cache = {}
    now = time.time()
    with _db_connect() as conn:
        for ip in ip_values:
            row = conn.execute("SELECT geo_json,updated_at FROM ip_geo_cache WHERE ip=?", (ip,)).fetchone()
            if row:
                try:
                    item = json.loads(row["geo_json"])
                except (TypeError, ValueError):
                    item = {}
                cache[ip] = item
                if now - float(row["updated_at"] or 0) > 30 * 86400:
                    cache.pop(ip, None)

    to_lookup = []
    for ip in ip_values:
        if ip in cache:
            continue
        try:
            parsed = ipaddress.ip_address(ip)
        except ValueError:
            cache[ip] = {"country": "Unknown", "city": "", "region": "", "location": "Unknown location", "isp": ""}
            continue
        if not parsed.is_global:
            label = "Private network" if (parsed.is_private or parsed.is_loopback or parsed.is_link_local) else "Reserved address"
            cache[ip] = {"country": label, "city": "", "region": "", "location": label, "isp": ""}
            continue
        if len(to_lookup) < max_lookups:
            to_lookup.append(ip)
        else:
            cache[ip] = {"country": "Lookup pending", "city": "", "region": "", "location": "Location lookup pending", "isp": ""}

    semaphore = asyncio.Semaphore(8)
    timeout = aiohttp.ClientTimeout(total=4, connect=2)
    async with aiohttp.ClientSession(timeout=timeout, headers={"User-Agent": "MatrixGlory-AdminGeo/1.0"}) as client:
        async def lookup(ip):
            async with semaphore:
                # Primary GeoIP provider, followed by a separate provider so a
                # transient outage/rate limit does not make every visitor unknown.
                try:
                    async with client.get(f"https://ipwho.is/{ip}", allow_redirects=False) as response:
                        if response.status != 200:
                            raise RuntimeError(f"ipwho.is returned {response.status}")
                        data = await response.json(content_type=None)
                    if not isinstance(data, dict) or not data.get("success"):
                        raise RuntimeError("ipwho.is lookup was unsuccessful")
                    country = str(data.get("country") or "Unknown")[:100]
                    region = str(data.get("region") or "")[:100]
                    city = str(data.get("city") or "")[:100]
                    parts = [part for part in (city, region, country) if part]
                    connection = data.get("connection") if isinstance(data.get("connection"), dict) else {}
                    return ip, {"country": country, "country_code": str(data.get("country_code") or "")[:3], "region": region, "city": city, "location": ", ".join(dict.fromkeys(parts)) or country, "isp": str(connection.get("isp") or connection.get("org") or "")[:140], "latitude": data.get("latitude"), "longitude": data.get("longitude"), "source": "IP geolocation estimate · ipwho.is"}
                except Exception:
                    pass
                try:
                    async with client.get(f"https://ipapi.co/{ip}/json/", allow_redirects=False) as response:
                        if response.status != 200:
                            raise RuntimeError(f"ipapi.co returned {response.status}")
                        data = await response.json(content_type=None)
                    if not isinstance(data, dict) or data.get("error"):
                        raise RuntimeError("ipapi.co lookup was unsuccessful")
                    country = str(data.get("country_name") or "Unknown")[:100]
                    region = str(data.get("region") or "")[:100]
                    city = str(data.get("city") or "")[:100]
                    parts = [part for part in (city, region, country) if part]
                    return ip, {"country": country, "country_code": str(data.get("country_code") or "")[:3], "region": region, "city": city, "location": ", ".join(dict.fromkeys(parts)) or country, "isp": str(data.get("org") or data.get("asn") or "")[:140], "latitude": data.get("latitude"), "longitude": data.get("longitude"), "source": "IP geolocation estimate · ipapi.co"}
                except Exception:
                    return ip, {"country": "Lookup unavailable", "country_code": "", "region": "", "city": "", "location": "Location lookup unavailable", "isp": ""}
        results = await asyncio.gather(*(lookup(ip) for ip in to_lookup), return_exceptions=False) if to_lookup else []
    if results:
        with _db_connect() as conn:
            for ip, data in results:
                cache[ip] = data
                ttl = 600 if data.get("country") == "Lookup unavailable" else 30 * 86400
                conn.execute("INSERT INTO ip_geo_cache(ip,geo_json,updated_at) VALUES(?,?,?) ON CONFLICT(ip) DO UPDATE SET geo_json=excluded.geo_json,updated_at=excluded.updated_at", (ip, json.dumps(data, ensure_ascii=False), now - (30 * 86400 - ttl)))
    for record in records:
        ip = str(record.get("ip") or "").strip()
        if ip and _is_owner_ip(ip):
            record.pop("ip", None)
            continue
        if not ip:
            geo = {"country": "Unknown", "city": "", "region": "", "location": "No public IP recorded", "isp": ""}
        else:
            geo = cache.get(ip) or {"country": "Unknown", "city": "", "region": "", "location": "Location lookup pending", "isp": ""}
        record.update({"country": geo.get("country", "Unknown"), "country_code": geo.get("country_code", ""), "city": geo.get("city", ""), "region": geo.get("region", ""), "location": geo.get("location", "Location lookup pending"), "isp": geo.get("isp", "")})
    return records


def _browser_label(user_agent: str) -> str:
    ua = str(user_agent or "").lower()
    browser = "Browser"
    if "edg/" in ua:
        browser = "Edge"
    elif "opr/" in ua or "opera" in ua:
        browser = "Opera"
    elif "chrome/" in ua or "crios/" in ua:
        browser = "Chrome"
    elif "firefox/" in ua or "fxios/" in ua:
        browser = "Firefox"
    elif "safari/" in ua:
        browser = "Safari"
    device = "Desktop"
    if "android" in ua:
        device = "Android"
    elif "iphone" in ua or "ipad" in ua or "ipod" in ua:
        device = "iOS"
    elif "mobile" in ua:
        device = "Mobile"
    return f"{browser} · {device}"


def _admin_client_seen(ip: str, user_agent: str) -> bool:
    ua = str(user_agent or "")[:500]
    client_key = hashlib.sha256((str(ip) + "|" + ua).encode("utf-8", errors="ignore")).hexdigest()
    now = time.time()
    with _db_connect() as conn:
        row = conn.execute("SELECT 1 FROM known_admin_clients WHERE client_key=?", (client_key,)).fetchone()
        conn.execute("INSERT INTO known_admin_clients(client_key,first_seen,last_seen,ip,user_agent) VALUES(?,?,?,?,?) ON CONFLICT(client_key) DO UPDATE SET last_seen=excluded.last_seen,ip=excluded.ip,user_agent=excluded.user_agent", (client_key, now, now, str(ip), ua))
    return row is not None


def _admin_login_page_seen(ip: str, user_agent: str, alert_interval: int = 600) -> bool:
    """Record an unauthenticated admin-login-page client and throttle alerts per IP/UA."""
    if _is_owner_ip(ip):
        return False
    ua = str(user_agent or "")[:500]
    client_key = hashlib.sha256((str(ip) + "|" + ua).encode("utf-8", errors="ignore")).hexdigest()
    now = time.time()
    with _db_connect() as conn:
        row = conn.execute("SELECT first_seen,last_alert_at FROM admin_login_page_alerts WHERE client_key=?", (client_key,)).fetchone()
        should_alert = row is None or now - float(row["last_alert_at"] or 0) >= max(60, int(alert_interval))
        if row is None:
            conn.execute("INSERT INTO admin_login_page_alerts(client_key,first_seen,last_seen,last_alert_at,visit_count,ip,user_agent) VALUES(?,?,?,?,?,?,?)", (client_key, now, now, now, 1, str(ip), ua))
        else:
            conn.execute("UPDATE admin_login_page_alerts SET last_seen=?,last_alert_at=?,visit_count=visit_count+1,ip=?,user_agent=? WHERE client_key=?", (now, now if should_alert else float(row["last_alert_at"] or now), str(ip), ua, client_key))
    return should_alert


def _admin_login_page_alert_recent(ip: str, user_agent: str, within: int = 600) -> bool:
    ua = str(user_agent or "")[:500]
    client_key = hashlib.sha256((str(ip) + "|" + ua).encode("utf-8", errors="ignore")).hexdigest()
    with _db_connect() as conn:
        row = conn.execute("SELECT last_alert_at FROM admin_login_page_alerts WHERE client_key=?", (client_key,)).fetchone()
    return bool(row and time.time() - float(row["last_alert_at"] or 0) < max(60, int(within)))


def _audit_page_visit(request, session) -> None:
    actor = str(session.get("username")) if session else "anonymous"
    page_name = {"/": "Login page", "/login": "Login page", "/dashboard": "User dashboard", "/index": "Operations console", "/admin-panel": "Admin panel"}.get(request.path, request.path)
    _audit_event("Visited " + page_name, request, actor=actor, category="visit", details={"page": page_name})


def _parse_schedule_timestamp(value) -> Optional[float]:
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        return float(value) if float(value) > 0 else None
    raw = str(value).strip()
    if not raw:
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            # Browser dates are sent as ISO strings with Z; naive values are treated as UTC.
            from datetime import timezone
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.timestamp()
    except (ValueError, OverflowError):
        return None


def _normalize_guest_prefix(value: Any) -> str:
    """Keep guest nicknames within the six-character configured prefix budget."""
    cleaned = re.sub(r"[^A-Za-z0-9]", "", str(value or "MTX")).upper()[:6]
    return cleaned or "MTX"


def load_site_settings() -> dict:
    data = _load_json_file(SITE_SETTINGS_FILE, {})
    enabled = data.get("enabled_regions", list(REGION_OPTIONS.keys()))
    if not isinstance(enabled, list):
        enabled = list(REGION_OPTIONS.keys())
    enabled = [str(code).upper() for code in enabled if str(code).upper() in REGION_OPTIONS]
    return {
        "payment_id": str(data.get("payment_id", "") or "").strip()[:100],
        "enabled_regions": enabled,
        "whatsapp_url": str(data.get("whatsapp_url", "") or "").strip()[:300],
        "telegram_url": str(data.get("telegram_url", "") or "").strip()[:300],
        "guest_prefix": _normalize_guest_prefix(data.get("guest_prefix", "MTX")),
        "use_saved_accounts": bool(data.get("use_saved_accounts", False)),
    }



def _saved_guest_accounts_fernet():
    """Return the Fernet cipher backed by an environment-only encryption key."""
    raw_key = str(os.environ.get("SAVED_ACCOUNTS_ENCRYPTION_KEY") or "").strip()
    if not raw_key:
        raise RuntimeError("SAVED_ACCOUNTS_ENCRYPTION_KEY is not configured in the hosting environment")
    try:
        return Fernet(raw_key.encode("ascii"))
    except Exception as exc:
        raise RuntimeError("SAVED_ACCOUNTS_ENCRYPTION_KEY is invalid; generate a Fernet key and save it as a Railway variable") from exc


def _saved_guest_accounts_encryption_ready() -> bool:
    """Return True only when the configured Fernet key is syntactically valid."""
    try:
        _saved_guest_accounts_fernet()
        return True
    except Exception:
        return False


def _load_saved_guest_accounts() -> list:
    """Read the encrypted accounts.txt pool. Passwords are never stored in plaintext."""
    with _SAVED_GUEST_ACCOUNTS_LOCK:
        _saved_guest_accounts_fernet()  # Validate the key even when the pool file does not exist yet.
        if not os.path.isfile(SAVED_GUEST_ACCOUNTS_FILE):
            return []
        try:
            raw = Path(SAVED_GUEST_ACCOUNTS_FILE).read_text(encoding="utf-8")
        except OSError as exc:
            raise RuntimeError("Could not read the saved account file") from exc
        if not raw.startswith(SAVED_GUEST_ACCOUNTS_HEADER):
            raise RuntimeError("accounts.txt is not in the encrypted MATRIX format; replace it using Engine Settings")
        try:
            encrypted = raw[len(SAVED_GUEST_ACCOUNTS_HEADER):].strip().encode("ascii")
            payload = _saved_guest_accounts_fernet().decrypt(encrypted)
            records = json.loads(payload.decode("utf-8"))
        except InvalidToken as exc:
            raise RuntimeError("Saved account file could not be decrypted; check that SAVED_ACCOUNTS_ENCRYPTION_KEY has not changed") from exc
        except (ValueError, UnicodeError, json.JSONDecodeError) as exc:
            raise RuntimeError("Saved account file is invalid or the encryption key is incorrect") from exc
        if not isinstance(records, list):
            raise RuntimeError("Saved account file has an invalid format")
        cleaned = []
        seen = set()
        for item in records[:MAX_SAVED_GUEST_ACCOUNTS]:
            if not isinstance(item, dict):
                continue
            uid = str(item.get("uid") or "").strip()
            password = str(item.get("password") or "")
            key = uid.casefold()
            if uid and password and key not in seen:
                cleaned.append({"uid": uid, "password": password})
                seen.add(key)
        return cleaned


def _save_saved_guest_accounts(records: list) -> None:
    """Encrypt and atomically write up to 20 guest credentials to DATA_DIR/accounts.txt."""
    if not isinstance(records, list) or len(records) > MAX_SAVED_GUEST_ACCOUNTS:
        raise ValueError(f"You can save a maximum of {MAX_SAVED_GUEST_ACCOUNTS} accounts")
    cipher = _saved_guest_accounts_fernet()
    payload = json.dumps(records, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    encrypted = cipher.encrypt(payload).decode("ascii")
    os.makedirs(DATA_DIR, exist_ok=True)
    temp_path = SAVED_GUEST_ACCOUNTS_FILE + ".tmp"
    with _SAVED_GUEST_ACCOUNTS_LOCK:
        try:
            fd = os.open(temp_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(SAVED_GUEST_ACCOUNTS_HEADER + encrypted + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            try:
                os.chmod(temp_path, 0o600)
            except OSError:
                pass
            os.replace(temp_path, SAVED_GUEST_ACCOUNTS_FILE)
            try:
                os.chmod(SAVED_GUEST_ACCOUNTS_FILE, 0o600)
            except OSError:
                pass
        finally:
            try:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            except OSError:
                pass


def _active_saved_guest_account_uids() -> set:
    active = set()
    try:
        for key, task in list(bot_state.account_workers.items()):
            if task is not None and not task.done():
                active.add(str(key).strip().casefold())
    except Exception:
        pass
    return active


def _saved_guest_account_pool_count_safe() -> int:
    try:
        return len(_load_saved_guest_accounts())
    except Exception:
        return 0


def _saved_guest_account_pool_stats() -> dict:
    records = _load_saved_guest_accounts()
    active = _active_saved_guest_account_uids()
    free = [row for row in records if str(row.get("uid") or "").strip().casefold() not in active]
    return {"count": len(records), "in_use": len(records) - len(free), "available": len(free)}


def _normalize_contact_url(value: Any, allowed_hosts: tuple) -> str:
    raw = str(value or "").strip()[:300]
    if not raw:
        return ""
    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower().rstrip(".")
    if parsed.scheme != "https" or not any(host == h or host.endswith("." + h) for h in allowed_hosts):
        return ""
    return raw


def save_site_settings(data: dict) -> None:
    normalized = {
        "payment_id": str(data.get("payment_id", "") or "").strip()[:100],
        "enabled_regions": [str(code).upper() for code in data.get("enabled_regions", [])
                            if str(code).upper() in REGION_OPTIONS],
        "whatsapp_url": _normalize_contact_url(data.get("whatsapp_url"), ("wa.me", "whatsapp.com", "api.whatsapp.com")),
        "telegram_url": _normalize_contact_url(data.get("telegram_url"), ("t.me", "telegram.me")),
        "guest_prefix": _normalize_guest_prefix(data.get("guest_prefix", "MTX")),
        "use_saved_accounts": bool(data.get("use_saved_accounts", False)),
        "updated_at": time.time(),
    }
    _save_json_file(SITE_SETTINGS_FILE, normalized)

def load_site_controls() -> dict:
    data = _load_json_file(SITE_CONTROLS_FILE, {})
    if not isinstance(data, dict):
        data = {}
    start_at = _parse_schedule_timestamp(data.get("maintenance_start_at"))
    end_at = _parse_schedule_timestamp(data.get("maintenance_end_at"))
    now = time.time()
    scheduled_active = bool(start_at and end_at and start_at <= now < end_at)
    manual_active = bool(data.get("maintenance_enabled", False))
    return {
        "maintenance_enabled": manual_active,
        "maintenance_active": bool(manual_active or scheduled_active),
        "custom_404_enabled": bool(data.get("custom_404_enabled", True)),
        "public_dashboard_404_enabled": bool(data.get("public_dashboard_404_enabled", False)),
        "maintenance_message": str(data.get("maintenance_message") or "We are upgrading MATRIX GLORY. Please check back shortly.")[:500],
        "maintenance_start_at": start_at,
        "maintenance_end_at": end_at,
        "update_version": str(data.get("update_version") or "")[:40],
        "update_title": str(data.get("update_title") or "")[:100],
        "update_message": str(data.get("update_message") or "")[:1200],
        "update_type": str(data.get("update_type") or "update")[:20],
        "update_id": str(data.get("update_id") or "")[:80],
        "updated_at": float(data.get("updated_at") or 0),
    }


def save_site_controls(data: dict) -> dict:
    current = _load_json_file(SITE_CONTROLS_FILE, {})
    if not isinstance(current, dict):
        current = {}
    new_message = str(data.get("update_message", current.get("update_message", "")) or "")[:1200]
    new_title = str(data.get("update_title", current.get("update_title", "")) or "")[:100]
    old_announcement = (str(current.get("update_title") or ""), str(current.get("update_message") or ""), str(current.get("update_type") or "update"))
    new_type = str(data.get("update_type", current.get("update_type", "update")) or "update").lower()
    if new_type not in {"update", "discount", "benefit", "warning", "info"}:
        new_type = "update"
    new_announcement = (new_title, new_message, new_type)
    current.update({
        "maintenance_enabled": bool(data.get("maintenance_enabled", current.get("maintenance_enabled", False))),
        "custom_404_enabled": bool(data.get("custom_404_enabled", current.get("custom_404_enabled", True))),
        "public_dashboard_404_enabled": bool(data.get("public_dashboard_404_enabled", current.get("public_dashboard_404_enabled", False))),
        "maintenance_message": str(data.get("maintenance_message", current.get("maintenance_message", "We are upgrading MATRIX GLORY. Please check back shortly.")) or "")[:500],
        "maintenance_start_at": _parse_schedule_timestamp(data.get("maintenance_start_at", current.get("maintenance_start_at"))),
        "maintenance_end_at": _parse_schedule_timestamp(data.get("maintenance_end_at", current.get("maintenance_end_at"))),
        "update_version": str(data.get("update_version", current.get("update_version", "")) or "")[:40],
        "update_title": new_title,
        "update_message": new_message,
        "update_type": new_type,
        "updated_at": time.time(),
    })
    if new_announcement != old_announcement or not current.get("update_id"):
        current["update_id"] = secrets.token_hex(12)
    _save_json_file(SITE_CONTROLS_FILE, current)
    return load_site_controls()


def _maintenance_is_active(controls: Optional[dict] = None) -> bool:
    item = controls or load_site_controls()
    return bool(item.get("maintenance_active", item.get("maintenance_enabled", False)))


def _maintenance_response(request_path: str = "/dashboard") -> aiohttp.web.Response:
    controls = load_site_controls()
    message = (controls.get("maintenance_message") or "We are upgrading MATRIX GLORY.").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    html = f"""<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover'><meta name='robots' content='noindex,nofollow'><title>MATRIX GLORY · Maintenance</title><style>*{{box-sizing:border-box}}html,body{{width:100%;height:100%;min-height:100%;margin:0;overflow:hidden!important;overscroll-behavior:none!important;touch-action:none!important;background:#0b0c09!important}}body{{position:fixed;inset:0;display:grid;place-items:center;padding:clamp(16px,5vw,28px);background:radial-gradient(circle at 20% 10%,#34352c,#11120d 55%,#090a08)!important;color:#f7f1e4;font-family:Inter,Arial,sans-serif;user-select:none;-webkit-user-select:none}}main{{width:min(560px,100%);max-height:calc(100dvh - 32px);padding:clamp(22px,6vw,36px);border-radius:24px;border:1px solid #77735c66;background:#1c1d16e8;box-shadow:0 28px 90px #0009;text-align:center;overflow:hidden}}.ic{{width:68px;height:68px;margin:0 auto 20px;border-radius:20px;display:grid;place-items:center;background:linear-gradient(135deg,#a0a58a,#d8cfbc);color:#15160f;font-size:30px}}h1{{margin:0 0 12px;font-size:clamp(20px,5vw,25px)}}p{{margin:0;color:#c8c2b2;line-height:1.7;font-size:14px;overflow-wrap:anywhere}}small{{display:block;margin-top:24px;color:#a0a58a;letter-spacing:2px;font-weight:800}}@media(max-height:480px){{.ic{{width:46px;height:46px;margin-bottom:10px}}main{{padding:16px}}small{{margin-top:12px}}}}</style></head><body><main role='status' aria-live='polite'><div class='ic'>⚙</div><h1>MATRIX GLORY is under maintenance</h1><p>{message}</p><small>WE WILL BE BACK SOON</small></main></body></html>"""
    html = html.replace("</body>", _MAINTENANCE_PAGE_LIVE_SCRIPT + "</body>")
    return aiohttp.web.Response(text=html, content_type="text/html", status=503, headers={"Cache-Control": "no-store, no-cache, must-revalidate"})

_SITE_UPDATE_SCRIPT = r"""<style id="matrix-site-update-style">#matrix-site-update{position:relative;z-index:99998;display:flex;gap:14px;align-items:flex-start;margin:14px auto;max-width:1100px;padding:17px 18px;border:1px solid rgba(216,207,188,.25);border-radius:18px;background:linear-gradient(125deg,rgba(44,45,36,.98),rgba(19,21,17,.98));color:#f7f1e4;font:13px/1.55 Inter,Arial,sans-serif;box-shadow:0 18px 48px #0007;overflow:hidden}#matrix-site-update:before{content:"";position:absolute;inset:0 auto 0 0;width:3px;background:linear-gradient(180deg,#d8cfbc,#7cd7b0)}#matrix-site-update .msu-icon{width:40px;height:40px;flex:0 0 40px;display:grid;place-items:center;border:1px solid #d8cfbc33;border-radius:13px;background:#d8cfbc13;color:#e8dec6;font-size:17px}#matrix-site-update .msu-copy{min-width:0;flex:1}#matrix-site-update .msu-type{display:block;margin-bottom:3px;color:#c9c1a9;font-size:9px;font-weight:900;letter-spacing:1.5px;text-transform:uppercase}#matrix-site-update b{display:block;margin-bottom:4px;color:#fffbf4;font-size:15px}#matrix-site-update .msu-version{display:inline-block;margin-left:7px;padding:2px 7px;border:1px solid #d8cfbc2b;border-radius:99px;color:#d8cfbc;font-size:9px;font-weight:800}#matrix-site-update p{margin:0;color:#d0ccbe;white-space:pre-wrap;overflow-wrap:anywhere}#matrix-site-update button{flex:0 0 auto;border:1px solid #bdb39155;border-radius:9px;background:#ffffff10;color:#eee;padding:6px 10px;font-weight:800;cursor:pointer}#matrix-site-update[data-type="warning"]{border-color:#c98e7166}#matrix-site-update[data-type="warning"]:before{background:#dc9274}#matrix-site-update[data-type="discount"]:before{background:#75d5ad}#matrix-site-update[data-type="benefit"]:before{background:#82c8e8}@media(max-width:560px){#matrix-site-update{margin:10px 10px;padding:14px;gap:10px}#matrix-site-update .msu-icon{width:34px;height:34px;flex-basis:34px}}</style><script>(async()=>{try{const r=await fetch('/api/site/status',{cache:'no-store'});const d=await r.json();if(!d.ok||!d.update_message)return;const key='matrix-announcement-dismissed-'+(d.update_id||d.update_version||'latest');if(localStorage.getItem(key)==='1')return;const themes={update:['fa-cloud-arrow-up','WEBSITE UPDATE'],discount:['fa-tags','SPECIAL DISCOUNT'],benefit:['fa-gift','EXTRA BENEFIT'],warning:['fa-triangle-exclamation','IMPORTANT WARNING'],info:['fa-circle-info','ANNOUNCEMENT']};const [icon,label]=themes[d.update_type]||themes.update;const box=document.createElement('aside');box.id='matrix-site-update';box.dataset.type=d.update_type||'update';const ic=document.createElement('div');ic.className='msu-icon';ic.innerHTML='<i class="fa-solid '+icon+'"></i>';const copy=document.createElement('div');copy.className='msu-copy';const type=document.createElement('small');type.className='msu-type';type.textContent=label;const title=document.createElement('b');title.textContent=d.update_title||label; if(d.update_version){const version=document.createElement('span');version.className='msu-version';version.textContent=d.update_version;title.appendChild(version)}const message=document.createElement('p');message.textContent=d.update_message;copy.append(type,title,message);const close=document.createElement('button');close.type='button';close.setAttribute('aria-label','Dismiss announcement');close.textContent='×';close.addEventListener('click',()=>{localStorage.setItem(key,'1');box.remove()});box.append(ic,copy,close);document.body.insertBefore(box,document.body.firstChild)}catch(e){}})();</script>"""

_LIVE_MAINTENANCE_SCRIPT = r"""<script>(()=>{let busy=false,redirecting=false;async function check(){if(busy||redirecting||document.visibilityState==='hidden')return;busy=true;try{const r=await fetch('/api/site/status?_='+Date.now(),{cache:'no-store',credentials:'same-origin'});if(!r.ok)return;const d=await r.json();if(d.ok&&d.maintenance_enabled){redirecting=true;location.replace('/maintenance')}}catch(e){}finally{busy=false}}check();setInterval(check,1200);document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')check()});window.addEventListener('focus',check)})();</script>"""

_MAINTENANCE_PAGE_LIVE_SCRIPT = r"""<script>(()=>{let busy=false,leaving=false;async function check(){if(busy||leaving)return;busy=true;try{const r=await fetch('/api/site/status?_='+Date.now(),{cache:'no-store',credentials:'same-origin'});const d=await r.json();if(d.ok&&!d.maintenance_enabled){leaving=true;location.replace('/login')}}catch(e){}finally{busy=false}}check();setInterval(check,800);document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')check()});window.addEventListener('focus',check)})();</script>"""

def _not_found_response(request) -> aiohttp.web.Response:
    """Return a standalone Matrix-themed 404 page for every missing HTML route/file."""
    if str(request.path or "").startswith("/api/"):
        return aiohttp.web.json_response({"ok": False, "error": "Not found"}, status=404,
                                         headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow"})
    controls = load_site_controls()
    headers = {"Cache-Control": "no-store, no-cache, must-revalidate", "Pragma": "no-cache",
               "X-Robots-Tag": "noindex, nofollow", "X-Content-Type-Options": "nosniff"}
    if not controls.get("custom_404_enabled", True):
        return aiohttp.web.Response(text="404: Page not found", status=404, content_type="text/plain", headers=headers)
    safe_path = (str(request.path or "/").replace("&", "&amp;").replace("<", "&lt;")
                 .replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;"))
    dashboard_hidden = bool(controls.get("public_dashboard_404_enabled", False))
    primary_href = "/" if dashboard_hidden else "/dashboard"
    primary_label = "Return Home" if dashboard_hidden else "Back to Dashboard"
    secondary_style = ' style="display:none"' if dashboard_hidden else ""
    try:
        html = Path(os.path.join(TEMPLATES_DIR, "404.html")).read_text(encoding="utf-8")
    except OSError:
        # Even if the 404 template itself is missing, keep a self-contained premium fallback.
        html = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>404 · MATRIX GLORY</title><style>*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px;background:radial-gradient(circle at 20% 15%,#4a3718,#171811 48%,#090a08);color:#f8f1df;font:15px system-ui}.card{max-width:560px;padding:42px;border:1px solid #d8bc6a55;border-radius:26px;background:#171811ee;text-align:center;box-shadow:0 30px 90px #0009}.number{font-size:clamp(78px,20vw,120px);font-weight:950;color:#e7c875;line-height:1}p{color:#c4bda9;line-height:1.8}.btn{display:inline-flex;padding:13px 18px;margin:18px 4px 0;border-radius:11px;background:#d9bd6d;color:#17150e;text-decoration:none;font-weight:900}.path{display:block;margin-top:18px;color:#a79d80;overflow-wrap:anywhere}</style></head><body><main class="card"><div class="number">404</div><h1>Page not found</h1><p>This address is unavailable or may have moved.</p><a class="btn" href="{{PRIMARY_HREF}}">{{PRIMARY_LABEL}}</a><code class="path">{{REQUESTED_PATH}}</code></main></body></html>"""
    html = html.replace("{{REQUESTED_PATH}}", safe_path)
    html = html.replace("{{PRIMARY_HREF}}", primary_href).replace("{{PRIMARY_LABEL}}", primary_label)
    html = html.replace("{{SECONDARY_STYLE}}", secondary_style)
    return aiohttp.web.Response(text=html, status=404, content_type="text/html", headers=headers)


async def serve_not_found(request):
    return _not_found_response(request)


def _serve_user_template(path: str, include_announcement: bool = True, request_path: str = "/") -> aiohttp.web.Response:
    controls = load_site_controls()
    try:
        with open(path, "r", encoding="utf-8") as f:
            html = f.read()
        if os.path.basename(path).lower() == "login.html":
            html = re.sub(r"<title>.*?</title>", "<title>Matrix Cheats | Matrix Glory Official Website</title>", html, count=1, flags=re.I | re.S)
            seo_head = (
                '<link rel="icon" href="/favicon.ico" sizes="any">'
                '<link rel="icon" type="image/png" sizes="48x48" href="/assets/favicon-48.png">'
                '<link rel="apple-touch-icon" href="/assets/favicon-180.png">'
                '<link rel="canonical" href="https://matrix-cheats.xyz/">'
                '<meta name="description" content="Visit the official Matrix Cheats website. Access Matrix Glory tools, your account dashboard, product updates and customer support.">'
                '<meta name="robots" content="index,follow,max-image-preview:large">'
                '<meta property="og:type" content="website"><meta property="og:site_name" content="Matrix Cheats">'
                '<meta property="og:title" content="Matrix Cheats | Matrix Glory">'
                '<meta property="og:description" content="Official Matrix Cheats website for Matrix Glory tools, account access and support.">'
                '<meta property="og:url" content="https://matrix-cheats.xyz/">'
                '<meta property="og:image" content="https://matrix-cheats.xyz/assets/guild-emblem.png">'
                '<meta property="og:locale" content="en_US">'
                '<meta name="twitter:card" content="summary"><meta name="twitter:title" content="Matrix Cheats | Matrix Glory">'
                '<meta name="twitter:description" content="Official Matrix Cheats website for Matrix Glory tools, account access and support.">'
                '<meta name="twitter:image" content="https://matrix-cheats.xyz/assets/guild-emblem.png">'
                '<script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite","name":"Matrix Cheats","alternateName":"Matrix Glory","url":"https://matrix-cheats.xyz/"}</script>'
            )
            html = html.replace("</head>", seo_head + "</head>", 1)
        else:
            html = html.replace("</head>", '<link rel="icon" href="/favicon.ico" sizes="any"><meta name="robots" content="noindex,nofollow">' + "</head>", 1)
        injected = _LIVE_MAINTENANCE_SCRIPT
        if include_announcement and controls.get("update_message"):
            injected += _SITE_UPDATE_SCRIPT
        html = html.replace("</body>", injected + "</body>")
        return aiohttp.web.Response(text=html, content_type="text/html", headers={"Cache-Control": "no-store, no-cache, must-revalidate"})
    except OSError:
        class _MissingTemplateRequest:
            path = request_path or "/missing-page-template"
        return _not_found_response(_MissingTemplateRequest())


def load_payments() -> list:
    return _load_json_file(PAYMENTS_FILE, [])


def save_payments(items: list) -> None:
    _save_json_file(PAYMENTS_FILE, items)


def load_support_tickets() -> list:
    return _load_json_file(SUPPORT_TICKETS_FILE, [])


def save_support_tickets(items: list) -> None:
    _save_json_file(SUPPORT_TICKETS_FILE, items)


def load_notices() -> list:
    value = _load_json_file(NOTICES_FILE, [])
    return value if isinstance(value, list) else []


def save_notices(notices: list):
    _save_json_file(NOTICES_FILE, notices if isinstance(notices, list) else [])


def _hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


def _make_session_token() -> str:
    return secrets.token_urlsafe(32)


def _current_user(request):
    token = request.cookies.get("session")
    if not token or token not in _sessions:
        return None
    session = _sessions[token]
    created = float(session.get("created") or time.time())
    max_age = ADMIN_SESSION_MAX_AGE if session.get("is_admin") else (7 * 86400)
    if time.time() - created > max_age:
        _sessions.pop(token, None)
        return None
    session["last_activity"] = time.time()
    return session


def _admin_password_record() -> dict:
    """Read the persisted owner password hash; bootstrap once from ADMIN_PASSWORD."""
    stored_record = _load_json_file(ADMIN_SECURITY_FILE, None)
    if stored_record is not None:
        try:
            record = stored_record
            if not isinstance(record, dict) or record.get("scheme") != "pbkdf2_sha256" or not record.get("password_hash") or not record.get("salt"):
                raise RuntimeError("admin_security.json is invalid; restore the persistent database backup before owner login")
            return record
        except (OSError, ValueError) as exc:
            raise RuntimeError("Cannot read admin_security.json; admin login is disabled until it is repaired") from exc
    bootstrap = str(ADMIN_PASSWORD or "").strip()
    if len(bootstrap) < 6:
        raise RuntimeError("Set ADMIN_PASSWORD to the existing bootstrap password (minimum 6 characters)")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", bootstrap.encode("utf-8"), salt, ADMIN_PASSWORD_ITERATIONS)
    record = {
        "scheme": "pbkdf2_sha256",
        "iterations": ADMIN_PASSWORD_ITERATIONS,
        "salt": base64.b64encode(salt).decode("ascii"),
        "password_hash": base64.b64encode(digest).decode("ascii"),
        "password_changed_at": time.time(),
        "last_totp_counter": -1,
    }
    _save_json_file(ADMIN_SECURITY_FILE, record)
    try:
        os.chmod(ADMIN_SECURITY_FILE, 0o600)
    except OSError:
        pass
    return record


def _admin_password_hash(password: str, salt: Optional[bytes] = None) -> dict:
    salt = salt or secrets.token_bytes(16)
    iterations = ADMIN_PASSWORD_ITERATIONS
    digest = hashlib.pbkdf2_hmac("sha256", str(password).encode("utf-8"), salt, iterations)
    return {
        "scheme": "pbkdf2_sha256",
        "iterations": iterations,
        "salt": base64.b64encode(salt).decode("ascii"),
        "password_hash": base64.b64encode(digest).decode("ascii"),
        "password_changed_at": time.time(),
        "last_totp_counter": -1,
    }


def _verify_admin_password(password: str) -> bool:
    try:
        record = _admin_password_record()
        salt = base64.b64decode(record["salt"], validate=True)
        rounds = max(200000, min(1000000, int(record.get("iterations") or ADMIN_PASSWORD_ITERATIONS)))
        candidate = hashlib.pbkdf2_hmac("sha256", str(password).encode("utf-8"), salt, rounds)
        expected = base64.b64decode(record["password_hash"], validate=True)
        return hmac.compare_digest(candidate, expected)
    except Exception:
        return False


def _verify_admin_totp(code: str, enforce_replay: bool = True) -> Optional[int]:
    """Verify RFC 6238 6-digit TOTP using stdlib only; return matched counter."""
    secret_text = str(os.environ.get("ADMIN_TOTP_SECRET") or "").strip().replace(" ", "").upper()
    candidate = re.sub(r"\D", "", str(code or ""))
    if not secret_text or len(candidate) != 6:
        return None
    try:
        padded = secret_text + ("=" * ((8 - len(secret_text) % 8) % 8))
        key = base64.b32decode(padded, casefold=True)
        record = _admin_password_record()
        last_counter = int(record.get("last_totp_counter", -1)) if enforce_replay else -1
        current = int(time.time() // 30)
        for counter in (current - 1, current, current + 1):
            if counter <= last_counter:
                continue
            msg = counter.to_bytes(8, "big")
            digest = hmac.new(key, msg, hashlib.sha1).digest()
            offset = digest[-1] & 0x0F
            binary = int.from_bytes(digest[offset:offset + 4], "big") & 0x7FFFFFFF
            expected = f"{binary % 1000000:06d}"
            if hmac.compare_digest(expected, candidate):
                return counter
    except Exception:
        return None
    return None


def _consume_admin_totp_counter(counter: int) -> None:
    record = _admin_password_record()
    record["last_totp_counter"] = int(counter)
    _save_json_file(ADMIN_SECURITY_FILE, record)


def _admin_security_ready() -> bool:
    secret = str(os.environ.get("ADMIN_TOTP_SECRET") or "").strip().replace(" ", "")
    if len(secret) < 16:
        return False
    try:
        padded = secret.upper() + ("=" * ((8 - len(secret) % 8) % 8))
        return len(base64.b32decode(padded, casefold=True)) >= 10
    except Exception:
        return False


def _get_client_ip(request) -> str:
    """Resolve the end-user IP from trusted Cloudflare/Railway proxy headers.

    Cloudflare's CF-Connecting-IP is authoritative when the app is deployed behind
    the configured proxy. X-Forwarded-For is only considered when TRUST_PROXY_HEADERS
    is enabled; private proxy hops are never reported as a visitor's public IP.
    """
    candidates = []
    if TRUST_PROXY_HEADERS:
        for header_name in ("CF-Connecting-IP", "True-Client-IP"):
            value = str(request.headers.get(header_name, "") or "").split(",", 1)[0].strip()
            if value:
                candidates.append(value)
        forwarded = str(request.headers.get("X-Forwarded-For", "") or "").strip()
        if forwarded:
            # Railway/Cloudflare proxy chain: the original client is the left-most entry.
            candidates.append(forwarded.split(",")[0].strip())
        real_ip = str(request.headers.get("X-Real-IP", "") or "").split(",", 1)[0].strip()
        if real_ip:
            candidates.append(real_ip)
    candidates.append(str(request.remote or "").strip())
    for candidate in candidates:
        try:
            parsed = ipaddress.ip_address(candidate)
            if isinstance(parsed, ipaddress.IPv6Address) and parsed.ipv4_mapped:
                parsed = parsed.ipv4_mapped
            # Skip a private proxy/container address when no public client IP was forwarded.
            if not parsed.is_global:
                continue
            return str(parsed)
        except ValueError:
            continue
    return "unknown"


def _load_admin_guard() -> dict:
    data = _load_json_file(ADMIN_LOGIN_GUARD_FILE, {})
    if not isinstance(data, dict):
        return {"failures": {}, "banned": {}}
    if not isinstance(data.get("failures"), dict):
        data["failures"] = {}
    if not isinstance(data.get("banned"), dict):
        data["banned"] = {}
    return data


def _is_admin_ip_banned(ip: str) -> bool:
    if not ip or ip == "unknown" or _is_owner_ip(ip):
        return False
    return ip in _load_admin_guard().get("banned", {})


def _record_admin_login_failure(ip: str) -> tuple:
    if not ip or ip == "unknown" or _is_owner_ip(ip):
        return 0, False
    data = _load_admin_guard()
    if ip in data["banned"]:
        return 3, True
    row = data["failures"].setdefault(ip, {"count": 0, "first_at": time.time()})
    row["count"] = int(row.get("count") or 0) + 1
    row["last_at"] = time.time()
    banned = row["count"] >= 3
    if banned:
        data["banned"][ip] = {"banned_at": time.time(), "attempts": row["count"], "reason": "Three failed admin authentication attempts"}
        data["failures"].pop(ip, None)
    _save_json_file(ADMIN_LOGIN_GUARD_FILE, data)
    return int(row.get("count") or 3), banned


def _clear_admin_login_failures(ip: str) -> None:
    if not ip or ip == "unknown":
        return
    data = _load_admin_guard()
    data["failures"].pop(ip, None)
    _save_json_file(ADMIN_LOGIN_GUARD_FILE, data)


def _set_admin_session_cookie(response, request, token: str) -> None:
    forwarded_proto = request.headers.get("X-Forwarded-Proto", "").split(",")[0].strip().lower()
    secure = bool(request.secure or (TRUST_PROXY_HEADERS and forwarded_proto == "https"))
    response.set_cookie("session", token, max_age=ADMIN_SESSION_MAX_AGE, httponly=True,
                        secure=secure, samesite="Strict", path="/")


# ==================== TEAMS STORAGE ====================
def _next_unique_group_id(clan_id: str) -> str:
    base = str(clan_id).strip()
    if not os.path.exists(os.path.join(TEAMS_DIR, f"group_{base}.json")) and not any(
        f.startswith(f"group_{base}_") and f.endswith(".json") for f in os.listdir(TEAMS_DIR)
    ):
        return base
    idx = 2 if os.path.exists(os.path.join(TEAMS_DIR, f"group_{base}.json")) else 1
    while os.path.exists(os.path.join(TEAMS_DIR, f"group_{base}_{idx}.json")):
        idx += 1
    return f"{base}_{idx}"


_teams_memo: Optional[list] = None
_teams_memo_time: float = 0.0
_TEAMS_MEMO_TTL = 2.5


def _invalidate_teams_memo():
    global _teams_memo, _teams_memo_time
    _teams_memo = None
    _teams_memo_time = 0.0


def save_team_file(clan_id: str, region: str, accounts: list, group_id: Optional[str] = None, owner_username: Optional[str] = None, launch_id: Optional[str] = None, ready: bool = True) -> str:
    gid = str(group_id).strip() if group_id else _next_unique_group_id(str(clan_id))
    path = os.path.join(TEAMS_DIR, f"group_{gid}.json")
    data = {
        "clan_id": str(clan_id),
        "region": str(region).upper(),
        "group_id": gid,
        "owner_username": str(owner_username or "").strip().lower(),
        "launch_id": str(launch_id or ""),
        "ready": bool(ready),
        "created_at": time.time(),
        "accounts": accounts,
    }
    _save_json_file(path, data)
    _invalidate_teams_memo()
    return gid


def load_all_team_files() -> list:
    global _teams_memo, _teams_memo_time
    now = time.time()
    if _teams_memo is not None and (now - _teams_memo_time) < _TEAMS_MEMO_TTL:
        return [dict(t) for t in _teams_memo]
    teams = []
    if not os.path.exists(TEAMS_DIR):
        return teams
    for f in os.listdir(TEAMS_DIR):
        if f.startswith("group_") and f.endswith(".json"):
            try:
                d = _load_json_file(os.path.join(TEAMS_DIR, f), {})
                if isinstance(d, dict):
                    # New launch records are hidden until their server-side readiness check passes.
                    if d.get("launch_id") and d.get("ready") is False:
                        continue
                    accs = d.get("accounts", [])
                    if accs:
                        d["uids"] = [str(a.get("uid")) for a in accs if a.get("uid")]
                        d["account_ids"] = [str(a.get("account_id")) for a in accs if a.get("account_id")]
                        d["count"] = len(accs)
                        teams.append(d)
            except Exception:
                pass
    _teams_memo = teams
    _teams_memo_time = now
    return [dict(t) for t in teams]


def _team_owner_index(teams: list, users: Optional[dict] = None) -> dict:
    """Resolve squad ownership from team metadata, launch history, then legacy user records.

    Legacy guild-id-only records are assigned only when there is exactly one
    possible customer owner; ambiguous squads remain private to admins.
    """
    owners = {}
    wanted = set()
    clan_by_group = {}
    for team in teams or []:
        gid = str(team.get("group_id") or team.get("clan_id") or "").strip()
        cid = str(team.get("clan_id") or "").strip()
        if not gid:
            continue
        wanted.add(gid)
        if cid:
            clan_by_group[gid] = cid
        direct = str(team.get("owner_username") or team.get("owner") or "").strip().lower()
        if direct:
            owners[gid] = direct

    missing = wanted - set(owners)
    if missing:
        try:
            with _db_connect() as conn:
                rows = conn.execute("SELECT username,record_json FROM launch_history ORDER BY launch_at DESC, updated_at DESC").fetchall()
            for row in rows:
                try:
                    record = json.loads(row["record_json"] or "{}")
                except Exception:
                    continue
                gid = str(record.get("group_id") or "").strip()
                owner = str(row["username"] or record.get("username") or "").strip().lower()
                if gid in missing and owner:
                    owners[gid] = owner
                    missing.discard(gid)
                if not missing:
                    break
        except Exception:
            pass

    if missing:
        users = users if isinstance(users, dict) else load_users()
        unique_matches = {gid: set() for gid in missing}
        legacy_clan_matches = {}
        for username, user_record in (users or {}).items():
            if not isinstance(user_record, dict):
                continue
            for launch in user_record.get("guilds", []) or []:
                if not isinstance(launch, dict):
                    continue
                launch_gid = str(launch.get("group_id") or "").strip()
                if launch_gid in unique_matches:
                    unique_matches[launch_gid].add(str(username).strip().lower())
                else:
                    launch_cid = str(launch.get("clan_id") or launch.get("guild_id") or "").strip()
                    if launch_cid:
                        legacy_clan_matches.setdefault(launch_cid, set()).add(str(username).strip().lower())
        for gid, matches in unique_matches.items():
            if len(matches) == 1:
                owners[gid] = next(iter(matches))
        for gid in missing - set(owners):
            cid = clan_by_group.get(gid, "")
            matches = legacy_clan_matches.get(cid, set()) if cid else set()
            if len(matches) == 1:
                owners[gid] = next(iter(matches))
    return owners


def _teams_visible_to_session(teams: list, session: Optional[dict], users: Optional[dict] = None) -> list:
    """Return only squads owned by the active customer; admins keep full visibility."""
    if not session or session.get("is_admin"):
        return list(teams or [])
    owner_index = _team_owner_index(teams, users=users)
    username = str(session.get("username") or "").strip().lower()
    return [t for t in (teams or [])
            if owner_index.get(str(t.get("group_id") or t.get("clan_id") or "").strip()) == username]


def _member_glory_snapshot(
    account: dict,
    live: Optional[dict],
    member_map: dict,
    baseline_map: Optional[dict] = None,
    seen_map: Optional[dict] = None,
    max_age_seconds: float = 45.0,
) -> dict:
    """Resolve one bot's current guild contribution and gained contribution.

    Account generator UID and in-game account ID are not always the same, so
    all known aliases are checked consistently. A cached member value is only
    considered live while its UID has a recent successful roster observation.
    """
    account = account if isinstance(account, dict) else {}
    live = live if isinstance(live, dict) else {}
    member_map = member_map if isinstance(member_map, dict) else {}
    baseline_map = baseline_map if isinstance(baseline_map, dict) else {}
    seen_map = seen_map if isinstance(seen_map, dict) else {}
    keys = list(dict.fromkeys(
        str(value).strip()
        for value in (
            account.get("account_id"), account.get("uid"), account.get("auth_uid"),
            live.get("uid"), live.get("auth_uid"), live.get("account_id"),
        )
        if value not in (None, "", 0, "0")
    ))
    now = time.time()
    fresh_keys = []
    for key in keys:
        if key not in member_map:
            continue
        try:
            seen_at = float(seen_map.get(key) or 0)
        except (TypeError, ValueError):
            seen_at = 0
        if seen_at > 0 and (now - seen_at) <= max(1.0, float(max_age_seconds)):
            fresh_keys.append(key)
    matched = fresh_keys[0] if fresh_keys else None
    baseline_key = matched if matched in baseline_map else next((key for key in keys if key in baseline_map), None)
    available = matched is not None
    current = int(member_map.get(matched, 0) or 0) if available else 0
    baseline = int(baseline_map.get(baseline_key, 0) or 0) if baseline_key is not None else 0
    gain_available = bool(available and baseline_key is not None)
    gained = max(0, current - baseline) if gain_available else 0
    return {
        "available": available,
        "current": current,
        "gained": gained,
        "gain_available": gain_available,
        "matched_key": matched,
        "baseline_key": baseline_key,
    }


# ==================== TOKEN CACHE & DEVICES (LEVEL-UP-OUT) ====================
_token_cache_memo: Dict[str, Any] = {}
_token_cache_memo_time: float = 0.0
_TOKEN_CACHE_MEMO_TTL = 60.0

def _json_serializer(obj):
    if isinstance(obj, (bytes, bytearray)):
        return {"__bytes_hex__": bytes(obj).hex()}
    raise TypeError(f"Type {type(obj)} not serializable")

def _json_deserializer(obj):
    if isinstance(obj, dict):
        if "__bytes_hex__" in obj and len(obj) == 1:
            try:
                return bytes.fromhex(obj["__bytes_hex__"])
            except Exception:
                return b""
        return {k: _json_deserializer(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_json_deserializer(x) for x in obj]
    return obj

def _load_token_cache() -> dict:
    global _token_cache_memo, _token_cache_memo_time
    now = time.time()
    if _token_cache_memo and (now - _token_cache_memo_time) < _TOKEN_CACHE_MEMO_TTL:
        return _token_cache_memo
    stored = _load_json_file(TOKEN_CACHE_FILE, {})
    try:
        parsed = _json_deserializer(stored) if isinstance(stored, dict) else {}
        if isinstance(parsed, dict):
            _token_cache_memo = parsed
            _token_cache_memo_time = now
            return parsed
    except Exception:
        pass
    return {}


def _save_token_cache(cache: dict) -> None:
    global _token_cache_memo, _token_cache_memo_time
    try:
        _save_json_file(TOKEN_CACHE_FILE, cache)
        _token_cache_memo = cache
        _token_cache_memo_time = time.time()
    except Exception:
        pass


def cache_get(uid: str) -> Optional[dict]:
    cache = _load_token_cache()
    entry = cache.get(str(uid))
    if not entry:
        return None
    ts = entry.get("cached_at") or entry.get("timestamp") or 0
    if time.time() - ts > TOKEN_CACHE_TTL:
        del cache[str(uid)]
        _save_token_cache(cache)
        return None
    if isinstance(entry.get("aes_ak"), str) and entry["aes_ak"]:
        try: entry["aes_ak"] = bytes.fromhex(entry["aes_ak"])
        except Exception: entry["aes_ak"] = AES_KEY
    if isinstance(entry.get("iv_i"), str) and entry["iv_i"]:
        try: entry["iv_i"] = bytes.fromhex(entry["iv_i"])
        except Exception: entry["iv_i"] = AES_IV
    return entry


def cache_set(uid: str, data: dict) -> None:
    cache = _load_token_cache()
    entry = dict(data)
    jitter = random.uniform(-TOKEN_CACHE_TTL * 0.20, TOKEN_CACHE_TTL * 0.20)
    now_t = time.time() + jitter
    entry["timestamp"] = now_t
    entry["cached_at"] = now_t
    cache[str(uid)] = entry
    _save_token_cache(cache)


def cache_invalidate(uid: str) -> None:
    cache = _load_token_cache()
    if str(uid) in cache:
        del cache[str(uid)]
        _save_token_cache(cache)


def _get_device_for_uid(uid: str) -> dict:
    # These are game-client emulation headers, not website visitor details.
    devs = _load_json_file(DEVICES_FILE, {})
    if not isinstance(devs, dict):
        devs = {}
    k = str(uid)
    if k in devs and isinstance(devs[k], dict) and devs[k].get("unique_device_id"):
        return devs[k]
    nd = {
        "unique_device_id": f"Google|{uuid.uuid4()}",
        "brand": "Android",
        "model": "Android Device",
        "gpu_renderer": "Unknown",
        "system_software": "Android OS",
    }
    devs[k] = nd
    _save_json_file(DEVICES_FILE, devs)
    return nd


# ==================== NETWORK & DNS HELPERS ====================
_APP_DNS_CACHE: Dict[str, Tuple[str, float]] = {}
_APP_DNS_CACHE_TTL = 300.0
_APP_HTTP_CLIENT: Optional[httpx.AsyncClient] = None


def _get_app_http_client() -> httpx.AsyncClient:
    global _APP_HTTP_CLIENT
    if _APP_HTTP_CLIENT is None:
        lim = httpx.Limits(max_connections=60, max_keepalive_connections=20)
        try:
            tr = httpx.AsyncHTTPTransport(verify=False, local_address="0.0.0.0", retries=1)
            _APP_HTTP_CLIENT = httpx.AsyncClient(timeout=8.0, verify=False, limits=lim, transport=tr)
        except Exception:
            _APP_HTTP_CLIENT = httpx.AsyncClient(timeout=8.0, verify=False, limits=lim)
    return _APP_HTTP_CLIENT


async def resolve_host_cloudflare(hostname: str) -> str:
    try:
        socket.inet_aton(hostname)
        return hostname
    except Exception:
        pass
    now = time.time()
    cached = _APP_DNS_CACHE.get(hostname)
    if cached and now < cached[1]:
        return cached[0]
    try:
        loop = asyncio.get_running_loop()
        info = await asyncio.wait_for(loop.getaddrinfo(hostname, None, family=socket.AF_INET), timeout=2.0)
        if info:
            ip = info[0][4][0]
            _APP_DNS_CACHE[hostname] = (ip, now + _APP_DNS_CACHE_TTL)
            return ip
    except Exception:
        pass
    for url, hdrs in (
        (f"https://1.1.1.1/dns-query?name={hostname}&type=A", {"accept": "application/dns-json", "Host": "cloudflare-dns.com"}),
        (f"https://8.8.8.8/resolve?name={hostname}&type=A", {"accept": "application/json"}),
    ):
        try:
            cli = _get_app_http_client()
            resp = await cli.get(url, headers=hdrs, timeout=2.5)
            if resp.status_code == 200:
                answers = resp.json().get("Answer", [])
                ips = [a["data"] for a in answers if a.get("type") == 1]
                if ips:
                    ip = ips[0]
                    _APP_DNS_CACHE[hostname] = (ip, now + _APP_DNS_CACHE_TTL)
                    return ip
        except Exception:
            pass
    return hostname


def optimize_tcp_socket(sock: socket.socket):
    try:
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
    except Exception:
        pass


def optimize_udp_socket(sock: socket.socket):
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 262144)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 262144)
    except Exception:
        pass


# ==================== PROTOBUF & CRYPTO PRIMITIVES ====================
def encode_varint(n: int) -> bytes:
    if n < 0:
        return b""
    res = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            res.append(b | 0x80)
        else:
            res.append(b)
            break
    return bytes(res)


def decode_varint(data: bytes, offset: int) -> Tuple[Optional[int], int]:
    result = 0
    shift = 0
    while offset < len(data):
        b = data[offset]
        offset += 1
        result |= (b & 0x7F) << shift
        if not (b & 0x80):
            return result, offset
        shift += 7
        if shift > 64:
            return None, offset
    return None, offset


def decode_protobuf_dict(data: bytes) -> dict:
    result: Dict[str, Any] = {}
    offset = 0
    while offset < len(data):
        tag, offset = decode_varint(data, offset)
        if tag is None:
            break
        wire_type = tag & 0x07
        field_num = str(tag >> 3)
        if wire_type == 0:
            val, offset = decode_varint(data, offset)
            result[field_num] = {"type": "int", "data": val}
        elif wire_type == 2:
            length, offset = decode_varint(data, offset)
            if length is None or offset + length > len(data):
                break
            val_bytes = data[offset:offset + length]
            offset += length
            try:
                result[field_num] = {"type": "str", "data": val_bytes.decode("utf-8")}
            except Exception:
                result[field_num] = {"type": "bytes", "data": val_bytes}
        else:
            break
    return result


def decode_protobuf_2(data: bytes) -> dict:
    try:
        from protobuf_decoder.protobuf_decoder import Parser
        parsed = Parser().parse(data)
        out = {}
        for f in parsed:
            val = getattr(f, "data", None) or getattr(f, "value", None)
            out[f.id] = {"data": val}
        return out
    except Exception:
        return {}


def _raw_fields_multi(buf: bytes) -> dict:
    out: Dict[int, list] = {}
    pos = 0
    n = len(buf)
    while pos < n:
        tag = 0
        shift = 0
        while pos < n:
            b = buf[pos]
            pos += 1
            tag |= (b & 0x7F) << shift
            if not (b & 0x80):
                break
            shift += 7
            if shift > 63:
                return out
        fn = tag >> 3
        wt = tag & 7
        if fn <= 0:
            return out
        if wt == 0:
            val = 0
            shift = 0
            while pos < n:
                b = buf[pos]
                pos += 1
                val |= (b & 0x7F) << shift
                if not (b & 0x80):
                    break
                shift += 7
            out.setdefault(fn, []).append(("varint", val))
        elif wt == 1:
            if pos + 8 > n:
                return out
            pos += 8
        elif wt == 2:
            ln = 0
            shift = 0
            while pos < n:
                b = buf[pos]
                pos += 1
                ln |= (b & 0x7F) << shift
                if not (b & 0x80):
                    break
                shift += 7
            if ln < 0 or pos + ln > n:
                return out
            out.setdefault(fn, []).append(("bytes", buf[pos:pos + ln]))
            pos += ln
        elif wt == 5:
            if pos + 4 > n:
                return out
            pos += 4
        else:
            return out
    return out


def _extract_member_glory(raw_bytes: bytes) -> Dict[str, int]:
    res: Dict[str, int] = {}
    if not raw_bytes or len(raw_bytes) < 6:
        return res
    for off in (0, 64, 48, 32, 16):
        if len(raw_bytes) <= off + 4:
            continue
        chunk = raw_bytes[off:]
        try:
            pb = infoClan_pb2.GuildInfoResponse()
            pb.ParseFromString(chunk)
            if pb.members:
                for m in pb.members:
                    muid = str(getattr(m.basicInfo, "uid", 0) or 0)
                    if muid and muid != "0":
                        res[muid] = int(getattr(m, "totalActivity", 0) or getattr(m, "contribution", 0) or getattr(m, "weeklyActivity", 0) or 0)
                if res:
                    return res
        except Exception:
            pass
        try:
            top = _raw_fields_multi(chunk)
            for fn in (1, 2):
                for wt, val in top.get(fn, []):
                    if wt != "bytes":
                        continue
                    mf = _raw_fields_multi(val)
                    bi_list = [v for t, v in mf.get(1, []) if t == "bytes"]
                    if not bi_list:
                        continue
                    bi = _raw_fields_multi(bi_list[0])
                    uid_vals = [v for t, v in bi.get(1, []) if t == "varint"]
                    if not uid_vals:
                        continue
                    muid = str(uid_vals[0])
                    if not muid or muid == "0":
                        continue
                    wk = 0
                    for gfn in (10, 13, 11):
                        gvals = [v for t, v in mf.get(gfn, []) if t == "varint"]
                        if gvals and int(gvals[0]) > 0:
                            wk = int(gvals[0])
                            break
                    res[muid] = wk
            if res:
                return res
        except Exception:
            pass
    return res


def create_proto(fields: Dict[Any, Any]) -> bytes:
    buf = bytearray()
    for field_num, value in fields.items():
        fn = int(field_num)
        if isinstance(value, int):
            buf.extend(encode_varint((fn << 3) | 0))
            buf.extend(encode_varint(value))
        elif isinstance(value, str):
            enc = value.encode("utf-8")
            buf.extend(encode_varint((fn << 3) | 2))
            buf.extend(encode_varint(len(enc)))
            buf.extend(enc)
        elif isinstance(value, (bytes, bytearray)):
            buf.extend(encode_varint((fn << 3) | 2))
            buf.extend(encode_varint(len(value)))
            buf.extend(value)
        elif isinstance(value, dict):
            sub = create_proto(value)
            buf.extend(encode_varint((fn << 3) | 2))
            buf.extend(encode_varint(len(sub)))
            buf.extend(sub)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    sub = create_proto(item)
                    buf.extend(encode_varint((fn << 3) | 2))
                    buf.extend(encode_varint(len(sub)))
                    buf.extend(sub)
    return bytes(buf)


async def aes_encrypt(payload: bytes, key: Any, iv: Any) -> bytes:
    if isinstance(key, str):
        try: key = bytes.fromhex(key)
        except Exception: key = AES_KEY
    elif isinstance(key, dict) and "__bytes_hex__" in key:
        try: key = bytes.fromhex(key["__bytes_hex__"])
        except Exception: key = AES_KEY
    elif not isinstance(key, (bytes, bytearray)) or len(key) != 16:
        key = AES_KEY
    if isinstance(iv, str):
        try: iv = bytes.fromhex(iv)
        except Exception: iv = AES_IV
    elif isinstance(iv, dict) and "__bytes_hex__" in iv:
        try: iv = bytes.fromhex(iv["__bytes_hex__"])
        except Exception: iv = AES_IV
    elif not isinstance(iv, (bytes, bytearray)) or len(iv) != 16:
        iv = AES_IV
    cipher = AES.new(key, AES.MODE_CBC, iv)
    return cipher.encrypt(pad(payload, AES.block_size))


def encrypt_aes(hex_data: str) -> str:
    cipher = AES.new(AES_KEY, AES.MODE_CBC, AES_IV)
    return cipher.encrypt(pad(bytes.fromhex(hex_data), AES.block_size)).hex()


def create_packet(Pk: str, N: str, K: bytes, V: bytes) -> bytes:
    A = encrypt_aes(Pk)
    O = len(A) // 2
    H = hex(O)[2:]
    H = H if len(H) > 1 else "0" + H
    data = N + "0" * (8 - len(H)) + H + A
    return bytes.fromhex(data)


async def build_tcp_startup_packet(account_id, token, server_time, key, iv, region="BD", typ="OnLine") -> str:
    uid_hex = f"{int(account_id):016x}"
    ts_hex = f"{int(server_time):08x}"
    enc = (await aes_encrypt(token.encode(), key, iv)).hex()
    enc_len = f"{len(enc)//2:08x}"
    reg = str(region).upper() if region else "BD"
    if typ == "OnLine":
        pfx = "7219" if reg in ("BD", "ID") else ("7214" if reg == "IND" else "7215")
        return f"{pfx}{uid_hex}{ts_hex}00000000{enc_len}{enc}"
    pfx = "9219" if reg in ("BD", "ID") else ("9214" if reg == "IND" else "9215")
    return f"{pfx}{uid_hex}{ts_hex}{enc_len}{enc}"


async def send_keep_alive(region="BD") -> bytes:
    try:
        reg = str(region).upper() if region else "BD"
        return bytes.fromhex("0219" if reg in ("BD", "ID") else ("0214" if reg == "IND" else "0215"))
    except Exception:
        return bytes.fromhex("0219")


# ==================== JXE BR RANK SQUAD PACKETS ====================
_BRR_14_1 = "08FBA33B0522052002041B0222220007000C00010004000547E265AE1080779546762514110104076fa2e8770e748c3f6a68ed75000000ff08080500cacfa16d"
_BRR_14_3 = "0107090a0b120f19202729"
_BRR_14_7 = "1002"
_BRR_14_11 = "0362625351"


def _JXE_br_prefix(region="BD") -> str:
    reg = str(region or "BD").upper()
    if reg == "IND":
        return "0514"
    if reg == "BD":
        return "0519"
    return "0515"


def JXE_create_team(key: bytes, iv: bytes, game_version="1.132.21", region="BD") -> bytes:
    """Create a BR Ranked squad room."""
    reg = str(region or "BD").upper()
    fields = {
        1: 1,
        2: {
            2: bytes.fromhex("01"), 3: 1, 4: 3, 5: "en",
            8: [{1: "IDC2", 3: reg}, {1: "IDC3", 3: reg}, {1: "IDC1", 3: reg}],
            9: 2,
            10: bytes.fromhex("01090a0b1219202729"),
            11: 1, 13: 1,
            14: {
                1: _BRR_14_1,
                2: 181,
                3: bytes.fromhex(_BRR_14_3),
                4: "vYY]", 6: 12,
                7: bytes.fromhex(_BRR_14_7),
                8: str(game_version or "1.132.21"), 9: 6, 10: 1,
                11: b"\x03" + _BRR_14_11.encode(),
            },
            19: 329, 21: bytes.fromhex("374f521955"),
            24: [{1: 3, 2: 394}, {1: 4, 2: 391}, {1: 5, 2: 192},
                 {1: 29, 2: 204}, {1: 22, 2: 120}, {1: 14, 2: 175}, {1: 21}],
        }
    }
    return create_packet(create_proto(fields).hex(), _JXE_br_prefix(reg), key, iv)


def JXE_join_match(account_id: int, group_id: str, key: bytes, iv: bytes, region="BD", game_version="1.132.21") -> bytes:
    """BR Ranked - join match room packet."""
    reg = str(region or "BD").upper()
    fields = {
        1: 4,
        2: {
            1: int(account_id), 3: int(account_id),
            4: bytes.fromhex("0107090a0b120f19202729"), 8: 1,
            9: {
                1: _BRR_14_1,
                2: 235, 3: {14: 80, 11: 86}, 4: "{Y\\R", 6: 13, 7: {2: 4},
                8: str(game_version), 9: 2, 10: 1, 11: "0362625351"
            },
            10: str(group_id), 11: {1: "IDC3", 2: 107, 3: reg},
            13: "en", 16: "374f5219", 20: {1: 21}, 23: "a_6534489873065906362",
            24: "https://dl-sg-production.freefiremobile.com/", 27: {1: 2, 2: 4}
        }
    }
    return create_packet(create_proto(fields).hex(), _JXE_br_prefix(reg), key, iv)


def JXE_start_match(account_id: int, key: bytes, iv: bytes, region="BD") -> bytes:
    """BR Ranked - leader starts matchmaking."""
    reg = str(region or "BD").upper()
    fields = {1: 9, 2: {1: int(account_id), 7: {1: "IDC3", 2: 410, 3: reg}}}
    return create_packet(create_proto(fields).hex(), _JXE_br_prefix(reg), key, iv)


def JXE_get_team(account_id: int, key: bytes, iv: bytes) -> bytes:
    """BR Ranked - refresh squad state."""
    return create_packet(create_proto({1: 72, 2: {1: int(account_id)}}).hex(), "0515", key, iv)


def invite_player_in_team(target_uid: int, key: bytes, iv: bytes, region="BD") -> bytes:
    reg = str(region or "BD").upper()
    fields = {1: 2, 2: {1: int(target_uid), 3: {1: "IDC1", 2: 500, 3: reg}}}
    return create_packet(create_proto(fields).hex(), _JXE_br_prefix(reg), key, iv)


def accept_team_invite(target_uid: int, group_id: str, key: bytes, iv: bytes, region="BD") -> bytes:
    reg = str(region or "BD").upper()
    fields = {1: 3, 2: {1: int(target_uid), 2: str(group_id), 3: {1: "IDC1", 2: 500, 3: reg}}}
    return create_packet(create_proto(fields).hex(), _JXE_br_prefix(reg), key, iv)


def ready_for_game(uid: int, key: bytes, iv: bytes, region="BD") -> bytes:
    reg = str(region or "BD").upper()
    fields = {1: 5, 2: {1: int(uid), 2: 1, 3: {1: "IDC1", 2: 500, 3: reg}}}
    return create_packet(create_proto(fields).hex(), _JXE_br_prefix(reg), key, iv)


def team_fresh(account_id: int, key: bytes, iv: bytes) -> bytes:
    fields = {1: 17, 2: {1: int(account_id)}}
    return create_packet(create_proto(fields).hex(), "0515", key, iv)


def start_match_team(account_id: int, key: bytes, iv: bytes, region="BD") -> bytes:
    return JXE_start_match(account_id, key, iv, region)


# ==================== BATTLE ROYALE START PACKET ====================
BR_HEX = (
    "080112ac0d0a0101100f3a0a0a04494443311a0242443a0a0a04494443321a0242443a0a0a04494443331a024244"
    "40064a0901090a0b1219202729580162bd0c0a800130384642413333423433323244433232303230333230303132"
    "32323130303031303038453030303330303841303032344235383634394234313330324437423434363736323531"
    "34303030313034303765306130643834383065373438633366366161303439643430303030303066663038306130"
    "353031636163666131366410c6011ab9037e585c541303054d51000b5c545102560057050309525a085207085303"
    "0057550101545600000b051204014f7d5c4045491a051d04191009034c01567c77025a6842627e7a63494477675b"
    "79770e7708647b007c7c081302447b5d635174567c4f7f677f76565074744c5a7b515c5a5b515063450812535f5d"
    "4c1e63791d754541044c646a6640014346504b594564134b7849470b6c7e7d5b466a1e46090d1104024908595078"
    "5761007e7e45067e410f5e0066567e427f520502734b000c130a494502601c5362621e6a0b71426f5a405343795a"
    "49197b1a5a4840790c13034c197349517642174051597f5c6f4342435e5a030008644a05435c790e1b084c606973"
    "791e40646217505d687b484c7f707a185269057943400005081302004d0700640a007370405d714943584261057a"
    "6655016c70797c6a7f7c0c16034f701a015563610475431b015e0558670553401a5a037413771b66000f16054956"
    "4a7f50477b697304606c0541696876046346561e464a047f74750c1300054d447705135059437e5579435e65674a"
    "434500074a7b0240597c4f700d12054e5a4746597b5e5f5b704250405c1e64745041537b61451a08616a44052204"
    "7b5f5d5d300c3a1a1101404b4202020201041511647b7163746e7c5b57725d5550534207312e3133322e39480650"
    "015ab1050362625351"
)


async def start_game_battle_royale(region: str, client_version: str, writer: asyncio.StreamWriter, key: bytes, iv: bytes):
    packet = bytes.fromhex(BR_HEX)
    try:
        proto = JXEFF_pb2.StartMatch()
        proto.ParseFromString(packet)
        if hasattr(proto, "main") and hasattr(proto.main, "region_list") and len(proto.main.region_list) > 0:
            proto.main.region_list[0].region = region
            if len(proto.main.region_list) > 1:
                proto.main.region_list[1].region = region
        if hasattr(proto, "main") and hasattr(proto.main, "client_version"):
            proto.main.client_version.remote_version = client_version
        packet = proto.SerializeToString()
    except Exception:
        pass

    enc = (await aes_encrypt(packet, key, iv)).hex()
    plen = len(enc) // 2
    hl = hex(plen)[2:]
    hl = hl if len(hl) > 1 else "0" + hl
    reg = str(region or "BD").upper()
    pfx = "0319" if reg == "BD" else ("0314" if reg == "IND" else "0315")
    final = bytes.fromhex(pfx + "0" * (8 - len(hl)) + hl + enc)
    writer.write(final)
    await writer.drain()
    bot_state.log(f"[SEARCH] BR Search Sent ({plen}B | Region: {reg})", "info")


# ==================== CLAN / GUILD JOIN ====================
def _create_clan_payload(clan_id: str) -> Optional[bytes]:
    try:
        raw = encode_varint(0x08) + encode_varint(int(clan_id))
        return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(raw, AES.block_size))
    except Exception:
        return None


async def join_clan(jwt_token: str, clan_id: str, region: str = "BD", server_url: Optional[str] = None) -> Tuple[bool, str]:
    try:
        payload = _create_clan_payload(clan_id)
        if not payload:
            return False, "Payload construction failed"
        base_url = _normalize_server_url(server_url, region)
        url = f"{base_url}/RequestJoinClan"
        hdrs = {
            "Expect": "100-continue",
            "Authorization": f"Bearer {jwt_token}",
            "X-Unity-Version": "2018.4.12f1",
            "X-GA": "v1 1",
            "ReleaseVersion": "OB55",
            "Content-Type": "application/octet-stream",
            "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 11; SM-A305F)",
            "Host": base_url.replace("https://", "").replace("http://", "").split("/")[0],
            "Connection": "Keep-Alive",
        }
        conn = aiohttp.TCPConnector(family=socket.AF_INET)
        async with aiohttp.ClientSession(connector=conn, timeout=aiohttp.ClientTimeout(total=12)) as session:
            async with session.post(url, headers=hdrs, data=payload) as resp:
                if resp.status == 200:
                    bot_state.log(f"[CLAN] Join Request Sent for Guild {clan_id} ({region})", "success")
                    return True, ""
                text = await resp.text()
                return False, text[:100]
    except Exception as e:
        return False, str(e)


# ==================== UDP MATCH RUNNER (BATTLE ROYALE) ====================
async def uleb_encode(n: int) -> bytes:
    res = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            res.append(b | 0x80)
        else:
            res.append(b)
            break
    return bytes(res)


async def zigzag_encode_signed(n: int) -> bytes:
    val = (n << 1) ^ (n >> 31)
    return await uleb_encode(val & 0xFFFFFFFF)


async def has_ssan_zig(n: int) -> bytes:
    return await uleb_encode(n)


async def tea_enc(v0: int, v1: int, k0: int, k1: int, k2: int, k3: int) -> Tuple[int, int]:
    delta = 0x9E3779B9
    s = 0
    MASK = 0xFFFFFFFF
    for _ in range(32):
        s = (s + delta) & MASK
        v0 = (v0 + ((((v1 << 4) & MASK) + k0) ^ ((v1 + s) & MASK) ^ (((v1 >> 5) & MASK) + k1))) & MASK
        v1 = (v1 + ((((v0 << 4) & MASK) + k2) ^ ((v0 + s) & MASK) ^ (((v0 >> 5) & MASK) + k3))) & MASK
    return v0, v1


async def tea_cbc_encrypt(padded: bytes, key_bytes: bytes) -> bytes:
    k = struct.unpack(">4I", key_bytes[:16])
    blocks = [padded[i:i + 8] for i in range(0, len(padded), 8)]
    out = bytearray()
    iv0 = iv1 = 0
    for blk in blocks:
        v0, v1 = struct.unpack(">2I", blk)
        v0 ^= iv0
        v1 ^= iv1
        ev0, ev1 = await tea_enc(v0, v1, *k)
        out += struct.pack(">2I", ev0, ev1)
        iv0, iv1 = ev0, ev1
    return bytes(out)


async def crc7_buff(crc: int, buf: bytes) -> int:
    for b in buf:
        crc ^= b
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0x8C
            else:
                crc >>= 1
    return crc & 0x7F


async def sv_frame(msg_key: int, layout: list, so: int, cmd: int, oid: Optional[int], flags: int,
                   content: bytes, key: bytes, encrypted: bool = True) -> bytes:
    hdr = bytearray([msg_key, 0, cmd & 0xFF, (cmd >> 8) & 0xFF])
    if oid is not None:
        hdr.append(oid & 0xFF)
    hdr.append(flags & 0xFF)
    tot = len(content)
    hdr.extend([tot & 0xFF, (tot >> 8) & 0xFF])
    raw = bytes(hdr) + content
    pad_len = (8 - (len(raw) % 8)) % 8
    padded = raw + bytes([pad_len] * pad_len) if pad_len else raw
    body = await tea_cbc_encrypt(padded, key) if encrypted else padded
    pkt = bytearray([0x5A, 0, len(body) & 0xFF, (len(body) >> 8) & 0xFF]) + body
    pkt[1] = await crc7_buff(0, pkt[2:])
    return bytes(pkt)


async def build_hello_packet(text: str, key: bytes, match_code: Any) -> str:
    content = text.encode("utf-8")
    pkt = await sv_frame(0x5B, [1, 2], 0, 1, 0, 0, content, key, encrypted=True)
    return pkt.hex()


async def build_match_startup_packets(token: str, udp_key: str, match_code: Any, account_id: Any,
                                      block_val: Any, server_ip="", region="BD",
                                      client_version="1.132.21", access_token="") -> Tuple[str, str]:
    token = token.strip()
    key_bytes = bytes.fromhex(udp_key)
    code_digits = [int(ch) for ch in str(match_code).strip() if ch.isdigit()] or [3, 0, 1, 4, 2]
    thunder_jwt = token[:660] if len(token) > 660 else token
    sharma_jwt = token[660:] if len(token) > 660 else ""
    eth = thunder_jwt.encode() if isinstance(thunder_jwt, str) else thunder_jwt
    esh = sharma_jwt.encode() if isinstance(sharma_jwt, str) else sharma_jwt
    garena420 = await has_ssan_zig(len(eth)) + eth

    reg = str(region or "BD").upper()
    csoversea_block = bytes.fromhex(
        "ca0163736f7665727365612e7374726f6e67686f6c642e66726565666972656d6f62696c652e636f6d"
        "3b302e302e302e303b33342e3132362e37362e34353b33342e38372e3137372e31343b33342e38372e"
        "3137302e3233303b33352e3138352e3138332e35370000000000000100000000000000000000000001"
        "0000ae0600000100000000030200e4fbd3e4b0bea5df110200"
    )
    mid = bytes.fromhex("0000000001000102030101") + await has_ssan_zig(len(reg)) + reg.encode()
    mid += bytes.fromhex("0001030001000004")
    mid += await has_ssan_zig(len(client_version)) + client_version.encode()
    mid += await has_ssan_zig(len("2019121229")) + b"2019121229"
    mid += csoversea_block
    clean_ip = server_ip.split(":")[0] if server_ip else "0.0.0.0"
    mid += await has_ssan_zig(len(clean_ip)) + clean_ip.encode()
    if access_token:
        ca = access_token.strip()
        mid += await has_ssan_zig(len(ca)) + ca.encode()
    mid += await has_ssan_zig(len(esh)) + esh

    acc_int = int(account_id) if str(account_id).isdigit() else 0
    blk_int = int(block_val) if str(block_val).isdigit() else 0
    tg = (
        await uleb_encode(acc_int) + await uleb_encode(blk_int) +
        await uleb_encode(1) + await uleb_encode(BR_MODE_ID) +
        await uleb_encode(blk_int) + await uleb_encode(BR_MAP_ID) + mid
    )

    process = await sv_frame(0x5E, code_digits, 2, 447, 0, 1, garena420, key_bytes)
    loading = await sv_frame(0x5A, code_digits, 2, 448, 1, 1, tg, key_bytes)
    return process.hex(), loading.hex()


async def play_game(server_ip_port: str, thunder: str, sharma: str, udp_key: str, match_code: Any,
                    account_id: Any, player_region: str, client_version: str,
                    key: bytes, iv: bytes, match_index: int, on_match_complete=None):
    """
    Asynchronous UDP match session for Free Fire Battle Royale.
    Delivers handshake, anti-AFK fire, ping, detects match finish, and increments glory.
    """
    t0 = time.time()
    sock = None
    uid_str = str(account_id)
    completed = False
    stop_event = asyncio.Event()

    try:
        if ":" not in server_ip_port:
            bot_state.log(f"[MATCH #{match_index}] Invalid server: {server_ip_port}", "error")
            return
        ip, port_s = server_ip_port.split(":", 1)
        port = int(port_s)
        rip = await resolve_host_cloudflare(ip)
        loop = asyncio.get_event_loop()

        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.bind(("0.0.0.0", 0))
        except Exception:
            pass
        optimize_udp_socket(sock)
        sock.setblocking(False)

        udp_key_bytes = bytes.fromhex(udp_key)
        hello_hex = await build_hello_packet(f"{account_id}_2585", udp_key_bytes, match_code)
        await loop.sock_sendto(sock, bytes.fromhex(hello_hex), (rip, port))

        bot_state.log(f"[MATCH #{match_index}] UDP Handshake -> {server_ip_port} (DNS: {rip})", "info")

        # Deliver thunder (CMD 447) and sharma (CMD 448)
        await asyncio.sleep(0.3)
        await loop.sock_sendto(sock, bytes.fromhex(thunder), (rip, port))
        await asyncio.sleep(0.2)
        await loop.sock_sendto(sock, bytes.fromhex(sharma), (rip, port))
        bot_state.log(f"[MATCH #{match_index}] Startup Packets Delivered", "success")

        # UDP KeepAlive Ping loop
        async def keepalive_loop():
            while not stop_event.is_set():
                try:
                    ping_pkt = await sv_frame(0x6D, [1, 2], 0, 1, 0, 0, b"\x01", udp_key_bytes)
                    await loop.sock_sendto(sock, ping_pkt, (rip, port))
                except Exception:
                    pass
                await asyncio.sleep(3.0)

        # Anti-AFK Fire action loop
        async def anti_afk_loop():
            while not stop_event.is_set():
                try:
                    await asyncio.sleep(random.uniform(2.0, 4.0))
                    fire_pkt = await sv_frame(0x68, [1, 2], 0, 104, 0, 0, b"\x01\x00", udp_key_bytes)
                    await loop.sock_sendto(sock, fire_pkt, (rip, port))
                except Exception:
                    pass

        ping_task = asyncio.create_task(keepalive_loop())
        afk_task = asyncio.create_task(anti_afk_loop())

        last_activity = time.time()
        while time.time() - t0 < MAX_MATCH_DURATION:
            if bot_state.is_paused(uid_str):
                break
            try:
                resp, _ = await asyncio.wait_for(loop.sock_recvfrom(sock, 65535), timeout=2.0)
                if resp:
                    last_activity = time.time()
                    if len(resp) > 8:
                        # Inspect frame CMD
                        cmd = resp[2] | (resp[3] << 8) if len(resp) >= 4 else 0
                        if cmd in [103, 107]:
                            bot_state.log(f"[MATCH #{match_index}] Server Match Finished! (CMD: {cmd})", "success")
                            completed = True
                            await add_glory(1)
                            break
            except asyncio.TimeoutError:
                if time.time() - last_activity > MATCH_IDLE_TIMEOUT:
                    bot_state.log(f"[MATCH #{match_index}] Natural Match Complete (Idle Timeout)", "success")
                    completed = True
                    await add_glory(1)
                    break
            except Exception:
                await asyncio.sleep(0.5)

        stop_event.set()
        ping_task.cancel()
        afk_task.cancel()

    except Exception as e:
        bot_state.log(f"[MATCH #{match_index}] Match error: {e}", "error")
    finally:
        stop_event.set()
        if sock:
            try:
                sock.close()
            except Exception:
                pass
        await _dec_match(uid_str)
        if completed:
            bot_state.increment_match(uid_str)
            if on_match_complete:
                try:
                    asyncio.create_task(on_match_complete())
                except Exception:
                    pass
        rem = await _get_match_count(uid_str)
        bot_state.update_status(uid_str, "IN_MATCH" if rem > 0 else "ONLINE", rem)


# ==================== AUTHENTICATION & LOGIN WORKFLOW (LEVEL-UP-OUT) ====================
_VER_CACHE: Optional[Tuple[str, str, str]] = None
_VER_CACHE_TIME: float = 0.0

async def _get_version_config_cached() -> Tuple[str, str, str]:
    global _VER_CACHE, _VER_CACHE_TIME
    if _VER_CACHE and (time.time() - _VER_CACHE_TIME) < 7200.0:
        return _VER_CACHE
    try:
        cli = _get_app_http_client()
        r = await cli.get(
            "https://version.ggwhitehawk.com/live/ver.php"
            "?version=1.132.21&lang=hi&device=android&channel=android"
            "&appstore=googleplay&region=BD&whitelist_version=1.3.0&whitelist_sp_version=1.0.0"
        )
        if r.status_code == 200:
                d = r.json()
                rel = d.get("latest_release_version") or "OB55"
                cv = d.get("remote_version") or "1.132.21"
                su = d.get("server_url") or "https://loginbp.ppmainecoonghj.com/"
                _VER_CACHE = (rel, cv, su)
                _VER_CACHE_TIME = time.time()
                return _VER_CACHE
    except Exception:
        pass
    return ("OB55", "1.132.21", "https://loginbp.ppmainecoonghj.com/")


def _extract_raw_key_iv(resp_bytes: bytes, offset: int = 0) -> Tuple[bytes, bytes]:
    try:
        buf = resp_bytes[offset:]
        pos = 0
        raw_fields = {}
        while pos < len(buf):
            tag, pos = decode_varint(buf, pos)
            if tag is None:
                break
            fn, wt = tag >> 3, tag & 7
            if wt == 0:
                _, pos = decode_varint(buf, pos)
            elif wt == 2:
                ln, pos = decode_varint(buf, pos)
                if ln is None or pos + ln > len(buf):
                    break
                raw_fields[fn] = buf[pos:pos + ln]
                pos += ln
            elif wt == 1:
                pos += 8
            elif wt == 5:
                pos += 4
            else:
                break
        for kf, vf in ((22, 23), (24, 25), (6, 7)):
            k = raw_fields.get(kf)
            v = raw_fields.get(vf)
            if isinstance(k, (bytes, bytearray)) and len(k) == 16 and isinstance(v, (bytes, bytearray)) and len(v) == 16:
                return bytes(k), bytes(v)
    except Exception:
        pass
    return AES_KEY, AES_IV


async def get_payload(access_token: str, open_id: str, platform: Any, version: str,
                      lang_code="en", region="BD", uid_hint: Optional[str] = None) -> Tuple[bytes, bytes]:
    dev = _get_device_for_uid(str(uid_hint or open_id))
    return build_login_and_data_payloads(
        access_token, open_id, platform, version, lang_code=lang_code, region=region,
        client_ip=dev.get("client_ip"), device_id=dev.get("unique_device_id")
    )


async def gl_major_login(payload: bytes, login_url: str, release_version: str) -> Optional[Any]:
    url = f"{login_url.rstrip('/')}/MajorLogin"
    hdrs = {
        "Host": "loginbp.ppmainecoonghj.com",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": "Bearer ",
        "Content-Type": "application/x-www-form-urlencoded",
        "ReleaseVersion": release_version,
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "X-Unity-Version": "2018.4.12f1",
    }
    _BAN_STATUS = {2, 3, 8, 9, 10, 14, 15}
    _BAN_WORDS = ("protection bypass", "ban", "suspend", "frozen", "freeze", "terminated", "block", "disabled", "restricted")
    try:
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE
        conn = aiohttp.TCPConnector(family=socket.AF_INET, ssl=ssl_ctx)
        async with aiohttp.ClientSession(connector=conn, timeout=aiohttp.ClientTimeout(total=12)) as s:
            async with s.post(url, headers=hdrs, data=payload) as r:
                if r.status != 200:
                    return None
                resp_bytes = await r.read()
                low_raw = resp_bytes.decode("latin1", errors="ignore").lower()
                if any(w in low_raw for w in ("protection bypass", "suspended", "account banned")):
                    return "BANNED"
                best = None
                best_score = -1
                best_off = 0
                for off in [0, 64, 48, 32, 80, 16, 128, 8, 96, 60, 56, 40, 24, 20]:
                    if off >= len(resp_bytes):
                        continue
                    cb = resp_bytes[off:]
                    cand = decode_protobuf_dict(cb)
                    if not cand:
                        continue
                    keys = set(cand.keys())
                    has_jwt = ("8" in keys) or (8 in keys)
                    has_url = ("10" in keys) or (10 in keys)
                    if not has_jwt:
                        st = cand.get("2", {}).get("data") if isinstance(cand.get("2"), dict) else cand.get("2")
                        msg = cand.get("5", {}).get("data") if isinstance(cand.get("5"), dict) else cand.get("5")
                        if st in _BAN_STATUS or (msg and any(w in str(msg).lower() for w in _BAN_WORDS)):
                            return "BANNED"
                    score = len(cand) + (100 if has_jwt else 0) + (50 if has_url else 0)
                    if score > best_score:
                        best = cand
                        best_score = score
                        best_off = off
                    if has_jwt and has_url:
                        break
                if best:
                    ak, iv = _extract_raw_key_iv(resp_bytes, best_off)
                    best["__AES_AK__"] = ak
                    best["__IV_I__"] = iv
                return best
    except Exception:
        return None


async def gl_get_login_data(payload: bytes, jwt_token: str, server_url: str, release_version: str) -> Optional[dict]:
    _base = (server_url or "https://clientbp.ppmainecoonghj.com").rstrip("/")
    url = f"{_base}/GetLoginData"
    _host = _base.replace("https://", "").replace("http://", "").split("/")[0] or "clientbp.ppmainecoonghj.com"
    hdrs = {
        "Host": _host,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": f"Bearer {jwt_token}",
        "Content-Type": "application/x-www-form-urlencoded",
        "ReleaseVersion": release_version,
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "X-Unity-Version": "2018.4.12f1",
    }
    try:
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE
        conn = aiohttp.TCPConnector(family=socket.AF_INET, ssl=ssl_ctx)
        async with aiohttp.ClientSession(connector=conn, timeout=aiohttp.ClientTimeout(total=10)) as s:
            async with s.post(url, headers=hdrs, data=payload) as r:
                if r.status != 200:
                    return None
                content = await r.read()
                for off in [0, 64, 48, 32, 80, 16, 128, 8]:
                    if off >= len(content):
                        continue
                    cand = decode_protobuf_dict(content[off:])
                    if cand and len(cand) >= 3:
                        return cand
        return None
    except Exception:
        return None


async def process_account_uid_pass(uid: str, password: str, region_override: Optional[str] = None) -> Optional[Any]:
    cached = cache_get(str(uid))
    if cached:
        return cached

    region = (region_override or "BD").upper()

    # Fast-path: Check the persistent account store for freshly generated tokens.
    try:
        acc_list = _load_json_file(ACCOUNTS_FILE, [])
        if isinstance(acc_list, list):
            for acc in acc_list:
                if str(acc.get("uid")) == str(uid) and acc.get("jwt_token"):
                    ak = acc.get("aes_ak")
                    if isinstance(ak, str) and ak:
                        try:
                            ak = bytes.fromhex(ak)
                        except Exception:
                            ak = AES_KEY
                    elif not isinstance(ak, (bytes, bytearray)):
                        ak = AES_KEY
                    iv = acc.get("iv_i")
                    if isinstance(iv, str) and iv:
                        try:
                            iv = bytes.fromhex(iv)
                        except Exception:
                            iv = AES_IV
                    elif not isinstance(iv, (bytes, bytearray)):
                        iv = AES_IV
                    account_data = {
                        "uid": str(uid),
                        "password": password or str(acc.get("password")),
                        "account_id": str(acc.get("account_id") or uid),
                        "nickname": acc.get("name") or f"MTX_{str(uid)[-4:]}",
                        "region": (region_override or acc.get("region") or region).upper(),
                        "level": int(acc.get("level", 2) or 2),
                        "exp": int(acc.get("exp", 48) or 48),
                        "likes": int(acc.get("likes", 0) or 0),
                        "token": acc["jwt_token"],
                        "server_url": acc.get("server_url") or "https://clientbp.ppmainecoonghj.com",
                        "functional_addrs": acc.get("functional_addrs") or "202.81.106.94:39699",
                        "informational_addrs": acc.get("informational_addrs") or "202.81.106.13:39801",
                        "access_token": acc.get("access_token", ""),
                        "aes_ak": ak,
                        "iv_i": iv,
                        "server_time": int(acc.get("server_time") or time.time()),
                    }
                    cache_set(str(uid), account_data)
                    return account_data
    except Exception:
        pass

    release_v, app_version, login_url = await _get_version_config_cached()
    _BAN_CODES = {1013, 1014, 1015, 10013, 10014, 10015, 4026531857}
    _BAN_WORDS = ("ban", "suspend", "frozen", "freeze", "terminated", "blocked", "disabled", "restricted")

    try:
        # 1. Grant Token (LEVEL-UP-OUT path with ban check)
        access_token = open_id = None
        platform = 4
        cli = _get_app_http_client()
        if True:
            hdrs_grant = {
                "Host": "100067.connect.garena.com",
                "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 12; SM-G998B Build/SP1A.210812.016)",
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "close",
            }
            grant_data = {
                "uid": str(uid),
                "password": password,
                "response_type": "token",
                "client_type": "2",
                "client_secret": HEX_KEY,
                "client_id": "100067",
            }
            for attempt in range(4):
                resp = await cli.post("https://100067.connect.garena.com/oauth/guest/token/grant", headers=hdrs_grant, data=grant_data)
                if resp.status_code == 403:
                    return "BANNED"
                if resp.status_code == 200:
                    rj = resp.json()
                    open_id = rj.get("open_id")
                    access_token = rj.get("access_token")
                    platform = rj.get("platform", 4)
                    if open_id and access_token:
                        break
                    ec = rj.get("error_code") or rj.get("code") or rj.get("errno")
                    em = str(rj.get("error_message") or rj.get("msg") or "").lower()
                    if (ec in _BAN_CODES) or any(w in em for w in _BAN_WORDS):
                        return "BANNED"
                if resp.status_code == 429:
                    await asyncio.sleep(1.5 * (attempt + 1))
                    continue
                await asyncio.sleep(0.4)

            if not (open_id and access_token):
                return None

            # 2. Persistent Device + MajorLogin & GetLoginData Payloads
            dev = _get_device_for_uid(str(uid))
            major_payload, login_payload = build_login_and_data_payloads(
                access_token, open_id, platform, app_version, region=region,
                client_ip=dev.get("client_ip"), device_id=dev.get("unique_device_id")
            )
            res_json = await gl_major_login(major_payload, login_url, release_v)
            if res_json == "BANNED":
                return "BANNED"
            if not res_json:
                return None

            def _gd(rj, k):
                v = rj.get(str(k))
                if isinstance(v, dict) and "data" in v:
                    return v["data"]
                if k in rj and not isinstance(rj[k], dict):
                    return rj[k]
                return None

            jwt_token = _gd(res_json, 8)
            region_res = _gd(res_json, 2) or region
            server_url_raw = _normalize_server_url(_gd(res_json, 10), region_res)
            account_id = _gd(res_json, 1)
            server_time = _gd(res_json, 21)
            aes_ak = res_json.get("__AES_AK__") or AES_KEY
            iv_i = res_json.get("__IV_I__") or AES_IV

            if not jwt_token:
                return None

            # 3. GetLoginData (real functional_addrs, informational_addrs, level, exp, nickname)
            ld_res = await gl_get_login_data(login_payload, jwt_token, server_url_raw, release_v)
            def _gf(k, d=None):
                if not ld_res:
                    return d
                v = ld_res.get(str(k))
                if isinstance(v, dict) and "data" in v:
                    return v["data"]
                return v if v is not None else d

            nickname = _gf(4) or f"MTX_{str(uid)[-4:]}"
            level = int(_gf(6, 1) or 1)
            exp = int(_gf(7, 0) or 0)
            likes = int(_gf(8, 0) or 0)
            func_addrs = _gf(14) or "202.81.106.94:39699"
            info_addrs = _gf(32) or "202.81.106.13:39801"

            account_data = {
                "uid": str(uid),
                "password": password,
                "account_id": str(account_id or uid),
                "nickname": nickname,
                "region": str(region_res or region).upper(),
                "level": level,
                "exp": exp,
                "likes": likes,
                "token": jwt_token,
                "server_url": server_url_raw,
                "functional_addrs": func_addrs,
                "informational_addrs": info_addrs,
                "access_token": access_token,
                "aes_ak": aes_ak,
                "iv_i": iv_i,
                "server_time": int(server_time) if (server_time and str(server_time).isdigit()) else int(time.time()),
            }

            cache_set(str(uid), account_data)
            return account_data

    except Exception as e:
        bot_state.log(f"Login error for {uid}: {e}", "error")
        return None


async def refresh_account_profile(account_data_or_uid: Any):
    try:
        uid = account_data_or_uid.get("uid") if isinstance(account_data_or_uid, dict) else str(account_data_or_uid)
        bot_state.log(f"Refreshing account profile: {uid}", "info")
    except Exception:
        pass


# ==================== ACCOUNT WORKER & SQUAD COORDINATION ====================
async def run_account_worker(account_data: dict, auth_uid: str, region_override: Optional[str] = None,
                             clan_override: Optional[str] = None, group_id: str = "default"):
    uid_str = str(account_data["uid"])
    account_id = str(account_data.get("account_id") or uid_str)
    region = (region_override or account_data.get("region") or "BD").upper()

    bot_state.register_account(
        uid=uid_str,
        nickname=account_data.get("nickname", f"MTX_{uid_str[-4:]}"),
        region=region,
        level=account_data.get("level", 1),
        exp=account_data.get("exp", 0),
        likes=account_data.get("likes", 0),
        token=account_data.get("token"),
        auth_uid=auth_uid,
    )

    # Auto Join Clan / Guild if specified
    clan_id = clan_override or os.environ.get("AUTO_JOIN_CLAN_ID", "")
    if clan_id and account_data.get("token"):
        asyncio.create_task(join_clan(account_data["token"], clan_id))

    # Initialize Team Group State
    if group_id not in _team_states:
        _team_states[group_id] = {
            "lock": asyncio.Lock(),
            "members_lock": asyncio.Lock(),
            "peers": {},
            "members": set(),
            "leader_uid": None,
            "group_id": group_id,
            "team_code": None,
            "status": "LOBBY",
        }

    team_state = _team_states[group_id]
    key = account_data.get("aes_ak", AES_KEY)
    iv = account_data.get("iv_i", AES_IV)

    play_matches = []

    # Team coordinator for Squad Leader
    async def _team_coordinator(writer: asyncio.StreamWriter):
        try:
            deadline = time.time() + TEAM_PEER_WAIT_TIMEOUT
            while time.time() < deadline:
                async with team_state["lock"]:
                    n = len(team_state["peers"])
                if n >= TEAM_BOTS or bot_state.is_paused(uid_str):
                    break
                await asyncio.sleep(0.05)

            async with team_state["lock"]:
                is_leader = (team_state["leader_uid"] == uid_str)
                peers_copy = dict(team_state["peers"])

            if not is_leader:
                return

            bot_state.log(f"[TEAM {group_id}] {uid_str} is Squad Leader! Creating BR squad...", "success")
            await asyncio.sleep(TEAM_READY_DELAY)

            # Send JXE BR Ranked Create Team Packet
            pkt = JXE_create_team(key, iv, region=region)
            if not writer.is_closing():
                writer.write(pkt)
                await writer.drain()

            await asyncio.sleep(TEAM_CREATE_WAIT)

            # Invite other 3 bots in group
            invite_targets = [int(p["account_id"]) for u, p in peers_copy.items() if u != uid_str and str(p.get("account_id")).isdigit()]
            for tuid in invite_targets:
                try:
                    inv = invite_player_in_team(tuid, key, iv, region=region)
                    if not writer.is_closing():
                        writer.write(inv)
                        await writer.drain()
                    bot_state.log(f"[TEAM {group_id}] Invited bot UID {tuid}", "info")
                except Exception:
                    pass
                await asyncio.sleep(0.02)

            # Loop sending ready and match start without spamming active search
            last_start_at = 0.0
            while not bot_state.is_paused(uid_str):
                if (time.time() - last_start_at) >= 12.0:
                    try:
                        rdy = ready_for_game(int(account_id), key, iv, region=region)
                        if not writer.is_closing():
                            writer.write(rdy)
                            await writer.drain()
                        await asyncio.sleep(0.15)
                        # Start BR Match
                        sm = JXE_start_match(int(account_id), key, iv, region=region)
                        if not writer.is_closing():
                            writer.write(sm)
                            await writer.drain()
                            last_start_at = time.time()
                            bot_state.log(f"[TEAM {group_id}] BR Match Search Started by Leader {uid_str}", "info")
                    except Exception:
                        pass
                await asyncio.sleep(0.5)

        except asyncio.CancelledError:
            pass
        except Exception as e:
            bot_state.log(f"Coordinator error: {e}", "error")

    # Gateway TCP Loop & Match Listener
    ka_task = None
    coord_task = None
    writer = None
    try:
        addrs = str(account_data.get("functional_addrs") or "202.81.106.94:39699").strip()
        if ":" in addrs:
            server_host, sport_s = addrs.split(":", 1)
            server_port = int(sport_s)
        else:
            server_host = addrs
            server_port = 39699

        rip = await resolve_host_cloudflare(server_host)
        reader, writer = await asyncio.wait_for(asyncio.open_connection(rip, server_port, family=socket.AF_INET), timeout=8.0)
        bot_state.register_writer(uid_str, writer)
        optimize_tcp_socket(writer.get_extra_info("socket"))

        # Send TCP Online startup token packet (identical to JXEFASTGG reference logic)
        tcp_online = await build_tcp_startup_packet(
            account_id=account_id,
            token=account_data.get("token") or "",
            server_time=account_data.get("server_time") or int(time.time()),
            key=key,
            iv=iv,
            region=region,
            typ="OnLine"
        )
        writer.write(bytes.fromhex(tcp_online))
        await writer.drain()

        # Send initial keepalive
        ka = await send_keep_alive(region)
        if ka:
            writer.write(ka)
            await writer.drain()

        bot_state.log(f"[GATEWAY] Connected: {uid_str} (IP: {rip}:{server_port})", "success")
        bot_state.update_status(uid_str, "ONLINE")

        async def _keepalive_loop():
            while not bot_state.is_paused(uid_str):
                await asyncio.sleep(3.0)
                try:
                    if writer and not writer.is_closing():
                        ka_pkt = await send_keep_alive(region)
                        if ka_pkt:
                            writer.write(ka_pkt)
                            await writer.drain()
                except Exception:
                    break

        ka_task = asyncio.create_task(_keepalive_loop())

        async with team_state["lock"]:
            team_state["peers"][uid_str] = {"writer": writer, "account_id": account_id}
            if team_state["leader_uid"] is None or uid_str < str(team_state["leader_uid"]):
                team_state["leader_uid"] = uid_str

        # Launch Squad Coordinator if leader
        coord_task = asyncio.create_task(_team_coordinator(writer))

        # Main read loop (with Free Fire TCP frame reassembly)
        recv_buf = bytearray()
        async def _read_next_frame():
            while True:
                if len(recv_buf) >= 5:
                    if recv_buf[1] == 0:
                        flen = int.from_bytes(recv_buf[2:5], "big")
                        total_len = 5 + flen
                        if 0 < flen <= 65536:
                            while len(recv_buf) < total_len:
                                more = await asyncio.wait_for(reader.read(8192), timeout=2.0)
                                if not more:
                                    return b""
                                recv_buf.extend(more)
                            frame = bytes(recv_buf[:total_len])
                            del recv_buf[:total_len]
                            return frame
                    frame = bytes(recv_buf)
                    recv_buf.clear()
                    return frame
                if recv_buf:
                    try:
                        more = await asyncio.wait_for(reader.read(8192), timeout=0.15)
                        if not more:
                            return b""
                        recv_buf.extend(more)
                        continue
                    except asyncio.TimeoutError:
                        frame = bytes(recv_buf)
                        recv_buf.clear()
                        return frame
                chunk = await asyncio.wait_for(reader.read(8192), timeout=1.0)
                if not chunk:
                    return b""
                recv_buf.extend(chunk)

        while not bot_state.is_paused(uid_str):
            try:
                data = await _read_next_frame()
            except asyncio.TimeoutError:
                continue
            if not data:
                break

            hex_data = data.hex()

            # Handle Team Invite (CMD 0500)
            if hex_data.startswith("05") and len(data) > 10:
                try:
                    # Accept invite if received from leader
                    if team_state["leader_uid"] != uid_str:
                        acc = accept_team_invite(int(team_state["leader_uid"] or 0), group_id, key, iv, region=region)
                        if not writer.is_closing():
                            writer.write(acc)
                            await writer.drain()
                        rdy = ready_for_game(int(account_id), key, iv, region=region)
                        if not writer.is_closing():
                            writer.write(rdy)
                            await writer.drain()
                        bot_state.log(f"[TEAM {group_id}] {uid_str} Accepted Squad Invite", "success")
                except Exception:
                    pass
                continue

            # Handle Match Found (CMD 0300)
            if hex_data.startswith("0300") and len(data) >= 150:
                bot_state.log(f"[MATCH FOUND] Gateway dispatched match to {uid_str}!", "success")
                try:
                    body = data[5:]
                    dec = decode_protobuf_dict(body)
                    r5 = dec.get("5", {}).get("data", {}) if isinstance(dec.get("5"), dict) else {}
                    server_ip_port = r5.get("2", {}).get("data")
                    udp_key = r5.get("3", {}).get("data")
                    token = r5.get("4", {}).get("data")
                    match_code = dec.get("42", {}).get("data") or r5.get("42", {}).get("data") or "30142"
                    block_val = r5.get("1", {}).get("data") or 0

                    if server_ip_port and udp_key and token:
                        thunder, sharma = await build_match_startup_packets(
                            token=token,
                            udp_key=udp_key,
                            match_code=match_code,
                            account_id=account_id,
                            block_val=block_val,
                            server_ip=server_ip_port,
                            region=region,
                            client_version="1.132.21",
                        )

                        match_index = await _inc_match(uid_str)
                        bot_state.increment_match_started()
                        bot_state.update_status(uid_str, "IN_MATCH", await _get_match_count(uid_str))

                        new_match = asyncio.create_task(play_game(
                            server_ip_port=server_ip_port,
                            thunder=thunder,
                            sharma=sharma,
                            udp_key=udp_key,
                            match_code=match_code,
                            account_id=account_id,
                            player_region=region,
                            client_version="1.132.21",
                            key=key,
                            iv=iv,
                            match_index=match_index,
                            on_match_complete=lambda: refresh_account_profile(account_data),
                        ))
                        play_matches.append(new_match)
                except Exception as me:
                    bot_state.log(f"Match parsing error: {me}", "error")

        if coord_task and not coord_task.done():
            coord_task.cancel()
        if ka_task and not ka_task.done():
            ka_task.cancel()
        if writer and not writer.is_closing():
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass

    except Exception as e:
        bot_state.log(f"Worker session error for {uid_str}: {e}", "error")
    finally:
        bot_state.update_status(uid_str, "OFFLINE")
        async with team_state["lock"]:
            team_state["peers"].pop(uid_str, None)


async def account_loop_guest(uid: str, password: str, region_override: Optional[str] = None,
                             clan_override: Optional[str] = None, group_id: str = "default"):
    uid_str = str(uid)
    bot_state.account_workers[uid_str] = asyncio.current_task()
    while True:
        try:
            bot_state.update_status(uid_str, "CONNECTING")
            ad = await process_account_uid_pass(uid_str, password, region_override)
            if ad == "BANNED":
                bot_state.update_status(uid_str, "ERROR")
                bot_state.log(f"[BANNED] Account {uid_str} banned — stopping worker", "error")
                break
            if not ad:
                bot_state.log(f"Login failed for {uid_str}. Retrying in 2s...", "warning")
                await asyncio.sleep(2)
                continue

            bot_state.log(f"[AUTHENTICATED] {uid_str} ({ad.get('nickname')}) | Group: {group_id}", "success")
            await run_account_worker(ad, uid_str, region_override, clan_override, group_id=group_id)
            await asyncio.sleep(0.15)

        except asyncio.CancelledError:
            bot_state.update_status(uid_str, "OFFLINE")
            break
        except Exception as e:
            bot_state.log(f"Loop error for {uid_str}: {e}", "error")
            await asyncio.sleep(1.5)


# ==================== FOUR-ACCOUNT SQUAD CREATION ====================
def _persist_launch_history(username: str, launch: dict) -> None:
    """Keep launch history independently of the customer account JSON record."""
    try:
        record = dict(launch or {})
        record.setdefault("username", str(username))
        launch_id = str(record.get("launch_id") or "")
        record_key = launch_id or ("legacy-" + hashlib.sha256((str(username) + "|" + json.dumps(record, sort_keys=True, default=str)).encode("utf-8")).hexdigest()[:32])
        now = time.time()
        payload = json.dumps(record, ensure_ascii=False, default=_json_storage_default)
        with _db_connect() as conn:
            conn.execute("INSERT INTO launch_history(record_key,username,launch_at,updated_at,record_json) VALUES(?,?,?,?,?) ON CONFLICT(record_key) DO UPDATE SET username=excluded.username,launch_at=excluded.launch_at,updated_at=excluded.updated_at,record_json=excluded.record_json", (record_key, str(username)[:80], float(record.get("at") or now), now, payload))
    except Exception:
        pass


def _create_launch_and_debit_credit(username: str, launch: dict) -> Tuple[bool, dict]:
    """Atomically debit one credit and persist the matching launch history record."""
    username = str(username or "").strip().lower()
    launch_record = dict(launch or {})
    launch_id = str(launch_record.get("launch_id") or "").strip()
    if not username or not launch_id:
        return False, {"error": "Invalid launch identity"}
    users_copy = None
    balance = 0
    try:
        with _db_connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            users_row = conn.execute("SELECT value_json FROM kv_store WHERE key=?", (_storage_key(USERS_FILE),)).fetchone()
            if not users_row:
                conn.rollback()
                return False, {"error": "Customer account not found"}
            users_copy = json.loads(users_row["value_json"])
            user = users_copy.get(username) if isinstance(users_copy, dict) else None
            if not isinstance(user, dict) or user.get("is_admin"):
                conn.rollback()
                return False, {"error": "Customer account not found"}
            balance_before = int(user.get("credits", 0) or 0)
            if balance_before < 1:
                conn.rollback()
                return False, {"error": f"Insufficient credits (Need 1, Have {balance_before})"}
            if conn.execute("SELECT 1 FROM launch_history WHERE record_key=?", (launch_id,)).fetchone():
                conn.rollback()
                return False, {"error": "Duplicate launch request rejected"}
            balance = balance_before - 1
            launch_record.update({
                "username": username, "credit_cost": 1,
                "credits_before": balance_before, "credits_after": balance,
                "status": "started", "account_count": 0, "bots_created": 0,
                "account_ids": [], "requested_count": 4, "refund_status": "pending",
            })
            user["credits"] = balance
            user.setdefault("guilds", []).append(launch_record)
            _write_json_row(conn, USERS_FILE, users_copy)
            conn.execute(
                "INSERT INTO launch_history(record_key,username,launch_at,updated_at,record_json) VALUES(?,?,?,?,?)",
                (launch_id, username[:80], float(launch_record.get("at") or time.time()), time.time(), _json_payload(launch_record)),
            )
        _refresh_json_mirror(USERS_FILE, users_copy)
        return True, {"credits_left": balance, "launch": launch_record}
    except Exception as exc:
        bot_state.log(f"[ERROR] Could not atomically create launch/debit credit: {exc}", "error")
        return False, {"error": "Could not safely start launch. No credit was deducted."}


def _update_launch_history(owner_username: Optional[str], launch_id: Optional[str], status: str, **fields) -> bool:
    """Atomically update the customer's launch record and its independent history row."""
    if not owner_username or not launch_id:
        return
    updated_launch = None
    users_copy = None
    try:
        with _db_connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            users_row = conn.execute("SELECT value_json FROM kv_store WHERE key=?", (_storage_key(USERS_FILE),)).fetchone()
            users_copy = json.loads(users_row["value_json"]) if users_row else {}
            user = users_copy.get(str(owner_username)) if isinstance(users_copy, dict) else None
            if isinstance(user, dict):
                for launch in reversed(user.get("guilds", []) or []):
                    if isinstance(launch, dict) and str(launch.get("launch_id") or "") == str(launch_id):
                        launch.update(fields)
                        launch["status"] = str(status)
                        launch["finished_at"] = time.time()
                        updated_launch = dict(launch)
                        break
            history_row = conn.execute("SELECT record_json FROM launch_history WHERE record_key=?", (str(launch_id),)).fetchone()
            if history_row:
                history_record = json.loads(history_row["record_json"] or "{}")
                if isinstance(history_record, dict):
                    if updated_launch is None:
                        updated_launch = history_record
                    updated_launch.update(fields)
                    updated_launch["status"] = str(status)
                    updated_launch["finished_at"] = time.time()
            if updated_launch is None:
                conn.rollback()
                return False
            if isinstance(user, dict):
                _write_json_row(conn, USERS_FILE, users_copy)
            payload = _json_payload(updated_launch)
            conn.execute(
                "INSERT INTO launch_history(record_key,username,launch_at,updated_at,record_json) VALUES(?,?,?,?,?) "
                "ON CONFLICT(record_key) DO UPDATE SET username=excluded.username,launch_at=excluded.launch_at,updated_at=excluded.updated_at,record_json=excluded.record_json",
                (str(launch_id), str(owner_username)[:80], float(updated_launch.get("at") or time.time()), time.time(), payload),
            )
        if isinstance(user, dict):
            _refresh_json_mirror(USERS_FILE, users_copy)
        _audit_event(
            "Guild launch " + str(status), actor=str(owner_username), category="launch",
            details={"launch_id": str(launch_id), "guild_id": updated_launch.get("guild_id"), **fields},
        )
        return True
    except Exception as exc:
        bot_state.log(f"[WARN] Could not persist launch result {launch_id}: {exc}", "warning")
        return False


def _verify_completed_launch(username: str, launch_id: str, group_id: str, expected_count: int = 4) -> bool:
    """Final independent read-back of customer history, launch history and saved team."""
    try:
        with _db_connect() as conn:
            users_row = conn.execute("SELECT value_json FROM kv_store WHERE key=?", (_storage_key(USERS_FILE),)).fetchone()
            history_row = conn.execute("SELECT username,record_json FROM launch_history WHERE record_key=?", (str(launch_id),)).fetchone()
            team_row = conn.execute("SELECT value_json FROM kv_store WHERE key=?", (_storage_key(os.path.join(TEAMS_DIR, f"group_{group_id}.json")),)).fetchone()
        if not users_row or not history_row or not team_row:
            return False
        users_data = json.loads(users_row["value_json"])
        history_data = json.loads(history_row["record_json"] or "{}")
        team_data = json.loads(team_row["value_json"])
        user_data = users_data.get(str(username).lower()) if isinstance(users_data, dict) else None
        user_launch = next((item for item in reversed((user_data or {}).get("guilds", []) or [])
                            if isinstance(item, dict) and str(item.get("launch_id") or "") == str(launch_id)), None)
        checks = [
            str(history_row["username"] or "").lower() == str(username).lower()
            and history_data.get("status") == "completed"
            and int(history_data.get("account_count") or 0) == expected_count
            and str(history_data.get("group_id") or "") == str(group_id),
            isinstance(user_launch, dict) and user_launch.get("status") == "completed"
            and int(user_launch.get("account_count") or 0) == expected_count
            and str(user_launch.get("group_id") or "") == str(group_id),
            isinstance(team_data, dict) and str(team_data.get("launch_id") or "") == str(launch_id)
            and str(team_data.get("owner_username") or "").lower() == str(username).lower()
            and team_data.get("ready") is True
            and len(team_data.get("accounts") or []) == expected_count,
        ]
        return all(checks)
    except Exception:
        return False


def _fail_launch_and_refund(owner_username: Optional[str], launch_id: Optional[str], failure_reason: str,
                             generated_accounts: Optional[list] = None, verification_checks: Optional[list] = None) -> dict:
    """Fail a launch and refund exactly once after independent server-side checks.

    The database transaction checks the customer's launch record, the independent
    launch_history row, and the absence of a completed four-account team record.
    Browser state never authorizes a credit movement.
    """
    username = str(owner_username or "").strip().lower()
    launch_key = str(launch_id or "").strip()
    if not username or not launch_key:
        return {"refunded": False, "reason": "missing_launch_identity"}
    checks = list(verification_checks or [])
    actual_accounts = list(generated_accounts or [])
    account_ids = [str(item.get("account_id") or item.get("uid") or "") for item in actual_accounts if isinstance(item, dict)]
    account_ids = [value for value in account_ids if value and value != "0"]
    users_copy = None
    updated_launch = None
    balance_after = None
    try:
        with _db_connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            users_row = conn.execute("SELECT value_json FROM kv_store WHERE key=?", (_storage_key(USERS_FILE),)).fetchone()
            history_row = conn.execute("SELECT username,record_json FROM launch_history WHERE record_key=?", (launch_key,)).fetchone()
            if not users_row or not history_row:
                conn.rollback()
                return {"refunded": False, "reason": "launch_records_missing"}
            users_copy = json.loads(users_row["value_json"])
            history_record = json.loads(history_row["record_json"] or "{}")
            if not isinstance(users_copy, dict) or not isinstance(history_record, dict):
                conn.rollback()
                return {"refunded": False, "reason": "launch_records_invalid"}
            user = users_copy.get(username)
            if not isinstance(user, dict) or str(history_row["username"] or "").lower() != username:
                conn.rollback()
                return {"refunded": False, "reason": "owner_verification_failed"}
            launch = next((item for item in reversed(user.get("guilds", []) or [])
                           if isinstance(item, dict) and str(item.get("launch_id") or "") == launch_key), None)
            if not isinstance(launch, dict) or str(history_record.get("launch_id") or "") != launch_key:
                conn.rollback()
                return {"refunded": False, "reason": "user_history_verification_failed"}
            # Use both independently persisted account lists when the worker
            # process disappeared before it could pass its in-memory results.
            for persisted_id in list(launch.get("account_ids") or []) + list(history_record.get("account_ids") or []):
                value = str(persisted_id or "").strip()
                if value and value != "0" and value not in account_ids:
                    account_ids.append(value)
            if bool(launch.get("refunded") or history_record.get("refunded")):
                conn.rollback()
                return {"refunded": False, "already_refunded": True, "reason": "already_refunded"}
            if conn.execute("SELECT 1 FROM launch_refunds WHERE launch_id=?", (launch_key,)).fetchone():
                conn.rollback()
                return {"refunded": False, "already_refunded": True, "reason": "refund_ledger_exists"}
            if str(history_record.get("username") or "").strip().lower() != username:
                conn.rollback()
                return {"refunded": False, "reason": "history_owner_mismatch"}
            allowed_statuses = {"started", "completed", "failed"}
            if str(launch.get("status") or "").lower() not in allowed_statuses or str(history_record.get("status") or "").lower() not in allowed_statuses:
                conn.rollback()
                return {"refunded": False, "reason": "launch_status_verification_failed"}
            if int(launch.get("credit_cost") or 0) != 1 or int(history_record.get("credit_cost") or 0) != 1:
                conn.rollback()
                return {"refunded": False, "reason": "credit_cost_verification_failed"}
            try:
                launch_before = int(launch.get("credits_before"))
                launch_after = int(launch.get("credits_after"))
                history_before = int(history_record.get("credits_before"))
                history_after = int(history_record.get("credits_after"))
            except (TypeError, ValueError):
                conn.rollback()
                return {"refunded": False, "reason": "credit_snapshot_missing"}
            if (launch_before - launch_after != 1 or history_before - history_after != 1
                    or launch_before != history_before or launch_after != history_after):
                conn.rollback()
                return {"refunded": False, "reason": "credit_debit_snapshot_mismatch"}
            group_id = str(launch.get("group_id") or history_record.get("group_id") or "").strip()
            saved_team = None
            saved_team_key = ""
            if group_id:
                saved_team_key = _storage_key(os.path.join(TEAMS_DIR, f"group_{group_id}.json"))
                team_row = conn.execute("SELECT value_json FROM kv_store WHERE key=?", (saved_team_key,)).fetchone()
                if team_row:
                    try:
                        saved_team = json.loads(team_row["value_json"])
                    except Exception:
                        saved_team = None
            # Recover a just-written team when the process stopped before its
            # group ID was copied into launch history.
            if not (isinstance(saved_team, dict)
                    and str(saved_team.get("launch_id") or "") == launch_key
                    and str(saved_team.get("owner_username") or "").lower() == username):
                saved_team = None
                saved_team_key = ""
                for candidate in conn.execute("SELECT key,value_json FROM kv_store WHERE key LIKE ?", ("teams/group_%.json",)).fetchall():
                    try:
                        candidate_data = json.loads(candidate["value_json"] or "{}")
                    except Exception:
                        continue
                    if (isinstance(candidate_data, dict)
                            and str(candidate_data.get("launch_id") or "") == launch_key
                            and str(candidate_data.get("owner_username") or "").lower() == username):
                        saved_team = candidate_data
                        saved_team_key = str(candidate["key"])
                        group_id = str(candidate_data.get("group_id") or group_id)
                        break
            complete_team_exists = bool(
                isinstance(saved_team, dict)
                and str(saved_team.get("launch_id") or "") == launch_key
                and saved_team.get("ready") is True
                and str(saved_team.get("owner_username") or "").lower() == username
                and len(saved_team.get("accounts") or []) == 4
                and len({str(a.get("uid") or "") for a in (saved_team.get("accounts") or []) if isinstance(a, dict)}) == 4
            )
            launch_committed_as_complete = (str(launch.get("status") or "").lower() == "completed"
                                             and str(history_record.get("status") or "").lower() == "completed")
            if complete_team_exists and launch_committed_as_complete:
                conn.rollback()
                return {"refunded": False, "reason": "verified_completed_team_exists"}
            # A ready-looking but uncommitted/orphaned group means the final launch
            # transaction never completed. Remove it atomically, then refund once.
            if saved_team_key:
                conn.execute("DELETE FROM kv_store WHERE key=?", (saved_team_key,))

            # Set failure provenance and account count in both records before refund.
            actual_count = len(set(account_ids))
            finished = time.time()
            failure_fields = {
                "status": "failed", "failure_reason": str(failure_reason or "Squad launch failed")[:500],
                "account_count": actual_count, "actual_account_count": actual_count,
                "bots_created": actual_count, "requested_count": 4, "expected_count": 4,
                "account_ids": account_ids, "verification_checks": checks,
                "refund_verification": ["customer launch record", "independent launch history", "no completed four-account team"],
                "finished_at": finished,
            }
            launch.update(failure_fields)
            history_record.update(failure_fields)
            credits_now = int(user.get("credits", 0) or 0)
            balance_after = credits_now + 1
            user["credits"] = balance_after
            launch.update({"refunded": True, "refund_status": "refunded", "refund_amount": 1, "refund_at": finished, "refund_balance": balance_after, "credits_after_refund": balance_after})
            history_record.update({"refunded": True, "refund_status": "refunded", "refund_amount": 1, "refund_at": finished, "refund_balance": balance_after, "credits_after_refund": balance_after})
            _write_json_row(conn, USERS_FILE, users_copy)
            conn.execute(
                "UPDATE launch_history SET updated_at=?,record_json=? WHERE record_key=?",
                (finished, _json_payload(history_record), launch_key),
            )
            conn.execute("INSERT INTO launch_refunds(launch_id,username,amount,refunded_at,verification_json) VALUES(?,?,?,?,?)",
                         (launch_key, username, 1, finished, _json_payload(checks + [{"name": "customer history + independent history + debit snapshot + non-ready team", "passed": True}])))
            updated_launch = dict(history_record)
        _refresh_json_mirror(USERS_FILE, users_copy)
        if saved_team_key:
            try:
                team_mirror = os.path.join(DATA_DIR, saved_team_key.replace("/", os.sep))
                if os.path.isfile(team_mirror):
                    os.remove(team_mirror)
                _invalidate_teams_memo()
            except OSError:
                pass
        _audit_event("Guild launch failed; credit refunded", actor=username, category="launch",
                     details={"launch_id": launch_key, "generated_count": len(set(account_ids)), "refund_amount": 1})
        return {"refunded": True, "balance": balance_after, "launch": updated_launch}
    except Exception as exc:
        bot_state.log(f"[ERROR] Automatic refund verification failed for {launch_key}: {exc}", "error")
        return {"refunded": False, "reason": "refund_transaction_failed"}


def _recover_orphaned_launches_on_startup() -> None:
    """Refund verified, interrupted launches left pending by a prior server process.

    This runs once as the web application is created, before it accepts new
    requests. It does not trust browser state. The same transaction and unique
    refund ledger used by live failures prevent duplicate credits across workers.
    """
    try:
        with _db_connect() as conn:
            rows = conn.execute(
                "SELECT record_key,username,record_json FROM launch_history ORDER BY launch_at ASC"
            ).fetchall()
        for row in rows:
            try:
                record = json.loads(row["record_json"] or "{}")
                if not isinstance(record, dict) or str(record.get("status") or "").lower() != "started":
                    continue
                launch_id = str(row["record_key"] or "").strip()
                username = str(row["username"] or "").strip().lower()
                if not re.fullmatch(r"[a-f0-9]{16,64}", launch_id) or not username:
                    continue
                result = _fail_launch_and_refund(
                    username, launch_id,
                    "The server restarted before this squad could complete its final verification.",
                    [],
                    [{"name": "startup recovery: stale launch record", "passed": True},
                     {"name": "same transactional owner/debit/refund-ledger checks", "passed": True}],
                )
                if result.get("refunded"):
                    bot_state.log(f"[RECOVERY] Refunded interrupted launch {launch_id} for {username} after database verification.", "warning")
                elif not result.get("already_refunded"):
                    _update_launch_history(username, launch_id, "failed",
                                           failure_reason="Server restarted before final launch verification; automatic refund checks require administrator review.",
                                           refund_status="verification_failed")
                    bot_state.log(f"[RECOVERY] Launch {launch_id} needs admin review: {result.get('reason', 'verification failed')}", "warning")
            except Exception as exc:
                bot_state.log(f"[RECOVERY] Could not safely recover a pending launch: {exc}", "error")
    except Exception as exc:
        bot_state.log(f"[RECOVERY] Startup launch recovery is unavailable: {exc}", "error")


async def create_four_accounts(region: str, clan_id: str, count: int = 4, password_prefix: str = "MTX", owner_username: Optional[str] = None, launch_id: Optional[str] = None):
    bot_state.creating = True
    bot_state.create_progress = []
    bot_state.create_meta = {
        "active": True, "step": 1, "done": 0, "total": count,
        "region": region, "clan_id": str(clan_id),
        "owner_username": str(owner_username or "").strip().lower(),
        "launch_id": str(launch_id or ""), "started_at": time.time(),
        "stage_text": f"Connecting to {region} guest service...",
        "connect_status": "running", "accounts_status": "pending", "group_status": "pending",
        "final_status": "running", "refund_status": "pending", "verification_checks": [],
        "accounts_source": "pending",
    }
    generated_slots = set()
    generated_uids = set()
    generated_lock = __import__("threading").Lock()
    team_path = None
    worker_tasks = []
    registered_account_ids = []

    def _prog(message: str):
        text_message = str(message)
        bot_state.create_progress.append(text_message)
        bot_state.create_meta["stage_text"] = text_message
        low = text_message.lower()
        # Count only explicit successful account completions, never "Account 4/4 generating".
        match = re.search(r"\[OK\]\s*\[Account\s+(\d+)\s*/\s*(\d+)\]\s+Created.*?UID:\s*([A-Za-z0-9_-]+)", text_message, re.I)
        if match:
            try:
                slot = int(match.group(1))
                uid = str(match.group(3)).strip()
                with generated_lock:
                    if uid:
                        generated_uids.add(uid)
                        bot_state.create_meta["done"] = min(count, len(generated_uids))
                        bot_state.create_meta["generated_account_count"] = min(count, len(generated_uids))
                        bot_state.create_meta["account_ids"] = sorted(generated_uids)
                    else:
                        generated_slots.add(slot)
                        bot_state.create_meta["done"] = min(count, len(generated_slots))
                        bot_state.create_meta["generated_account_count"] = min(count, len(generated_slots))
                bot_state.create_meta["connect_status"] = "success"
                bot_state.create_meta["accounts_status"] = "running"
                bot_state.create_meta["step"] = 2
            except Exception:
                pass
        if "429" in low or "rate limit" in low or "failed" in low or "[err]" in low:
            bot_state.create_meta["stage_text"] = text_message
        bot_state.log(text_message, "info")

    verification_checks = []
    try:
        guest_prefix = _normalize_guest_prefix(load_site_settings().get("guest_prefix", "MTX"))
        site_engine_settings = load_site_settings()
        use_saved_accounts = bool(site_engine_settings.get("use_saved_accounts", False))
        bot_state.create_meta["name_prefix"] = guest_prefix
        bot_state.create_meta["accounts_source"] = "saved" if use_saved_accounts else "generated"
        bot_state.create_meta["step"] = 2
        bot_state.create_meta["accounts_status"] = "running"
        if use_saved_accounts:
            bot_state.create_meta["stage_text"] = f"Signing in to saved accounts · 0 of {count}"
            _prog(f"[CONNECT] Saved guest-account pool selected for {region}.")
            saved_pool = _load_saved_guest_accounts()
            active_uids = _active_saved_guest_account_uids()
            selected = [row for row in saved_pool if str(row.get("uid") or "").strip().casefold() not in active_uids][:count]
            if len(selected) < count:
                raise RuntimeError(f"Only {len(selected)} unused saved accounts are available; {count} are required.")
            login_semaphore = asyncio.Semaphore(2)
            saved_login_successes = set()

            async def _login_saved_account(slot, saved_row):
                uid = str(saved_row["uid"]).strip()
                password = str(saved_row["password"])
                async with login_semaphore:
                    _prog(f"[LOGIN] Checking saved account {slot}/{count} · {uid[-4:]}…")
                    login_result = await br_engine.process_account_uid_pass(uid, password, region_hint=region)
                if not isinstance(login_result, dict) or not (login_result.get("token") or login_result.get("jwt_token")):
                    reason = "account banned" if login_result == "BANNED" else "login failed"
                    return {"error": f"Saved account {uid[-4:]} {reason}"}
                saved_login_successes.add(uid.casefold())
                bot_state.create_meta["done"] = len(saved_login_successes)
                bot_state.create_meta["generated_account_count"] = len(saved_login_successes)
                bot_state.create_meta["account_ids"] = [str(row.get("uid") or "") for row in selected if str(row.get("uid") or "").casefold() in saved_login_successes]
                _prog(f"[OK] Saved account {slot}/{count} login verified · UID ending {uid[-4:]}")
                return {
                    "uid": uid, "password": password,
                    "account_id": str(login_result.get("account_id") or uid),
                    "name": str(login_result.get("nickname") or login_result.get("name") or f"MTX_{uid[-4:]}"),
                    "nickname": str(login_result.get("nickname") or login_result.get("name") or f"MTX_{uid[-4:]}"),
                    "jwt_token": login_result.get("token") or login_result.get("jwt_token"),
                    "token": login_result.get("token") or login_result.get("jwt_token"),
                    "server_url": login_result.get("server_url") or "",
                    "functional_addrs": login_result.get("functional_addrs") or "",
                    "informational_addrs": login_result.get("informational_addrs") or "",
                    "server_time": int(login_result.get("server_time") or time.time()),
                    "aes_ak": login_result.get("aes_ak") or "",
                    "iv_i": login_result.get("iv_i") or "",
                    "access_token": login_result.get("access_token") or "",
                    "level": int(login_result.get("level") or 1),
                    "exp": int(login_result.get("exp") or 0),
                    "region": str(login_result.get("region") or region),
                }

            login_results = await asyncio.gather(
                *[_login_saved_account(index + 1, row) for index, row in enumerate(selected)],
                return_exceptions=True,
            )
            accounts = []
            login_errors = []
            for result in login_results:
                if isinstance(result, dict) and result.get("uid") and result.get("password") and result.get("token"):
                    accounts.append(result)
                elif isinstance(result, dict):
                    login_errors.append(str(result.get("error") or "Saved account login failed"))
                elif isinstance(result, Exception):
                    login_errors.append(str(result)[:180])
            if login_errors:
                _prog("[WARN] " + "; ".join(login_errors[:4]))
        else:
            bot_state.create_meta["stage_text"] = f"Generating accounts · 0 of {count}"
            _prog(f"[CONNECT] Guest generator session requested for {region}.")
            loop = asyncio.get_running_loop()
            accounts = await loop.run_in_executor(
                None,
                lambda: AccountGenerator.generate_batch(count=count, region=region, prefix=guest_prefix,
                                                         active_mode=True, callback=_prog)
            )
            accounts = [item for item in (accounts or []) if isinstance(item, dict)]
        # Check 1: verify four unique, usable account records from the selected source.
        valid_accounts = []
        seen_uids = set()
        for item in accounts:
            uid = str(item.get("uid") or "").strip()
            password = str(item.get("password") or "").strip()
            token = str(item.get("jwt_token") or item.get("token") or "").strip()
            if uid and password and token and uid not in seen_uids:
                seen_uids.add(uid)
                valid_accounts.append(item)
        accounts = valid_accounts
        generated_count = len(accounts)
        bot_state.create_meta["done"] = generated_count
        bot_state.create_meta["connect_status"] = "success" if generated_count else "failed"
        bot_state.create_meta["accounts_status"] = "success" if generated_count == count else "failed"
        bot_state.create_meta["generated_account_count"] = generated_count
        bot_state.create_meta["account_ids"] = [str(a.get("account_id") or a.get("uid") or "") for a in accounts]
        source_label = "saved account login" if use_saved_accounts else "guest generator result"
        verification_checks.append({"name": source_label, "passed": generated_count == count,
                                    "observed": f"{generated_count}/{count}"})
        _update_launch_history(owner_username, launch_id, "started", account_count=generated_count,
                               actual_account_count=generated_count, bots_created=generated_count,
                               expected_count=count, requested_count=count,
                               account_source="saved" if use_saved_accounts else "generated",
                               account_ids=[str(a.get("account_id") or a.get("uid") or "") for a in accounts],
                               verification_checks=verification_checks)
        if generated_count != count:
            failure = (f"Only {generated_count} of {count} saved guest accounts could sign in."
                       if use_saved_accounts else f"Only {generated_count} of {count} valid guest accounts were generated.")
            bot_state.create_meta.update({"group_status": "failed", "stage_text": failure,
                                          "step": 2, "final_status": "failed"})
            refund = _fail_launch_and_refund(owner_username, launch_id, failure, accounts, verification_checks)
            bot_state.create_meta["refund_status"] = "refunded" if refund.get("refunded") else ("already_refunded" if refund.get("already_refunded") else "verification_failed")
            bot_state.create_meta["refund_balance"] = refund.get("balance")
            bot_state.create_meta["stage_text"] = (failure + (" Credit refunded and verified." if refund.get("refunded") else " Refund needs admin review."))
            return []

        bot_state.create_meta["step"] = 3
        bot_state.create_meta["group_status"] = "running"
        bot_state.create_meta["stage_text"] = f"Preparing the 4-account group for clan {clan_id}..."
        team_accounts = [
            {
                "uid": str(a["uid"]), "password": str(a["password"]),
                "account_id": str(a.get("account_id", "")),
                "nickname": str(a.get("name", "")),
                "jwt_token": str(a.get("jwt_token") or a.get("token") or ""),
                "server_url": _normalize_server_url(a.get("server_url"), region),
                "functional_addrs": str(a.get("functional_addrs") or ""),
                "informational_addrs": str(a.get("informational_addrs") or ""),
                "server_time": int(a.get("server_time") or time.time()),
                "aes_ak": a.get("aes_ak", ""), "iv_i": a.get("iv_i", ""),
            } for a in accounts
        ]
        gid = save_team_file(clan_id, region, team_accounts, owner_username=owner_username, launch_id=launch_id, ready=False)
        team_path = os.path.join(TEAMS_DIR, f"group_{gid}.json")
        _invalidate_teams_memo()
        # Check 2: re-read the team via the persistent JSON/SQLite storage layer.
        stored_team = _load_json_file(team_path, {})
        team_ok = (isinstance(stored_team, dict)
                   and str(stored_team.get("launch_id") or "") == str(launch_id or "")
                   and str(stored_team.get("owner_username") or "").lower() == str(owner_username or "").lower()
                   and len(stored_team.get("accounts") or []) == count
                   and len({str(a.get("uid") or "") for a in stored_team.get("accounts", []) if isinstance(a, dict)}) == count)
        verification_checks.append({"name": "persisted team file", "passed": team_ok,
                                    "observed": f"{len(stored_team.get('accounts') or []) if isinstance(stored_team, dict) else 0}/{count}"})
        # Check 3: independently re-read the SQLite row by storage key and compare its identity.
        with _db_connect() as conn:
            row = conn.execute("SELECT value_json FROM kv_store WHERE key=?", (_storage_key(team_path),)).fetchone()
        db_team = json.loads(row["value_json"]) if row else None
        db_ok = (isinstance(db_team, dict) and str(db_team.get("launch_id") or "") == str(launch_id or "")
                 and str(db_team.get("group_id") or "") == str(gid)
                 and len(db_team.get("accounts") or []) == count)
        verification_checks.append({"name": "database team record", "passed": db_ok,
                                    "observed": f"{len(db_team.get('accounts') or []) if isinstance(db_team, dict) else 0}/{count}"})
        if not (team_ok and db_ok):
            raise RuntimeError("The generated group did not pass all persistence verification checks.")

        _prog(f"[TEAM SAVED] Created Group {gid} ({count} bots) and verified persistent storage.")
        # Pre-seed token/session cache only after the stored squad passes verification.
        for a in accounts:
            uid_s = str(a["uid"])
            tok_val = a.get("jwt_token") or a.get("token")
            ak_val = a.get("aes_ak")
            if isinstance(ak_val, str) and ak_val:
                try: ak_val = bytes.fromhex(ak_val)
                except Exception: ak_val = AES_KEY
            elif not isinstance(ak_val, (bytes, bytearray)):
                ak_val = AES_KEY
            iv_val = a.get("iv_i")
            if isinstance(iv_val, str) and iv_val:
                try: iv_val = bytes.fromhex(iv_val)
                except Exception: iv_val = AES_IV
            elif not isinstance(iv_val, (bytes, bytearray)):
                iv_val = AES_IV
            entry = {
                "uid": uid_s, "password": str(a["password"]),
                "account_id": str(a.get("account_id") or uid_s),
                "nickname": str(a.get("name") or a.get("nickname") or f"MTX_{uid_s[-4:]}"),
                "region": region, "level": int(a.get("level", 2) or 2),
                "exp": int(a.get("exp", 48) or 48), "likes": 0, "token": tok_val,
                "server_url": _normalize_server_url(a.get("server_url"), region),
                "functional_addrs": a.get("functional_addrs") or ("" if str(region).upper() == "IND" else "202.81.106.94:39699"),
                "informational_addrs": a.get("informational_addrs") or ("" if str(region).upper() == "IND" else "202.81.106.13:39801"),
                "access_token": a.get("access_token"), "auth_type": "guest", "auth_uid": uid_s,
                "auth_password": str(a["password"]), "release_version": "OB55", "client_version": "1.132.21",
                "aes_ak": ak_val, "iv_i": iv_val, "server_time": int(a.get("server_time") or time.time()),
            }
            existing_cache = br_engine.cache_get(uid_s) or cache_get(uid_s)
            if not entry.get("access_token") and isinstance(existing_cache, dict) and existing_cache.get("access_token"):
                entry["access_token"] = existing_cache["access_token"]
            if entry.get("access_token"):
                cache_set(uid_s, entry)
                br_engine.cache_set(uid_s, entry)

        _prog(f"[LAUNCH] Starting {count} BR Glory bot workers...")
        for index, account in enumerate(accounts):
            uid_s = str(account["uid"])
            account_id = str(account.get("account_id") or uid_s)
            bot_state.register_account(
                uid=account_id, nickname=str(account.get("name") or account.get("nickname") or f"MTX_{uid_s[-4:]}"),
                region=region, level=int(account.get("level", 2) or 2), exp=int(account.get("exp", 48) or 48),
                likes=0, token=account.get("jwt_token") or account.get("token"),
                auth_uid=uid_s, group_id=gid, clan_id=str(clan_id),
            )
            registered_account_ids.append(account_id)
            bot_state.update_status(account_id, "CONNECTING", 0)
            task = asyncio.create_task(br_engine.account_loop_guest(
                uid_s, account["password"], region_override=region, clan_override=clan_id, group_id=gid
            ))
            bot_state.account_workers[uid_s] = task
            worker_tasks.append(task)
            _prog(f"[OK] Bot worker {index + 1}/{count} scheduled (UID: {uid_s})")

        # Let all tasks enter their worker coroutine and confirm none exited immediately.
        await asyncio.sleep(0.15)
        workers_ok = len(worker_tasks) == count and all(not task.done() and not task.cancelled() for task in worker_tasks)
        verification_checks.append({"name": "four live worker tasks scheduled", "passed": workers_ok,
                                    "observed": f"{sum(1 for task in worker_tasks if not task.done() and not task.cancelled())}/{count}"})
        if not workers_ok:
            raise RuntimeError("One or more bot workers stopped before the group became ready.")

        # Publish the team only after worker scheduling has passed.
        stored_team["ready"] = True
        stored_team["ready_at"] = time.time()
        _save_json_file(team_path, stored_team)
        _invalidate_teams_memo()
        ready_team = _load_json_file(team_path, {})
        ready_ok = (isinstance(ready_team, dict) and ready_team.get("ready") is True
                    and str(ready_team.get("launch_id") or "") == str(launch_id or "")
                    and str(ready_team.get("owner_username") or "").lower() == str(owner_username or "").lower()
                    and len(ready_team.get("accounts") or []) == count)
        verification_checks.append({"name": "ready team record", "passed": ready_ok, "observed": f"{count if ready_ok else 0}/{count}"})
        if not ready_ok:
            raise RuntimeError("The group-ready record could not be verified.")

        # All three checks passed; the group is ready to be used by this account.
        history_saved = _update_launch_history(
            owner_username, launch_id, "completed", group_id=str(gid),
            account_count=count, actual_account_count=count, bots_created=count,
            expected_count=count, requested_count=count,
            account_ids=[str(a.get("account_id") or a.get("uid") or "") for a in accounts],
            verification_checks=verification_checks, refund_status="not_required",
        )
        final_readback_ok = bool(history_saved and _verify_completed_launch(str(owner_username or ""), str(launch_id or ""), str(gid), count))
        verification_checks.append({"name": "final server read-back", "passed": final_readback_ok,
                                    "observed": "customer + history + group records"})
        if not final_readback_ok:
            raise RuntimeError("Final server-side launch verification did not pass.")
        bot_state.create_meta.update({"done": count, "step": 3, "group_status": "success",
                                      "final_status": "completed", "refund_status": "not_required",
                                      "verification_checks": verification_checks,
                                      "stage_text": f"Group ready · {count}/{count} bots verified."})
        _prog(f"[READY] Group {gid} is ready. All {count} accounts and persistent records verified.")
        return accounts

    except Exception as exc:
        failure = str(exc)[:500] or "Squad launch failed"
        for task in worker_tasks:
            if not task.done():
                task.cancel()
        for uid in registered_account_ids:
            bot_state.close_writers_for_account(uid)
        if team_path:
            try:
                _delete_json_file(team_path)
                _invalidate_teams_memo()
                os.remove(team_path) if os.path.exists(team_path) else None
            except Exception:
                pass
        # Preserve partial successes even when the generator raises before it
        # returns its batch list. These UIDs came only from explicit usable-account
        # success callbacks and are deduplicated before being persisted.
        partial_accounts = list(locals().get("accounts", []) or [])
        known_partial_uids = {str(item.get("uid") or "").strip() for item in partial_accounts if isinstance(item, dict)}
        for partial_uid in sorted(generated_uids - known_partial_uids):
            partial_accounts.append({"uid": partial_uid, "account_id": partial_uid})
        partial_ids = [str(item.get("account_id") or item.get("uid") or "") for item in partial_accounts if isinstance(item, dict)]
        partial_ids = list(dict.fromkeys(value for value in partial_ids if value and value != "0"))
        _update_launch_history(owner_username, launch_id, "started", account_count=len(partial_ids),
                               actual_account_count=len(partial_ids), bots_created=len(partial_ids),
                               expected_count=count, requested_count=count, account_ids=partial_ids)
        bot_state.create_meta.update({"done": len(partial_ids), "generated_account_count": len(partial_ids),
                                      "account_ids": partial_ids, "group_status": "failed",
                                      "final_status": "failed", "stage_text": failure})
        refund = _fail_launch_and_refund(owner_username, launch_id, failure, partial_accounts, verification_checks)
        bot_state.create_meta["refund_status"] = "refunded" if refund.get("refunded") else ("already_refunded" if refund.get("already_refunded") else "verification_failed")
        bot_state.create_meta["refund_balance"] = refund.get("balance")
        bot_state.create_meta["generated_account_count"] = len(partial_ids)
        bot_state.create_meta["done"] = len(partial_ids)
        if not refund.get("refunded") and not refund.get("already_refunded"):
            _update_launch_history(owner_username, launch_id, "failed", failure_reason=failure,
                                   actual_account_count=len(partial_ids), account_count=len(partial_ids),
                                   bots_created=len(partial_ids), account_ids=partial_ids,
                                   requested_count=count, expected_count=count,
                                   refund_status="verification_failed")
        if refund.get("refunded"):
            bot_state.create_meta["stage_text"] = failure + " · 1 credit refunded and verified."
        else:
            bot_state.create_meta["stage_text"] = failure + " · Refund verification failed; admin review required."
        bot_state.log(f"[ERR] {failure}", "error")
        return []
    finally:
        bot_state.creating = False
        bot_state.create_meta["active"] = False


# ==================== WEB HANDLERS & ROUTING ====================
async def serve_maintenance(request):
    """Serve the original standalone maintenance page only while maintenance is active."""
    session = _current_user(request)
    if session and session.get("is_admin"):
        raise aiohttp.web.HTTPFound("/admin-panel")
    if not _maintenance_is_active():
        raise aiohttp.web.HTTPFound("/login")
    return _maintenance_response(request.path)


async def serve_index(request):
    session = _current_user(request)
    if _maintenance_is_active() and not (session and session.get("is_admin")):
        raise aiohttp.web.HTTPFound("/maintenance")
    return _serve_user_template(os.path.join(TEMPLATES_DIR, "index.html"), include_announcement=False, request_path=request.path)


async def serve_dashboard(request):
    session = _current_user(request)
    if _maintenance_is_active() and not (session and session.get("is_admin")):
        raise aiohttp.web.HTTPFound("/maintenance")
    return _serve_user_template(os.path.join(TEMPLATES_DIR, "dashboard.html"), request_path=request.path)


async def serve_login(request):
    session = _current_user(request)
    if _maintenance_is_active() and not (session and session.get("is_admin")):
        raise aiohttp.web.HTTPFound("/maintenance")
    return _serve_user_template(os.path.join(TEMPLATES_DIR, "login.html"), include_announcement=False, request_path=request.path)


async def serve_admin(request):
    path = os.path.join(TEMPLATES_DIR, "admin.html")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            html = f.read()
        html = html.replace("</head>", '<link rel="icon" href="/favicon.ico" sizes="any"><meta name="robots" content="noindex,nofollow"></head>', 1)
        return aiohttp.web.Response(text=html, content_type="text/html", headers={"Cache-Control": "no-store, no-cache, must-revalidate"})
    return _not_found_response(request)


async def serve_robots(request):
    body = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /admin-panel\n"
        "Disallow: /dashboard\n"
        "Disallow: /index\n"
        "Disallow: /api/\n"
        "Sitemap: https://matrix-cheats.xyz/sitemap.xml\n"
    )
    return aiohttp.web.Response(text=body, content_type="text/plain", headers={"Cache-Control": "public, max-age=3600"})


async def serve_sitemap(request):
    body = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n" + (
        "<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">"
        "<url><loc>https://matrix-cheats.xyz/</loc><changefreq>weekly</changefreq><priority>1.0</priority></url>"
        "</urlset>"
    )
    return aiohttp.web.Response(text=body, content_type="application/xml", headers={"Cache-Control": "public, max-age=3600"})


async def serve_asset(request):
    """Serve an asset only from ASSETS_DIR; missing assets use the branded 404."""
    relative = str(request.match_info.get("asset_path") or "").strip()
    if not relative or "\x00" in relative:
        return _not_found_response(request)
    asset_root = Path(ASSETS_DIR).resolve()
    candidate = (asset_root / relative).resolve()
    try:
        candidate.relative_to(asset_root)
    except ValueError:
        return _not_found_response(request)
    if not candidate.is_file():
        return _not_found_response(request)
    if request.method not in ("GET", "HEAD"):
        return aiohttp.web.Response(status=405, headers={"Allow": "GET, HEAD", "Cache-Control": "no-store"})
    return aiohttp.web.FileResponse(candidate, headers={"Cache-Control": "public, max-age=604800",
                                                        "X-Content-Type-Options": "nosniff"})


async def serve_favicon(request):
    path = os.path.join(ASSETS_DIR, "favicon.ico")
    if not os.path.isfile(path):
        path = os.path.join(ASSETS_DIR, "favicon.png")
    if os.path.isfile(path):
        return aiohttp.web.FileResponse(path, headers={"Cache-Control": "public, max-age=604800"})
    raise aiohttp.web.HTTPNotFound()


async def api_ping(request):
    return aiohttp.web.json_response({"pong": True, "app": "JXE BR RANK GLORY", "version": "OB55"})


def _resolve_weekly_baseline(ch: dict, cur_t: int, cur_w: int) -> int:
    """Resolve the initial weekly glory baseline for Started Glory / Was display."""
    if ch.get("weekly_baseline_locked"):
        return max(0, int(ch.get("initial_weekly_glory") or 0))

    init_w = ch.get("initial_weekly_glory")
    if init_w is not None and int(init_w or 0) > 0:
        return int(init_w)

    init_t = int(ch.get("initial_total_glory") or 0)
    if cur_w <= 0:
        return 0

    if cur_t > 0 and cur_t == cur_w and 0 < init_t <= cur_w:
        return init_t

    if init_t > 0 and cur_t >= init_t:
        derived = cur_w - (cur_t - init_t)
        if derived > 0:
            return derived

    nz = [int(p.get("weekly_glory") or 0) for p in (ch.get("history") or []) if int(p.get("weekly_glory") or 0) > 0]
    if nz and nz[0] < cur_w:
        return nz[0]

    return 0


async def api_stats(request):
    session = _current_user(request)
    all_teams_raw = load_all_team_files()
    teams_raw = _teams_visible_to_session(all_teams_raw, session) if session and not session.get("is_admin") else all_teams_raw
    all_accs = list(bot_state.accounts.values())
    if session and not session.get("is_admin"):
        owned_group_ids = {str(t.get("group_id") or t.get("clan_id") or "") for t in teams_raw}
        owned_account_ids = {
            str(value) for t in teams_raw for account in (t.get("accounts") or [])
            for value in (account.get("uid"), account.get("account_id")) if value not in (None, "", 0, "0")
        }
        accs = [a for a in all_accs if
                str(a.get("group_id") or "") in owned_group_ids
                or str(a.get("uid") or "") in owned_account_ids
                or str(a.get("auth_uid") or "") in owned_account_ids]
        logs = []
    else:
        accs = all_accs
        logs = bot_state.logs[-150:]
    online = sum(
        1 for a in accs
        if not a.get("is_paused")
        and any(k in str(a.get("status", "")).upper() for k in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "JOINING", "CONNECTING"))
    )
    active_matches = sum(int(a.get("active_matches", 0) or 0) for a in accs)
    uptime = max(1, int(time.time() - bot_state.start_time))
    uptime_h = max(0.016, uptime / 3600.0)
    clan_hist = _load_clan_history()
    clan_summaries = {}
    for cid in {str(t.get("clan_id") or "") for t in teams_raw if t.get("clan_id")}:
        ch = clan_hist.get(cid, {})
        latest = dict(_clan_info_cache.get(cid, {}).get("data") or ch.get("last_info") or {})
        if not latest:
            latest = {
                "clan_id": cid,
                "clan_name": f"Guild {cid}",
                "level": 1,
                "member_count": 0,
                "capacity": 55,
                "captain_uid": 0,
                "slogan": "",
                "total_glory": 0,
                "weekly_glory": 0,
                "initial_total_glory": 0,
                "initial_weekly_glory": 0,
                "weekly_baseline_locked": False,
                "total_gained": 0,
                "weekly_gained": 0,
                "history": [],
                "sync_ok": False,
                "updated_at": 0,
            }
        else:
            cur_t = int(latest.get("total_glory", 0) or 0)
            cur_w = int(latest.get("weekly_glory", 0) or 0)
            init_t = int(ch.get("initial_total_glory") or cur_t or 0)
            init_w = _resolve_weekly_baseline(ch, cur_t, cur_w)
            locked_w = bool(ch.get("weekly_baseline_locked"))
            latest["initial_total_glory"] = init_t
            latest["initial_weekly_glory"] = init_w
            latest["weekly_baseline_locked"] = locked_w
            latest["total_gained"] = max(0, cur_t - init_t) if init_t > 0 else 0
            latest["weekly_gained"] = max(0, cur_w - init_w) if (locked_w or init_w > 0 or (init_t > 0 and cur_t >= init_t)) else 0
            latest["history"] = ch.get("history", [])[-2200:]
            latest["updated_at"] = int(latest.get("updated_at") or ch.get("last_sync_at") or 0)
            sync_fresh = bool(latest["updated_at"] > 0 and (time.time() - latest["updated_at"]) <= 45.0)
            latest["sync_ok"] = bool(latest.get("sync_ok", ch.get("last_sync_ok", False)) and sync_fresh)
        clan_summaries[cid] = latest

    real_total_guild_glory = sum(int(c.get("total_glory", 0) or 0) for c in clan_summaries.values())
    real_weekly_glory = sum(int(c.get("weekly_glory", 0) or 0) for c in clan_summaries.values())
    real_weekly_gained = sum(int(c.get("weekly_gained", 0) or 0) for c in clan_summaries.values())
    real_bots_glory = 0
    enriched_accs = []
    for a in accs:
        ac = dict(a)
        cid_a = str(ac.get("clan_id") or "")
        uid_a = str(ac.get("uid") or "")
        auid_a = str(ac.get("auth_uid") or "")
        mg_map = (clan_hist.get(cid_a, {}) or {}).get("member_glory", {})
        if not mg_map and cid_a in clan_summaries:
            mg_map = clan_summaries[cid_a].get("member_glory", {}) or {}
        if mg_map:
            b_glory = int(mg_map.get(uid_a) or mg_map.get(auid_a) or ac.get("clan_glory") or 0)
        else:
            b_glory = int(ac.get("clan_glory") or 0)
        ac["clan_glory"] = b_glory
        real_bots_glory += b_glory
        enriched_accs.append(ac)

    data = {
        "accounts": enriched_accs,
        "logs": logs,
        "total_accounts": len(enriched_accs),
        "total_online": online,
        "total_matches": bot_state.total_matches if not (session and not session.get("is_admin")) else sum(int(a.get("matches_played", a.get("matches", 0)) or 0) for a in accs),
        "total_matches_started": bot_state.matches_started if not (session and not session.get("is_admin")) else sum(int(a.get("matches_started", 0) or 0) for a in accs),
        "total_active_matches": active_matches,
        "total_gained_exp": bot_state.total_exp_gained if not (session and not session.get("is_admin")) else sum(int(a.get("gained_exp", 0) or 0) for a in accs),
        "total_glory": real_weekly_glory if real_weekly_glory > 0 else real_bots_glory,
        "total_guild_glory": real_total_guild_glory,
        "real_weekly_glory": real_weekly_glory,
        "real_weekly_gained": real_weekly_gained,
        "real_bots_glory": real_bots_glory,
        "glory_updated_at": max((int(c.get("updated_at", 0) or 0) for c in clan_summaries.values()), default=0),
        "uptime": uptime,
        "exp_per_hour": int((bot_state.total_exp_gained if not (session and not session.get("is_admin")) else sum(int(a.get("gained_exp", 0) or 0) for a in accs)) / uptime_h),
        "matches_per_hour": int((bot_state.matches_started if not (session and not session.get("is_admin")) else sum(int(a.get("matches_played", a.get("matches", 0)) or 0) for a in accs)) / uptime_h),
        "creating": bot_state.creating,
        "create_meta": bot_state.create_meta if (not session or session.get("is_admin") or str(bot_state.create_meta.get("owner_username") or "") == str(session.get("username") or "")) else {"active": False, "stage_text": "Idle"},
        "create_progress": bot_state.create_progress[-30:] if (not session or session.get("is_admin") or str(bot_state.create_meta.get("owner_username") or "") == str(session.get("username") or "")) else [],
        "team_size": sum(len(ts["peers"]) for gid, ts in _team_states.items() if not (session and not session.get("is_admin")) or str(gid) in {str(t.get("group_id") or "") for t in teams_raw}),
        "max_concurrent_matches": br_engine.MAX_CONCURRENT_MATCHES,
        "clans": clan_summaries,
    }
    return aiohttp.web.Response(
        text=json.dumps(data, default=str, ensure_ascii=False),
        content_type="application/json",
        charset="utf-8",
        headers={"Cache-Control": "no-store, max-age=0", "Pragma": "no-cache", "Expires": "0"},
    )


async def api_state(request):
    session = _current_user(request)
    if not session:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"}, status=401)
    teams = _teams_visible_to_session(load_all_team_files(), session)
    if session.get("is_admin"):
        accounts = list(bot_state.accounts.values())
        team_groups = list(_team_states.keys())
        meta = bot_state.create_meta
        progress = bot_state.create_progress[-40:]
        creating = bot_state.creating
    else:
        allowed_groups = {str(t.get("group_id") or t.get("clan_id") or "") for t in teams}
        allowed_ids = {str(v) for t in teams for a in (t.get("accounts") or [])
                       for v in (a.get("uid"), a.get("account_id")) if v not in (None, "", 0, "0")}
        accounts = [a for a in bot_state.accounts.values() if
                    str(a.get("group_id") or "") in allowed_groups
                    or str(a.get("uid") or "") in allowed_ids
                    or str(a.get("auth_uid") or "") in allowed_ids]
        team_groups = [gid for gid in _team_states.keys() if str(gid) in allowed_groups]
        owns_active_launch = str(bot_state.create_meta.get("owner_username") or "").strip().lower() == str(session.get("username") or "").strip().lower()
        meta = bot_state.create_meta if owns_active_launch else {"active": False, "stage_text": "Idle"}
        progress = bot_state.create_progress[-40:] if owns_active_launch else []
        creating = bool(bot_state.creating and owns_active_launch)
    data = {
        "ok": True,
        "creating": creating,
        "create_meta": meta,
        "create_progress": progress,
        "accounts": accounts,
        "team_groups": team_groups,
    }
    return aiohttp.web.json_response(data, headers={"Cache-Control": "no-store, max-age=0"})


async def api_progress(request):
    session = _current_user(request)
    if not session:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"}, status=401)
    username = str(session.get("username") or "").strip().lower()
    requested_launch_id = str(request.query.get("launch_id") or "").strip()
    current_meta = bot_state.create_meta if isinstance(bot_state.create_meta, dict) else {}
    current_launch_id = str(current_meta.get("launch_id") or "")

    # A browser polls one immutable launch ID. If the shared live slot has moved
    # to another user's launch, return this user's own persisted result instead.
    if requested_launch_id and requested_launch_id != current_launch_id:
        if not session.get("is_admin"):
            try:
                with _db_connect() as conn:
                    row = conn.execute(
                        "SELECT username,record_json FROM launch_history WHERE record_key=?",
                        (requested_launch_id,),
                    ).fetchone()
                if not row or str(row["username"] or "").strip().lower() != username:
                    return aiohttp.web.json_response({"ok": False, "error": "Launch record not found"}, status=404,
                                                     headers={"Cache-Control": "no-store"})
                record = json.loads(row["record_json"] or "{}")
                if not isinstance(record, dict):
                    record = {}
                status = str(record.get("status") or "started").lower()
                if status not in ("completed", "failed"):
                    # A previous process may have stopped before recording a terminal
                    # result. The server re-verifies persisted state and refunds once.
                    _fail_launch_and_refund(
                        username, requested_launch_id,
                        "Launch process was interrupted before a verified result was saved.",
                        [], record.get("verification_checks") or [],
                    )
                    with _db_connect() as conn:
                        refreshed = conn.execute(
                            "SELECT record_json FROM launch_history WHERE record_key=? AND username=?",
                            (requested_launch_id, username),
                        ).fetchone()
                    if refreshed:
                        record = json.loads(refreshed["record_json"] or "{}")
                        if not isinstance(record, dict):
                            record = {}
                actual = max(0, int(record.get("bots_created", record.get("account_count", 0)) or 0))
                total = max(1, int(record.get("requested_count", record.get("count", 4)) or 4))
                final_status = str(record.get("status") or "failed").lower()
                if final_status not in ("completed", "failed"):
                    final_status = "failed"
                progress_meta = {
                    "active": False, "launch_id": requested_launch_id,
                    "owner_username": username, "done": actual, "total": total,
                    "connect_status": "success" if actual else "failed",
                    "accounts_status": "success" if actual == total else "failed",
                    "group_status": "success" if final_status == "completed" else "failed",
                    "final_status": final_status,
                    "refund_status": str(record.get("refund_status") or ("not_required" if final_status == "completed" else "verification_failed")),
                    "stage_text": ("Group ready · all records verified." if final_status == "completed"
                                   else str(record.get("failure_reason") or "Launch failed.")),
                }
                return aiohttp.web.json_response({"ok": True, "creating": False,
                    "create_meta": progress_meta, "create_progress": []},
                    headers={"Cache-Control": "no-store"})
            except Exception:
                return aiohttp.web.json_response({"ok": False, "error": "Launch status could not be verified"}, status=503,
                                                 headers={"Cache-Control": "no-store"})

    owner = str(current_meta.get("owner_username") or "").strip().lower()
    if not session.get("is_admin") and owner != username:
        return aiohttp.web.json_response({"ok": True, "creating": False,
            "create_meta": {"active": False, "stage_text": "Idle"}, "create_progress": []},
            headers={"Cache-Control": "no-store"})
    return aiohttp.web.json_response({
        "ok": True,
        "creating": bool(bot_state.creating and (not requested_launch_id or requested_launch_id == current_launch_id)),
        "create_meta": current_meta,
        "create_progress": bot_state.create_progress[-50:],
    }, headers={"Cache-Control": "no-store"})


async def api_logs_clear(request):
    bot_state.logs = []
    return aiohttp.web.json_response({"ok": True})


async def api_create_team(request):
    try:
        body = await request.json()
        region = str(body.get("region", "BD")).upper()
        clan_id = str(body.get("clan_id", "")).strip() or "3101807266"
        count = int(body.get("count", 4))
        if bot_state.creating:
            return aiohttp.web.json_response({"ok": False, "error": "Creation already in progress"})
        count = max(1, min(4, count))
        asyncio.create_task(create_four_accounts(region, clan_id, count, "MTX"))
        return aiohttp.web.json_response({"ok": True, "msg": f"Creating {count} JXE bots for {region}..."})
    except Exception as e:
        return aiohttp.web.json_response({"ok": False, "error": str(e)})


async def api_account_add(request):
    try:
        body = await request.json()
        uid = str(body.get("uid", "")).strip()
        pwd = str(body.get("password", "")).strip()
        if not uid or not pwd:
            return aiohttp.web.json_response({"status": "error", "error": "UID and password required"})
        task = asyncio.create_task(br_engine.account_loop_guest(uid, pwd))
        bot_state.account_workers[uid] = task
        return aiohttp.web.json_response({"status": "ok"})
    except Exception as e:
        return aiohttp.web.json_response({"status": "error", "error": str(e)})


async def api_account_delete(request):
    try:
        body = await request.json()
        uid = str(body.get("uid", "")).strip()
        auth_uid = str(body.get("auth_uid", "")).strip()
        for k in (uid, auth_uid, bot_state.game_to_auth_id.get(uid), bot_state.auth_to_game_id.get(uid)):
            if not k:
                continue
            if k in bot_state.account_workers:
                bot_state.account_workers[k].cancel()
                bot_state.account_workers.pop(k, None)
            bot_state.accounts.pop(k, None)
            cache_invalidate(k)
            try:
                br_engine.cache_invalidate(k)
            except Exception:
                pass
        return aiohttp.web.json_response({"status": "ok"})
    except Exception as e:
        return aiohttp.web.json_response({"status": "error", "error": str(e)})


async def api_account_refresh(request):
    try:
        body = await request.json()
        uid = str(body.get("uid", "")).strip()
        asyncio.create_task(br_engine.refresh_account_profile(bot_state._resolve_uid(uid)))
        return aiohttp.web.json_response({"status": "ok"})
    except Exception as e:
        return aiohttp.web.json_response({"status": "error", "error": str(e)})


async def api_account_pause(request):
    try:
        body = await request.json()
        uid = str(body.get("uid", "")).strip()
        new_state = bot_state.toggle_pause(uid)
        return aiohttp.web.json_response({"status": "ok", "is_paused": new_state})
    except Exception as e:
        return aiohttp.web.json_response({"status": "error", "error": str(e)})


async def api_account_pause_all(request):
    try:
        accs = list(bot_state.accounts.keys())
        all_paused = all(bot_state.is_paused(u) for u in accs) if accs else False
        new_state = not all_paused
        for u in accs:
            bot_state.toggle_pause(u, new_state)
        return aiohttp.web.json_response({"status": "ok", "all_paused": new_state})
    except Exception as e:
        return aiohttp.web.json_response({"status": "error", "error": str(e)})


async def api_account_restart(request):
    try:
        body = await request.json()
        uid = str(body.get("uid", "")).strip()
        if not uid:
            return aiohttp.web.json_response({"ok": False, "error": "UID required"})
        resolved_key = bot_state._resolve_uid(uid)
        alt_auth = bot_state.game_to_auth_id.get(resolved_key) or uid
        for k in {uid, resolved_key, alt_auth}:
            if k in bot_state.account_workers:
                try:
                    bot_state.account_workers[k].cancel()
                except Exception:
                    pass
                bot_state.account_workers.pop(k, None)

        pwd = ""
        reg = None
        clan = None
        gid = "default"
        launch_uid = alt_auth
        for a in load_accounts():
            if str(a.get("uid")) in (uid, alt_auth) or str(a.get("account_id")) in (uid, resolved_key):
                pwd = a.get("password", "")
                launch_uid = str(a.get("uid") or launch_uid)
                break
        if not pwd:
            for t in load_all_team_files():
                for a in t.get("accounts", []):
                    if str(a.get("uid")) in (uid, alt_auth) or str(a.get("account_id")) in (uid, resolved_key):
                        pwd = str(a.get("password", ""))
                        reg = t.get("region")
                        clan = t.get("clan_id")
                        gid = str(t.get("group_id") or t.get("clan_id") or "default")
                        launch_uid = str(a.get("uid") or launch_uid)
                        break
                if pwd:
                    break
        if not pwd:
            cred = bot_state.account_credentials.get(uid) or bot_state.account_credentials.get(resolved_key) or {}
            pwd = str(cred.get("auth_password") or cred.get("password") or "")
            launch_uid = str(cred.get("auth_uid") or cred.get("uid") or launch_uid)
            reg = reg or cred.get("region")
        if pwd:
            task = asyncio.create_task(br_engine.account_loop_guest(
                launch_uid, pwd, region_override=reg, clan_override=clan, group_id=gid
            ))
            bot_state.account_workers[launch_uid] = task
            bot_state.update_status(resolved_key, "CONNECTING", 0)
            bot_state.log(f"[RESTART] Restarted bot worker for UID {launch_uid}", "info")
            return aiohttp.web.json_response({"ok": True, "message": f"Worker restarted for {launch_uid}"})
        return aiohttp.web.json_response({"ok": False, "error": "Account not found"})
    except Exception as e:
        return aiohttp.web.json_response({"ok": False, "error": str(e)})


# ==================== NATIVE WEB PUSH NOTIFICATIONS ====================
# Web Push uses standard browser Push API + Service Worker + VAPID.
# A generated private key is stored locally on first use. For ephemeral hosts,
# set VAPID_PRIVATE_KEY and VAPID_PUBLIC_KEY as persistent environment vars.

def _push_library_available() -> bool:
    return importlib.util.find_spec("pywebpush") is not None


def _b64url_no_padding(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _get_vapid_key_config() -> dict:
    """Return a stable VAPID key pair, creating a local P-256 key if needed."""
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import ec
    except Exception as exc:
        raise RuntimeError("cryptography is unavailable; install requirements.txt") from exc

    configured_private = (os.environ.get("VAPID_PRIVATE_KEY") or "").strip()
    configured_public = (os.environ.get("VAPID_PUBLIC_KEY") or "").strip()
    key_path = VAPID_PRIVATE_KEY_FILE

    if configured_private:
        candidate = configured_private.replace("\\n", "\n")
        if os.path.isfile(candidate):
            key_path = candidate
        elif "BEGIN" in candidate and "PRIVATE KEY" in candidate:
            key_path = os.path.join(DATA_DIR, "vapid_private_env.pem")
            if not os.path.exists(key_path) or open(key_path, "r", encoding="utf-8").read() != candidate:
                with open(key_path, "w", encoding="utf-8") as key_file:
                    key_file.write(candidate.rstrip() + "\n")
                try:
                    os.chmod(key_path, 0o600)
                except OSError:
                    pass
        else:
            raise RuntimeError("VAPID_PRIVATE_KEY must be a PEM private key or a readable PEM file path")
    elif not os.path.exists(key_path):
        private_key = ec.generate_private_key(ec.SECP256R1())
        pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        try:
            fd = os.open(key_path, flags, 0o600)
        except FileExistsError:
            fd = None  # Another worker generated the key first.
        if fd is not None:
            with os.fdopen(fd, "wb") as key_file:
                key_file.write(pem)
    else:
        try:
            os.chmod(key_path, 0o600)
        except OSError:
            pass

    try:
        with open(key_path, "rb") as key_file:
            private_key = serialization.load_pem_private_key(key_file.read(), password=None)
        public_bytes = private_key.public_key().public_bytes(
            encoding=serialization.Encoding.X962,
            format=serialization.PublicFormat.UncompressedPoint,
        )
    except Exception as exc:
        raise RuntimeError("VAPID private key is invalid; run generate_vapid_keys.py and set the Railway variables") from exc

    derived_public = _b64url_no_padding(public_bytes)
    if configured_public and configured_public.strip() != derived_public:
        raise RuntimeError("VAPID_PUBLIC_KEY does not match VAPID_PRIVATE_KEY")
    return {
        "private_key_path": key_path,
        "public_key": derived_public,
        "subject": (os.environ.get("VAPID_SUBJECT") or "mailto:admin@matrix-cheats.xyz").strip(),
    }


def _push_owner_key(username: Any) -> str:
    raw = str(username or "").strip()
    if raw.casefold() in {"admin", "__admin__"}:
        return "__admin__"
    return raw.casefold()


def _normalise_push_registry(value: Any) -> dict:
    """Merge legacy mixed-case account keys and duplicate endpoints safely."""
    if not isinstance(value, dict):
        return {}
    merged: dict = {}
    for owner, raw_entries in value.items():
        key = _push_owner_key(owner)
        if not key:
            continue
        if isinstance(raw_entries, dict) and raw_entries.get("endpoint"):
            entries = [raw_entries]
        elif isinstance(raw_entries, list):
            entries = raw_entries
        else:
            continue
        bucket = merged.setdefault(key, {})
        for item in entries:
            if not isinstance(item, dict):
                continue
            endpoint = str(item.get("endpoint") or "").strip()
            if not endpoint:
                continue
            previous = bucket.get(endpoint)
            try:
                new_sync = float(item.get("last_sync") or item.get("created") or 0)
                old_sync = float((previous or {}).get("last_sync") or (previous or {}).get("created") or 0)
            except (TypeError, ValueError):
                new_sync, old_sync = 0.0, 0.0
            if previous is None or new_sync >= old_sync:
                bucket[endpoint] = item
    return {owner: list(entries.values())[-8:] for owner, entries in merged.items() if entries}


def _load_push_subscriptions() -> dict:
    value = _load_json_file(PUSH_SUBSCRIPTIONS_FILE, {})
    return _normalise_push_registry(value)


def _save_push_subscriptions(value: dict) -> None:
    _save_json_file(PUSH_SUBSCRIPTIONS_FILE, _normalise_push_registry(value))


def _push_entries_for_account(username: Any, registry: Optional[dict] = None) -> list:
    """Return endpoint-deduplicated subscriptions regardless of old key casing."""
    key = _push_owner_key(username)
    source = _normalise_push_registry(registry if registry is not None else _load_push_subscriptions())
    rows = source.get(key, [])
    unique = {}
    for item in rows if isinstance(rows, list) else []:
        endpoint = str(item.get("endpoint") or "").strip() if isinstance(item, dict) else ""
        if endpoint:
            unique[endpoint] = item
    return list(unique.values())


def _load_user_notifications() -> list:
    value = _load_json_file(USER_NOTIFICATIONS_FILE, [])
    return value if isinstance(value, list) else []


def _save_user_notifications(value: list) -> None:
    _save_json_file(USER_NOTIFICATIONS_FILE, value[-10000:])


def _load_push_history() -> list:
    value = _load_json_file(PUSH_HISTORY_FILE, [])
    return value if isinstance(value, list) else []


def _save_push_history(value: list) -> None:
    _save_json_file(PUSH_HISTORY_FILE, value[-300:])


def _valid_push_subscription(subscription: Any) -> bool:
    if not isinstance(subscription, dict):
        return False
    endpoint = str(subscription.get("endpoint") or "")
    parsed = urlparse(endpoint)
    host = (parsed.hostname or "").lower().rstrip(".")
    allowed_hosts = (
        "fcm.googleapis.com",
        "push.services.mozilla.com",
        "updates.push.services.mozilla.com",
        "push.apple.com",
        "web.push.apple.com",
        "notify.windows.com",
        "wns.windows.com",
        "push.microsoft.com",
    )
    allowed_host = any(host == domain or host.endswith("." + domain) for domain in allowed_hosts)
    keys = subscription.get("keys") if isinstance(subscription.get("keys"), dict) else {}
    p256dh = str(keys.get("p256dh") or "")
    auth = str(keys.get("auth") or "")
    if not (parsed.scheme == "https" and allowed_host and len(endpoint) <= 3000):
        return False
    if not (20 <= len(p256dh) <= 200 and 8 <= len(auth) <= 100):
        return False
    try:
        p_raw = base64.urlsafe_b64decode(p256dh + "=" * ((4 - len(p256dh) % 4) % 4))
        a_raw = base64.urlsafe_b64decode(auth + "=" * ((4 - len(auth) % 4) % 4))
        return len(p_raw) == 65 and len(a_raw) == 16
    except Exception:
        return False


async def serve_service_worker(request):
    path = os.path.join(ASSETS_DIR, "sw.js")
    if not os.path.isfile(path):
        return aiohttp.web.Response(status=404, text="Service worker not found")
    with open(path, "r", encoding="utf-8") as f:
        body = f.read()
    return aiohttp.web.Response(
        text=body,
        content_type="application/javascript",
        headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Service-Worker-Allowed": "/"},
    )


async def api_push_public_key(request):
    try:
        config = _get_vapid_key_config()
        return aiohttp.web.json_response({
            "ok": True,
            "enabled": _push_library_available(),
            "public_key": config["public_key"],
            "message": "Web Push is ready" if _push_library_available() else "Install dependencies with pip install -r requirements.txt",
        })
    except Exception as exc:
        return aiohttp.web.json_response({"ok": False, "enabled": False, "error": str(exc)}, status=503)


async def api_push_subscribe(request):
    session = _current_user(request)
    if not session:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"}, status=401,
                                        headers={"Cache-Control": "no-store"})
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400,
                                        headers={"Cache-Control": "no-store"})
    subscription = body.get("subscription") if isinstance(body, dict) else None
    if not _valid_push_subscription(subscription):
        return aiohttp.web.json_response({"ok": False, "error": "Invalid browser push subscription"}, status=400,
                                        headers={"Cache-Control": "no-store"})

    # Admin Panel uses this endpoint too. Store admin devices in a dedicated
    # bucket rather than treating the admin session as a customer account.
    is_admin_session = bool(session.get("is_admin"))
    username = "__admin__" if is_admin_session else str(session.get("username") or "").strip().casefold()
    if not username or (not is_admin_session and username in {"admin", "__admin__"}):
        return aiohttp.web.json_response({"ok": False, "error": "A valid signed-in account is required"}, status=403,
                                        headers={"Cache-Control": "no-store"})

    endpoint = str(subscription.get("endpoint") or "").strip()
    subscriptions = _load_push_subscriptions()
    current = _push_entries_for_account(username, subscriptions)
    previous = next((item for item in current if str(item.get("endpoint") or "") == endpoint), {})

    # A browser endpoint belongs to exactly one account at a time. Re-login as
    # another user moves that browser subscription to the newly authenticated account.
    for owner, entries in list(subscriptions.items()):
        if owner == username:
            continue
        subscriptions[owner] = [item for item in entries if str(item.get("endpoint") or "") != endpoint]
        if not subscriptions[owner]:
            subscriptions.pop(owner, None)

    current = [item for item in current if str(item.get("endpoint") or "") != endpoint]
    current.append({
        "endpoint": endpoint,
        "keys": {"p256dh": str(subscription["keys"]["p256dh"]), "auth": str(subscription["keys"]["auth"])},
        "created": float(previous.get("created") or time.time()),
        "last_sync": time.time(),
        "user_agent": str(body.get("user_agent") or previous.get("user_agent") or "")[:300],
    })
    subscriptions[username] = current[-8:]
    _save_push_subscriptions(subscriptions)
    saved_devices = sum(1 for item in subscriptions.get(username, []) if _valid_push_subscription(item))
    _audit_event("Push device subscription saved", request, actor=username, category="notification",
                 details={"saved_devices": saved_devices})
    return aiohttp.web.json_response({"ok": True, "username": username, "devices": saved_devices,
                                      "saved": True, "owner_key": username}, headers={"Cache-Control": "no-store"})


async def api_push_unsubscribe(request):
    session = _current_user(request)
    if not session:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"}, status=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    if not isinstance(body, dict):
        body = {}
    username = "__admin__" if session.get("is_admin") else _push_owner_key(session.get("username"))
    endpoint = str(body.get("endpoint") or "").strip()
    subscriptions = _load_push_subscriptions()
    entries = _push_entries_for_account(username, subscriptions)
    if endpoint:
        entries = [item for item in entries if str(item.get("endpoint") or "") != endpoint]
    else:
        entries = []
    subscriptions.pop(username, None)
    if entries:
        subscriptions[username] = entries[-8:]
    _save_push_subscriptions(subscriptions)
    return aiohttp.web.json_response({"ok": True, "devices": len(entries)}, headers={"Cache-Control": "no-store"})


async def api_user_notifications(request):
    session = _current_user(request)
    if not session:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"}, status=401)
    username = str(session.get("username") or "")
    rows = [item for item in _load_user_notifications() if item.get("username") == username]
    rows.sort(key=lambda item: item.get("created", 0), reverse=True)
    subscriptions = _push_entries_for_account(username)
    unread_count = sum(1 for item in rows if not item.get("read", False))
    summary_only = request.query.get("summary") == "1"
    return aiohttp.web.json_response({
        "ok": True,
        "notifications": [] if summary_only else rows[:100],
        "unread_count": unread_count,
        "push_devices": len(subscriptions),
    })


async def api_user_notifications_read(request):
    session = _current_user(request)
    if not session:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"}, status=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    if not isinstance(body, dict):
        body = {}
    username = str(session.get("username") or "")
    notification_id = str(body.get("id") or "")
    mark_all = bool(body.get("all"))
    rows = _load_user_notifications()
    changed = False
    for item in rows:
        if item.get("username") != username:
            continue
        if mark_all or (notification_id and item.get("id") == notification_id):
            item["read"] = True
            changed = True
    if changed:
        _save_user_notifications(rows)
    return aiohttp.web.json_response({"ok": True})


async def api_admin_push_admin_status(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    items = _load_push_subscriptions().get("__admin__", [])
    return aiohttp.web.json_response({"ok": True, "available": _push_library_available(), "devices": len(items) if isinstance(items, list) else 0})


async def api_admin_push_status(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401,
                                        headers={"Cache-Control": "no-store"})
    users = load_users()
    account_by_key = {
        str(username).strip().casefold(): record
        for username, record in users.items()
        if isinstance(record, dict)
    }
    subscriptions = _normalise_push_registry(_load_push_subscriptions())
    targets = []
    invalid_devices = 0
    orphaned_accounts = 0
    for key, entries in subscriptions.items():
        if not key or key == "__admin__" or not isinstance(entries, list):
            continue
        record = account_by_key.get(key)
        if not record or record.get("is_admin"):
            orphaned_accounts += len(entries)
            continue
        unique = {str(item.get("endpoint") or ""): item for item in entries if isinstance(item, dict) and item.get("endpoint")}
        valid = [item for item in unique.values() if _valid_push_subscription(item)]
        invalid_devices += len(unique) - len(valid)
        if valid:
            targets.append({"username": key, "devices": len(valid)})
    targets.sort(key=lambda item: item["username"])
    vapid_ready = False
    vapid_error = ""
    try:
        _get_vapid_key_config()
        vapid_ready = True
    except Exception as exc:
        vapid_error = str(exc)[:180]
    history = sorted(_load_push_history(), key=lambda item: item.get("created", 0), reverse=True)[:30]
    return aiohttp.web.json_response({
        "ok": True,
        "available": _push_library_available(),
        "vapid_ready": vapid_ready,
        "vapid_error": vapid_error,
        "subscribed_users": len(targets),
        "devices": sum(item["devices"] for item in targets),
        "stored_devices": sum(len(entries) for owner, entries in subscriptions.items() if owner != "__admin__" and isinstance(entries, list)),
        "invalid_devices": invalid_devices,
        "orphaned_devices": orphaned_accounts,
        "users": targets,
        "history": history,
    }, headers={"Cache-Control": "no-store, no-cache, must-revalidate", "Pragma": "no-cache"})


async def _send_one_web_push(subscription: dict, payload: dict, private_key_path: str, subject: str) -> tuple:
    try:
        from pywebpush import webpush_async
        await webpush_async(
            subscription_info=subscription,
            data=json.dumps(payload, ensure_ascii=False),
            vapid_private_key=private_key_path,
            vapid_claims={"sub": subject},
            ttl=86400,
            timeout=12,
        )
        return True, None
    except Exception as exc:
        response = getattr(exc, "response", None)
        status = getattr(response, "status_code", None) or getattr(response, "status", None)
        return False, status


def _schedule_admin_push_notification(title: str, message: str, url: str, notification_id: str) -> None:
    """Dispatch admin security push after the page response path has continued."""
    async def _send():
        try:
            await _send_push_to_account("__admin__", title, message, url, notification_id)
        except Exception as exc:
            print(f"[Security] Admin push delivery failed: {exc}")
    try:
        asyncio.get_running_loop().create_task(_send())
    except RuntimeError:
        # There is normally an active aiohttp loop; retain the Inbox record if not.
        pass


def _create_user_notification(username: str, title: str, message: str, url: str = "/dashboard") -> str:
    notification_id = secrets.token_hex(12)
    rows = _load_user_notifications()
    rows.append({"id": notification_id, "username": str(username), "title": str(title)[:80],
                 "message": str(message)[:500], "url": url if str(url).startswith("/") and not str(url).startswith("//") else "/dashboard",
                 "created": time.time(), "read": False})
    _save_user_notifications(rows)
    return notification_id


async def _send_push_to_account(username: str, title: str, message: str, url: str, notification_id: Optional[str] = None) -> dict:
    """Best-effort Web Push delivery to one account/device group."""
    subscriptions = _load_push_subscriptions()
    owner_key = _push_owner_key(username)
    entries = [item for item in _push_entries_for_account(owner_key, subscriptions) if _valid_push_subscription(item)]
    if not entries or not _push_library_available():
        return {"devices": len(entries) if isinstance(entries, list) else 0, "sent": 0, "failed": 0}
    try:
        config = _get_vapid_key_config()
    except Exception:
        return {"devices": len(entries), "sent": 0, "failed": len(entries)}
    nid = notification_id or secrets.token_hex(12)
    safe_url = str(url or "/dashboard")
    if not safe_url.startswith("/") or safe_url.startswith("//") or "\\" in safe_url:
        safe_url = "/dashboard"
    payload = {"id": nid, "title": str(title)[:80], "body": str(message)[:240], "url": safe_url,
               "icon": "/assets/guild-emblem.png", "badge": "/assets/guild-emblem.png",
               # Collapse the admin alert stream into one tray item while keeping
               # unique IDs in the durable in-app inbox and audit history.
               "tag": "matrix-glory-admin-alerts" if owner_key == "__admin__" else "matrix-glory-" + nid,
               "timestamp": int(time.time() * 1000)}
    results = await asyncio.gather(*[_send_one_web_push(item, payload, config["private_key_path"], config["subject"]) for item in entries], return_exceptions=True)
    sent = 0
    expired = set()
    failed = 0
    for item, result in zip(entries, results):
        if isinstance(result, tuple) and result[0]:
            sent += 1
        else:
            failed += 1
            status = result[1] if isinstance(result, tuple) and len(result) > 1 else None
            if status in (404, 410):
                expired.add(str(item.get("endpoint") or ""))
    if expired:
        subscriptions[owner_key] = [item for item in entries if str(item.get("endpoint") or "") not in expired]
        if not subscriptions[owner_key]:
            subscriptions.pop(owner_key, None)
        _save_push_subscriptions(subscriptions)
    return {"devices": len(entries), "sent": sent, "failed": failed}


async def api_admin_push_send(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400)
    if not isinstance(body, dict):
        return aiohttp.web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400)
    title = str(body.get("title") or "MATRIX GLORY").strip()[:60]
    message = str(body.get("message") or "").strip()[:240]
    target = str(body.get("target") or "all").strip().lower()
    target_user = str(body.get("username") or "").strip().lower()
    url = str(body.get("url") or "/dashboard").strip()[:300]
    if not title or not message:
        return aiohttp.web.json_response({"ok": False, "error": "Title and message are required"}, status=400)
    if not url.startswith("/") or url.startswith("//") or "\\" in url:
        url = "/dashboard"
    users = load_users()
    subscriptions = _load_push_subscriptions()
    users_by_key = {_push_owner_key(name): (name, record) for name, record in users.items() if isinstance(record, dict)}
    if target == "all":
        recipients = [name for name, record in users.items() if not record.get("is_admin")]
        target_label = "All users"
    else:
        match = users_by_key.get(_push_owner_key(target_user))
        if not match or match[1].get("is_admin"):
            return aiohttp.web.json_response({"ok": False, "error": "Choose a valid user"}, status=400)
        recipients = [match[0]]
        target_label = "@" + match[0]

    # Persist every announcement to the in-app inbox even when the optional
    # pywebpush dependency or VAPID configuration is unavailable.
    now = time.time()
    notification_id = secrets.token_hex(12)
    inbox_rows = _load_user_notifications()
    payload = {
        "id": notification_id, "title": title, "body": message, "url": url,
        "icon": "/assets/guild-emblem.png", "badge": "/assets/guild-emblem.png",
        # One stable tag per admin announcement stream helps browsers replace
        # stale notifications instead of accumulating a burst in the tray.
        "tag": "matrix-glory-admin-announcement", "timestamp": int(now * 1000),
    }
    for username in recipients:
        inbox_rows.append({"id": notification_id, "username": username, "title": title,
                           "message": message, "url": url, "created": now, "read": False})
    _save_user_notifications(inbox_rows)

    config = None
    push_error = ""
    if _push_library_available():
        try:
            config = _get_vapid_key_config()
        except Exception as exc:
            push_error = str(exc)[:200]
    else:
        push_error = "Web Push dependency is not installed; announcement was saved to the in-app inbox."

    delivery_jobs = []
    if config:
        for username in recipients:
            entries = _push_entries_for_account(username, subscriptions)
            delivery_jobs.extend((username, item) for item in entries if _valid_push_subscription(item))
        if not delivery_jobs and not push_error:
            push_error = "No valid browser push subscriptions are registered yet. User devices must enable Browser Push in their dashboard Inbox."

    semaphore = asyncio.Semaphore(20)
    async def deliver(entry):
        username, subscription = entry
        async with semaphore:
            ok, status = await _send_one_web_push(subscription, payload, config["private_key_path"], config["subject"])
            return username, subscription.get("endpoint"), ok, status

    results = await asyncio.gather(*(deliver(entry) for entry in delivery_jobs), return_exceptions=False) if delivery_jobs else []
    sent = sum(1 for item in results if item[2])
    failed = len(results) - sent
    removed_endpoints = {item[1] for item in results if not item[2] and item[3] in (404, 410)}
    if removed_endpoints:
        for username, entries in list(subscriptions.items()):
            subscriptions[username] = [item for item in entries if item.get("endpoint") not in removed_endpoints]
            if not subscriptions[username]:
                subscriptions.pop(username, None)
        _save_push_subscriptions(subscriptions)

    history = _load_push_history()
    history.append({"id": notification_id, "title": title, "message": message, "url": url,
                    "target": target_label, "recipients": len(recipients), "devices": len(delivery_jobs),
                    "sent": sent, "failed": failed, "created": now, "inbox_saved": len(recipients),
                    "push_error": push_error})
    _save_push_history(history)
    _audit_event("Admin announcement sent", request, actor="__admin__", category="admin_action",
                 details={"target": target_label, "recipients": len(recipients), "push_sent": sent, "push_failed": failed})
    return aiohttp.web.json_response({"ok": True, "recipients": len(recipients), "devices": len(delivery_jobs),
                                      "sent": sent, "failed": failed, "inbox_saved": len(recipients),
                                      "push_error": push_error})


# User Auth APIs
async def api_register(request):
    ip = _get_client_ip(request)
    if _is_device_banned(_presence_cookie_key(request)):
        return aiohttp.web.json_response({"ok": False, "banned": True, "error": "This browser/device is permanently blocked from creating accounts on MATRIX GLORY."}, status=403, headers={"Cache-Control": "no-store"})
    if _is_site_ip_banned(ip):
        return aiohttp.web.json_response({"ok": False, "error": "This network address is blocked from creating or accessing accounts."}, status=403)
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid request"}, status=400)
    try:
        await deployment_integrations.validate_turnstile(str(body.get("turnstile_token", "")), ip, "auth")
    except deployment_integrations.IntegrationError as exc:
        _audit_event("Cloudflare verification rejected registration", request, actor="anonymous", category="security", details={"reason": str(exc)[:160]})
        return aiohttp.web.json_response({"ok": False, "error": str(exc)}, status=403)
    u = str(body.get("username", "")).strip().lower()
    p = str(body.get("password", "")).strip()
    if not u or len(u) < 3 or len(u) > 32 or not re.fullmatch(r"[a-z0-9_.-]+", u) or len(p) < 4 or u in {"admin", "__admin__"}:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid username or password"})
    users = load_users()
    if u in users:
        return aiohttp.web.json_response({"ok": False, "error": "Username already exists"})
    users[u] = {
        "password": _hash_password(p),
        "is_admin": False,
        "credits": 0,
        "guilds": [],
        "created": time.time(),
        "registered_ip": ip,
        "registered_user_agent": str(request.headers.get("User-Agent", "") or "")[:500],
        "last_login_ip": ip,
        "last_login_user_agent": str(request.headers.get("User-Agent", "") or "")[:500],
        "last_login": time.time(),
    }
    save_users(users)
    _audit_event("Account registered", request, actor=u, category="authentication", details={"username": u})
    token = _make_session_token()
    _sessions[token] = {"username": u, "is_admin": False, "created": time.time()}
    response = aiohttp.web.json_response({"ok": True, "signed_in": True})
    device_key = _presence_cookie_key(request) or secrets.token_urlsafe(32)
    _record_presence_for_device(u, request, device_key)
    _set_presence_device_cookie(response, request, device_key)
    _set_admin_session_cookie(response, request, token)
    return response


async def api_login(request):
    ip = _get_client_ip(request)
    if _is_device_banned(_presence_cookie_key(request)):
        return aiohttp.web.json_response({"ok": False, "banned": True, "error": "This browser/device is permanently blocked from MATRIX GLORY."}, status=403, headers={"Cache-Control": "no-store"})
    if _is_site_ip_banned(ip):
        return aiohttp.web.json_response({"ok": False, "error": "This IP address is blocked from accessing MATRIX GLORY."}, status=403)
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid request"}, status=400)
    try:
        await deployment_integrations.validate_turnstile(str(body.get("turnstile_token", "")), ip, "auth")
    except deployment_integrations.IntegrationError as exc:
        _audit_event("Cloudflare verification rejected sign-in", request, actor="anonymous", category="security", details={"reason": str(exc)[:160]})
        return aiohttp.web.json_response({"ok": False, "error": str(exc)}, status=403)
    u = str(body.get("username", "")).strip().lower()
    p = str(body.get("password", "")).strip()
    users = load_users()
    user_rec = users.get(u)
    if not user_rec or user_rec.get("password") != _hash_password(p):
        _audit_event("Failed customer sign-in", request, actor=u or "anonymous", category="authentication", details={"username": u})
        return aiohttp.web.json_response({"ok": False, "error": "Invalid credentials"})
    if user_rec.get("device_ban"):
        _audit_event("Blocked sign-in: permanent device/account block", request, actor=u, category="security", details={"reason": str((user_rec.get("device_ban") or {}).get("reason") or "Device ban")[:200]})
        return aiohttp.web.json_response({"ok": False, "banned": True, "error": "This account is permanently blocked by the site administrator."}, status=403)
    if user_rec.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Admin accounts must use the authorized owner unlock page."}, status=403)
    ban = user_rec.get("ban") or {}
    if ban:
        if ban.get("type") == "permanent" or float(ban.get("until") or 0) > time.time():
            until = "permanently" if ban.get("type") == "permanent" else datetime.fromtimestamp(float(ban.get("until") or 0)).strftime("%Y-%m-%d %H:%M")
            _audit_event("Blocked sign-in: account ban", request, actor=u, category="security", details={"reason": str(ban.get("reason") or "")[:200]})
            return aiohttp.web.json_response({"ok": False, "error": f"This account is suspended {until}. Reason: {str(ban.get('reason') or 'No reason provided')[:200]}"}, status=403)
        user_rec.pop("ban", None)
    user_rec["last_login"] = time.time()
    user_rec["last_login_ip"] = ip
    user_rec["last_login_user_agent"] = str(request.headers.get("User-Agent", "") or "")[:500]
    save_users(users)
    tok = _make_session_token()
    _sessions[tok] = {"username": u, "is_admin": False, "created": time.time()}
    _audit_event("Customer signed in", request, actor=u, category="authentication", details={"username": u})
    response = aiohttp.web.json_response({"ok": True})
    device_key = _presence_cookie_key(request) or secrets.token_urlsafe(32)
    _record_presence_for_device(u, request, device_key)
    _set_presence_device_cookie(response, request, device_key)
    _set_admin_session_cookie(response, request, tok)
    return response


async def api_logout(request):
    tok = request.cookies.get("session")
    if tok and tok in _sessions:
        del _sessions[tok]
    resp = aiohttp.web.json_response({"ok": True})
    resp.del_cookie("session")
    return resp


async def api_me(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not authenticated"})
    users = load_users()
    user_rec = users.get(s["username"], {})
    if user_rec.get("device_ban") or _is_device_banned(_presence_cookie_key(request)):
        for token, session_data in list(_sessions.items()):
            if session_data.get("username") == s.get("username"):
                _sessions.pop(token, None)
        return aiohttp.web.json_response({"ok": False, "banned": True, "error": "Account/device access is permanently blocked."}, status=403)
    ban = user_rec.get("ban") or {}
    if ban and (ban.get("type") == "permanent" or float(ban.get("until") or 0) > time.time()):
        for token, session_data in list(_sessions.items()):
            if session_data.get("username") == s.get("username"):
                _sessions.pop(token, None)
        return aiohttp.web.json_response({"ok": False, "error": "Account suspended"}, status=403)
    return aiohttp.web.json_response({
        "ok": True,
        "username": s["username"],
        "is_admin": s.get("is_admin", False),
        "credits": user_rec.get("credits", 0),
        "guilds": user_rec.get("guilds", []),
    })


async def api_public_config(request):
    settings = load_site_settings()
    return aiohttp.web.json_response({
        "ok": True,
        "payment_id": settings["payment_id"],
        "whatsapp_url": settings.get("whatsapp_url", ""),
        "telegram_url": settings.get("telegram_url", ""),
        "turnstile_enabled": bool(deployment_integrations.cloudflare_config().get("site_key") and deployment_integrations.cloudflare_config().get("secret_key")),
        "turnstile_site_key": deployment_integrations.cloudflare_config().get("site_key", ""),
        "regions": [
            {"code": code, "label": label}
            for code, label in REGION_OPTIONS.items()
            if code in settings["enabled_regions"]
        ],
    })


async def api_user_create_coupon(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    body = await request.json()
    try:
        credits = int(body.get("credits", 0))
    except (TypeError, ValueError):
        credits = 0
    if credits < 1 or credits > 100:
        return aiohttp.web.json_response({"ok": False, "error": "Choose between 1 and 100 credits"})
    users = load_users()
    user = users.get(s["username"])
    if not user or int(user.get("credits", 0)) < credits:
        return aiohttp.web.json_response({"ok": False, "error": "Not enough credits"})
    coupons = load_coupons()
    code = _generate_premium_coupon_code(coupons)
    user["credits"] = int(user.get("credits", 0)) - credits
    coupons[code] = {
        "credits": credits,
        "created": time.time(),
        "created_by": s["username"],
        "max_uses": 1,
        "used_count": 0,
        "used_by": None,
    }
    save_users(users)
    save_coupons(coupons)
    return aiohttp.web.json_response({"ok": True, "code": code, "credits": credits, "new_balance": user["credits"]})


async def api_user_coupon_history(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    username = s["username"]
    rows = [
        {"code": code, **item}
        for code, item in load_coupons().items()
        if str(item.get("created_by") or "") == username
    ]
    rows.sort(key=lambda item: item.get("created", 0), reverse=True)
    return aiohttp.web.json_response({"ok": True, "coupons": rows[:50]})


async def api_user_payment_create(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    body = await request.json()
    try:
        credits = int(body.get("credits", 0))
    except (TypeError, ValueError):
        credits = 0
    order_id = str(body.get("order_id", "")).strip()
    if credits < 1 or credits > 500:
        return aiohttp.web.json_response({"ok": False, "error": "Choose between 1 and 500 credits"})
    if len(order_id) < 6 or len(order_id) > 100:
        return aiohttp.web.json_response({"ok": False, "error": "Enter a valid Binance Pay order ID"})
    settings = load_site_settings()
    if not settings["payment_id"]:
        return aiohttp.web.json_response({"ok": False, "error": "Binance ID (BUID), email or phone is not configured yet. Contact support."})
    payments = load_payments()
    if any(str(item.get("order_id", "")).strip().lower() == order_id.lower() for item in payments):
        return aiohttp.web.json_response({"ok": False, "error": "This Binance order ID has already been submitted"})
    payment = {
        "id": secrets.token_hex(10),
        "username": s["username"],
        "credits": credits,
        "amount_usdt": round(float(credits), 2),
        "order_id": order_id,
        "payment_id": settings["payment_id"],
        "status": "pending",
        "note": "Payment submitted. Waiting for admin approval.",
        "created": time.time(),
    }
    payments.append(payment)
    save_payments(payments)
    admin_message = f"@{s['username']} submitted {credits} credits ({payment['amount_usdt']:.2f} USDT). Tap to review and verify."
    admin_push = await _send_push_to_account("__admin__", "New Payment Request", admin_message, "/admin-panel#page-payments", payment["id"])
    payment["admin_alert_sent"] = int(admin_push.get("sent", 0))
    return aiohttp.web.json_response({"ok": True, "payment": payment, "admin_alert": admin_push})


async def api_user_transactions(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    rows = [item for item in load_payments() if item.get("username") == s["username"]]
    rows.sort(key=lambda item: item.get("created", 0), reverse=True)
    user = load_users().get(s["username"], {})
    return aiohttp.web.json_response(
        {
            "ok": True,
            "transactions": rows,
            "credits_balance": int(user.get("credits", 0)),
            "server_time": time.time(),
        },
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Expires": "0",
        },
    )


async def api_user_support_create(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    body = await request.json()
    category = str(body.get("category", "other")).strip().lower()
    subject = str(body.get("subject", "")).strip()
    description = str(body.get("description", "")).strip()
    if category not in ("payment", "squad", "other"):
        return aiohttp.web.json_response({"ok": False, "error": "Choose a valid support category"})
    if not subject or len(subject) > 120:
        return aiohttp.web.json_response({"ok": False, "error": "Subject is required (maximum 120 characters)"})
    if not description or len(description) > 2000:
        return aiohttp.web.json_response({"ok": False, "error": "Describe the problem (maximum 2000 characters)"})
    tickets = load_support_tickets()
    if any(t.get("username") == s["username"] and t.get("status") in ("open", "in_review") for t in tickets):
        return aiohttp.web.json_response({"ok": False, "error": "You already have an open support ticket. Wait for it to be resolved."})
    ticket = {
        "id": secrets.token_hex(10),
        "username": s["username"],
        "category": category,
        "subject": subject,
        "description": description,
        "status": "open",
        "created": time.time(),
        "admin_reply": "",
    }
    if category == "payment":
        order_id = str(body.get("order_id", "")).strip()
        owned = any(p.get("username") == s["username"] and str(p.get("order_id", "")).lower() == order_id.lower()
                    for p in load_payments())
        if not order_id or not owned:
            return aiohttp.web.json_response({"ok": False, "error": "Choose a valid Binance Pay order ID from your transactions"})
        ticket["order_id"] = order_id
    elif category == "squad":
        squad_id = str(body.get("squad_id", "")).strip()
        squad_status = str(body.get("squad_status", "")).strip().lower()
        users = load_users()
        user = users.get(s["username"], {})
        owned_ids = {str(g.get("clan_id") or g.get("guild_id") or "") for g in user.get("guilds", [])}
        if not squad_id or squad_id not in owned_ids:
            return aiohttp.web.json_response({"ok": False, "error": "Choose one of your squads"})
        if squad_status not in ("offline", "running", "stopped", "paused"):
            return aiohttp.web.json_response({"ok": False, "error": "Choose the squad status"})
        ticket["squad_id"] = squad_id
        ticket["squad_status"] = squad_status
    tickets.append(ticket)
    save_support_tickets(tickets)
    return aiohttp.web.json_response({"ok": True, "ticket": ticket})


async def api_user_support_list(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    rows = [ticket for ticket in load_support_tickets() if ticket.get("username") == s["username"]]
    rows.sort(key=lambda item: item.get("created", 0), reverse=True)
    return aiohttp.web.json_response({"ok": True, "tickets": rows})


async def api_redeem(request):
    session = _current_user(request)
    if not session:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"}, status=401)
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400)
    code = str((body or {}).get("code", "")).strip().upper()
    device_key = _presence_cookie_key(request) or secrets.token_urlsafe(32)
    ip = _get_client_ip(request)
    ip_hash = _coupon_identity_hash("ip", ip)
    device_hash = _coupon_identity_hash("device", device_key)
    result = _redeem_coupon_atomic(code, session["username"], ip_hash, device_hash)
    response = aiohttp.web.json_response(result, status=200 if result.get("ok") else 400,
                                         headers={"Cache-Control": "no-store"})
    if not _presence_cookie_key(request):
        _set_presence_device_cookie(response, request, device_key)
    return response


async def api_start_guild(request):
    session = _current_user(request)
    if not session:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"}, status=401)
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400)
    if not isinstance(body, dict):
        return aiohttp.web.json_response({"ok": False, "error": "Invalid launch request"}, status=400)
    guild_id = str(body.get("clan_id") or body.get("guild_id", "")).strip()
    try:
        count = int(body.get("count", 4))
    except (TypeError, ValueError):
        count = 0
    region = str(body.get("region", "BD")).upper()
    if count != 4:
        return aiohttp.web.json_response({"ok": False, "error": "A launch always contains exactly 4 bots"}, status=400)
    settings = load_site_settings()
    if settings.get("use_saved_accounts"):
        try:
            pool_stats = _saved_guest_account_pool_stats()
        except Exception as exc:
            return aiohttp.web.json_response({"ok": False, "error": f"Saved account mode is unavailable: {exc}"}, status=503)
        if pool_stats["available"] < 4:
            return aiohttp.web.json_response({"ok": False, "error": f"Only {pool_stats['available']} saved accounts are available. Four unused accounts are required; no credit was deducted."}, status=409)
    if region not in settings["enabled_regions"]:
        return aiohttp.web.json_response({"ok": False, "error": "This region is currently unavailable"}, status=400)
    if not guild_id or len(guild_id) > 32 or not re.fullmatch(r"[A-Za-z0-9_-]+", guild_id):
        return aiohttp.web.json_response({"ok": False, "error": "Enter a valid Guild / Clan ID"}, status=400)
    if bot_state.creating:
        return aiohttp.web.json_response({"ok": False, "error": "Another squad launch is already in progress. Wait a moment and retry."}, status=409)
    username = str(session.get("username") or "").strip().lower()
    launch_time = time.time()
    launch_ip = _get_client_ip(request)
    launch_ua = str(request.headers.get("User-Agent", "") or "")[:500]
    launch_id = secrets.token_hex(8)
    launch_record = {
        "launch_id": launch_id, "guild_id": guild_id, "clan_id": guild_id,
        "guild_name": str(body.get("guild_name") or "")[:80],
        "count": 4, "requested_count": 4, "region": region,
        "status": "started", "at": launch_time,
        "source_ip": "" if _is_owner_ip(launch_ip) else launch_ip,
        "user_agent": launch_ua,
    }
    created, result = _create_launch_and_debit_credit(username, launch_record)
    if not created:
        return aiohttp.web.json_response({"ok": False, "error": result.get("error", "Launch could not be started")}, status=400)
    _audit_event("Guild launch requested", request, actor=username, category="launch",
                 details={"launch_id": launch_id, "guild_id": guild_id, "region": region, "bot_count": 4, "credit_cost": 1})
    bot_state.creating = True
    try:
        asyncio.create_task(create_four_accounts(region, guild_id, count, "MTX", owner_username=username, launch_id=launch_id))
    except Exception:
        bot_state.creating = False
        refund_result = _fail_launch_and_refund(username, launch_id, "Could not schedule the squad launch task.", [],
                                                [{"name": "launch task scheduling", "passed": False}])
        return aiohttp.web.json_response({"ok": False, "error": "Launch could not be scheduled; credit refund " + ("verified" if refund_result.get("refunded") else "requires review")}, status=500)
    return aiohttp.web.json_response({"ok": True, "launch_id": launch_id, "credits_left": result["credits_left"]},
                                     headers={"Cache-Control": "no-store"})


async def api_teams(request):
    session = _current_user(request)
    teams = load_all_team_files()
    if session and not session.get("is_admin"):
        teams = _teams_visible_to_session(teams, session)
    hist = _load_clan_history()
    now = time.time()
    refresh_clans = set()
    for t in teams:
        cid = str(t.get("clan_id") or "")
        reg = str(t.get("region") or "BD").upper()
        if not cid:
            continue
        cached_c = _clan_info_cache.get(cid)
        ch_rec_pre = hist.get(cid, {})
        if not cached_c or not ch_rec_pre.get("last_sync_ok") or (now - float(cached_c.get("ts") or 0)) >= _CLAN_CACHE_TTL:
            refresh_clans.add((cid, reg))

    if refresh_clans:
        # Keep the My Guilds response fast: serve the latest cached snapshot now,
        # and refresh stale guilds in the background. A per-guild job registry
        # below prevents every dashboard poll from queuing duplicate requests.
        for clan_id, clan_region in refresh_clans:
            _schedule_clan_refresh(clan_id, clan_region)
        hist = _load_clan_history()
        now = time.time()

    enriched = []
    for t in teams:
        t_copy = dict(t)
        t_copy.pop("owner_username", None)
        cid = str(t.get("clan_id") or "")
        reg = str(t.get("region") or "BD").upper()
        cached_c = _clan_info_cache.get(cid)
        c_data = dict((cached_c or {}).get("data") or hist.get(cid, {}).get("last_info") or {})
        ch_rec = hist.get(cid, {})
        member_glory_map = ch_rec.get("member_glory", {})
        init_member_glory_map = ch_rec.get("initial_member_glory", {})
        member_glory_seen_at = ch_rec.get("member_glory_seen_at", {}) if isinstance(ch_rec.get("member_glory_seen_at"), dict) else {}

        bots_live = []
        active_list = []
        played_list = []
        total_exp_gained = 0
        group_member_glory = 0
        group_member_gained = 0
        alive = 0
        for a in t.get("accounts", []):
            auid = str(a.get("uid", ""))
            gid = str(a.get("account_id", "") or auid)
            # A bot can be referenced by its generator/auth UID or its in-game UID.
            # Merge both records because older launches can leave legacy aliases
            # with counters on only one side of the mapping.
            live_records = []
            for alias in (auid, gid):
                rec = bot_state.get_account(alias)
                if rec and all(rec is not item for item in live_records):
                    live_records.append(rec)
            live = {}
            for rec in sorted(live_records, key=lambda item: float(item.get("updated_at", 0) or 0)):
                live.update(rec)
            persisted_matches = _get_persisted_bot_match_count(auid, gid, live.get("uid"), live.get("auth_uid"))
            am = max([int(rec.get("active_matches", 0) or 0) for rec in live_records] or [0])
            mp = max(
                [int(rec.get("matches_played", 0) or 0) for rec in live_records]
                + [int(rec.get("matches", 0) or 0) for rec in live_records]
                + [persisted_matches, 0]
            )
            live["active_matches"] = am
            live["matches"] = mp
            live["matches_played"] = mp
            st = str(live.get("status") or "CONNECTING").upper()
            paused = bool(live.get("is_paused") or st == "PAUSED")
            gx = int(live.get("gained_exp", 0) or 0)
            # Match the game UID and generator/auth UID consistently across
            # dashboard, launch history, and administrator summaries.
            glory = _member_glory_snapshot(a, live, member_glory_map, init_member_glory_map, member_glory_seen_at)
            matched_key = glory["matched_key"]
            init_key = glory["baseline_key"]
            in_guild = bool(glory["available"])
            mg = int(glory["current"])
            # A first successful sync establishes the baseline; do not count
            # the account's lifetime glory as newly gained in this session.
            # A baseline of exactly zero is valid.  Testing `img > 0` used to
            # suppress all gain for bots whose first guild contribution was 0.
            glory_available = bool(glory["available"])
            gain_baseline_available = bool(glory["gain_available"])
            mg_gain = int(glory["gained"])
            if glory_available:
                group_member_glory += mg
            if glory_available and gain_baseline_available:
                group_member_gained += mg_gain
            if not paused and any(k in st for k in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "JOINING", "CONNECTING")):
                alive += 1
            active_list.append(am)
            played_list.append(mp)
            total_exp_gained += gx
            bots_live.append({
                "uid": str(live.get("uid") or gid),
                "auth_uid": auid,
                "nickname": live.get("nickname") or a.get("nickname") or f"MTX_{auid[-4:]}",
                "status": st,
                "is_paused": paused,
                "active_matches": am,
                "matches_played": mp,
                "matches": mp,
                "level": int(live.get("level") or a.get("level") or 2),
                "exp": int(live.get("exp") or a.get("exp") or 48),
                "gained_exp": gx,
                "clan_glory": mg,
                "gained_glory": mg_gain,
                "glory_available": glory_available,
                "glory_gain_available": bool(glory_available and gain_baseline_available),
                "in_guild": in_guild,
                "last_match_time": live.get("last_match_time") or "Ready",
            })

        # 4 bots share 1 squad match -> deduplicate squad active/done counts using max across squad bots
        active_matches = max(active_list) if active_list else 0
        matches_played = max(played_list) if played_list else 0

        cur_t = int(c_data.get("total_glory", 0) or 0)
        cur_w = int(c_data.get("weekly_glory", 0) or 0)
        init_t = int(ch_rec.get("initial_total_glory") or cur_t or 0)
        init_w = _resolve_weekly_baseline(ch_rec, cur_t, cur_w)
        locked_w = bool(ch_rec.get("weekly_baseline_locked"))
        c_summary = {
            "clan_id": cid,
            "clan_name": c_data.get("clan_name") or f"Guild {cid}",
            "level": int(c_data.get("level", 1) or 1),
            "slogan": str(c_data.get("slogan") or ""),
            "captain_uid": int(c_data.get("captain_uid", 0) or 0),
            "member_count": int(c_data.get("member_count", 0) or 0),
            "capacity": int(c_data.get("capacity", 55) or 55),
            "region": str(c_data.get("region") or reg),
            "total_glory": cur_t,
            "weekly_glory": cur_w,
            "initial_total_glory": init_t,
            "initial_weekly_glory": init_w,
            "weekly_baseline_locked": locked_w,
            "total_gained": max(0, cur_t - init_t) if init_t > 0 else 0,
            "weekly_gained": max(0, cur_w - init_w) if (locked_w or init_w > 0 or (init_t > 0 and cur_t >= init_t)) else 0,
            "history": ch_rec.get("history", [])[-2200:],
            "sync_ok": bool(c_data.get("sync_ok", ch_rec.get("last_sync_ok", False))),
            "updated_at": int(c_data.get("updated_at") or ch_rec.get("last_sync_at") or 0),
        }

        squad_gid = str(t.get("group_id") or cid or "default")
        matched_cnt = sum(1 for b in bots_live if b.get("in_guild"))
        t_copy["group_id"] = squad_gid
        t_copy["clan_name"] = c_summary["clan_name"]
        t_copy["clan_info"] = c_summary
        # Squad total is the sum of the four bot member contributions from the
        # latest successful clan-member sync. Guild total is kept separately.
        t_copy["group_glory"] = group_member_glory
        t_copy["group_glory_gained"] = group_member_gained
        t_copy["group_glory_available_count"] = sum(1 for b in bots_live if b.get("glory_available"))
        t_copy["group_glory_gain_available_count"] = sum(1 for b in bots_live if b.get("glory_gain_available"))
        t_copy["group_glory_bot_count"] = len(bots_live)
        t_copy["group_glory_complete"] = bool(bots_live) and all(b.get("glory_available") for b in bots_live)
        t_copy["glory_sync_updated_at"] = int(c_summary.get("updated_at", 0) or 0)
        t_copy["guild_members_matched"] = matched_cnt
        t_copy["clan_total_glory"] = int(c_summary.get("total_glory", 0) or 0)
        t_copy["clan_weekly_glory"] = int(c_summary.get("weekly_glory", 0) or 0)
        t_copy["clan_sync_ok"] = bool(c_summary.get("sync_ok", False))
        t_copy["clan_updated_at"] = int(c_summary.get("updated_at", 0) or 0)
        t_copy["bots_live"] = bots_live
        t_copy["alive_bots"] = alive
        t_copy["active_matches"] = active_matches
        t_copy["matches_played"] = matches_played
        t_copy["matches"] = matches_played
        t_copy["total_gained_exp"] = total_exp_gained
        t_copy["uptime_seconds"] = max(1, int(now - max(float(t.get("created_at") or bot_state.start_time), bot_state.start_time)))
        enriched.append(t_copy)

    return aiohttp.web.json_response(
        {"ok": True, "teams": enriched, "max_concurrent_matches": br_engine.MAX_CONCURRENT_MATCHES},
        headers={"Cache-Control": "no-store, max-age=0", "Pragma": "no-cache", "Expires": "0"},
    )


async def api_team_delete(request):
    session = _current_user(request)
    if not session:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"}, status=401)
    body = await request.json()
    group_id = str(body.get("group_id") or "").strip()
    clan_id = str(body.get("clan_id") or "").strip()
    if not group_id and not clan_id:
        return aiohttp.web.json_response({"ok": False, "error": "group_id or clan_id required"})
    paths = []
    visible_group_ids = None
    if not session.get("is_admin"):
        visible_group_ids = {str(t.get("group_id") or t.get("clan_id") or "") for t in _teams_visible_to_session(load_all_team_files(), session)}
    if os.path.exists(TEAMS_DIR):
        for fname in os.listdir(TEAMS_DIR):
            if fname.startswith("group_") and fname.endswith(".json"):
                fp = os.path.join(TEAMS_DIR, fname)
                try:
                    with open(fp, "r", encoding="utf-8") as f:
                        d = json.load(f)
                    tgid = str(d.get("group_id") or d.get("clan_id") or "")
                    tcid = str(d.get("clan_id") or "")
                    if visible_group_ids is not None and tgid not in visible_group_ids:
                        continue
                    if group_id:
                        if tgid == group_id or fname == f"group_{group_id}.json":
                            paths.append(fp)
                    elif clan_id and tcid == clan_id:
                        paths.append(fp)
                except Exception:
                    pass
    for path in paths:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    d = json.load(f)
                del_gid = str(d.get("group_id") or "")
                if del_gid:
                    _team_states.pop(del_gid, None)
                    try:
                        br_engine._team_states.pop(del_gid, None)
                    except Exception:
                        pass
                for a in d.get("accounts", []):
                    u = str(a.get("uid", ""))
                    aid = str(a.get("account_id", ""))
                    for k in {u, aid, bot_state.auth_to_game_id.get(u), bot_state.game_to_auth_id.get(aid)}:
                        if not k:
                            continue
                        try:
                            br_engine.cancel_matches_for_uid(k)
                        except Exception:
                            pass
                        if k in bot_state.account_workers:
                            try:
                                bot_state.account_workers[k].cancel()
                            except Exception:
                                pass
                            bot_state.account_workers.pop(k, None)
                        bot_state.accounts.pop(k, None)
                _delete_json_file(path)
                _invalidate_teams_memo()
            except Exception:
                pass
    return aiohttp.web.json_response({"ok": True, "deleted": len(paths)})


def _restart_team_accounts(t: dict) -> int:
    """Cancel existing workers/matches for a team dict and respawn fresh loops."""
    reg = str(t.get("region") or "BD").upper()
    clan = str(t.get("clan_id") or "")
    gid = str(t.get("group_id") or clan or "default")
    affected = 0
    for a in t.get("accounts", []):
        u = str(a.get("uid") or "")
        aid = str(a.get("account_id") or "")
        pwd = str(a.get("password") or "")
        resolved = bot_state._resolve_uid(u or aid)
        for k in {u, aid, resolved, bot_state.game_to_auth_id.get(resolved)}:
            if not k:
                continue
            try:
                br_engine.cancel_matches_for_uid(k)
            except Exception:
                pass
            if k in bot_state.account_workers:
                try:
                    bot_state.account_workers[k].cancel()
                except Exception:
                    pass
                bot_state.account_workers.pop(k, None)
        if u and pwd:
            task = asyncio.create_task(br_engine.account_loop_guest(
                u, pwd, region_override=reg, clan_override=clan, group_id=gid
            ))
            bot_state.account_workers[u] = task
            bot_state.update_status(resolved, "CONNECTING", 0)
            affected += 1
    bot_state.log(f"[SQUAD] Restarted squad #{gid} ({affected} bots)", "info")
    return affected


async def api_team_action(request):
    session = _current_user(request)
    if not session:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"}, status=401)
    try:
        body = await request.json()
        group_id = str(body.get("group_id") or "").strip()
        clan_id = str(body.get("clan_id") or "").strip()
        action = str(body.get("action") or "").strip().lower()
        if action not in ("pause", "resume", "toggle_pause", "restart"):
            return aiohttp.web.json_response({"ok": False, "error": "Invalid action"})
        target_teams = []
        source_teams = _teams_visible_to_session(load_all_team_files(), session)
        for t in source_teams:
            tgid = str(t.get("group_id") or t.get("clan_id") or "")
            tcid = str(t.get("clan_id") or "")
            if group_id and tgid == group_id:
                target_teams.append(t)
            elif not group_id and clan_id and tcid == clan_id:
                target_teams.append(t)
        if not target_teams:
            return aiohttp.web.json_response({"ok": False, "error": "Squad not found"})

        affected = 0
        for t in target_teams:
            accs = t.get("accounts", [])
            if action in ("pause", "resume", "toggle_pause"):
                if action == "toggle_pause":
                    all_paused = all(
                        bot_state.is_paused(str(a.get("uid") or a.get("account_id") or ""))
                        for a in accs
                    ) if accs else False
                    new_state = not all_paused
                else:
                    new_state = (action == "pause")
                for a in accs:
                    u = str(a.get("uid") or a.get("account_id") or "")
                    if u:
                        bot_state.toggle_pause(u, new_state)
                        affected += 1
            elif action == "restart":
                affected += _restart_team_accounts(t)
        return aiohttp.web.json_response({"ok": True, "affected": affected})
    except Exception as e:
        return aiohttp.web.json_response({"ok": False, "error": str(e)})


# ==================== ADDITIONAL USER & ADMIN APIS ====================
async def api_change_password(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    body = await request.json()
    old_pw = str(body.get("old_password", "")).strip()
    new_pw = str(body.get("new_password", "")).strip()
    if not old_pw or not new_pw:
        return aiohttp.web.json_response({"ok": False, "error": "Password required"})
    if len(new_pw) < 4:
        return aiohttp.web.json_response({"ok": False, "error": "New password too short (min 4)"})
    users = load_users()
    u = users.get(s["username"])
    if not u or u.get("password") != _hash_password(old_pw):
        return aiohttp.web.json_response({"ok": False, "error": "Incorrect current password"})
    u["password"] = _hash_password(new_pw)
    users[s["username"]] = u
    save_users(users)
    return aiohttp.web.json_response({"ok": True})


async def api_squad_info(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    clan_id = str(request.rel_url.query.get("clan_id", "")).strip()
    group_id = str(request.rel_url.query.get("group_id", "")).strip()
    if not clan_id and not group_id:
        return aiohttp.web.json_response({"ok": False, "error": "clan_id or group_id is required"})
    bots = []
    token_cache = _load_token_cache()
    visible_teams = _teams_visible_to_session(load_all_team_files(), s)
    matching_teams = []
    for t in visible_teams:
        tgid = str(t.get("group_id") or t.get("clan_id") or "")
        tcid = str(t.get("clan_id") or "")
        if group_id:
            if tgid != group_id:
                continue
        elif clan_id and tcid != clan_id:
            continue
        matching_teams.append(t)
    if not matching_teams:
        return aiohttp.web.json_response({"ok": False, "error": "Squad not found in your account"}, status=404)
    for t in matching_teams:
        for a in t.get("accounts", []):
            auth_uid = str(a.get("uid", "")).strip()
            account_id = str(a.get("account_id", "")).strip()
            acc_info = bot_state.get_account(auth_uid) or bot_state.get_account(account_id)
            token = acc_info.get("token") or (token_cache.get(auth_uid) or {}).get("token") or a.get("jwt_token") or a.get("token") or ""
            nickname = acc_info.get("nickname") or a.get("nickname") or f"MTX_{auth_uid[-4:]}"
            bots.append({
                "nickname": nickname,
                "account_id": account_id or auth_uid,
                "auth_uid": auth_uid,
                "password": str(a.get("password", "")),
                "token": token,
                "level": int(acc_info.get("level") or a.get("level") or 2),
                "region": str(acc_info.get("region") or t.get("region") or "BD"),
            })
    return aiohttp.web.json_response({"ok": True, "clan_id": clan_id, "group_id": group_id, "bots": bots})


async def api_user_launch_status(request):
    session = _current_user(request)
    if not session:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"}, status=401)
    launch_id = str(request.match_info.get("launch_id") or "").strip().lower()
    if not re.fullmatch(r"[a-f0-9]{16,64}", launch_id):
        return aiohttp.web.json_response({"ok": False, "error": "Invalid launch ID"}, status=400)
    username = str(session.get("username") or "").strip().lower()
    try:
        with _db_connect() as conn:
            row = conn.execute("SELECT username,record_json FROM launch_history WHERE record_key=?", (launch_id,)).fetchone()
        if not row or str(row["username"] or "").lower() != username:
            return aiohttp.web.json_response({"ok": False, "error": "Launch not found"}, status=404)
        record = json.loads(row["record_json"] or "{}")
        if not isinstance(record, dict) or str(record.get("launch_id") or "") != launch_id:
            return aiohttp.web.json_response({"ok": False, "error": "Launch record could not be verified"}, status=409)
        meta = {}
        current_meta = bot_state.create_meta if isinstance(bot_state.create_meta, dict) else {}
        if str(current_meta.get("launch_id") or "") == launch_id and str(current_meta.get("owner_username") or "").lower() == username:
            meta = dict(current_meta)
        status = str(record.get("status") or "started").lower()
        live_launch = bool(meta)
        if meta:
            final_status = str(meta.get("final_status") or "")
            if final_status == "completed": status = "completed"
            elif final_status == "failed": status = "failed"
            # While a generator task is active, use only its explicit successful
            # account-completion callbacks. Do not wait for the final DB write.
            done = int(meta.get("generated_account_count", meta.get("done", record.get("actual_account_count", 0))) or 0)
            meta["done"] = max(0, min(4, done))
        else:
            done = int(record.get("actual_account_count", record.get("account_count", 0)) or 0)
            meta = {"step": 3 if status == "completed" else 2, "done": done, "total": 4,
                    "connect_status": "success" if done else ("failed" if status == "failed" else "running"),
                    "accounts_status": "success" if done == 4 else ("failed" if status == "failed" else "running"),
                    "group_status": "success" if status == "completed" else ("failed" if status == "failed" else "pending"),
                    "final_status": status if status in ("completed", "failed") else "",
                    "stage_text": record.get("failure_reason") or ("Group ready · 4/4 bots verified." if status == "completed" else "Checking launch status…")}
        meta["refund_status"] = record.get("refund_status") or meta.get("refund_status") or "pending"
        meta["refund_balance"] = record.get("refund_balance", meta.get("refund_balance"))
        record_count = int(record.get("actual_account_count", record.get("account_count", 0)) or 0)
        actual_count = max(0, min(4, int(done if live_launch and status not in ("completed", "failed", "cancelled") else record_count)))
        if status in ("completed", "failed"):
            actual_count = max(0, min(4, record_count))
            meta["done"] = actual_count
        meta["generated_account_count"] = actual_count
        group_ready = False
        if status == "completed":
            group_ready = _verify_completed_launch(username, launch_id, str(record.get("group_id") or ""), 4)
            if group_ready:
                meta["connect_status"] = "success"
                meta["accounts_status"] = "success"
                meta["group_status"] = "success"
                meta["final_status"] = "completed"
            else:
                # Do not show a green final state on a failed read-back. Keep the
                # UI in a visible verification stage; the browser cannot approve it.
                status = "verifying"
                meta["group_status"] = "running"
                meta["final_status"] = ""
                meta["stage_text"] = "Server is rechecking the saved group before confirming readiness…"
        return aiohttp.web.json_response({"ok": True, "launch_id": launch_id, "status": status,
            "creating": status not in ("completed", "failed", "cancelled"),
            "actual_account_count": actual_count,
            "expected_count": int(record.get("expected_count", record.get("requested_count", 4)) or 4),
            "group_ready": group_ready,
            "refunded": bool(record.get("refunded")), "refund_status": meta.get("refund_status"),
            "refund_balance": meta.get("refund_balance"), "failure_reason": record.get("failure_reason") or "",
            "create_meta": meta}, headers={"Cache-Control": "no-store, no-cache, must-revalidate"})
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Launch status is temporarily unavailable"}, status=500)


async def api_history(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"}, status=401)
    username = str(s.get("username") or "").strip().lower()
    users = load_users()
    u = users.get(username, {})
    launches = list(u.get("guilds", []) or [])
    by_id = {}
    for index, item in enumerate(launches):
        if not isinstance(item, dict):
            continue
        key = str(item.get("launch_id") or f"legacy:{index}:{item.get('at', 0)}:{item.get('guild_id', item.get('clan_id', ''))}")
        by_id[key] = dict(item)
    try:
        with _db_connect() as conn:
            rows = conn.execute("SELECT record_json FROM launch_history WHERE username=? ORDER BY launch_at DESC, updated_at DESC", (username,)).fetchall()
        for row in rows:
            try:
                record = json.loads(row["record_json"] or "{}")
            except Exception:
                continue
            if not isinstance(record, dict):
                continue
            launch_id = str(record.get("launch_id") or "")
            if launch_id:
                merged = dict(by_id.get(launch_id, {}))
                merged.update(record)
                by_id[launch_id] = merged
    except Exception:
        pass

    owned_teams = _teams_visible_to_session(load_all_team_files(), s, users=users)
    # A history visit must not depend on the home tab having been opened first.
    # Refresh each owned guild once (the shared lock/cache coalesces concurrent
    # dashboard/admin requests) so the per-launch total is based on live member
    # contributions rather than a value copied at launch time.
    owned_clans = {
        (str(t.get("clan_id") or "").strip(), str(t.get("region") or "BD").upper())
        for t in owned_teams if str(t.get("clan_id") or "").strip().isdigit()
    }
    history_refresh_tasks = [
        asyncio.create_task(_refresh_clan_if_stale(cid, region))
        for cid, region in owned_clans
    ]
    if history_refresh_tasks:
        try:
            await asyncio.wait(history_refresh_tasks, timeout=4.0)
        except Exception:
            pass
    clan_history = _load_clan_history()
    teams_by_group = {str(t.get("group_id") or t.get("clan_id") or ""): t for t in owned_teams}
    history = list(by_id.values())
    history.sort(key=lambda item: float(item.get("at") or 0), reverse=True)
    safe_history = []
    now = time.time()
    for item in history:
        record = dict(item)
        gid = str(record.get("group_id") or "").strip()
        team = teams_by_group.get(gid) if gid else None
        if team is None:
            legacy_cid = str(record.get("clan_id") or record.get("guild_id") or "").strip()
            legacy_matches = [t for t in owned_teams if str(t.get("clan_id") or "") == legacy_cid] if legacy_cid else []
            if len(legacy_matches) == 1:
                team = legacy_matches[0]
                gid = str(team.get("group_id") or team.get("clan_id") or "")
        account_rows = (team or {}).get("accounts", []) or []
        account_ids = record.get("account_ids") or [str(a.get("account_id") or a.get("uid") or "") for a in account_rows if isinstance(a, dict)]
        account_ids = [str(x) for x in account_ids if x not in (None, "", 0, "0")]
        clan_id = str(record.get("clan_id") or record.get("guild_id") or (team or {}).get("clan_id") or "").strip()
        clan_record = clan_history.get(clan_id, {}) if clan_id else {}
        member_map = clan_record.get("member_glory", {}) if isinstance(clan_record.get("member_glory"), dict) else {}
        baseline_map = clan_record.get("initial_member_glory", {}) if isinstance(clan_record.get("initial_member_glory"), dict) else {}
        seen_map = clan_record.get("member_glory_seen_at", {}) if isinstance(clan_record.get("member_glory_seen_at"), dict) else {}
        live_bot_glory = 0
        synced_bot_count = 0
        gain_synced_bot_count = 0
        expected_bot_count = max(
            len(account_rows), len(account_ids),
            int(record.get("requested_count") or record.get("count") or 0),
        )
        if account_rows:
            for account in account_rows:
                auid = str(account.get("uid") or "")
                account_id = str(account.get("account_id") or "")
                live = bot_state.get_account(auid) or bot_state.get_account(account_id)
                snapshot = _member_glory_snapshot(account, live, member_map, baseline_map, seen_map)
                if snapshot["available"]:
                    live_bot_glory += int(snapshot["current"])
                    synced_bot_count += 1
                if snapshot["gain_available"]:
                    gain_synced_bot_count += 1
        elif account_ids:
            # Deleted/legacy squads may no longer have a team JSON file. The
            # launch record stores the in-game account IDs, which are sufficient
            # to recover current member contributions when the clan cache has them.
            for account_id in account_ids:
                snapshot = _member_glory_snapshot({"account_id": account_id}, None, member_map, baseline_map, seen_map)
                if snapshot["available"]:
                    live_bot_glory += int(snapshot["current"])
                    synced_bot_count += 1
                if snapshot["gain_available"]:
                    gain_synced_bot_count += 1
        start_at = float(record.get("at") or record.get("started_at") or 0)
        finish_at = float(record.get("finished_at") or 0)
        status = str(record.get("status") or "started").lower()
        elapsed_end = finish_at if finish_at > 0 else (now if status not in ("completed", "failed", "cancelled") else start_at)
        duration = max(0, int(elapsed_end - start_at)) if start_at > 0 else 0
        actual_account_count = max(len(account_ids), len(account_rows))
        if status in ("failed", "error", "cancelled", "canceled"):
            actual_account_count = max(len(account_ids), int(record.get("actual_account_count") or record.get("account_count") or 0))
        record.update({
            "group_id": gid,
            "account_ids": account_ids,
            "credits_after": (record.get("refund_balance") if record.get("refunded") else record.get("credits_after")),
            "requested_count": int(record.get("requested_count") or record.get("count") or 4),
            "account_count": actual_account_count,
            "actual_account_count": actual_account_count,
            "expected_count": int(record.get("expected_count") or record.get("requested_count") or record.get("count") or 4),
            "bots_created": actual_account_count,
            "current_bots": len(account_rows),
            "bot_glory_total": live_bot_glory if synced_bot_count else None,
            "bot_glory_synced_count": synced_bot_count,
            "bot_glory_expected_count": expected_bot_count,
            "bot_glory_complete": bool(expected_bot_count) and synced_bot_count >= expected_bot_count,
            "bot_glory_gain_synced_count": gain_synced_bot_count,
            "bot_glory_updated_at": int(clan_record.get("last_sync_at") or 0),
            "duration_seconds": duration,
            "status": status,
            "finished_at": finish_at or None,
        })
        # Network/device metadata is deliberately not returned to the customer UI.
        record.pop("source_ip", None)
        record.pop("user_agent", None)
        record.pop("owner_username", None)
        for secret_key in ("password", "passwords", "token", "tokens", "jwt_token", "access_token"):
            record.pop(secret_key, None)
        safe_history.append(record)
    return aiohttp.web.json_response({"ok": True, "history": safe_history}, headers={"Cache-Control": "no-store, max-age=0"})


async def api_notices(request):
    return aiohttp.web.json_response({
        "ok": True,
        "notices": [n for n in load_notices() if n.get("active", True)],
    })


_clan_info_cache: Dict[str, dict] = {}
_CLAN_CACHE_TTL = 5.0
_clan_match_refresh_ts: Dict[str, float] = {}
_CLAN_MATCH_REFRESH_COOLDOWN = 12.0
_clan_refresh_locks: Dict[str, asyncio.Lock] = {}
_clan_refresh_jobs: Dict[str, asyncio.Task] = {}
# Admin-triggered guild syncs run in the background so a slow upstream response
# cannot hold the admin HTTP request open until the browser/proxy times out.
_admin_guild_sync_jobs: Dict[str, dict] = {}
_admin_guild_sync_task: Optional[asyncio.Task] = None
_admin_guild_sync_tasks: Dict[str, asyncio.Task] = {}
_clan_history_memo: Optional[dict] = None
_clan_history_memo_time: float = 0.0
_CLAN_HISTORY_MEMO_TTL = 5.0


async def _fast_refresh_clan_for_uid(uid: str):
    try:
        acc = bot_state.get_account(uid)
        cid = str(acc.get("clan_id") or "")
        reg = str(acc.get("region") or "BD").upper()
        if cid and cid.isdigit():
            now = time.time()
            if now - _clan_match_refresh_ts.get(cid, 0.0) < _CLAN_MATCH_REFRESH_COOLDOWN:
                return
            _clan_match_refresh_ts[cid] = now
            await fetch_clan_info_live(cid, region=reg, force=True)
    except Exception:
        pass


bot_state.on_match_complete_cb = _fast_refresh_clan_for_uid


def _load_clan_history() -> dict:
    value = _load_json_file(CLAN_HISTORY_FILE, {})
    return value if isinstance(value, dict) else {}


def _save_clan_history(data: dict) -> None:
    _save_json_file(CLAN_HISTORY_FILE, data if isinstance(data, dict) else {})



def _jwt_is_fresh(tok: str, server_time: Any = None, cached_at: Any = None) -> Tuple[bool, str]:
    try:
        parts = str(tok).split(".")
        if len(parts) < 2:
            return False, ""
        p = parts[1] + "=" * ((4 - len(parts[1]) % 4) % 4)
        claims = json.loads(base64.urlsafe_b64decode(p))
        exp = float(claims.get("exp") or 0)
        jreg = str(claims.get("lock_region") or claims.get("noti_region") or "").upper()
        # Note: Windows host clock may differ from Garena server clock by days/weeks.
        # Compute elapsed time relative to server_time/cached_at when available rather than comparing raw exp against local time.time().
        try:
            st = float(server_time or 0)
            ca = float(cached_at or 0)
            if exp and st > 0 and ca > 0:
                est_server_now = st + max(0.0, time.time() - ca)
                if exp < est_server_now + 15:
                    return False, jreg
        except Exception:
            pass
        return True, jreg
    except Exception:
        return True, ""


def _pick_clan_auth_candidates(region: str = "BD") -> List[Tuple[str, str, int]]:
    reg = str(region or "BD").upper()
    default_url = _default_client_url(reg)
    raw_items = []
    for prio, src in enumerate((
        list(bot_state.account_credentials.values()),
        list(bot_state.accounts.values()),
        list(_load_token_cache().values()),
    )):
        for item in src:
            if isinstance(item, dict):
                tok = item.get("token") or item.get("jwt_token")
                if tok:
                    raw_items.append((
                        prio,
                        str(tok),
                        str(item.get("region") or "").upper(),
                        str(item.get("server_url") or ""),
                        item.get("server_time"),
                        item.get("cached_at") or item.get("updated_at"),
                    ))
    for t in load_all_team_files():
        treg = str(t.get("region") or "").upper()
        tcat = t.get("created_at")
        for a in t.get("accounts", []):
            tok = a.get("jwt_token") or a.get("token")
            if tok:
                raw_items.append((
                    3,
                    str(tok),
                    treg,
                    str(a.get("server_url") or ""),
                    a.get("server_time"),
                    tcat,
                ))

    same_region = []
    fallback = []
    seen = set()
    for prio, tok, ireg, isrv, st, ca in raw_items:
        ok, jreg = _jwt_is_fresh(tok, server_time=st, cached_at=ca)
        eff_reg = jreg or ireg or reg
        eff_url = _normalize_server_url(isrv or _default_client_url(eff_reg), eff_reg)
        key = (tok, eff_url)
        if key in seen:
            continue
        seen.add(key)
        entry = (tok, _normalize_server_url(isrv or default_url, reg) if eff_reg == reg else eff_url, int(st) if st and str(st).isdigit() else 0)
        if ok and eff_reg == reg:
            same_region.append(entry)
        elif eff_reg == reg:
            fallback.append(entry)
        elif ok:
            fallback.append(entry)
        else:
            fallback.append(entry)
    return same_region + fallback


def _pick_clan_auth_candidates_for_guild(clan_id: str, region: str = "BD") -> List[Tuple[str, str, int]]:
    """Prioritize auth tokens owned by bots managed in this exact guild.

    A flat global candidate list used to be truncated to four entries. When
    two or more squads shared a guild, that often meant the second squad's
    accounts were never used to retrieve their member contribution rows.
    """
    cid = str(clan_id or "").strip()
    reg = str(region or "BD").upper()
    token_cache = _load_token_cache()
    fresh_targeted: List[Tuple[str, str, int]] = []
    fallback_targeted: List[Tuple[str, str, int]] = []
    seen = set()

    def add_item(item: Any, fallback_region: str = reg) -> None:
        if not isinstance(item, dict):
            return
        token = str(item.get("token") or item.get("jwt_token") or "").strip()
        if not token:
            return
        item_region = str(item.get("region") or fallback_region or reg).upper()
        fresh, jwt_region = _jwt_is_fresh(
            token,
            server_time=item.get("server_time"),
            cached_at=item.get("cached_at") or item.get("updated_at"),
        )
        effective_region = jwt_region or item_region or reg
        server_url = _normalize_server_url(
            item.get("server_url") or _default_client_url(effective_region),
            effective_region,
        )
        key = (token, server_url)
        if key in seen:
            return
        seen.add(key)
        entry = (token, server_url, int(item.get("server_time") or 0) if str(item.get("server_time") or "").isdigit() else 0)
        # Fresh, same-region bot credentials are attempted before older or
        # cross-region fallbacks. The latter remain available for recovery.
        if fresh and effective_region == reg:
            fresh_targeted.append(entry)
        else:
            fallback_targeted.append(entry)

    for team in load_all_team_files():
        if str(team.get("clan_id") or "").strip() != cid:
            continue
        team_region = str(team.get("region") or reg).upper()
        for account in team.get("accounts", []) or []:
            if not isinstance(account, dict):
                continue
            add_item(account, team_region)
            for key in (str(account.get("uid") or "").strip(), str(account.get("account_id") or "").strip()):
                if not key:
                    continue
                add_item(bot_state.account_credentials.get(key), team_region)
                add_item(bot_state.accounts.get(key), team_region)
                add_item(token_cache.get(key), team_region)
                add_item(bot_state.get_account(key), team_region)

    # Prefer the normal fresh global pool before older guild-specific saved
    # tokens, while still retaining those saved credentials as last-resort
    # candidates.
    broad_fallback = []
    for token, server_url, server_time in _pick_clan_auth_candidates(reg):
        key = (token, server_url)
        if key not in seen:
            seen.add(key)
            broad_fallback.append((token, server_url, server_time))
    return fresh_targeted + broad_fallback + fallback_targeted


def _pick_clan_auth(region: str = "BD") -> Tuple[str, str]:
    cands = _pick_clan_auth_candidates(region)
    if cands:
        return cands[0][0], cands[0][1]
    return "", _default_client_url(region)


def _extract_guild_main_info(raw_bytes: bytes, cid: str, default_region: str) -> Optional[Tuple[Dict[str, Any], Dict[str, int]]]:
    if not raw_bytes or len(raw_bytes) < 10:
        return None
    for off in (0, 64, 48, 32, 16):
        if len(raw_bytes) <= off + 6:
            continue
        chunk = raw_bytes[off:]
        try:
            resp_pb = infoClan_pb2.GuildInfoResponse()
            resp_pb.ParseFromString(chunk)
            gi = resp_pb.guildInfo
            if gi and (gi.clanName or gi.clanId):
                info = {
                    "clan_id": str(gi.clanId or cid),
                    "clan_name": str(gi.clanName or f"Guild {cid}"),
                    "captain_uid": int(gi.captainUid or 0),
                    "level": int(gi.clanLevel or 1),
                    "capacity": int(gi.capacity or 55),
                    "member_count": int(gi.memberNum or 0),
                    "slogan": str(gi.slogan or gi.description or ""),
                    "region": str(gi.region or default_region or "BD"),
                    "honor_points": int(gi.honorPoints or 0),
                    "total_glory": int(gi.totalActivity or 0),
                    "weekly_glory": int(gi.weeklyActivity or 0),
                    "next_reward_at": int(resp_pb.nextRewardAt or 0),
                }
                m_map: Dict[str, int] = {}
                for m in getattr(resp_pb, "members", []) or []:
                    muid = str(getattr(m.basicInfo, "uid", 0) or 0)
                    if muid and muid != "0":
                        m_map[muid] = int(getattr(m, "totalActivity", 0) or getattr(m, "contribution", 0) or getattr(m, "weeklyActivity", 0) or 0)
                return info, m_map
        except Exception:
            pass
    return None


def _clan_expected_member_key_groups(clan_id: str) -> List[set]:
    """Return per-bot UID aliases that should be present in the guild member list.

    A list of alias sets (rather than one flat set) lets a game UID match its
    authentication UID without requiring both IDs to appear in the response.
    It also ensures one guild sync accounts for every squad attached to that
    guild, not only the first squad found.
    """
    cid = str(clan_id or "").strip()
    groups: List[set] = []
    for team in load_all_team_files():
        if str(team.get("clan_id") or team.get("guild_id") or "").strip() != cid:
            continue
        for account in team.get("accounts", []) or []:
            auid = str(account.get("uid") or "").strip()
            account_id = str(account.get("account_id") or "").strip()
            live = bot_state.get_account(auid) or bot_state.get_account(account_id)
            keys = {
                str(value).strip()
                for value in (
                    account_id, auid, live.get("uid"), live.get("auth_uid"), live.get("account_id")
                )
                if value not in (None, "", 0, "0")
            }
            if keys:
                groups.append(keys)
    return groups


def _clan_expected_members_complete(expected_groups: List[set], member_map: Dict[str, int]) -> bool:
    return all(any(key in member_map for key in aliases) for aliases in expected_groups)


async def _refresh_clan_if_stale(clan_id: str, region: str = "BD") -> dict:
    """Refresh one clan through the shared per-clan lock and cache."""
    return await fetch_clan_info_live(clan_id, region=region, force=False)


def _schedule_clan_refresh(clan_id: str, region: str = "BD") -> None:
    """Schedule at most one background refresh per guild ID."""
    cid = str(clan_id or "").strip()
    if not cid or not cid.isdigit():
        return
    active = _clan_refresh_jobs.get(cid)
    if active and not active.done():
        return

    async def _run_refresh():
        current = asyncio.current_task()
        try:
            await _refresh_clan_if_stale(cid, region)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            bot_state.log(f"[GLORY] Background guild refresh failed for {cid}: {str(exc)[:120]}", "warning")
        finally:
            if _clan_refresh_jobs.get(cid) is current:
                _clan_refresh_jobs.pop(cid, None)

    _clan_refresh_jobs[cid] = asyncio.create_task(_run_refresh(), name=f"guild-refresh-{cid}")


async def fetch_clan_info_live(clan_id: str, region: str = "BD", force: bool = False) -> dict:
    """Serialize every refresh path for a clan to prevent overlapping writes.

    Dashboard, admin, manual sync, and match-completion callbacks all use this
    wrapper. Before this, only one route used a lock, so concurrent responses
    could race while replacing the same clan/member cache.
    """
    cid = str(clan_id or "").strip()
    if not cid or not cid.isdigit():
        return {"ok": False, "clan_id": cid, "clan_name": f"Guild {cid}"}
    lock = _clan_refresh_locks.setdefault(cid, asyncio.Lock())
    async with lock:
        cached = _clan_info_cache.get(cid)
        if not force and cached and (time.time() - float(cached.get("ts") or 0)) < _CLAN_CACHE_TTL:
            return cached.get("data") or {}
        return await _fetch_clan_info_live_unlocked(cid, region=region)


async def _fetch_clan_info_live_unlocked(clan_id: str, region: str = "BD") -> dict:
    cid = str(clan_id or "").strip()
    if not cid or not cid.isdigit():
        return {"ok": False, "clan_id": cid, "clan_name": f"Guild {cid}"}

    now = time.time()

    hist = _load_clan_history()
    ch = hist.setdefault(cid, {
        "initial_total_glory": None,
        "initial_weekly_glory": None,
        "started_at": now,
        "history": [],
        "last_info": {},
    })

    info_res: Dict[str, Any] = {}
    member_glory_map: Dict[str, int] = {}
    sync_ok = False
    expected_member_groups = _clan_expected_member_key_groups(cid)
    cands = _pick_clan_auth_candidates_for_guild(cid, region)
    # The old implementation queried every candidate serially and always made
    # both upstream calls. With several squads this could mean minutes of
    # waiting, even when the first response already contained the roster.
    # Keep the candidate pool bounded and query a small batch concurrently.
    candidate_limit = min(len(cands), max(8, min(18, len(expected_member_groups) + 4)))
    if cands:
        try:
            req_msg = infoClan_pb2.GuildReq()
            req_msg.guildId = int(cid)
            req_msg.garena = 1
            payload = AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(req_msg.SerializeToString(), AES.block_size))
            hc = _get_app_http_client()
            request_timeout = httpx.Timeout(4.5, connect=3.0)

            async def _query_guild_candidate(candidate, fetch_member_list=True):
                tok, base_url, srv_t = candidate
                base_url = str(base_url or _default_client_url(region)).rstrip("/")
                headers = {
                    "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
                    "Accept": "*/*",
                    "Accept-Encoding": "deflate, gzip",
                    "Authorization": f"Bearer {tok}",
                    "Content-Type": "application/x-www-form-urlencoded",
                    "X-GA": "v1 1",
                    "X-GA-SV": str(srv_t if srv_t > 0 else int(now)),
                    "ReleaseVersion": "OB55",
                    "X-Unity-Version": "2018.4.12f1",
                    "Host": base_url.replace("https://", "").replace("http://", "").split("/")[0],
                }
                candidate_info = {}
                candidate_members = {}
                candidate_ok = False
                try:
                    response = await hc.post(
                        f"{base_url}/GetClanMainPageInfo",
                        headers=headers, content=payload, timeout=request_timeout,
                    )
                    if response.status_code == 200 and response.content and len(response.content) >= 10:
                        parsed = _extract_guild_main_info(response.content, cid, region)
                        if parsed:
                            candidate_info, candidate_members = parsed
                            candidate_ok = bool(candidate_info)
                except Exception:
                    pass

                # Avoid a second network request when the main-page response
                # already contains every managed bot contribution.
                if fetch_member_list and expected_member_groups and not _clan_expected_members_complete(expected_member_groups, candidate_members):
                    try:
                        members_response = await hc.post(
                            f"{base_url}/GetClanMembers",
                            headers=headers, content=payload, timeout=request_timeout,
                        )
                        if members_response.status_code == 200 and members_response.content and len(members_response.content) >= 6:
                            extracted = _extract_member_glory(members_response.content)
                            if extracted:
                                candidate_members.update(extracted)
                                candidate_ok = True
                    except Exception:
                        pass
                elif not expected_member_groups and not candidate_members:
                    # With no managed bot roster, the guild overview is all we need.
                    pass
                return candidate_info, candidate_members, candidate_ok

            # Five concurrent candidate checks balance latency against upstream
            # throttling. Each candidate has a strict 4.5s request timeout.
            batch_size = 5
            candidates_to_try = cands[:candidate_limit]
            for offset in range(0, len(candidates_to_try), batch_size):
                batch = candidates_to_try[offset:offset + batch_size]
                need_members = bool(expected_member_groups and not _clan_expected_members_complete(expected_member_groups, member_glory_map))
                batch_results = await asyncio.gather(
                    *(_query_guild_candidate(candidate, fetch_member_list=need_members) for candidate in batch),
                    return_exceptions=True,
                )
                for candidate_result in batch_results:
                    if isinstance(candidate_result, Exception):
                        continue
                    candidate_info, candidate_members, candidate_ok = candidate_result
                    if candidate_info and not info_res:
                        info_res = candidate_info
                    if candidate_members:
                        for member_uid, member_value in candidate_members.items():
                            member_glory_map[str(member_uid)] = int(member_value or 0)
                    sync_ok = sync_ok or bool(candidate_ok)

                # Stop as soon as the responses in this batch cover every
                # managed bot UID. Otherwise continue with the next batch.
                if expected_member_groups:
                    if info_res and _clan_expected_members_complete(expected_member_groups, member_glory_map):
                        break
                elif info_res:
                    break
        except Exception as exc:
            bot_state.log(f"[GLORY] Guild sync error for {cid}: {str(exc)[:140]}", "warning")

    if sync_ok:
        ch["last_sync_ok"] = True
        ch["last_sync_at"] = int(now)

    if not info_res:
        info_res = dict(ch.get("last_info") or {})
        info_res.setdefault("clan_id", cid)
        info_res.setdefault("clan_name", f"Guild {cid}")
        info_res.setdefault("captain_uid", 0)
        info_res.setdefault("level", 1)
        info_res.setdefault("capacity", 55)
        info_res.setdefault("member_count", 0)
        info_res.setdefault("slogan", "")
        info_res.setdefault("region", str(region or "BD").upper())
        info_res.setdefault("honor_points", 0)
        info_res.setdefault("total_glory", 0)
        info_res.setdefault("weekly_glory", 0)
        info_res.setdefault("next_reward_at", 0)

    cur_t = int(info_res.get("total_glory", 0) or 0)
    cur_w = int(info_res.get("weekly_glory", 0) or 0)

    weekly_reset = False
    if sync_ok and (cur_t > 0 or cur_w > 0):
        if (not ch.get("initial_total_glory")) and cur_t > 0:
            ch["initial_total_glory"] = cur_t
        previous_points = list(ch.get("history") or [])
        previous_weekly = int(previous_points[-1].get("weekly_glory") or 0) if previous_points else 0
        if not ch.get("weekly_baseline_locked"):
            resolved_w = _resolve_weekly_baseline(ch, cur_t, cur_w)
            ch["initial_weekly_glory"] = resolved_w
            ch["weekly_baseline_locked"] = True
        elif previous_weekly > 0 and cur_w < previous_weekly:
            # Weekly counter reset: start a fresh chart baseline for the new week.
            ch["initial_weekly_glory"] = cur_w
            weekly_reset = True

    init_t = int(ch.get("initial_total_glory") or 0)
    init_w = _resolve_weekly_baseline(ch, cur_t, cur_w)
    locked_w = bool(ch.get("weekly_baseline_locked"))
    total_gained = max(0, cur_t - init_t) if init_t > 0 else 0
    weekly_gained = max(0, cur_w - init_w) if (locked_w or init_w > 0 or (init_t > 0 and cur_t >= init_t)) else 0

    pts = list(ch.get("history") or [])
    if weekly_reset:
        pts = [{
            "t": int(now), "time": datetime.now().strftime("%H:%M"),
            "total_glory": cur_t, "weekly_glory": cur_w,
            "weekly_gained": 0, "total_gained": total_gained,
        }]
    elif not pts and locked_w:
        # The initial value is a real baseline from the first successful sync,
        # not a synthetic midpoint inserted by the browser.
        baseline_time = int(float(ch.get("started_at") or now))
        pts.append({
            "t": baseline_time, "time": datetime.fromtimestamp(baseline_time).strftime("%H:%M"),
            "total_glory": init_t, "weekly_glory": init_w,
            "weekly_gained": 0, "total_gained": 0,
        })
    last_pt = pts[-1] if pts else None
    should_append = (sync_ok or cur_t > 0 or cur_w > 0) and (
        last_pt is None
        or (now - float(last_pt.get("t", 0))) >= 300
        or int(last_pt.get("weekly_glory", -1) or 0) != cur_w
        or int(last_pt.get("total_glory", -1) or 0) != cur_t
    )
    if should_append:
        pts.append({
            "t": int(now),
            "time": datetime.now().strftime("%H:%M"),
            "total_glory": cur_t,
            "weekly_glory": cur_w,
            "weekly_gained": weekly_gained,
            "total_gained": total_gained,
        })
    week_cutoff = now - (7 * 24 * 60 * 60)
    pts = [p for p in pts if float(p.get("t") or 0) >= week_cutoff][-2200:]
    ch["history"] = pts
    prev_li = ch.get("last_info") or {}
    if sync_ok or not prev_li or (cur_t > 0 or cur_w > 0):
        ch["last_info"] = info_res
    if member_glory_map:
        old_member_map = ch.get("member_glory", {}) if isinstance(ch.get("member_glory"), dict) else {}
        # The current sync combines roster pages from several squad-owned
        # credentials. Prefer values returned in this sync over older cached
        # values so server-side contribution resets/decreases are reflected.
        merged_member_map = dict(old_member_map)
        for muid, mval in member_glory_map.items():
            merged_member_map[str(muid)] = int(mval or 0)
        ch["member_glory"] = merged_member_map
        member_seen_at = ch.setdefault("member_glory_seen_at", {})
        for muid in member_glory_map:
            member_seen_at[str(muid)] = int(now)
        init_mg = ch.setdefault("initial_member_glory", {})
        for muid, mval in member_glory_map.items():
            # Presence is the baseline marker. Zero is a legitimate initial
            # contribution and must never be overwritten on later syncs.
            if muid not in init_mg:
                init_mg[muid] = int(mval)
    hist[cid] = ch
    _save_clan_history(hist)

    last_sync_at = int(ch.get("last_sync_at") or 0)
    member_sync_fresh = bool(last_sync_at > 0 and (now - last_sync_at) <= 45.0)
    fresh_members_matched = sum(
        1 for aliases in expected_member_groups
        if any(str(alias) in member_glory_map for alias in aliases)
    )
    fresh_members_complete = (not expected_member_groups) or (fresh_members_matched >= len(expected_member_groups))
    out = {
        "ok": True,
        **info_res,
        "initial_total_glory": init_t,
        "initial_weekly_glory": init_w,
        "weekly_baseline_locked": locked_w,
        "total_gained": total_gained,
        "weekly_gained": weekly_gained,
        "history": pts[-2200:],
        "member_glory": ch.get("member_glory", {}),
        # A forced/explicit sync reports success only when THIS request
        # refreshed the provider data. A previous successful sync inside the
        # freshness window must not mask a failed current refresh.
        "sync_ok": bool(sync_ok and member_sync_fresh),
        "members_expected": len(expected_member_groups),
        # Counts only member values returned by THIS forced request, not stale
        # cached values from a previous sync. The merged map is still retained
        # for display continuity, but sync status remains honest.
        "members_matched": fresh_members_matched,
        "members_complete": fresh_members_complete,
        "updated_at": last_sync_at,
    }
    _clan_info_cache[cid] = {
        "ts": now,
        "data": out,
    }
    return out


async def api_clan_info(request):
    clan_id = str(request.rel_url.query.get("clan_id", "")).strip()
    region = str(request.rel_url.query.get("region", "BD")).strip() or "BD"
    force = request.rel_url.query.get("refresh") in ("1", "true", "yes")
    data = await fetch_clan_info_live(clan_id, region=region, force=force)
    return aiohttp.web.json_response(data)


async def api_clan_reset_baseline(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    cid = str(body.get("clan_id") or "").strip()
    region = str(body.get("region") or "BD").strip() or "BD"
    if not cid or not cid.isdigit():
        return aiohttp.web.json_response({"ok": False, "error": "Invalid clan_id"})
    if not s.get("is_admin"):
        visible_clans = {str(t.get("clan_id") or "") for t in _teams_visible_to_session(load_all_team_files(), s)}
        if cid not in visible_clans:
            return aiohttp.web.json_response({"ok": False, "error": "This guild is not part of your account"}, status=403)
    live = await fetch_clan_info_live(cid, region=region, force=True)
    hist = _load_clan_history()
    ch = hist.get(cid, {})
    cur_t = int(live.get("total_glory") or (ch.get("last_info") or {}).get("total_glory") or 0)
    cur_w = int(live.get("weekly_glory") or (ch.get("last_info") or {}).get("weekly_glory") or 0)
    ch["initial_total_glory"] = cur_t
    ch["initial_weekly_glory"] = cur_w
    ch["weekly_baseline_locked"] = True
    ch["started_at"] = time.time()
    ch["initial_member_glory"] = {k: int(v) for k, v in (ch.get("member_glory") or {}).items()}
    hist[cid] = ch
    _save_clan_history(hist)
    _clan_info_cache.pop(cid, None)
    data = await fetch_clan_info_live(cid, region=region, force=False)
    return aiohttp.web.json_response(data)


# Admin Panel APIs
async def api_admin_login(request):
    ip = _get_client_ip(request)
    if not _is_owner_ip(ip):
        return aiohttp.web.json_response({"ok": False, "error": "Not found"}, status=404,
                                         headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow"})
    if _is_admin_ip_banned(ip):
        return aiohttp.web.json_response({"ok": False, "banned": True, "error": "This IP is permanently blocked after three failed admin login attempts."}, status=403)
    if not _admin_security_ready():
        return aiohttp.web.json_response({"ok": False, "error": "Owner Authenticator is not configured. Set ADMIN_TOTP_SECRET in Railway Variables before admin login."}, status=503)
    try:
        body = await request.json()
        try:
            await deployment_integrations.validate_turnstile(str(body.get("turnstile_token", "")), ip, "auth")
        except deployment_integrations.IntegrationError as exc:
            _audit_event("Cloudflare verification rejected admin sign-in", request, actor="anonymous", category="security", details={"reason": str(exc)[:160]})
            return aiohttp.web.json_response({"ok": False, "error": str(exc)}, status=403)
        password = str(body.get("password", ""))
        otp = str(body.get("otp", ""))
        password_ok = _verify_admin_password(password)
        otp_counter = _verify_admin_totp(otp) if password_ok else None
        if not password_ok or otp_counter is None:
            attempts, banned = _record_admin_login_failure(ip)
            _audit_event("Admin login failed", request, actor="anonymous", category="security", details={"attempt": attempts, "ip_blocked": banned, "device": _browser_label(str(request.headers.get("User-Agent", "") or ""))})
            message = ("This IP is permanently blocked after three failed attempts." if banned
                       else f"Incorrect password or security code. Attempt {attempts}/3.")
            return aiohttp.web.json_response({"ok": False, "banned": banned, "error": message}, status=403 if banned else 401)
        _consume_admin_totp_counter(otp_counter)
        _clear_admin_login_failures(ip)
        ua = str(request.headers.get("User-Agent", "") or "")[:500]
        known_client = _admin_client_seen(ip, ua)
        _audit_event("Owner admin signed in" if known_client else "Owner admin signed in from a new IP/device", request, actor="__admin__", category="security", details={"ip": ip, "device": _browser_label(ua), "new_client": not known_client})
        if not known_client and not _admin_login_page_alert_recent(ip, ua):
            title = "New admin login detected"
            message = f"Admin panel login from {ip} · {_browser_label(ua)}. Review Security and Audit Logs."
            notification_id = _create_user_notification("__admin__", title, message, "/admin-panel#page-security")
            await _send_push_to_account("__admin__", title, message, "/admin-panel#page-security", notification_id)
        token = _make_session_token()
        _sessions[token] = {"username": "__admin__", "is_admin": True, "created": time.time(), "auth_level": "owner_totp"}
        resp = aiohttp.web.json_response({"ok": True, "new_client": not known_client})
        _set_admin_session_cookie(resp, request, token)
        return resp
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Admin authentication could not be completed."}, status=500)


async def api_admin_security_status(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    data = _load_admin_guard()
    bans = []
    for ip, item in data.get("banned", {}).items():
        if _is_owner_ip(str(ip)):
            continue
        bans.append({"ip": str(ip), "banned_at": float(item.get("banned_at") or 0),
                     "attempts": int(item.get("attempts") or 3), "reason": str(item.get("reason") or "Admin login protection")})
    bans.sort(key=lambda row: row["banned_at"], reverse=True)
    try:
        record = _admin_password_record()
    except Exception as exc:
        print(f"[Security] Password metadata unavailable while refreshing security status: {exc}")
        record = {}
    owner_ips = sorted(_owner_ip_addresses())
    owner_placeholders = ",".join("?" for _ in owner_ips)
    exclusion = f" WHERE ip NOT IN ({owner_placeholders})" if owner_ips else ""
    with _db_connect() as conn:
        site_bans = [dict(row) for row in conn.execute("SELECT ip,reason,banned_at,banned_by,username,user_agent FROM ip_bans" + exclusion + " ORDER BY banned_at DESC LIMIT 300", owner_ips).fetchall()]
        known_clients = [dict(row) for row in conn.execute("SELECT ip,user_agent,first_seen,last_seen FROM known_admin_clients" + exclusion + " ORDER BY last_seen DESC LIMIT 30", owner_ips).fetchall()]
        page_alerts = [dict(row) for row in conn.execute("SELECT ip,user_agent,first_seen,last_seen,last_alert_at,visit_count FROM admin_login_page_alerts" + exclusion + " ORDER BY last_seen DESC LIMIT 50", owner_ips).fetchall()]
        device_bans = [dict(row) for row in conn.execute("SELECT username,MAX(ip) AS ip,MAX(reason) AS reason,MAX(banned_at) AS banned_at,COUNT(*) AS device_count FROM device_bans GROUP BY username ORDER BY MAX(banned_at) DESC LIMIT 150").fetchall()]
        if owner_ips:
            device_bans = [item for item in device_bans if not _is_owner_ip(str(item.get("ip") or ""))]
    for item in known_clients:
        item["device"] = _browser_label(item.get("user_agent", ""))
    for item in page_alerts:
        item["device"] = _browser_label(item.get("user_agent", ""))
    security_rows = bans + site_bans + known_clients + page_alerts
    try:
        # GeoIP enrichment is supplementary. Never let a slow third-party lookup
        # block the Security refresh or hide the underlying IP/device records.
        await asyncio.wait_for(_enrich_ip_locations(security_rows, max_lookups=6), timeout=4.0)
    except Exception as exc:
        print(f"[Security] GeoIP enrichment skipped during status refresh: {exc}")
        for item in security_rows:
            if item.get("ip"):
                item.setdefault("location", "Location lookup pending")
                item.setdefault("country", "Unknown")
    return aiohttp.web.json_response({"ok": True, "two_factor": _admin_security_ready(),
                                      "server_time": time.time(),
                                      "security_warning": "Password metadata needs repair" if not record else "",
                                      "password_changed_at": float(record.get("password_changed_at") or 0),
                                      "permanent_ip_bans": bans[:200],
                                      "site_ip_bans": site_bans,
                                      "device_bans": device_bans,
                                      "known_admin_clients": known_clients,
                                      "admin_login_page_visits": page_alerts})


async def api_admin_change_password(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        body = await request.json()
        current_password = str(body.get("current_password") or "")
        new_password = str(body.get("new_password") or "")
        confirm_password = str(body.get("confirm_password") or "")
        otp = str(body.get("otp") or "")
        if not _verify_admin_password(current_password):
            return aiohttp.web.json_response({"ok": False, "error": "Current admin password is incorrect."}, status=403)
        otp_counter = _verify_admin_totp(otp)
        if otp_counter is None:
            return aiohttp.web.json_response({"ok": False, "error": "Authenticator code is invalid or already used."}, status=403)
        if new_password != confirm_password:
            return aiohttp.web.json_response({"ok": False, "error": "New passwords do not match."}, status=400)
        if len(new_password) < 12 or not any(c.islower() for c in new_password) or not any(c.isupper() for c in new_password) or not any(c.isdigit() for c in new_password) or not any(not c.isalnum() for c in new_password):
            return aiohttp.web.json_response({"ok": False, "error": "Use at least 12 characters with uppercase, lowercase, number and symbol."}, status=400)
        if hmac.compare_digest(current_password, new_password):
            return aiohttp.web.json_response({"ok": False, "error": "Choose a different password."}, status=400)
        record = _admin_password_hash(new_password)
        record["last_totp_counter"] = int(otp_counter)
        _save_json_file(ADMIN_SECURITY_FILE, record)
        try:
            os.chmod(ADMIN_SECURITY_FILE, 0o600)
        except OSError:
            pass
        # Password rotation invalidates every other admin session immediately.
        for old_token, data in list(_sessions.items()):
            if data.get("is_admin"):
                _sessions.pop(old_token, None)
        token = _make_session_token()
        _sessions[token] = {"username": "__admin__", "is_admin": True, "created": time.time(), "auth_level": "owner_totp"}
        resp = aiohttp.web.json_response({"ok": True, "message": "Admin password changed. The previous password is now invalid."})
        _set_admin_session_cookie(resp, request, token)
        return resp
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Could not update the admin password."}, status=500)


async def api_admin_unban_ip(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        body = await request.json()
        ip = str(body.get("ip") or "").strip()
        ip = str(ipaddress.ip_address(ip))
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "A valid IP address is required."}, status=400)
    data = _load_admin_guard()
    existed = ip in data["banned"]
    data["banned"].pop(ip, None)
    data["failures"].pop(ip, None)
    _save_json_file(ADMIN_LOGIN_GUARD_FILE, data)
    return aiohttp.web.json_response({"ok": True, "removed": existed})


async def api_admin_ip_ban(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    try:
        ip = str(ipaddress.ip_address(str(body.get("ip") or "").strip()))
    except ValueError:
        return aiohttp.web.json_response({"ok": False, "error": "A valid IPv4 or IPv6 address is required"}, status=400)
    if _is_owner_ip(ip):
        return aiohttp.web.json_response({"ok": False, "error": "The configured owner/admin IP is protected and cannot be blocked."}, status=400)
    if ip == _get_client_ip(request):
        return aiohttp.web.json_response({"ok": False, "error": "You cannot block the IP address used by your current admin session."}, status=400)
    reason = str(body.get("reason") or "Blocked by site administrator").strip()[:300]
    username = str(body.get("username") or "")[:80]
    with _db_connect() as conn:
        conn.execute("INSERT INTO ip_bans(ip,reason,banned_at,banned_by,username,user_agent) VALUES(?,?,?,?,?,?) ON CONFLICT(ip) DO UPDATE SET reason=excluded.reason,banned_at=excluded.banned_at,banned_by=excluded.banned_by,username=excluded.username,user_agent=excluded.user_agent", (ip, reason, time.time(), "__admin__", username, str(body.get("user_agent") or "")[:500]))
    _audit_event("IP address blocked", request, actor="__admin__", category="security", details={"ip": ip, "username": username, "reason": reason})
    return aiohttp.web.json_response({"ok": True, "ip": ip})


async def api_admin_ip_unban(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        body = await request.json()
        ip = str(ipaddress.ip_address(str(body.get("ip") or "").strip()))
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "A valid IP address is required"}, status=400)
    with _db_connect() as conn:
        result = conn.execute("DELETE FROM ip_bans WHERE ip=?", (ip,))
        removed = result.rowcount > 0
    _audit_event("IP address unblocked", request, actor="__admin__", category="security", details={"ip": ip, "removed": removed})
    return aiohttp.web.json_response({"ok": True, "removed": removed})


async def api_admin_user_device_ban(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    username = str(body.get("username") or "").strip().lower()[:80]
    reason = str(body.get("reason") or "Permanent account, known-device and observed-IP block by administrator").strip()[:300]
    users = load_users()
    user = users.get(username)
    if not user or user.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Customer account not found or cannot be blocked."}, status=404)
    now = time.time()
    current_admin_ip = _get_client_ip(request)
    owner_ips = _owner_ip_addresses()
    with _db_connect() as conn:
        device_rows = conn.execute("SELECT device_key,ip,user_agent FROM user_presence_devices WHERE username=?", (username,)).fetchall()
        ips = set(str(row["ip"] or "") for row in device_rows if row["ip"])
        ips.update(str(user.get(key) or "") for key in ("last_login_ip", "registered_ip") if user.get(key))
        device_count = 0
        for row in device_rows:
            key = str(row["device_key"] or "")
            if not key:
                continue
            conn.execute("INSERT INTO device_bans(device_key,username,ip,reason,banned_at,banned_by,user_agent) VALUES(?,?,?,?,?,?,?) ON CONFLICT(device_key) DO UPDATE SET username=excluded.username,ip=excluded.ip,reason=excluded.reason,banned_at=excluded.banned_at,banned_by=excluded.banned_by,user_agent=excluded.user_agent",
                         (key, username, str(row["ip"] or ""), reason, now, "__admin__", str(row["user_agent"] or "")[:500]))
            device_count += 1
        blocked_ips = []
        for ip in ips:
            try:
                canonical_ip = str(ipaddress.ip_address(ip))
            except ValueError:
                continue
            if canonical_ip in owner_ips or canonical_ip == current_admin_ip:
                continue
            conn.execute("INSERT INTO ip_bans(ip,reason,banned_at,banned_by,username,user_agent) VALUES(?,?,?,?,?,?) ON CONFLICT(ip) DO UPDATE SET reason=excluded.reason,banned_at=excluded.banned_at,banned_by=excluded.banned_by,username=excluded.username,user_agent=excluded.user_agent",
                         (canonical_ip, reason, now, "__admin__", username, str(user.get("last_login_user_agent") or user.get("registered_user_agent") or "")[:500]))
            blocked_ips.append(canonical_ip)
    user["device_ban"] = {"reason": reason, "created": now, "blocked_devices": device_count, "blocked_ips": len(blocked_ips), "type": "permanent"}
    # Preserve any separate moderation ban record; device_ban is enforced independently at login and /api/me.
    save_users(users)
    for token, data in list(_sessions.items()):
        if str(data.get("username") or "").lower() == username:
            _sessions.pop(token, None)
    _audit_event("Account, known devices and observed IPs permanently blocked", request, actor="__admin__", category="security",
                 details={"username": username, "devices": device_count, "ips": blocked_ips, "reason": reason})
    return aiohttp.web.json_response({"ok": True, "username": username, "blocked_devices": device_count, "blocked_ips": blocked_ips,
                                      "account_permanently_blocked": True,
                                      "note": "Existing account access is blocked from every network. Known browser cookies and observed IPs are also blocked. A cleared browser on a brand-new VPN IP cannot be reliably identified by IP controls alone."})


async def api_admin_user_device_unban(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    username = str(body.get("username") or "").strip().lower()[:80]
    users = load_users()
    user = users.get(username)
    if not user or user.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Customer account not found."}, status=404)
    with _db_connect() as conn:
        removed_devices = conn.execute("DELETE FROM device_bans WHERE username=?", (username,)).rowcount
        removed_ips = conn.execute("DELETE FROM ip_bans WHERE username=?", (username,)).rowcount
    user.pop("device_ban", None)
    save_users(users)
    _audit_event("Account device/IP access block released", request, actor="__admin__", category="security",
                 details={"username": username, "devices_released": removed_devices, "ips_released": removed_ips})
    return aiohttp.web.json_response({"ok": True, "username": username, "devices_released": removed_devices, "ips_released": removed_ips})


async def api_admin_audit_logs(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        limit = max(25, min(500, int(request.query.get("limit", "250"))))
    except ValueError:
        limit = 250
    try:
        offset = max(0, min(10_000_000, int(request.query.get("offset", "0"))))
    except ValueError:
        offset = 0
    category = str(request.query.get("category") or "all").lower()
    search = str(request.query.get("q") or "").strip().lower()[:120]
    owner_ips = sorted(_owner_ip_addresses())
    owner_placeholders = ",".join("?" for _ in owner_ips)
    clauses = [f"ip NOT IN ({owner_placeholders})"] if owner_ips else []
    args = list(owner_ips)
    if category != "all":
        clauses.append("category=?")
        args.append(category)
    if search:
        clauses.append("(lower(actor) LIKE ? OR lower(action) LIKE ? OR lower(ip) LIKE ? OR lower(path) LIKE ? OR lower(user_agent) LIKE ? OR lower(details_json) LIKE ?)")
        term = f"%{search}%"
        args.extend([term, term, term, term, term, term])
    where_sql = " WHERE " + " AND ".join(clauses) if clauses else ""
    query = "SELECT id,occurred_at,actor,category,action,ip,user_agent,path,method,details_json FROM audit_logs" + where_sql + " ORDER BY id DESC LIMIT ? OFFSET ?"
    count_query = "SELECT COUNT(*) FROM audit_logs" + where_sql
    presence_query = "SELECT username,ip,user_agent,first_seen,last_seen,last_path FROM user_presence_devices" + (f" WHERE ip NOT IN ({owner_placeholders})" if owner_ips else "") + " ORDER BY last_seen DESC LIMIT 500"
    with _db_connect() as conn:
        rows = [dict(row) for row in conn.execute(query, [*args, limit, offset]).fetchall()]
        presence = [dict(row) for row in conn.execute(presence_query, owner_ips).fetchall()]
        total = int(conn.execute("SELECT COUNT(*) FROM audit_logs" + (f" WHERE ip NOT IN ({owner_placeholders})" if owner_ips else ""), owner_ips).fetchone()[0])
        matched_total = int(conn.execute(count_query, args).fetchone()[0])
    for row in rows:
        try:
            row["details"] = json.loads(row.pop("details_json") or "{}")
        except ValueError:
            row["details"] = {}
        row["device"] = _browser_label(row.get("user_agent", ""))
    now = time.time()
    for item in presence:
        item["online"] = now - float(item.get("last_seen") or 0) <= PRESENCE_ONLINE_WINDOW_SECONDS
        item["device"] = _browser_label(item.get("user_agent", ""))
        item["is_anonymous"] = str(item.get("username", "")).startswith("visitor:")
        if item["is_anonymous"]:
            item["username"] = "Anonymous visitor " + str(item["username"]).split(":", 1)[-1]
    await _enrich_ip_locations(rows + presence)
    online_identities = {str(item.get("username") or "") for item in presence if item["online"]}
    return aiohttp.web.json_response({"ok": True, "logs": rows, "presence": presence, "total": total, "matched_total": matched_total,
                                      "offset": offset, "next_offset": offset + len(rows), "has_more": offset + len(rows) < matched_total,
                                      "online_users": len(online_identities), "online_devices": sum(1 for x in presence if x["online"]),
                                      "location_source": "IP geolocation estimate"},
                                     headers={"Cache-Control": "no-store"})


def _create_database_backup(kind: str = "manual") -> tuple[str, str]:
    """Create a consistent SQLite snapshot and ZIP all persistent application data."""
    os.makedirs(BACKUPS_DIR, exist_ok=True)
    safe_kind = "before-reset" if kind == "before-reset" else "manual"
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup_name = f"database-backup-{safe_kind}-{stamp}.zip"
    backup_path = os.path.join(BACKUPS_DIR, backup_name)
    fd, staged_db = __import__("tempfile").mkstemp(prefix="matrix-glory-", suffix=".sqlite3", dir=BACKUPS_DIR)
    os.close(fd)
    try:
        with _db_connect() as source, sqlite3.connect(staged_db) as destination:
            source.backup(destination)
        with zipfile.ZipFile(backup_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.write(staged_db, "database/matrix_glory.sqlite3")
            for root, dirs, files in os.walk(DATA_DIR):
                dirs[:] = [d for d in dirs if os.path.abspath(os.path.join(root, d)) != os.path.abspath(BACKUPS_DIR)]
                for filename in files:
                    full_path = os.path.join(root, filename)
                    if os.path.abspath(full_path) in (os.path.abspath(backup_path), os.path.abspath(staged_db), os.path.abspath(DATABASE_FILE)) or filename.endswith((".tmp", "-wal", "-shm")):
                        continue
                    try:
                        archive.write(full_path, os.path.relpath(full_path, DATA_DIR))
                    except OSError:
                        continue
        return backup_name, backup_path
    except Exception:
        try:
            os.remove(backup_path)
        except OSError:
            pass
        raise
    finally:
        try:
            os.remove(staged_db)
        except OSError:
            pass


async def api_admin_database_backups(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    os.makedirs(BACKUPS_DIR, exist_ok=True)
    files = []
    for name in os.listdir(BACKUPS_DIR):
        path = _safe_database_backup_path(name)
        if path and os.path.isfile(path):
            files.append({"name": name, "size": os.path.getsize(path), "created": os.path.getmtime(path), "url": "/api/admin/database/backup/" + name})
    files.sort(key=lambda item: item["created"], reverse=True)
    return aiohttp.web.json_response({"ok": True, "backups": files[:50], "latest": files[0] if files else None}, headers={"Cache-Control": "no-store"})


async def api_admin_database_backup_create(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        name, path = await asyncio.to_thread(_create_database_backup, "manual")
        _audit_event("Created manual database backup", request, actor="__admin__", category="database", details={"backup": name, "bytes": os.path.getsize(path)})
        return aiohttp.web.json_response({"ok": True, "backup": name, "backup_url": "/api/admin/database/backup/" + name, "bytes": os.path.getsize(path)})
    except Exception as exc:
        return aiohttp.web.json_response({"ok": False, "error": "Database backup failed: " + str(exc)[:180]}, status=500)


_DATABASE_BACKUP_NAME_RE = re.compile(r"^database-backup-(?:manual|before-reset)-\d{8}-\d{6}-\d{6}\.zip$")


def _safe_database_backup_path(name: str) -> Optional[str]:
    """Resolve only generated backup ZIPs directly inside BACKUPS_DIR; never follow symlinks."""
    candidate_name = str(name or "")
    if not _DATABASE_BACKUP_NAME_RE.fullmatch(candidate_name):
        return None
    backup_root = os.path.realpath(BACKUPS_DIR)
    candidate = os.path.join(BACKUPS_DIR, candidate_name)
    if os.path.islink(candidate):
        return None
    resolved = os.path.realpath(candidate)
    if os.path.dirname(resolved) != backup_root:
        return None
    return resolved


async def api_admin_database_backup_delete(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    if not isinstance(body, dict):
        body = {}
    name = str(body.get("name") or "").strip()
    confirmation = str((body or {}).get("confirmation") or "")
    if confirmation != name or not name:
        return aiohttp.web.json_response({"ok": False, "error": "Type the exact backup filename to confirm deletion."}, status=400)
    path = _safe_database_backup_path(name)
    if not path:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid or protected backup path."}, status=400)
    if not os.path.isfile(path):
        return aiohttp.web.json_response({"ok": False, "error": "Backup file not found."}, status=404)
    try:
        size = os.path.getsize(path)
        await asyncio.to_thread(os.remove, path)
        _audit_event("Deleted database backup", request, actor="__admin__", category="database", details={"backup": name, "bytes": size})
        return aiohttp.web.json_response({"ok": True, "deleted": name, "bytes": size}, headers={"Cache-Control": "no-store"})
    except OSError as exc:
        return aiohttp.web.json_response({"ok": False, "error": "Could not delete backup: " + str(exc)[:160]}, status=500)


async def api_admin_database_status(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        with _db_connect() as conn:
            kv_count = conn.execute("SELECT COUNT(*) FROM kv_store").fetchone()[0]
            audit_count = conn.execute("SELECT COUNT(*) FROM audit_logs").fetchone()[0]
            presence_count = conn.execute("SELECT COUNT(DISTINCT username) FROM user_presence_devices").fetchone()[0]
            ip_ban_count = conn.execute("SELECT COUNT(*) FROM ip_bans").fetchone()[0]
            launch_count = conn.execute("SELECT COUNT(*) FROM launch_history").fetchone()[0]
            conn.execute("PRAGMA wal_checkpoint(PASSIVE)")
        size = os.path.getsize(DATABASE_FILE) if os.path.isfile(DATABASE_FILE) else 0
        backups = [os.path.join(BACKUPS_DIR, name) for name in os.listdir(BACKUPS_DIR) if name.endswith(".zip")]
        last_backup = max((os.path.getmtime(x) for x in backups), default=0)
        return aiohttp.web.json_response({"ok": True, "engine": "SQLite · WAL · synchronous FULL", "database_file": os.path.basename(DATABASE_FILE), "data_directory": DATA_DIR, "database_bytes": size, "stored_records": int(kv_count), "audit_events": int(audit_count), "known_users": int(presence_count), "ip_blocks": int(ip_ban_count), "launch_records": int(launch_count), "last_backup": last_backup, "persistent_volume_configured": bool(DATA_DIR_EXPLICIT), "storage_mode": "DATA_DIR environment path" if DATA_DIR_EXPLICIT else "Application default data path"})
    except Exception as exc:
        return aiohttp.web.json_response({"ok": False, "error": f"Database status unavailable: {str(exc)[:200]}"}, status=500)


async def api_admin_create_coupon(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    try:
        credits = int(body.get("credits", 1))
        count = max(1, min(20, int(body.get("count", 1))))
        max_uses = int(body.get("max_uses", 1))
    except (TypeError, ValueError):
        return aiohttp.web.json_response({"ok": False, "error": "Credits and quantity must be whole numbers"}, status=400)
    if credits < 1 or credits > 1_000_000_000:
        return aiohttp.web.json_response({"ok": False, "error": "Credits must be between 1 and 1,000,000,000"}, status=400)
    if max_uses < 0 or max_uses > 1_000_000:
        return aiohttp.web.json_response({"ok": False, "error": "Redemption limit must be 0 (unlimited) or 1 to 1,000,000"}, status=400)
    custom_code = str(body.get("code") or "").strip().upper()
    if custom_code:
        premium_custom_pattern = r"MTX-GLORY-(?:[A-HJ-NP-Z2-9]{4}-){3}[A-HJ-NP-Z2-9]{4}"
        if not re.fullmatch(premium_custom_pattern, custom_code):
            return aiohttp.web.json_response({"ok": False, "error": "Custom code must use the premium MTX-GLORY format with four 4-character blocks"}, status=400)
        count = 1
    coupons = load_coupons()
    codes = []
    now_t = time.time()
    for index in range(count):
        code = custom_code if custom_code else _generate_premium_coupon_code(coupons)
        if code in coupons:
            return aiohttp.web.json_response({"ok": False, "error": "This redeem code already exists"}, status=409)
        coupons[code] = {"credits": credits, "created": now_t, "created_by": s.get("username", "__admin__"), "custom": bool(custom_code), "max_uses": max_uses, "used_count": 0, "used_by": None}
        codes.append(code)
    save_coupons(coupons)
    return aiohttp.web.json_response({"ok": True, "code": codes[0], "codes": codes, "credits": credits, "count": len(codes), "max_uses": max_uses, "custom": bool(custom_code)})


async def api_admin_coupons(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    out = []
    for code, value in load_coupons().items():
        item = dict(value) if isinstance(value, dict) else {}
        item.setdefault("max_uses", 1)
        item.setdefault("used_count", 1 if item.get("used_by") else 0)
        item["remaining_uses"] = None if int(item.get("max_uses", 1) or 0) == 0 else max(0, int(item.get("max_uses", 1) or 0) - int(item.get("used_count", 0) or 0))
        out.append({"code": code, **item})
    out.sort(key=lambda x: x.get("created", 0), reverse=True)
    return aiohttp.web.json_response({"ok": True, "coupons": out})


async def api_admin_users(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    now = time.time()
    owner_ips = sorted(_owner_ip_addresses())
    owner_placeholders = ",".join("?" for _ in owner_ips)
    presence_sql = "SELECT device_key,username,ip,user_agent,first_seen,last_seen,last_path FROM user_presence_devices"
    if owner_ips:
        presence_sql += f" WHERE ip NOT IN ({owner_placeholders})"
    presence_sql += " ORDER BY last_seen DESC"
    with _db_connect() as conn:
        presence_rows = [dict(row) for row in conn.execute(presence_sql, owner_ips).fetchall()]
        banned_ips = {row["ip"] for row in conn.execute("SELECT ip FROM ip_bans").fetchall()}
        device_banned_users = {str(row[0]) for row in conn.execute("SELECT DISTINCT username FROM device_bans").fetchall()}
        device_ban_counts = {str(row[0]): int(row[1]) for row in conn.execute("SELECT username,COUNT(*) FROM device_bans GROUP BY username").fetchall()}
    grouped_presence = {}
    for row in presence_rows:
        grouped_presence.setdefault(str(row.get("username") or ""), []).append(row)
    out = []
    for username, record in load_users().items():
        devices = grouped_presence.get(username, [])
        # Rows are sorted newest-first. Any active browser means the account is online.
        latest = devices[0] if devices else {}
        active = [item for item in devices if now - float(item.get("last_seen") or 0) <= PRESENCE_ONLINE_WINDOW_SECONDS]
        if active:
            latest = active[0]
        presence_seen = float(latest.get("last_seen") or 0)
        last_login_seen = float(record.get("last_login") or 0)
        session_seen = max((float(data.get("last_activity") or data.get("created") or 0) for data in _sessions.values()
                            if str(data.get("username") or "").lower() == str(username).lower() and not data.get("is_admin")), default=0.0)
        last_seen = max(presence_seen, last_login_seen, session_seen)
        active_session_count = sum(1 for data in _sessions.values()
                                   if str(data.get("username") or "").lower() == str(username).lower()
                                   and not data.get("is_admin")
                                   and now - float(data.get("last_activity") or data.get("created") or 0) <= PRESENCE_ONLINE_WINDOW_SECONDS)
        # When the most recent account login is newer than the last heartbeat,
        # show that login's saved network/browser metadata instead of stale data.
        use_login_meta = bool(last_login_seen > presence_seen)
        ip = str((record.get("last_login_ip") if use_login_meta else latest.get("ip")) or "")
        if not ip or ip.lower() == "unknown":
            ip = str(record.get("last_login_ip") or record.get("registered_ip") or "")
        if _is_owner_ip(ip):
            ip = ""
        ua = str((record.get("last_login_user_agent") if use_login_meta else latest.get("user_agent")) or record.get("registered_user_agent") or "")
        out.append({
            "username": username, "credits": record.get("credits", 0), "guilds": record.get("guilds", []),
            "created": record.get("created", 0), "is_admin": bool(record.get("is_admin")),
            "ban": record.get("ban") or None, "device_ban": record.get("device_ban") or None,
            "device_banned": bool(record.get("device_ban") or username in device_banned_users),
            "blocked_device_count": int(device_ban_counts.get(username, 0)),
            "ip": ip, "ip_banned": bool(ip and ip in banned_ips),
            "last_seen": last_seen, "last_path": latest.get("last_path") or "",
            "user_agent": ua, "device": _browser_label(ua) if ua else ("Last login · device details unavailable" if last_seen else "Unknown device"),
            "online": bool(active or active_session_count), "active_devices": max(len(active), active_session_count), "tracked_devices": len(devices),
            "last_login": float(record.get("last_login") or 0)
        })
    out.sort(key=lambda x: x.get("created", 0), reverse=True)
    await _enrich_ip_locations(out)
    return aiohttp.web.json_response({"ok": True, "users": out})


async def api_admin_add_credits(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    username = str(body.get("username", "")).strip().lower()
    try:
        amount = int(body.get("amount", 0))
    except (TypeError, ValueError):
        return aiohttp.web.json_response({"ok": False, "error": "Credit amount must be a whole number"}, status=400)
    # Keep credit values inside JavaScript's exact integer range while allowing
    # very large custom grants/deductions from the admin panel.
    max_safe_credit = 9_007_199_254_740_991
    if abs(amount) > max_safe_credit:
        return aiohttp.web.json_response({"ok": False, "error": "Credit amount is above the safe integer limit"}, status=400)
    users = load_users()
    if username not in users:
        return aiohttp.web.json_response({"ok": False, "error": "User not found"})
    if users[username].get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Admin account credits cannot be adjusted here"}, status=400)
    users[username]["credits"] = min(max_safe_credit, max(0, int(users[username].get("credits", 0) or 0) + amount))
    save_users(users)
    return aiohttp.web.json_response({"ok": True, "new_balance": users[username]["credits"]})


async def api_admin_notices(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    return aiohttp.web.json_response({"ok": True, "notices": load_notices()})


async def api_admin_notice_create(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    title = str(body.get("title", "")).strip()
    msg = str(body.get("message", "")).strip()
    if not title or not msg:
        return aiohttp.web.json_response({"ok": False, "error": "Title and message required"})
    notices = load_notices()
    notices.append({"id": secrets.token_hex(6), "title": title, "message": msg, "active": True, "created": time.time()})
    save_notices(notices)
    return aiohttp.web.json_response({"ok": True})


async def api_admin_notice_dismiss(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    nid = str(body.get("id", "")).strip()
    save_notices([n for n in load_notices() if n.get("id") != nid])
    return aiohttp.web.json_response({"ok": True})


async def api_admin_payments(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    rows = load_payments()
    rows.sort(key=lambda item: item.get("created", 0), reverse=True)
    return aiohttp.web.json_response({"ok": True, "payments": rows})


async def api_admin_payment_action(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    body = await request.json()
    payment_id = str(body.get("payment_id", "")).strip()
    action = str(body.get("action", "")).strip().lower()
    if action == "cancel":
        action = "reject"
    payments = load_payments()
    payment = next((item for item in payments if item.get("id") == payment_id), None)
    if not payment:
        return aiohttp.web.json_response({"ok": False, "error": "Payment request not found"}, status=404)
    if payment.get("status") != "pending":
        return aiohttp.web.json_response({"ok": False, "error": "This payment request has already been processed"}, status=409)
    username = str(payment.get("username") or "")
    amount = int(payment.get("credits", 0) or 0)
    if action == "approve":
        users = load_users()
        user = users.get(username)
        if not user:
            return aiohttp.web.json_response({"ok": False, "error": "The payment owner no longer exists"}, status=404)
        if amount < 1:
            return aiohttp.web.json_response({"ok": False, "error": "Invalid credit amount"}, status=400)
        user["credits"] = int(user.get("credits", 0)) + amount
        save_users(users)
        payment["status"] = "approved"
        payment["approved_at"] = time.time()
        payment["note"] = f"Payment verified. {amount} credits added to your balance."
        notification_title = "Payment APPROVED"
        notification_message = f"Your payment was approved. {amount} credits have been added to your balance. Payment ID: {payment_id}."
    elif action == "reject":
        payment["status"] = "rejected"
        payment["rejected_at"] = time.time()
        payment["note"] = "Payment was rejected by admin. No credits were added. Contact support if you need help."
        notification_title = "Payment REJECTED"
        notification_message = f"Your payment was rejected. No credits were added. Payment ID: {payment_id}. Contact support if you believe this is a mistake."
    else:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid payment action"}, status=400)
    payment["processed_by"] = s.get("username", "admin")
    save_payments(payments)
    # Save the in-app Inbox item first so the customer receives the status update
    # even when Web Push is unavailable, denied, or a device endpoint has expired.
    nid = _create_user_notification(username, notification_title, notification_message, "/dashboard")
    try:
        user_push = await _send_push_to_account(username, notification_title, notification_message, "/dashboard", nid)
    except Exception as exc:
        print(f"[Payments] Web Push delivery failed for {payment_id}: {exc}")
        user_push = {"devices": 0, "sent": 0, "failed": 0, "error": "Push delivery unavailable; Inbox notification was saved."}
    return aiohttp.web.json_response({
        "ok": True,
        "payment": payment,
        "user_notification": {"id": nid, **user_push},
        "notification_saved": True,
    })

async def api_admin_tickets(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    rows = load_support_tickets()
    rows.sort(key=lambda item: item.get("created", 0), reverse=True)
    return aiohttp.web.json_response({"ok": True, "tickets": rows})


async def api_admin_ticket_action(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    ticket_id = str(body.get("ticket_id", "")).strip()
    action = str(body.get("action", "")).strip().lower()
    status = str(body.get("status", "")).strip().lower()
    reply = str(body.get("admin_reply", "")).strip()[:2000]
    tickets = load_support_tickets()
    if action == "clear_all":
        removed = len(tickets)
        save_support_tickets([])
        return aiohttp.web.json_response({"ok": True, "removed": removed})
    if action == "delete":
        before = len(tickets)
        tickets = [item for item in tickets if str(item.get("id")) != ticket_id]
        if len(tickets) == before:
            return aiohttp.web.json_response({"ok": False, "error": "Ticket not found"})
        save_support_tickets(tickets)
        return aiohttp.web.json_response({"ok": True, "deleted": ticket_id})
    if status not in ("open", "in_review", "resolved"):
        return aiohttp.web.json_response({"ok": False, "error": "Invalid ticket status"})
    ticket = next((item for item in tickets if item.get("id") == ticket_id), None)
    if not ticket:
        return aiohttp.web.json_response({"ok": False, "error": "Ticket not found"})
    ticket["status"] = status
    ticket["updated_at"] = time.time()
    ticket["admin_reply"] = reply
    ticket["handled_by"] = s.get("username", "admin")
    save_support_tickets(tickets)
    return aiohttp.web.json_response({"ok": True, "ticket": ticket})


async def api_admin_stats(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    users = load_users()
    coupons = load_coupons()
    total_spent = sum(sum(int(g.get("credit_cost", g.get("count", 0)) or 0) for g in u.get("guilds", [])) for u in users.values())
    payments = load_payments()
    approved_payments = [p for p in payments if str(p.get("status") or "").lower() == "approved"]
    total_revenue_usdt = round(sum(float(p.get("amount_usdt", 0) or 0) for p in approved_payments), 8)
    pending_payments = sum(1 for p in payments if str(p.get("status") or "").lower() == "pending")
    now_ts = time.time()
    customer_users = {k: v for k, v in users.items() if not v.get("is_admin")}
    active_bans = sum(1 for v in customer_users.values() if v.get("ban") and (v["ban"].get("type") == "permanent" or float(v["ban"].get("until") or 0) > now_ts))
    total_squads_launched = sum(len(u.get("guilds", [])) for u in customer_users.values())
    revenue_days = []
    for day_offset in range(6, -1, -1):
        day_start = (int(now_ts // 86400) - day_offset) * 86400
        day_key = datetime.fromtimestamp(day_start).strftime("%Y-%m-%d")
        day_total = sum(float(p.get("amount_usdt", 0) or 0) for p in approved_payments if datetime.fromtimestamp(float(p.get("approved_at") or p.get("created") or 0)).strftime("%Y-%m-%d") == day_key)
        revenue_days.append({"date": day_key, "label": datetime.fromtimestamp(day_start).strftime("%a"), "revenue": round(day_total, 4)})
    accs = list(bot_state.accounts.values())
    online_bots = sum(
        1 for a in accs
        if not a.get("is_paused")
        and any(k in str(a.get("status", "")).upper() for k in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "JOINING", "CONNECTING"))
    )
    active_matches = sum(int(a.get("active_matches", 0) or 0) for a in accs)
    clan_hist = _load_clan_history()
    team_records = load_all_team_files()
    active_clan_ids = {str(t.get("clan_id") or "") for t in team_records if str(t.get("clan_id") or "").isdigit()}
    refresh_admin_clans = [
        asyncio.create_task(_refresh_clan_if_stale(cid, next((str(t.get("region") or "BD").upper() for t in team_records if str(t.get("clan_id") or "") == cid), "BD")))
        for cid in active_clan_ids if cid.isdigit()
    ]
    if refresh_admin_clans:
        try:
            await asyncio.wait(refresh_admin_clans, timeout=4.0)
        except Exception:
            pass
        clan_hist = _load_clan_history()
    guild_total_glory = 0
    guild_weekly_glory = 0
    bot_glory_total = 0
    glory_sync_times = []
    synced_guild_count = 0
    for clan_id in active_clan_ids:
        cached = globals().get("_clan_info_cache", {}).get(clan_id, {})
        latest = (cached.get("data") if isinstance(cached, dict) else None) or (clan_hist.get(clan_id, {}) or {}).get("last_info") or {}
        guild_total_glory += int(latest.get("total_glory", 0) or 0)
        guild_weekly_glory += int(latest.get("weekly_glory", 0) or 0)
        sync_at = int(latest.get("updated_at", 0) or (clan_hist.get(clan_id, {}) or {}).get("last_sync_at", 0) or 0)
        if sync_at:
            glory_sync_times.append(sync_at)
            if (now_ts - sync_at) <= 45:
                synced_guild_count += 1
    seen_bot_glory_ids = set()
    expected_bot_glory_ids = set()
    active_squad_ids = set()
    live_status_tokens = ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "JOINING", "CONNECTING")
    for team in team_records:
        team_accounts = team.get("accounts", []) or []
        resolved_live = []
        squad_is_running = False
        for account in team_accounts:
            uid = str(account.get("uid") or "").strip()
            account_id = str(account.get("account_id") or "").strip()
            live_records = []
            for alias in (uid, account_id):
                record = bot_state.get_account(alias) if alias else None
                if record and all(record is not existing for existing in live_records):
                    live_records.append(record)
            live = {}
            for record in sorted(live_records, key=lambda item: float(item.get("updated_at", 0) or 0)):
                live.update(record)
            status_text = str(live.get("status") or "UNKNOWN").upper()
            running = not bool(live.get("is_paused") or status_text == "PAUSED") and any(token in status_text for token in live_status_tokens)
            if running:
                squad_is_running = True
            resolved_live.append((account, live))
        if not squad_is_running:
            continue
        squad_id = str(team.get("group_id") or team.get("clan_id") or "")
        if squad_id:
            active_squad_ids.add(squad_id)
        clan_id = str(team.get("clan_id") or "")
        clan_data = clan_hist.get(clan_id, {}) or {}
        member_map = clan_data.get("member_glory", {}) or {}
        baseline_map = clan_data.get("initial_member_glory", {}) or {}
        seen_map = clan_data.get("member_glory_seen_at", {}) or {}
        for account, live in resolved_live:
            expected_id = str(live.get("uid") or account.get("account_id") or account.get("uid") or "")
            if expected_id:
                expected_bot_glory_ids.add(expected_id)
            snapshot = _member_glory_snapshot(account, live, member_map, baseline_map, seen_map)
            dedupe_id = str(expected_id or snapshot.get("matched_key") or "")
            if snapshot["available"] and dedupe_id and dedupe_id not in seen_bot_glory_ids:
                bot_glory_total += int(snapshot["current"])
                seen_bot_glory_ids.add(dedupe_id)
    live_weekly_glory = sum(int((clan_hist.get(cid, {}).get("last_info") or {}).get("weekly_glory", 0) or 0) for cid in active_clan_ids)
    return aiohttp.web.json_response({
        "ok": True,
        "total_users": len(customer_users),
        "total_credits": sum(int(u.get("credits", 0)) for u in customer_users.values()),
        "total_spent": total_spent,
        "total_revenue_usdt": total_revenue_usdt,
        "approved_payments": len(approved_payments),
        "pending_payments": pending_payments,
        "active_users": len(customer_users),
        "banned_users": active_bans,
        "total_squads_launched": total_squads_launched,
        "revenue_days": revenue_days,
        "total_coupons": len(coupons),
        "total_coupon_credits": sum(int(c.get("credits", 0)) for c in coupons.values()),
        "total_glory": live_weekly_glory or _load_glory(),
        "total_guild_glory": guild_total_glory,
        "weekly_guild_glory": guild_weekly_glory,
        "total_bot_glory": bot_glory_total,
        "synced_bot_glory_count": len(seen_bot_glory_ids),
        "expected_bot_glory_count": len(expected_bot_glory_ids),
        "active_squad_count": len(active_squad_ids),
        "synced_guild_count": synced_guild_count,
        "expected_guild_count": len(active_clan_ids),
        "glory_updated_at": max(glory_sync_times, default=0),
        "total_matches": bot_state.total_matches,
        "online_bots": online_bots,
        "total_bots": len(accs),
        "active_matches": active_matches,
    }, headers={"Cache-Control": "no-store, max-age=0", "Pragma": "no-cache", "Expires": "0"})


async def api_admin_coupon_delete(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    mode = str(body.get("mode") or "single").strip().lower()
    code = str(body.get("code") or "").strip().upper()
    coupons = load_coupons()
    removed = 0
    if mode == "used":
        for k in [k for k, v in coupons.items() if v.get("used_by")]:
            del coupons[k]
            removed += 1
    elif code and code in coupons:
        del coupons[code]
        removed = 1
    else:
        return aiohttp.web.json_response({"ok": False, "error": "Coupon not found"})
    save_coupons(coupons)
    return aiohttp.web.json_response({"ok": True, "removed": removed})


async def api_admin_user_action(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    username = str(body.get("username") or "").strip().lower()
    action = str(body.get("action") or "").strip().lower()
    users = load_users()
    if action == "create_user":
        pw = str(body.get("password") or "").strip()
        cr = max(0, int(body.get("credits", 0) or 0))
        if len(username) < 3 or not username.isalnum():
            return aiohttp.web.json_response({"ok": False, "error": "Username must be ≥3 alphanumeric chars"})
        if len(pw) < 4:
            return aiohttp.web.json_response({"ok": False, "error": "Password must be at least 4 characters"})
        if username in users:
            return aiohttp.web.json_response({"ok": False, "error": "Username already exists"})
        users[username] = {"password": _hash_password(pw), "credits": cr, "created": time.time(), "guilds": [], "is_admin": False}
        save_users(users)
        return aiohttp.web.json_response({"ok": True, "username": username, "credits": cr})
    if username not in users:
        return aiohttp.web.json_response({"ok": False, "error": "User not found"})
    if action == "set_credits":
        val = max(0, int(body.get("credits", 0)))
        users[username]["credits"] = val
        save_users(users)
        return aiohttp.web.json_response({"ok": True, "new_balance": val})
    if action == "reset_password":
        pw = str(body.get("password") or "").strip()
        if len(pw) < 4:
            return aiohttp.web.json_response({"ok": False, "error": "Password must be at least 4 characters"})
        users[username]["password"] = _hash_password(pw)
        save_users(users)
        return aiohttp.web.json_response({"ok": True})
    if action == "ban_user":
        if users[username].get("is_admin"):
            return aiohttp.web.json_response({"ok": False, "error": "Cannot ban the admin account"})
        ban_type = str(body.get("ban_type") or "permanent").lower()
        reason = str(body.get("reason") or "No reason provided").strip()[:300]
        now = time.time()
        if ban_type == "temporary":
            try:
                duration_hours = float(body.get("duration_hours", 24))
            except (TypeError, ValueError):
                duration_hours = 24
            if not (1 <= duration_hours <= 24 * 365):
                return aiohttp.web.json_response({"ok": False, "error": "Temporary ban must be 1 hour to 365 days"}, status=400)
            users[username]["ban"] = {"type": "temporary", "until": now + duration_hours * 3600, "reason": reason, "created": now}
        elif ban_type == "permanent":
            users[username]["ban"] = {"type": "permanent", "until": None, "reason": reason, "created": now}
        else:
            return aiohttp.web.json_response({"ok": False, "error": "Invalid ban type"}, status=400)
        save_users(users)
        for token, session_data in list(_sessions.items()):
            if str(session_data.get("username") or "").lower() == username:
                _sessions.pop(token, None)
        return aiohttp.web.json_response({"ok": True, "ban": users[username]["ban"]})
    if action == "unban_user":
        users[username].pop("ban", None)
        save_users(users)
        return aiohttp.web.json_response({"ok": True})
    if action == "delete_user":
        if users[username].get("is_admin"):
            return aiohttp.web.json_response({"ok": False, "error": "Cannot delete admin account"})
        del users[username]
        save_users(users)
        return aiohttp.web.json_response({"ok": True})
    return aiohttp.web.json_response({"ok": False, "error": "Invalid user action"})


async def api_admin_squads(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    res = await api_teams(request)
    return res



def _saved_guest_accounts_storage_diagnostics() -> dict:
    """Inspect saved guest-account storage without exposing credentials or attempting sign-in."""
    settings = load_site_settings()
    result = {
        "file": os.path.basename(SAVED_GUEST_ACCOUNTS_FILE),
        "exists": os.path.isfile(SAVED_GUEST_ACCOUNTS_FILE),
        "encryption_key_configured": bool(str(os.environ.get("SAVED_ACCOUNTS_ENCRYPTION_KEY") or "").strip()),
        "encryption_key_valid": False,
        "use_saved_accounts_enabled": bool(settings.get("use_saved_accounts", False)),
        "count": 0,
        "max_accounts": MAX_SAVED_GUEST_ACCOUNTS,
        "status": "missing",
        "login_test": "not_performed_offline_diagnostics_only",
    }
    try:
        _saved_guest_accounts_fernet()
        result["encryption_key_valid"] = True
        if result["exists"]:
            stat = os.stat(SAVED_GUEST_ACCOUNTS_FILE)
            result["size_bytes"] = int(stat.st_size)
            result["modified_at"] = int(stat.st_mtime)
            result["mode"] = oct(stat.st_mode & 0o777)
            rows = _load_saved_guest_accounts()
            result["count"] = len(rows)
            result["status"] = "ready" if rows else "empty"
        else:
            result["status"] = "missing"
    except Exception as exc:
        result["status"] = "error"
        # These messages describe configuration/storage, never credential values.
        result["error"] = str(exc)[:240]
    if result["use_saved_accounts_enabled"] and result["status"] in ("missing", "empty"):
        result["status"] = "error"
        result["error"] = "Saved-account mode is ON, but accounts.txt is missing or contains no usable records"
    return result


async def api_admin_region_account_inventory(request):
    """Admin-only encrypted inventory CRUD. This endpoint is offline-only and never logs accounts in."""
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401,
                                         headers={"Cache-Control": "no-store"})
    no_store = {"Cache-Control": "no-store", "Pragma": "no-cache"}
    if request.method == "GET":
        region = str(request.query.get("region") or "").strip().upper()
        try:
            if region:
                rows = REGION_ACCOUNT_INVENTORY.safe_rows(region)
                return aiohttp.web.json_response({"ok": True, "region": region, "accounts": rows,
                                                  "count": len(rows), "max_accounts": REGION_INVENTORY_MAX,
                                                  "file": f"account_{region.lower()}.json.enc"}, headers=no_store)
            return aiohttp.web.json_response({"ok": True, "regions": REGION_ACCOUNT_INVENTORY.summary(),
                                              "max_accounts_per_region": REGION_INVENTORY_MAX,
                                              "encryption_ready": _saved_guest_accounts_encryption_ready()}, headers=no_store)
        except InventoryError as exc:
            return aiohttp.web.json_response({"ok": False, "error": str(exc)}, status=400, headers=no_store)
        except Exception:
            return aiohttp.web.json_response({"ok": False, "error": "Could not read region inventory"}, status=503, headers=no_store)

    if request.content_length and request.content_length > 1_500_000:
        return aiohttp.web.json_response({"ok": False, "error": "Request is too large (maximum 1.5 MB)"}, status=413, headers=no_store)
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400, headers=no_store)
    if not isinstance(body, dict):
        return aiohttp.web.json_response({"ok": False, "error": "JSON body must be an object"}, status=400, headers=no_store)
    action = str(body.get("action") or "").strip().lower()
    region = str(body.get("region") or "").strip().upper()
    try:
        if action == "diagnostics":
            guest_storage = _saved_guest_accounts_storage_diagnostics()
            region_storage = REGION_ACCOUNT_INVENTORY.diagnostics()
            enabled_regions = load_site_settings().get("enabled_regions", list(REGION_OPTIONS.keys()))
            launch_source = "saved_accounts_txt" if guest_storage.get("use_saved_accounts_enabled") else "automatic_guest_generator"
            note = (
                "The current launch setting selects accounts.txt. Region Inventory is a separate encrypted storage area and is not connected to the game sign-in/launch pipeline."
                if launch_source == "saved_accounts_txt" else
                "The current launch setting selects the automatic guest generator. Saved accounts.txt and Region Inventory are not selected by this setting."
            )
            return aiohttp.web.json_response({
                "ok": True,
                "checked_at": int(time.time()),
                "launch_source": launch_source,
                "enabled_regions": enabled_regions,
                "saved_guest_accounts": guest_storage,
                "region_inventory": region_storage,
                "scope": "storage_and_configuration_only",
                "note": note,
            }, headers=no_store)
        if action == "validate":
            result = REGION_ACCOUNT_INVENTORY.validate_document(region, body.get("document"))
            # This only checks JSON structure and field formats. It never performs a real account login.
            return aiohttp.web.json_response({"ok": True, **result}, headers=no_store)
        if action == "import":
            result = REGION_ACCOUNT_INVENTORY.import_rows(region, body.get("document"), body.get("mode", "merge"))
            _audit_event("Region account inventory imported", request, actor=str(session.get("username") or "admin"),
                         category="engine", details={"region": result["region"], "imported": result["imported"], "total": result["total"]})
            return aiohttp.web.json_response({"ok": True, **result}, headers=no_store)
        if action == "add":
            result = REGION_ACCOUNT_INVENTORY.add(region, body.get("account"))
            _audit_event("Region account inventory entry added", request, actor=str(session.get("username") or "admin"),
                         category="engine", details={"region": result["region"], "total": result["total"]})
            return aiohttp.web.json_response({"ok": True, **result}, headers=no_store)
        if action == "delete":
            result = REGION_ACCOUNT_INVENTORY.delete(region, body.get("uid"))
            _audit_event("Region account inventory entry deleted", request, actor=str(session.get("username") or "admin"),
                         category="engine", details={"region": result["region"], "total": result["total"]})
            return aiohttp.web.json_response({"ok": True, **result}, headers=no_store)
        if action == "clear":
            result = REGION_ACCOUNT_INVENTORY.clear(region)
            _audit_event("Region account inventory cleared", request, actor=str(session.get("username") or "admin"),
                         category="engine", details={"region": result["region"]})
            return aiohttp.web.json_response({"ok": True, **result}, headers=no_store)
        if action == "export":
            # Secrets are returned only after an explicit export request by an authenticated admin.
            result = REGION_ACCOUNT_INVENTORY.export_document(region)
            return aiohttp.web.json_response({"ok": True, **result}, headers=no_store)
        return aiohttp.web.json_response({"ok": False, "error": "Unsupported inventory action"}, status=400, headers=no_store)
    except InventoryError as exc:
        return aiohttp.web.json_response({"ok": False, "error": str(exc)}, status=400, headers=no_store)
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Region inventory operation failed"}, status=503, headers=no_store)


async def api_admin_saved_accounts(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401,
                                         headers={"Cache-Control": "no-store"})
    if request.method == "GET":
        try:
            records = _load_saved_guest_accounts()
            stats = _saved_guest_account_pool_stats()
            return aiohttp.web.json_response({
                "ok": True,
                "accounts": [{"uid": row["uid"], "password_set": True} for row in records],
                "count": stats["count"], "in_use": stats["in_use"], "available": stats["available"],
                "max_accounts": MAX_SAVED_GUEST_ACCOUNTS,
                "encryption_ready": _saved_guest_accounts_encryption_ready(),
            }, headers={"Cache-Control": "no-store"})
        except Exception as exc:
            return aiohttp.web.json_response({"ok": False, "error": str(exc),
                                             "encryption_ready": _saved_guest_accounts_encryption_ready()},
                                            status=503, headers={"Cache-Control": "no-store"})
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400)
    submitted = body.get("accounts") if isinstance(body, dict) else None
    if not isinstance(submitted, list):
        return aiohttp.web.json_response({"ok": False, "error": "Accounts must be a list"}, status=400)
    if len(submitted) > MAX_SAVED_GUEST_ACCOUNTS:
        return aiohttp.web.json_response({"ok": False, "error": f"Maximum {MAX_SAVED_GUEST_ACCOUNTS} accounts are allowed"}, status=400)
    try:
        existing = _load_saved_guest_accounts()
        old_by_uid = {str(row["uid"]).casefold(): row for row in existing}
        cleaned, seen = [], set()
        for index, item in enumerate(submitted, 1):
            if not isinstance(item, dict):
                return aiohttp.web.json_response({"ok": False, "error": f"Account row {index} is invalid"}, status=400)
            uid = str(item.get("uid") or "").strip()
            password = str(item.get("password") or "")
            if not uid and not password:
                continue
            if not re.fullmatch(r"[A-Za-z0-9_-]{4,128}", uid):
                return aiohttp.web.json_response({"ok": False, "error": f"Account {index}: ID must contain 4–128 letters, numbers, _ or -"}, status=400)
            key = uid.casefold()
            if key in seen:
                return aiohttp.web.json_response({"ok": False, "error": f"Duplicate account ID: {uid}"}, status=400)
            if not password:
                old = old_by_uid.get(key)
                if not old:
                    return aiohttp.web.json_response({"ok": False, "error": f"Enter a password for new account {uid}"}, status=400)
                password = str(old.get("password") or "")
            if len(password) > 256 or any(ch in password for ch in "\r\n\x00"):
                return aiohttp.web.json_response({"ok": False, "error": f"Account {index}: password is invalid or too long"}, status=400)
            if not password:
                return aiohttp.web.json_response({"ok": False, "error": f"Account {index}: password is required"}, status=400)
            cleaned.append({"uid": uid, "password": password})
            seen.add(key)
        _save_saved_guest_accounts(cleaned)
        stats = _saved_guest_account_pool_stats()
        _audit_event("Saved guest account pool updated", request, actor=str(session.get("username") or "admin"),
                     category="engine", details={"count": stats["count"]})
        return aiohttp.web.json_response({"ok": True, "count": stats["count"], "in_use": stats["in_use"],
                                          "available": stats["available"], "max_accounts": MAX_SAVED_GUEST_ACCOUNTS},
                                         headers={"Cache-Control": "no-store"})
    except Exception as exc:
        return aiohttp.web.json_response({"ok": False, "error": str(exc)}, status=503,
                                         headers={"Cache-Control": "no-store"})

async def api_admin_settings(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    if request.method == "POST":
        body = await request.json()
        if any(k in body for k in ("payment_id", "enabled_regions", "whatsapp_url", "telegram_url", "guest_prefix")):
            site = load_site_settings()
            if "payment_id" in body:
                site["payment_id"] = str(body.get("payment_id", "") or "").strip()[:100]
            if "enabled_regions" in body and isinstance(body.get("enabled_regions"), list):
                site["enabled_regions"] = [str(code).upper() for code in body["enabled_regions"]
                                           if str(code).upper() in REGION_OPTIONS]
            if "whatsapp_url" in body:
                site["whatsapp_url"] = _normalize_contact_url(body.get("whatsapp_url"), ("wa.me", "whatsapp.com", "api.whatsapp.com"))
            if "telegram_url" in body:
                site["telegram_url"] = _normalize_contact_url(body.get("telegram_url"), ("t.me", "telegram.me"))
            if "guest_prefix" in body:
                site["guest_prefix"] = _normalize_guest_prefix(body.get("guest_prefix"))
            save_site_settings(site)
        if "max_concurrent_matches" in body:
            br_engine.MAX_CONCURRENT_MATCHES = max(0, int(body["max_concurrent_matches"]))
        if "match_idle_timeout" in body:
            br_engine.MATCH_IDLE_TIMEOUT = max(8.0, float(body["match_idle_timeout"]))
        if "match_search_timeout" in body:
            br_engine.MATCH_SEARCH_TIMEOUT = max(15.0, float(body["match_search_timeout"]))
        if "token_cache_ttl" in body:
            v = max(300, int(body["token_cache_ttl"]))
            br_engine.TOKEN_CACHE_TTL = v
            globals()["TOKEN_CACHE_TTL"] = v
        if "use_saved_accounts" in body:
            use_saved = bool(body.get("use_saved_accounts"))
            if use_saved:
                try:
                    saved_pool = _load_saved_guest_accounts()
                except Exception as exc:
                    return aiohttp.web.json_response({"ok": False, "error": str(exc)}, status=503)
                if len(saved_pool) < 4:
                    return aiohttp.web.json_response({"ok": False, "error": "Save at least 4 valid guest accounts before enabling saved-account mode."}, status=400)
            site = load_site_settings()
            site["use_saved_accounts"] = use_saved
            save_site_settings(site)
        bot_state.log(
            f"[ADMIN] Engine updated: MaxConc={br_engine.MAX_CONCURRENT_MATCHES}, Idle={br_engine.MATCH_IDLE_TIMEOUT}s, Search={br_engine.MATCH_SEARCH_TIMEOUT}s",
            "info",
        )
    site_settings = load_site_settings()
    return aiohttp.web.json_response({
        "ok": True,
        "max_concurrent_matches": int(br_engine.MAX_CONCURRENT_MATCHES),
        "match_idle_timeout": float(br_engine.MATCH_IDLE_TIMEOUT),
        "match_search_timeout": float(br_engine.MATCH_SEARCH_TIMEOUT),
        "token_cache_ttl": int(br_engine.TOKEN_CACHE_TTL),
        "payment_id": site_settings["payment_id"],
        "whatsapp_url": site_settings.get("whatsapp_url", ""),
        "telegram_url": site_settings.get("telegram_url", ""),
        "guest_prefix": site_settings.get("guest_prefix", "MTX"),
        "use_saved_accounts": bool(site_settings.get("use_saved_accounts", False)),
        "saved_accounts_count": (_saved_guest_account_pool_count_safe() if _saved_guest_accounts_encryption_ready() else 0),
        "saved_accounts_encryption_ready": _saved_guest_accounts_encryption_ready(),
        "regions": [
            {"code": code, "label": label, "enabled": code in site_settings["enabled_regions"]}
            for code, label in REGION_OPTIONS.items()
        ],
    })


async def api_admin_site_controls(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    if request.method == "POST":
        try:
            body = await request.json()
        except Exception:
            return aiohttp.web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400)
        body = body if isinstance(body, dict) else {}
        start_at = _parse_schedule_timestamp(body.get("maintenance_start_at"))
        end_at = _parse_schedule_timestamp(body.get("maintenance_end_at"))
        if bool(start_at) != bool(end_at) or (start_at and end_at and end_at <= start_at):
            return aiohttp.web.json_response({"ok": False, "error": "Choose both a valid maintenance start and end time; the end must be after the start."}, status=400)
        controls = save_site_controls(body)
        _audit_event("Updated site controls", request, category="settings", details={"maintenance_enabled": controls["maintenance_enabled"], "custom_404_enabled": controls.get("custom_404_enabled", True), "public_dashboard_404_enabled": controls.get("public_dashboard_404_enabled", False), "maintenance_start_at": controls["maintenance_start_at"], "maintenance_end_at": controls["maintenance_end_at"], "update_type": controls["update_type"]})
        bot_state.log("[ADMIN] Site controls updated", "info")
    else:
        controls = load_site_controls()
    return aiohttp.web.json_response({"ok": True, **controls})


async def api_presence_heartbeat(request):
    """Refresh the current first-party browser presence and its cookie."""
    session = _current_user(request)
    username = str(session.get("username") or "") if session and not session.get("is_admin") else ""
    ip = _get_client_ip(request)
    device_key = _presence_cookie_key(request) or secrets.token_urlsafe(32)
    authenticated = bool(username)
    ua = str(request.headers.get("User-Agent", "") or "")[:500]
    if not _is_owner_ip(ip):
        if authenticated:
            presence_name = username
        else:
            # Anonymous visitors are tracked independently per browser cookie.
            presence_name = "visitor:" + hashlib.sha256(device_key.encode("utf-8", errors="ignore")).hexdigest()[:12].upper()
        _record_presence_for_device(presence_name, request, device_key)
    response = aiohttp.web.json_response({"ok": True, "authenticated": authenticated,
        "online_window_seconds": PRESENCE_ONLINE_WINDOW_SECONDS, "server_time": time.time()}, headers={"Cache-Control": "no-store"})
    if not _presence_cookie_key(request) and not _is_owner_ip(ip):
        _set_presence_device_cookie(response, request, device_key)
    return response


async def api_site_status(request):
    controls = load_site_controls()
    return aiohttp.web.json_response({
        "ok": True,
        "maintenance_enabled": controls["maintenance_active"],
        "custom_404_enabled": controls.get("custom_404_enabled", True),
        "public_dashboard_404_enabled": controls.get("public_dashboard_404_enabled", False),
        "maintenance_message": controls["maintenance_message"],
        "maintenance_start_at": controls["maintenance_start_at"],
        "maintenance_end_at": controls["maintenance_end_at"],
        "update_version": controls["update_version"],
        "update_title": controls["update_title"],
        "update_message": controls["update_message"],
        "update_type": controls["update_type"],
        "update_id": controls["update_id"],
    }, headers={"Cache-Control": "no-store, no-cache, must-revalidate", "Pragma": "no-cache", "Expires": "0"})


async def api_admin_database_reset(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    if str(body.get("confirmation") or "") != "RESET ALL DATA":
        return aiohttp.web.json_response({"ok": False, "error": "Type RESET ALL DATA exactly to confirm"}, status=400)
    if bot_state.creating:
        return aiohttp.web.json_response({"ok": False, "error": "A squad generation is still running. Wait for it to finish before resetting the database so no new records are written during the backup/reset."}, status=409)

    try:
        backup_name, backup_path = await asyncio.to_thread(_create_database_backup, "before-reset")
    except Exception as exc:
        return aiohttp.web.json_response({"ok": False, "error": f"Could not create the pre-reset backup: {str(exc)[:180]}"}, status=500)

    # Keep owner authentication/security, VAPID keys, public site settings and
    # maintenance schedules. Remove all customer operational records/history.
    for path in (USERS_FILE, COUPONS_FILE, NOTICES_FILE, PAYMENTS_FILE, SUPPORT_TICKETS_FILE,
                 PUSH_SUBSCRIPTIONS_FILE, USER_NOTIFICATIONS_FILE, PUSH_HISTORY_FILE,
                 ACCOUNTS_FILE, TOKEN_CACHE_FILE, DEVICES_FILE, CLAN_HISTORY_FILE, GLORY_FILE,
                 os.path.join(DATA_DIR, "clan_state.json")):
        _delete_json_file(path)
    _save_json_file(USERS_FILE, {})
    _save_json_file(COUPONS_FILE, {})
    _save_json_file(NOTICES_FILE, [])
    _save_json_file(PAYMENTS_FILE, [])
    _save_json_file(SUPPORT_TICKETS_FILE, [])
    _save_json_file(PUSH_SUBSCRIPTIONS_FILE, {})
    _save_json_file(USER_NOTIFICATIONS_FILE, [])
    _save_json_file(PUSH_HISTORY_FILE, [])
    _save_json_file(ACCOUNTS_FILE, [])
    _save_json_file(TOKEN_CACHE_FILE, {})
    _save_json_file(DEVICES_FILE, {})
    _save_json_file(CLAN_HISTORY_FILE, {})
    _save_json_file(ADMIN_LOGIN_GUARD_FILE, {"failures": {}, "banned": {}})
    _save_glory(0)
    if os.path.isdir(TEAMS_DIR):
        for root, _, filenames in os.walk(TEAMS_DIR):
            for filename in filenames:
                if filename.lower().endswith(".json"):
                    _delete_json_file(os.path.join(root, filename))
    for uid in list(bot_state.writers):
        bot_state.close_writers_for_account(uid)
    pending_workers = []
    for task in list(bot_state.account_workers.values()):
        try:
            if task and not task.done():
                task.cancel()
                pending_workers.append(task)
        except Exception:
            pass
    if pending_workers:
        await asyncio.gather(*pending_workers, return_exceptions=True)
    bot_state.accounts.clear()
    bot_state.account_credentials.clear()
    bot_state.account_workers.clear()
    bot_state.auth_to_game_id.clear()
    bot_state.game_to_auth_id.clear()
    bot_state.writers.clear()
    bot_state.paused.clear()
    bot_state.logs = []
    bot_state.total_matches = 0
    bot_state.matches_started = 0
    bot_state.total_exp_gained = 0
    bot_state.creating = False
    bot_state.create_meta.update({"active": False, "stage_text": "Idle", "done": 0, "step": 0})
    bot_state.start_time = time.time()
    try:
        _global_match_counter.clear()
        globals()["_token_cache_memo"] = {}
        globals()["_token_cache_memo_time"] = 0
        globals()["_teams_memo"] = None
        globals()["_teams_memo_time"] = 0
        globals()["_clan_info_cache"].clear()
        globals()["_glory_memo"] = 0
        br_engine.GLORY_COUNT = 0
        br_engine._DEVICES_MEMORY_CACHE = {}
        br_engine._DEVICES_CACHE_LOADED = False
        with _db_connect() as conn:
            conn.execute("DELETE FROM audit_logs")
            conn.execute("DELETE FROM user_presence")
            conn.execute("DELETE FROM user_presence_devices")
            conn.execute("DELETE FROM launch_history")
            conn.execute("DELETE FROM launch_refunds")
            conn.execute("DELETE FROM ip_bans")
            conn.execute("DELETE FROM known_admin_clients")
            conn.execute("DELETE FROM admin_login_page_alerts")
            conn.execute("DELETE FROM ip_geo_cache")
            conn.execute("DELETE FROM coupon_redemptions")
    except Exception:
        pass
    _audit_event("Application database reset", request, actor="__admin__", category="database", details={"backup": backup_name})
    _sessions.clear()
    new_token = _make_session_token()
    _sessions[new_token] = {"username": "__admin__", "is_admin": True, "created": time.time(), "auth_level": "owner_totp"}
    response = aiohttp.web.json_response({"ok": True, "backup": backup_name, "backup_url": "/api/admin/database/backup/" + backup_name, "message": "Application data reset. Owner credentials, site settings, scheduled maintenance and VAPID keys were preserved; customer and visitor history/security blocks were cleared."})
    _set_admin_session_cookie(response, request, new_token)
    return response


async def api_admin_database_backup_download(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    name = str(request.match_info.get("name") or "")
    path = _safe_database_backup_path(name)
    if not path:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid backup name"}, status=400)
    if not os.path.isfile(path):
        return aiohttp.web.json_response({"ok": False, "error": "Backup file not found"}, status=404)
    return aiohttp.web.FileResponse(path, headers={"Content-Disposition": f'attachment; filename="{name}"'})


async def api_admin_push_delete(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    notification_id = str(body.get("id") or "").strip()
    clear_all = bool(body.get("all"))
    history = _load_push_history()
    inbox = _load_user_notifications()
    if clear_all:
        removed_history = len(history)
        removed_inbox = len(inbox)
        _save_push_history([])
        _save_user_notifications([])
        return aiohttp.web.json_response({"ok": True, "removed_history": removed_history, "removed_inbox": removed_inbox})
    if not notification_id:
        return aiohttp.web.json_response({"ok": False, "error": "Notification ID required"}, status=400)
    new_history = [item for item in history if str(item.get("id") or "") != notification_id]
    new_inbox = [item for item in inbox if str(item.get("id") or "") != notification_id]
    removed = (len(history) - len(new_history)) + (len(inbox) - len(new_inbox))
    if not removed:
        return aiohttp.web.json_response({"ok": False, "error": "Notification not found"}, status=404)
    _save_push_history(new_history)
    _save_user_notifications(new_inbox)
    return aiohttp.web.json_response({"ok": True, "removed": removed})


async def api_admin_sync_guild(request):
    """Queue a force-refresh job for the selected admin squad without holding an HTTP request open."""
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    group_id = str(body.get("group_id") or "").strip()
    clan_id = str(body.get("clan_id") or body.get("guild_id") or "").strip()
    region = str(body.get("region") or "BD").strip().upper() or "BD"
    teams = load_all_team_files()
    matching = [
        team for team in teams
        if str(team.get("clan_id") or team.get("guild_id") or "").strip() == clan_id
        and (not group_id or str(team.get("group_id") or team.get("clan_id") or team.get("guild_id") or "").strip() == group_id)
    ]
    if not clan_id or not clan_id.isdigit() or not matching:
        return aiohttp.web.json_response({"ok": False, "error": "Squad/guild not found. Refresh Live Squads and try again."}, status=404)
    region = str(matching[0].get("region") or region).upper()

    # Reuse an in-flight job for this guild instead of stacking identical API calls.
    for active in _admin_guild_sync_jobs.values():
        active_guilds = [tuple(x) for x in active.get("guilds", [])]
        if active.get("status") == "running" and (clan_id, region) in active_guilds:
            return aiohttp.web.json_response({
                "ok": True, "status": "running", "job_id": active["job_id"],
                "total": active["total"], "message": "This guild is already being synced.",
            }, status=202)

    job_id = secrets.token_hex(12)
    _admin_guild_sync_jobs[job_id] = {
        "job_id": job_id, "kind": "single_guild", "status": "running",
        "started_at": time.time(), "total": 1, "completed": 0,
        "synced": 0, "guild_api_synced": 0, "failed": 0, "pending_members": 0,
        "current_guild": clan_id, "current_region": region,
        "guilds": [[clan_id, region]], "results": [], "message": "Guild sync queued.",
    }
    task = asyncio.create_task(
        _run_admin_guild_sync_job(job_id, [(clan_id, region)]),
        name=f"admin-single-guild-sync-{job_id}",
    )
    _admin_guild_sync_tasks[job_id] = task
    bot_state.log(f"[ADMIN] Single squad sync queued: group={group_id or 'n/a'} guild={clan_id}/{region}", "info")
    return aiohttp.web.json_response({
        "ok": True, "status": "running", "job_id": job_id, "total": 1,
        "message": "Guild sync started. This panel will follow progress.",
    }, status=202)



async def _run_admin_guild_sync_job(job_id: str, guilds: list) -> None:
    job = _admin_guild_sync_jobs.get(job_id)
    if not job:
        return
    semaphore = asyncio.Semaphore(2)

    async def _sync_one(guild):
        cid, region = guild
        async with semaphore:
            try:
                result = await asyncio.wait_for(fetch_clan_info_live(cid, region=region, force=True), timeout=75.0)
                expected_groups = _clan_expected_member_key_groups(cid)
                matched_members = int(result.get("members_matched", 0) or 0)
                expected_members = int(result.get("members_expected", len(expected_groups)) or 0)
                members_complete = bool(result.get("members_complete", (not expected_members) or matched_members >= expected_members))
                guild_success = bool(result.get("sync_ok"))
                success = guild_success and members_complete
                message = "" if success else (
                    "Guild API sync failed" if not guild_success else
                    f"Guild refreshed; {matched_members}/{expected_members} bot contributions matched"
                )
                return {
                    "clan_id": cid, "region": region, "ok": success,
                    "guild_synced": guild_success, "members_complete": members_complete,
                    "matched_members": matched_members, "expected_members": expected_members,
                    "clan_name": str(result.get("clan_name") or "")[:80],
                    "total_glory": int(result.get("total_glory", 0) or 0),
                    "weekly_glory": int(result.get("weekly_glory", 0) or 0),
                    "updated_at": int(result.get("updated_at") or 0), "error": message,
                }
            except asyncio.TimeoutError:
                return {"clan_id": cid, "region": region, "ok": False, "guild_synced": False, "error": "Sync timed out after 75 seconds"}
            except Exception as exc:
                return {"clan_id": cid, "region": region, "ok": False, "guild_synced": False, "error": str(exc)[:180]}

    try:
        async def _sync_and_record(guild):
            job["current_guild"] = guild[0]
            job["current_region"] = guild[1]
            result = await _sync_one(guild)
            # All writes happen on this event loop; no blocking I/O is done
            # between the append and counter updates.
            job["results"].append(result)
            job["completed"] = len(job["results"])
            job["synced"] = sum(1 for item in job["results"] if item.get("ok"))
            job["guild_api_synced"] = sum(1 for item in job["results"] if item.get("guild_synced"))
            job["failed"] = job["completed"] - job["synced"]
            job["pending_members"] = sum(max(0, int(item.get("expected_members", 0)) - int(item.get("matched_members", 0))) for item in job["results"])
            return result

        await asyncio.gather(*(_sync_and_record(guild) for guild in guilds), return_exceptions=False)
        job["status"] = "completed"
        job["finished_at"] = time.time()
        job["message"] = (
            f"Guild API refreshed {job['guild_api_synced']}/{job['total']}. "
            f"Full bot contribution sync: {job['synced']}/{job['total']}; "
            f"{job['failed']} partial/failed; {job['pending_members']} bot contribution(s) pending."
        )
        bot_state.log(f"[ADMIN] Sync All Guilds completed: {job['synced']}/{job['total']} complete, {job['failed']} partial/failed, {job['pending_members']} contributions pending", "info" if job["failed"] == 0 else "warning")
    except asyncio.CancelledError:
        job["status"] = "cancelled"
        job["message"] = "Guild sync job was cancelled."
        raise
    except Exception as exc:
        job["status"] = "failed"
        job["message"] = str(exc)[:240]
        bot_state.log(f"[ADMIN] Sync All Guilds job failed: {str(exc)[:160]}", "error")
    finally:
        if job.get("status") == "running":
            job["status"] = "completed"
        # Keep recent completed jobs available for the admin UI; bound memory use.
        finished = [key for key, value in _admin_guild_sync_jobs.items() if value.get("status") != "running"]
        for old_id in sorted(finished, key=lambda key: _admin_guild_sync_jobs[key].get("started_at", 0))[:-20]:
            _admin_guild_sync_jobs.pop(old_id, None)
        _admin_guild_sync_tasks.pop(job_id, None)


async def api_admin_bulk_sync_status(request):
    session = _current_user(request)
    if not session or not session.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    job_id = str(request.query.get("job_id") or "").strip()
    job = _admin_guild_sync_jobs.get(job_id)
    if not job:
        return aiohttp.web.json_response({"ok": False, "error": "Sync job not found or expired"}, status=404)
    return aiohttp.web.json_response({"ok": True, **job}, headers={"Cache-Control": "no-store"})


async def api_admin_bulk_action(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    action = str(body.get("action") or "").strip().lower()
    if action == "clear_logs":
        bot_state.logs = []
        return aiohttp.web.json_response({"ok": True, "message": "Logs cleared"})
    if action == "sync_guilds":
        global _admin_guild_sync_task
        teams = load_all_team_files()
        guild_map = {}
        for team in teams:
            cid = str(team.get("clan_id") or team.get("guild_id") or "").strip()
            if not cid.isdigit():
                continue
            region = str(team.get("region") or "BD").upper()
            guild_map[(cid, region)] = True
        guilds = sorted(guild_map.keys())
        if not guilds:
            return aiohttp.web.json_response({"ok": True, "status": "completed", "synced": 0, "failed": 0, "total": 0, "results": [], "message": "No valid guild IDs are attached to the current squads."})
        if _admin_guild_sync_task and not _admin_guild_sync_task.done():
            active_job = next((item for item in _admin_guild_sync_jobs.values() if item.get("status") == "running" and item.get("kind") == "all_guilds"), None)
            if active_job:
                return aiohttp.web.json_response({"ok": True, "status": "running", "job_id": active_job["job_id"], "total": active_job["total"], "message": "A Sync All Guilds job is already running."}, status=202)
        job_id = secrets.token_hex(12)
        _admin_guild_sync_jobs[job_id] = {
            "job_id": job_id, "kind": "all_guilds", "status": "running", "started_at": time.time(),
            "total": len(guilds), "completed": 0, "synced": 0,
            "guild_api_synced": 0, "failed": 0, "pending_members": 0,
            "current_guild": "", "current_region": "", "guilds": [[cid, region] for cid, region in guilds],
            "results": [], "message": "Guild sync job queued.",
        }
        _admin_guild_sync_task = asyncio.create_task(_run_admin_guild_sync_job(job_id, guilds), name=f"admin-guild-sync-{job_id}")
        _admin_guild_sync_tasks[job_id] = _admin_guild_sync_task
        bot_state.log(f"[ADMIN] Sync All Guilds started for {len(guilds)} unique guild/region pair(s)", "info")
        return aiohttp.web.json_response({"ok": True, "status": "running", "job_id": job_id, "total": len(guilds), "message": f"Sync started for {len(guilds)} unique guild(s)."}, status=202)
    if action in ("pause_all", "resume_all"):
        new_p = (action == "pause_all")
        for u in list(bot_state.accounts.keys()):
            bot_state.toggle_pause(u, new_p)
        return aiohttp.web.json_response({"ok": True, "paused": new_p, "affected": len(bot_state.accounts)})
    if action == "restart_all":
        teams = load_all_team_files()
        restarted = sum(_restart_team_accounts(t) for t in teams)
        return aiohttp.web.json_response({"ok": True, "restarted": restarted, "squads": len(teams)})
    return aiohttp.web.json_response({"ok": False, "error": "Invalid bulk action"})


async def api_admin_logs(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    logs = list(bot_state.logs[-150:])
    return aiohttp.web.json_response({"ok": True, "logs": logs})


async def api_admin_history(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        limit = max(25, min(500, int(request.query.get("limit", "250"))))
        offset = max(0, min(10_000_000, int(request.query.get("offset", "0"))))
    except (TypeError, ValueError):
        limit, offset = 250, 0
    with _db_connect() as conn:
        total = int(conn.execute("SELECT COUNT(*) FROM launch_history").fetchone()[0])
        stored = conn.execute("SELECT record_json FROM launch_history ORDER BY launch_at DESC, rowid DESC LIMIT ? OFFSET ?", (limit, offset)).fetchall()
    rows = []
    for item in stored:
        try:
            g = json.loads(item["record_json"])
        except (ValueError, TypeError):
            continue
        ua = str(g.get("user_agent") or "")
        launch_ip = str(g.get("source_ip") or "")
        if _is_owner_ip(launch_ip):
            launch_ip = ""
        rows.append({
            "username": g.get("username") or "unknown",
            "launch_id": g.get("launch_id") or "legacy",
            "guild_id": g.get("clan_id") or g.get("guild_id"),
            "guild_name": g.get("guild_name") or "",
            "count": g.get("count", 4),
            "requested_count": g.get("requested_count", g.get("count", 4)),
            "region": g.get("region", "BD"),
            "credits_spent": g.get("credit_cost", 1),
            "credits_before": g.get("credits_before"),
            "credits_after": g.get("refund_balance") if g.get("refunded") else g.get("credits_after"),
            "refunded": bool(g.get("refunded")),
            "refund_amount": int(g.get("refund_amount") or 0),
            "refund_status": g.get("refund_status") or "",
            "group_id": g.get("group_id") or "",
            "account_count": max(len(g.get("account_ids") or []), int(g.get("actual_account_count") or g.get("account_count") or 0)),
            "actual_account_count": max(len(g.get("account_ids") or []), int(g.get("actual_account_count") or g.get("account_count") or 0)),
            "bots_created": max(len(g.get("account_ids") or []), int(g.get("bots_created") or g.get("actual_account_count") or g.get("account_count") or 0)),
            "expected_count": int(g.get("expected_count") or g.get("requested_count") or g.get("count") or 4),
            "account_ids": g.get("account_ids") or [],
            "refunded": bool(g.get("refunded")),
            "refund_status": g.get("refund_status") or "not_required",
            "refund_balance": g.get("refund_balance"),
            "finished_at": g.get("finished_at"),
            "failure_reason": g.get("failure_reason") or "",
            "status": g.get("status", "recorded"),
            "ip": launch_ip,
            "user_agent": ua,
            "device": _browser_label(ua),
            "at": g.get("at", 0),
        })
    await _enrich_ip_locations(rows)
    return aiohttp.web.json_response({"ok": True, "history": rows, "total": total, "offset": offset, "next_offset": offset + len(rows), "has_more": offset + len(rows) < total}, headers={"Cache-Control": "no-store"})


# ==================== WEB APPLICATION INITIALIZATION ====================
@aiohttp.web.middleware
async def site_maintenance_middleware(request, handler):
    # Keep the public hostname canonical so both www and apex resolve to the same SEO URL.
    if request.host.lower().split(":", 1)[0] == "www.matrix-cheats.xyz":
        return aiohttp.web.HTTPMovedPermanently(
            location="https://matrix-cheats.xyz" + request.rel_url.path_qs,
            headers={"Cache-Control": "public, max-age=3600"},
        )
    # IP blocks reject every application route server-side. This prevents loading
    # fresh pages/APIs, but cannot erase source already delivered to a browser.
    client_ip = _get_client_ip(request)
    admin_ip_blocked = _is_admin_ip_banned(client_ip)
    site_ip_blocked = _is_site_ip_banned(client_ip)
    device_ip_blocked = _is_device_banned(_presence_cookie_key(request))
    if admin_ip_blocked or site_ip_blocked or device_ip_blocked:
        message = ("This browser/device and account are blocked from MATRIX GLORY. Contact the site administrator if you believe this is an error."
                   if device_ip_blocked else "This network address is permanently blocked from this website. Contact the site administrator if you believe this is an error.")
        if request.path in ("/api/auth/register", "/api/auth/login"):
            return aiohttp.web.json_response({"ok": False, "banned": True, "error": message}, status=403, headers={"Cache-Control": "no-store"})
        if request.path.startswith("/api/"):
            return aiohttp.web.json_response({"ok": False, "banned": True, "error": message}, status=403, headers={"Cache-Control": "no-store"})
        return aiohttp.web.Response(status=403, text="<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><meta name='robots' content='noindex,nofollow'><title>Access blocked · Matrix Glory</title><style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#10110d;color:#f7f1e4;font:15px system-ui;padding:24px}main{max-width:520px;padding:30px;border:1px solid #6d6755;border-radius:20px;background:#202117}h1{font-size:22px}p{color:#c8c2b2;line-height:1.7}</style></head><body><main><h1>Access blocked</h1><p>" + message.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") + "</p></main></body></html>", content_type="text/html", headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow"})

    session = _current_user(request)
    is_admin_page = request.path == "/admin-panel" or request.path.startswith("/admin-panel/")
    is_admin_api = request.path.startswith("/api/admin/")
    if session:
        _record_presence(str(session.get("username") or ""), request)
    is_html_page = (request.method == "GET" and not request.path.startswith(("/api/", "/assets/"))
                    and not request.path.rsplit("/", 1)[-1].lower().endswith((".js", ".css", ".png", ".jpg", ".jpeg", ".svg", ".ico", ".webp", ".woff", ".woff2", ".map"))
                    and ("text/html" in request.headers.get("Accept", "") or request.path in ("/", "/login", "/dashboard", "/index", "/admin-panel", "/admin-panel/")))
    if is_html_page:
        if not session:
            _record_anonymous_presence(request)
        _audit_page_visit(request, session)
    controls_for_request = load_site_controls()
    if (request.method in ("GET", "HEAD") and request.path.rstrip("/") in ("/dashboard", "/index")
            and controls_for_request.get("public_dashboard_404_enabled", False)
            and not (session and session.get("is_admin") and _is_owner_ip(client_ip))):
        return _not_found_response(request)

    if request.method == "GET" and request.path in ("/admin-panel", "/admin-panel/") and not (session and session.get("is_admin")):
        ua = str(request.headers.get("User-Agent", "") or "")[:500]
        try:
            if _admin_login_page_seen(client_ip, ua):
                _audit_event("Admin login page opened from a new IP/device", request, actor="anonymous", category="security", details={"device": _browser_label(ua), "requires_authentication": True})
                title = "Admin panel access attempt"
                message = f"Admin login page opened from {client_ip} · {_browser_label(ua)}. No successful login is implied; review Security and Audit Logs."
                notification_id = _create_user_notification("__admin__", title, message, "/admin-panel#page-security")
                _schedule_admin_push_notification(title, message, "/admin-panel#page-security", notification_id)
        except Exception as exc:
            print(f"[Security] Could not record admin login page alert: {exc}")

    # Hide the admin HTML and every admin API from non-owner networks only after
    # logging the attempted page visit, preserving the existing security audit trail.
    if is_admin_page or is_admin_api:
        if not _is_owner_ip(client_ip):
            if is_admin_api:
                return aiohttp.web.json_response({"ok": False, "error": "Not found"}, status=404,
                                                 headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow"})
            return _not_found_response(request)

    # Keep admin endpoints and public maintenance status reachable while the site is closed.
    if request.path.startswith("/api/") and not request.path.startswith("/api/admin/") and request.path not in ("/api/site/status", "/api/presence/heartbeat"):
        controls = load_site_controls()
        if _maintenance_is_active(controls) and not (session and session.get("is_admin")):
            return aiohttp.web.json_response({"ok": False, "maintenance": True, "error": controls.get("maintenance_message") or "Website is under maintenance"}, status=503)
    try:
        response = await handler(request)
    except aiohttp.web.HTTPNotFound:
        return _not_found_response(request)
    if response.status == 404:
        # Static-file handlers also raise/return 404 after a route has matched.
        if request.path.startswith("/api/"):
            return aiohttp.web.json_response({"ok": False, "error": "Not found"}, status=404,
                                             headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow"})
        if request.method in ("GET", "HEAD"):
            return _not_found_response(request)
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and response.status < 400 and request.path.startswith("/api/"):
        ignored = {"/api/auth/register", "/api/auth/login", "/api/auth/logout", "/api/admin/login", "/api/admin/database/reset", "/api/presence/heartbeat"}
        if request.path not in ignored:
            actor = str(session.get("username") or "anonymous") if session else "anonymous"
            category = "admin_action" if request.path.startswith("/api/admin/") else "user_action"
            _audit_event("Successful API action: " + request.path, request, actor=actor, category=category, details={"status": response.status})
    return response


def _admin_deployment_authorized(request):
    session = _current_user(request)
    return bool(session and session.get("is_admin"))


def _record_deployment_history(kind: str, status: str, summary: str, details: Optional[dict] = None) -> None:
    try:
        with _db_connect() as conn:
            conn.execute(
                "INSERT INTO deployment_history(occurred_at,kind,status,summary,details_json) VALUES(?,?,?,?,?)",
                (time.time(), str(kind)[:40], str(status)[:40], str(summary)[:240], json.dumps(details or {}, ensure_ascii=False, default=_json_storage_default)[:12000]),
            )
    except Exception as exc:
        print(f"[Deployment] Could not persist deployment history: {exc}")


async def api_admin_deployment_config(request):
    if not _admin_deployment_authorized(request):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    return aiohttp.web.json_response({"ok": True, "integrations": deployment_integrations.integration_status()})


async def api_admin_deployment_history(request):
    if not _admin_deployment_authorized(request):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        limit = max(1, min(50, int(request.query.get("limit", "5"))))
        offset = max(0, min(10_000_000, int(request.query.get("offset", "0"))))
    except (TypeError, ValueError):
        limit, offset = 5, 0
    with _db_connect() as conn:
        total = int(conn.execute("SELECT COUNT(*) FROM deployment_history").fetchone()[0])
        rows = conn.execute("SELECT id,occurred_at,kind,status,summary,details_json FROM deployment_history ORDER BY occurred_at DESC,id DESC LIMIT ? OFFSET ?", (limit, offset)).fetchall()
    result = []
    for row in rows:
        try:
            details = json.loads(row["details_json"] or "{}")
        except Exception:
            details = {}
        result.append({"id": row["id"], "occurred_at": row["occurred_at"], "kind": row["kind"], "status": row["status"], "summary": row["summary"], "details": details})
    next_offset = offset + len(result)
    return aiohttp.web.json_response({"ok": True, "history": result, "total": total, "offset": offset,
                                      "next_offset": next_offset, "has_more": next_offset < total})


async def api_admin_github_check(request):
    if not _admin_deployment_authorized(request):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        result = await deployment_integrations.github_check()
        _record_deployment_history("github_check", "success", f"Checked {result['owner']}/{result['repo']}:{result['branch']}", {"head_sha": result.get("head_sha"), "short_sha": result.get("head_short")})
        return aiohttp.web.json_response(result)
    except deployment_integrations.IntegrationError as exc:
        return aiohttp.web.json_response({"ok": False, "error": str(exc)}, status=400)


async def api_admin_github_tree(request):
    if not _admin_deployment_authorized(request):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        result = await deployment_integrations.github_tree(request.query.get("path", ""))
        return aiohttp.web.json_response(result)
    except deployment_integrations.IntegrationError as exc:
        return aiohttp.web.json_response({"ok": False, "error": str(exc)}, status=400)


def _expand_deployment_uploads(files: list[tuple[str, bytes]]) -> list[tuple[str, bytes]]:
    """Expand optional ZIP archives safely; never extract to the filesystem."""
    expanded: list[tuple[str, bytes]] = []
    for filename, content in files:
        if not str(filename).lower().endswith(".zip"):
            expanded.append((filename, content))
            continue
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                members = [item for item in archive.infolist() if not item.is_dir()]
                if len(members) > deployment_integrations.MAX_UPLOAD_FILES:
                    raise deployment_integrations.IntegrationError("ZIP contains more than 200 files.")
                files_in_archive = []
                total_unpacked = 0
                for item in members:
                    relative = str(item.filename or "").replace("\\", "/")
                    if relative.startswith("__MACOSX/") or relative.endswith(".DS_Store"):
                        continue
                    # Unix symlinks are not accepted in uploaded archives.
                    unix_mode = (item.external_attr >> 16) & 0xFFFF
                    if (unix_mode & 0o170000) == 0o120000:
                        raise deployment_integrations.IntegrationError("ZIP archives containing symbolic links are not accepted.")
                    if item.file_size > deployment_integrations.MAX_UPLOAD_FILE_BYTES:
                        raise deployment_integrations.IntegrationError(f"{relative} is larger than the 8 MB per-file limit.")
                    total_unpacked += int(item.file_size or 0)
                    if total_unpacked > deployment_integrations.MAX_UPLOAD_TOTAL_BYTES:
                        raise deployment_integrations.IntegrationError("ZIP expands beyond the 35 MB total limit.")
                    files_in_archive.append((relative, archive.read(item)))
                # Drop a single common wrapper directory (typical ZIP-from-folder layout).
                path_parts = [name.split("/") for name, _ in files_in_archive]
                if path_parts and all(len(parts) > 1 and parts[0] == path_parts[0][0] for parts in path_parts):
                    wrapper = path_parts[0][0]
                    files_in_archive = [(name[len(wrapper) + 1:], data) for name, data in files_in_archive]
                expanded.extend(files_in_archive)
        except deployment_integrations.IntegrationError:
            raise
        except (zipfile.BadZipFile, OSError, RuntimeError) as exc:
            raise deployment_integrations.IntegrationError(f"{filename} is not a valid readable ZIP archive.") from exc
    if not expanded:
        raise deployment_integrations.IntegrationError("No uploadable files were found. Do not include only empty folders or metadata files.")
    if len(expanded) > deployment_integrations.MAX_UPLOAD_FILES:
        raise deployment_integrations.IntegrationError("Expanded upload contains more than 200 files.")
    return expanded


async def api_admin_github_upload(request):
    if not _admin_deployment_authorized(request):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        reader = await request.multipart()
        target_path = ""
        message = "Update website from Matrix Glory Admin"
        files = []
        total = 0
        skipped_paths = []
        client_skipped_count = 0
        while True:
            part = await reader.next()
            if part is None:
                break
            if part.name == "target_path":
                target_path = (await part.text())[:400]
            elif part.name == "commit_message":
                message = (await part.text())[:160]
            elif part.name == "client_skipped_count":
                try:
                    client_skipped_count = max(0, min(200, int((await part.text()).strip() or "0")))
                except ValueError:
                    client_skipped_count = 0
            elif part.name in ("files", "folder_files") and part.filename:
                filename = str(part.filename).replace("\\", "/")[:700]
                exclusion = deployment_integrations.upload_exclusion_reason(filename)
                if exclusion:
                    if len(skipped_paths) < 200:
                        skipped_paths.append(filename[:300])
                    await part.release()
                    continue
                content = await part.read(decode=False)
                total += len(content)
                if len(files) >= deployment_integrations.MAX_UPLOAD_FILES:
                    raise deployment_integrations.IntegrationError("You can upload at most 200 eligible files in one update.")
                if total > deployment_integrations.MAX_UPLOAD_TOTAL_BYTES:
                    raise deployment_integrations.IntegrationError("Eligible upload files exceed the 35 MB total limit.")
                files.append((filename, content))
        files = _expand_deployment_uploads(files)
        result = await deployment_integrations.github_upload(files, target_path, message)
        all_skipped = list(dict.fromkeys(skipped_paths + list(result.get("skipped_paths") or [])))
        total_skipped = client_skipped_count + len(all_skipped)
        result["skipped_count"] = total_skipped
        result["skipped_paths"] = all_skipped[:200]
        _record_deployment_history("github_upload", "success", f"Committed {result['files']} file(s) to {result['owner']}/{result['repo']}:{result['branch']}", {"commit_sha": result["commit_sha"], "paths": result["paths"], "skipped_count": total_skipped, "skipped_paths": all_skipped[:100], "html_url": result["html_url"]})
        _audit_event("Website files committed to GitHub", request, actor="__admin__", category="admin_action", details={"repository": f"{result['owner']}/{result['repo']}", "branch": result["branch"], "files": result["files"], "commit": result["short_sha"]})
        return aiohttp.web.json_response(result)
    except deployment_integrations.IntegrationError as exc:
        return aiohttp.web.json_response({"ok": False, "error": str(exc)}, status=400)
    except Exception as exc:
        return aiohttp.web.json_response({"ok": False, "error": "Upload failed safely: " + str(exc)[:180]}, status=500)



async def api_admin_namefi_check(request):
    if not _admin_deployment_authorized(request):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        result = await deployment_integrations.namefi_domain_check()
        _record_deployment_history(
            "namefi_domain_check",
            "success",
            f"Checked Namefi domain {result['domain']}: {'parked' if result['parked'] else 'not parked'}",
            {"domain": result["domain"], "parked": result["parked"], "records_count": result.get("records_count")},
        )
        _audit_event("Namefi domain status checked", request, actor="__admin__", category="admin_action", details={"domain": result["domain"], "parked": result["parked"]})
        return aiohttp.web.json_response(result)
    except deployment_integrations.IntegrationError as exc:
        _record_deployment_history("namefi_domain_check", "failed", str(exc)[:220], {})
        return aiohttp.web.json_response({"ok": False, "error": str(exc)}, status=400)


async def api_admin_cloudflare_check(request):
    if not _admin_deployment_authorized(request):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        result = await deployment_integrations.cloudflare_zone_check()
        return aiohttp.web.json_response(result)
    except deployment_integrations.IntegrationError as exc:
        return aiohttp.web.json_response({"ok": False, "error": str(exc)}, status=400)


async def api_admin_cloudflare_apply(request):
    if not _admin_deployment_authorized(request):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"}, status=401)
    try:
        result = await deployment_integrations.cloudflare_apply_managed_challenge()
        _record_deployment_history("cloudflare_waf", "success", result.get("message", "Cloudflare Managed Challenge configured"), {"zone": result.get("zone"), "rule_id": result.get("rule_id"), "ruleset_id": result.get("ruleset_id")})
        _audit_event("Cloudflare Managed Challenge configuration checked/applied", request, actor="__admin__", category="security", details={"zone": result.get("zone"), "already_configured": result.get("already_configured")})
        return aiohttp.web.json_response(result)
    except deployment_integrations.IntegrationError as exc:
        _record_deployment_history("cloudflare_waf", "failed", str(exc)[:220], {})
        return aiohttp.web.json_response({"ok": False, "error": str(exc)}, status=400)


def create_web_app() -> aiohttp.web.Application:
    _storage_init()
    _recover_orphaned_launches_on_startup()
    try:
        br_engine.GLORY_COUNT = int(_load_glory())
    except Exception:
        pass
    app = aiohttp.web.Application(middlewares=[site_maintenance_middleware], client_max_size=45 * 1024 * 1024)

    # Route mappings
    app.router.add_get("/", serve_login)
    app.router.add_get("/login", serve_login)
    app.router.add_get("/maintenance", serve_maintenance)
    app.router.add_get("/dashboard", serve_dashboard)
    app.router.add_get("/index", serve_index)
    app.router.add_get("/admin-panel", serve_admin)
    app.router.add_get("/admin-panel/", serve_admin)
    app.router.add_get("/sw.js", serve_service_worker)
    app.router.add_get("/robots.txt", serve_robots)
    app.router.add_get("/sitemap.xml", serve_sitemap)
    app.router.add_get("/favicon.ico", serve_favicon)

    # Static assets use a path-safe handler so missing files also render the
    # same branded 404 page (aiohttp's built-in static route can return an empty 404).
    app.router.add_route("*", "/assets/{asset_path:.*}", serve_asset, name="matrix_assets")

    # REST APIs
    app.router.add_get("/api/ping", api_ping)
    app.router.add_get("/api/stats", api_stats)
    app.router.add_get("/api/state", api_state)
    app.router.add_get("/api/progress", api_progress)
    app.router.add_post("/api/logs/clear", api_logs_clear)

    # Account and Squad APIs
    app.router.add_post("/api/create_team", api_create_team)
    app.router.add_post("/api/account/add", api_account_add)
    app.router.add_post("/api/account/delete", api_account_delete)
    app.router.add_post("/api/account/refresh", api_account_refresh)
    app.router.add_post("/api/account/pause", api_account_pause)
    app.router.add_post("/api/account/pause_all", api_account_pause_all)
    app.router.add_post("/api/account/restart", api_account_restart)
    app.router.add_get("/api/teams", api_teams)
    app.router.add_post("/api/team/action", api_team_action)
    app.router.add_post("/api/team/delete", api_team_delete)
    app.router.add_get("/api/clan/info", api_clan_info)
    app.router.add_post("/api/clan/reset_baseline", api_clan_reset_baseline)

    # User & Auth APIs
    app.router.add_post("/api/auth/register", api_register)
    app.router.add_post("/api/auth/login", api_login)
    app.router.add_post("/api/auth/logout", api_logout)
    app.router.add_get("/api/auth/me", api_me)
    app.router.add_get("/api/push/public-key", api_push_public_key)
    app.router.add_post("/api/push/subscribe", api_push_subscribe)
    app.router.add_post("/api/push/unsubscribe", api_push_unsubscribe)
    app.router.add_get("/api/user/notifications", api_user_notifications)
    app.router.add_post("/api/user/notifications/read", api_user_notifications_read)
    app.router.add_get("/api/public/config", api_public_config)
    app.router.add_post("/api/user/redeem", api_redeem)
    app.router.add_post("/api/user/coupon/create", api_user_create_coupon)
    app.router.add_get("/api/user/coupons", api_user_coupon_history)
    app.router.add_post("/api/user/payment/create", api_user_payment_create)
    app.router.add_get("/api/user/transactions", api_user_transactions)
    app.router.add_post("/api/user/support", api_user_support_create)
    app.router.add_get("/api/user/support", api_user_support_list)
    app.router.add_post("/api/user/start_guild", api_start_guild)
    app.router.add_get("/api/user/launch-status/{launch_id}", api_user_launch_status)
    app.router.add_post("/api/user/change_password", api_change_password)
    app.router.add_get("/api/user/squad_info", api_squad_info)
    app.router.add_get("/api/user/history", api_history)
    app.router.add_get("/api/notices", api_notices)

    # Admin APIs
    app.router.add_post("/api/admin/login", api_admin_login)
    app.router.add_get("/api/admin/security/status", api_admin_security_status)
    app.router.add_post("/api/admin/security/password", api_admin_change_password)
    app.router.add_post("/api/admin/security/unban-ip", api_admin_unban_ip)
    app.router.add_post("/api/admin/security/ip-ban", api_admin_ip_ban)
    app.router.add_post("/api/admin/security/ip-unban", api_admin_ip_unban)
    app.router.add_post("/api/admin/security/device-ban", api_admin_user_device_ban)
    app.router.add_post("/api/admin/security/device-unban", api_admin_user_device_unban)
    app.router.add_get("/api/admin/audit", api_admin_audit_logs)
    app.router.add_get("/api/admin/database/status", api_admin_database_status)
    app.router.add_get("/api/admin/database/backups", api_admin_database_backups)
    app.router.add_post("/api/admin/database/backup/create", api_admin_database_backup_create)
    app.router.add_post("/api/admin/database/backup/delete", api_admin_database_backup_delete)
    app.router.add_post("/api/admin/coupon/create", api_admin_create_coupon)
    app.router.add_post("/api/admin/coupon/delete", api_admin_coupon_delete)
    app.router.add_get("/api/admin/coupons", api_admin_coupons)
    app.router.add_get("/api/admin/payments", api_admin_payments)
    app.router.add_post("/api/admin/payment/action", api_admin_payment_action)
    app.router.add_get("/api/admin/tickets", api_admin_tickets)
    app.router.add_post("/api/admin/ticket/action", api_admin_ticket_action)
    app.router.add_get("/api/admin/users", api_admin_users)
    app.router.add_post("/api/admin/user/action", api_admin_user_action)
    app.router.add_post("/api/admin/credits/add", api_admin_add_credits)
    app.router.add_get("/api/admin/notices", api_admin_notices)
    app.router.add_post("/api/admin/notice/create", api_admin_notice_create)
    app.router.add_post("/api/admin/notice/dismiss", api_admin_notice_dismiss)
    app.router.add_get("/api/admin/stats", api_admin_stats)
    app.router.add_get("/api/admin/history", api_admin_history)
    app.router.add_get("/api/admin/squads", api_admin_squads)
    app.router.add_post("/api/admin/squads/sync", api_admin_sync_guild)
    app.router.add_get("/api/admin/bulk/sync-guilds", api_admin_bulk_sync_status)
    app.router.add_get("/api/admin/settings", api_admin_settings)
    app.router.add_post("/api/admin/settings", api_admin_settings)
    app.router.add_get("/api/admin/saved-accounts", api_admin_saved_accounts)
    app.router.add_post("/api/admin/saved-accounts", api_admin_saved_accounts)
    app.router.add_get("/api/admin/region-account-inventory", api_admin_region_account_inventory)
    app.router.add_post("/api/admin/region-account-inventory", api_admin_region_account_inventory)
    app.router.add_post("/api/admin/bulk", api_admin_bulk_action)
    app.router.add_get("/api/admin/logs", api_admin_logs)
    app.router.add_get("/api/admin/push/status", api_admin_push_status)
    app.router.add_get("/api/admin/push/admin-status", api_admin_push_admin_status)
    app.router.add_post("/api/admin/push/send", api_admin_push_send)
    app.router.add_post("/api/admin/push/delete", api_admin_push_delete)
    app.router.add_get("/api/admin/site-controls", api_admin_site_controls)
    app.router.add_post("/api/admin/site-controls", api_admin_site_controls)
    app.router.add_post("/api/presence/heartbeat", api_presence_heartbeat)
    app.router.add_get("/api/site/status", api_site_status)
    app.router.add_post("/api/admin/database/reset", api_admin_database_reset)
    app.router.add_get("/api/admin/database/backup/{name}", api_admin_database_backup_download)
    # Owner-only website deployment integrations. Tokens are environment-only and never returned.
    app.router.add_get("/api/admin/deployment/config", api_admin_deployment_config)
    app.router.add_get("/api/admin/deployment/history", api_admin_deployment_history)
    app.router.add_get("/api/admin/deployment/github/check", api_admin_github_check)
    app.router.add_get("/api/admin/deployment/github/tree", api_admin_github_tree)
    app.router.add_post("/api/admin/deployment/github/upload", api_admin_github_upload)
    app.router.add_get("/api/admin/deployment/namefi/check", api_admin_namefi_check)
    app.router.add_get("/api/admin/deployment/cloudflare/check", api_admin_cloudflare_check)
    app.router.add_post("/api/admin/deployment/cloudflare/apply", api_admin_cloudflare_apply)

    # Unknown routes receive the same standalone, admin-toggleable 404 page.
    app.router.add_route("*", "/{tail:.*}", serve_not_found, name="matrix_not_found")
    return app


async def main():
    print_colored("========================================================", Colors.MAGENTA)
    print_colored("          J X E   B R   R A N K   G L O R Y             ", Colors.MAGENTA)
    print_colored("        Modern Web System - Free Fire Automation        ", Colors.CYAN)
    print_colored("========================================================", Colors.MAGENTA)

    app = create_web_app()
    runner = aiohttp.web.AppRunner(app)
    await runner.setup()
    site = aiohttp.web.TCPSite(runner, WEB_HOST, WEB_PORT)
    await site.start()

    print_success(f"JXE BR Rank Glory Web Server Online -> http://localhost:{WEB_PORT}")
    print_info(f"User Portal      : http://localhost:{WEB_PORT}/")
    print_info(f"Guild Dashboard  : http://localhost:{WEB_PORT}/dashboard")
    print_info(f"Live Console     : http://localhost:{WEB_PORT}/index")
    print_info(f"Admin Panel      : http://localhost:{WEB_PORT}/admin-panel")

    # Autoload active squad files
    existing_teams = load_all_team_files()
    if existing_teams:
        print_info(f"Auto-loading {len(existing_teams)} active squad teams from {TEAMS_DIR}...")
        for team in existing_teams:
            gid = team.get("group_id", "default")
            reg = team.get("region", "BD")
            clan = team.get("clan_id", "")
            for a in team.get("accounts", []):
                uid = str(a.get("uid"))
                pwd = str(a.get("password"))
                if uid and pwd and uid not in bot_state.account_workers:
                    ak_val = a.get("aes_ak")
                    if isinstance(ak_val, str) and ak_val:
                        try: ak_val = bytes.fromhex(ak_val)
                        except Exception: ak_val = AES_KEY
                    elif not isinstance(ak_val, (bytes, bytearray)):
                        ak_val = AES_KEY

                    iv_val = a.get("iv_i")
                    if isinstance(iv_val, str) and iv_val:
                        try: iv_val = bytes.fromhex(iv_val)
                        except Exception: iv_val = AES_IV
                    elif not isinstance(iv_val, (bytes, bytearray)):
                        iv_val = AES_IV

                    st_val = int(a.get("server_time") or time.time())
                    tok_val = a.get("jwt_token") or a.get("token")

                    cached_entry = {
                        "uid": uid,
                        "password": pwd,
                        "account_id": str(a.get("account_id") or uid),
                        "nickname": str(a.get("nickname") or f"MTX_{uid[-4:]}"),
                        "region": reg,
                        "level": int(a.get("level", 2) or 2),
                        "exp": int(a.get("exp", 48) or 48),
                        "likes": 0,
                        "token": tok_val,
                        "server_url": _normalize_server_url(a.get("server_url"), reg),
                        "functional_addrs": a.get("functional_addrs") or ("" if str(reg).upper() == "IND" else "202.81.106.94:39699"),
                        "informational_addrs": a.get("informational_addrs") or ("" if str(reg).upper() == "IND" else "202.81.106.13:39801"),
                        "access_token": a.get("access_token"),
                        "auth_type": "guest",
                        "auth_uid": uid,
                        "auth_password": pwd,
                        "release_version": "OB55",
                        "client_version": "1.132.21",
                        "aes_ak": ak_val,
                        "iv_i": iv_val,
                        "server_time": st_val,
                    }
                    _is_team_tok_fresh = (time.time() - float(team.get("created_at") or 0)) < br_engine.TOKEN_CACHE_TTL
                    _existing_c = br_engine.cache_get(uid) or cache_get(uid)
                    if not cached_entry.get("access_token") and isinstance(_existing_c, dict) and _existing_c.get("access_token"):
                        cached_entry["access_token"] = _existing_c["access_token"]
                    if tok_val and cached_entry.get("access_token") and _is_team_tok_fresh:
                        cache_set(uid, cached_entry)
                        br_engine.cache_set(uid, cached_entry)
                    bot_state.register_account(
                        uid=str(cached_entry["account_id"]),
                        nickname=cached_entry["nickname"],
                        region=reg,
                        level=cached_entry["level"],
                        exp=cached_entry["exp"],
                        likes=0,
                        token=tok_val,
                        auth_uid=uid,
                        group_id=gid,
                        clan_id=str(clan),
                    )
                    bot_state.update_status(str(cached_entry["account_id"]), "CONNECTING", 0)

                    task = asyncio.create_task(br_engine.account_loop_guest(uid, pwd, region_override=reg, clan_override=clan, group_id=gid))
                    bot_state.account_workers[uid] = task
                    print_success(f"Autoloaded squad bot UID: {uid} | Clan: {clan}")

    while True:
        await asyncio.sleep(3600)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print_warning("JXE Web System stopped.")
