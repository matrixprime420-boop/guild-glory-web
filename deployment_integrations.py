"""Server-side integrations for Matrix Glory GitHub, Namefi and Cloudflare.

Credentials are read only from process environment and are never returned to the
browser or written into the application database.
"""
from __future__ import annotations

import base64
import os
import re
from pathlib import PurePosixPath
from typing import Any
from urllib.parse import quote

import httpx

GITHUB_API = "https://api.github.com"
NAMEFI_API = "https://api.namefi.io/v4"
CLOUDFLARE_API = "https://api.cloudflare.com/client/v4"

MAX_UPLOAD_FILES = 200
MAX_UPLOAD_FILE_BYTES = 8 * 1024 * 1024
MAX_UPLOAD_TOTAL_BYTES = 35 * 1024 * 1024


class IntegrationError(RuntimeError):
    pass


def _env(name: str, default: str = "") -> str:
    return str(os.environ.get(name, default) or "").strip()


def github_config() -> dict[str, str]:
    repository = _env("GITHUB_REPOSITORY")
    owner = _env("GITHUB_OWNER")
    repo = _env("GITHUB_REPO")
    if repository and "/" in repository:
        owner, repo = repository.split("/", 1)
    return {
        "token": _env("GITHUB_TOKEN"),
        "owner": owner,
        "repo": repo,
        "branch": _env("GITHUB_BRANCH", "main") or "main",
    }


def namefi_config() -> dict[str, str]:
    return {
        "token": _env("NAMEFI_API_KEY"),
        "domain": _env("NAMEFI_DOMAIN", _env("CLOUDFLARE_DOMAIN", "matrix-cheats.xyz")).lower().strip().strip("."),
    }


def cloudflare_config() -> dict[str, str]:
    return {
        "token": _env("CLOUDFLARE_API_TOKEN"),
        "zone_id": _env("CLOUDFLARE_ZONE_ID"),
        "domain": _env("CLOUDFLARE_DOMAIN", "matrix-cheats.xyz").lower().strip(),
        "site_key": _env("TURNSTILE_SITE_KEY"),
        "secret_key": _env("TURNSTILE_SECRET_KEY"),
        "required": _env("TURNSTILE_REQUIRED", "0").lower() in ("1", "true", "yes", "on"),
    }


def integration_status() -> dict[str, Any]:
    gh = github_config()
    nf = namefi_config()
    cf = cloudflare_config()
    gh_ready = bool(gh["token"] and gh["owner"] and gh["repo"])
    namefi_ready = bool(nf["token"] and nf["domain"])
    cf_api_ready = bool(cf["token"] and cf["zone_id"] and cf["domain"])
    turnstile_ready = bool(cf["site_key"] and cf["secret_key"])
    return {
        "github": {
            "configured": gh_ready,
            "connected": False,
            "owner": gh["owner"],
            "repo": gh["repo"],
            "branch": gh["branch"],
            "missing": [key for key, ok in (("GITHUB_TOKEN", bool(gh["token"])), ("GITHUB_OWNER or GITHUB_REPOSITORY", bool(gh["owner"])), ("GITHUB_REPO or GITHUB_REPOSITORY", bool(gh["repo"]))) if not ok],
        },
        "namefi": {
            "configured": namefi_ready,
            "domain": nf["domain"],
            "missing": [key for key, ok in (("NAMEFI_API_KEY", bool(nf["token"])), ("NAMEFI_DOMAIN", bool(nf["domain"]))) if not ok],
        },
        "cloudflare": {
            "api_configured": cf_api_ready,
            "turnstile_configured": turnstile_ready,
            "turnstile_required": cf["required"],
            "domain": cf["domain"],
            "missing_api": [key for key, ok in (("CLOUDFLARE_API_TOKEN", bool(cf["token"])), ("CLOUDFLARE_ZONE_ID", bool(cf["zone_id"]))) if not ok],
            "missing_turnstile": [key for key, ok in (("TURNSTILE_SITE_KEY", bool(cf["site_key"])), ("TURNSTILE_SECRET_KEY", bool(cf["secret_key"]))) if not ok],
        },
    }


def _github_headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "Matrix-Glory-Deployment-Center",
    }


async def _github_request(client: httpx.AsyncClient, method: str, url: str, token: str, **kwargs: Any) -> dict:
    try:
        response = await client.request(method, url, headers=_github_headers(token), **kwargs)
    except httpx.HTTPError as exc:
        raise IntegrationError(f"Could not reach GitHub: {type(exc).__name__}") from exc
    try:
        payload = response.json()
    except Exception:
        payload = {}
    if response.is_error:
        message = str(payload.get("message") or f"GitHub returned HTTP {response.status_code}")
        if response.status_code == 401:
            message = "GitHub token was rejected. Check GITHUB_TOKEN and its repository permissions."
        elif response.status_code == 403:
            message = "GitHub denied the operation. Grant repository Contents: Read and write permission and check rate limits."
        elif response.status_code == 404:
            message = "GitHub repository, branch or commit was not found. Check the owner, repository and branch."
        raise IntegrationError(message[:350])
    if not isinstance(payload, dict):
        raise IntegrationError("GitHub returned an unexpected response.")
    return payload


async def github_check() -> dict:
    cfg = github_config()
    if not (cfg["token"] and cfg["owner"] and cfg["repo"]):
        raise IntegrationError("Configure GITHUB_TOKEN and GITHUB_OWNER/GITHUB_REPO (or GITHUB_REPOSITORY) in Railway Variables first.")
    async with httpx.AsyncClient(timeout=httpx.Timeout(20.0, connect=8.0)) as client:
        repo = await _github_request(client, "GET", f"{GITHUB_API}/repos/{quote(cfg['owner'])}/{quote(cfg['repo'])}", cfg["token"])
        ref = await _github_request(client, "GET", f"{GITHUB_API}/repos/{quote(cfg['owner'])}/{quote(cfg['repo'])}/git/ref/heads/{quote(cfg['branch'], safe='/')}", cfg["token"])
    object_info = ref.get("object") or {}
    return {
        "ok": True,
        "owner": cfg["owner"],
        "repo": cfg["repo"],
        "branch": cfg["branch"],
        "default_branch": repo.get("default_branch"),
        "private": bool(repo.get("private")),
        "html_url": repo.get("html_url"),
        "head_sha": object_info.get("sha", ""),
        "head_short": str(object_info.get("sha", ""))[:12],
    }


async def github_tree(path: str = "") -> dict:
    cfg = github_config()
    check = await github_check()
    async with httpx.AsyncClient(timeout=httpx.Timeout(35.0, connect=8.0)) as client:
        commit = await _github_request(client, "GET", f"{GITHUB_API}/repos/{quote(cfg['owner'])}/{quote(cfg['repo'])}/git/commits/{check['head_sha']}", cfg["token"])
        tree_sha = str((commit.get("tree") or {}).get("sha") or "")
        if not tree_sha:
            raise IntegrationError("Could not resolve the current repository tree.")
        tree = await _github_request(client, "GET", f"{GITHUB_API}/repos/{quote(cfg['owner'])}/{quote(cfg['repo'])}/git/trees/{tree_sha}?recursive=1", cfg["token"])
    if tree.get("truncated"):
        raise IntegrationError("The repository tree is too large for one complete browser listing. Use the target path field and upload directly instead.")
    target = _clean_repo_path(path)
    prefix = target + "/" if target else ""
    entries = {}
    for item in tree.get("tree", []):
        item_path = str(item.get("path") or "")
        if not item_path.startswith(prefix) or item_path == target:
            continue
        rest = item_path[len(prefix):]
        if not rest:
            continue
        first = rest.split("/", 1)[0]
        is_dir = "/" in rest or item.get("type") == "tree"
        key = first
        previous = entries.get(key)
        if is_dir or (previous and previous.get("type") == "dir"):
            entries[key] = {"name": key, "type": "dir", "path": prefix + key}
        else:
            entries[key] = {"name": key, "type": "file", "path": prefix + key, "size": item.get("size"), "sha": item.get("sha")}
    ordered = sorted(entries.values(), key=lambda x: (x["type"] != "dir", x["name"].lower()))
    return {"ok": True, "path": target, "parent": str(PurePosixPath(target).parent) if target else "", "items": ordered[:500], "truncated": len(ordered) > 500, "head_sha": check["head_sha"]}


def _clean_repo_path(value: str) -> str:
    value = str(value or "").replace("\\", "/").strip().strip("/")
    if not value:
        return ""
    parts = value.split("/")
    if len(parts) > 12 or any(part in ("", ".", "..") for part in parts):
        raise IntegrationError("Invalid repository folder path.")
    for part in parts:
        if len(part) > 120 or not re.fullmatch(r"[A-Za-z0-9._@ +()\-\[\]]+", part):
            raise IntegrationError("Folder path contains unsupported characters.")
    return "/".join(parts)


def upload_exclusion_reason(value: str) -> str | None:
    """Return why a selected path must be skipped, while rejecting unsafe paths."""
    raw = str(value or "").replace("\\", "/").strip()
    if not raw or raw.startswith("/") or "\x00" in raw:
        raise IntegrationError("An uploaded file has an invalid path.")
    parts = raw.split("/")
    if len(parts) > 16 or any(part in ("", ".", "..") for part in parts):
        raise IntegrationError("An uploaded file path contains an invalid folder segment.")
    for part in parts:
        # Permit normal Unicode and punctuation in real project filenames, but reject
        # control characters and Windows-reserved path characters.
        if len(part) > 160 or any(ord(char) < 32 or ord(char) == 127 or char in '<>:\"|?*' for char in part):
            raise IntegrationError("An uploaded path contains unsupported characters.")

    blocked_dirs = {
        ".git", ".venv", "venv", "env", "__pycache__", "node_modules", "bower_components",
        "vendor", "site-packages", "runtime", "data", "backups", ".idea", ".vscode",
        ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", ".gradle", ".next", ".nuxt",
        "coverage", "secret", "secrets", ".secrets", "secret-storage", "credential-store",
        "credentials", ".ssh", "logs", "tmp", "temp", "cache", ".cache", "sessions",
    }
    if any(part.lower() in blocked_dirs for part in parts):
        return "Runtime, dependency and secret-storage folders are automatically excluded from this upload."

    filename = parts[-1].lower()
    blocked_names = {
        ".env", ".env.local", ".env.production", "admin_security.json", "admin_login_guard.json",
        "vapid_private.pem", "vapid_private_env.pem", "service_account.json", "service-account.json",
        "credentials.json", "secrets.json", "id_rsa", "id_ed25519", ".npmrc", ".pypirc", ".netrc",
        ".ds_store", "thumbs.db", "desktop.ini",
    }
    if filename in blocked_names or filename.endswith((
        ".sqlite", ".sqlite3", ".sqlite3-wal", ".sqlite3-shm", ".pem", ".key", ".p12", ".pfx",
        ".secret", ".secrets",
    )):
        return "A private credential, key, secret or runtime database file is automatically excluded."
    if filename.startswith(".env."):
        return "Environment secret files are automatically excluded."
    return None


def _clean_upload_path(value: str) -> str:
    raw = str(value or "").replace("\\", "/").strip()
    reason = upload_exclusion_reason(raw)
    if reason:
        raise IntegrationError(reason)
    return raw


async def github_upload(files: list[tuple[str, bytes]], target_path: str, message: str = "Update website from Matrix Glory Admin") -> dict:
    cfg = github_config()
    if not (cfg["token"] and cfg["owner"] and cfg["repo"]):
        raise IntegrationError("Configure the GitHub integration in Railway Variables before uploading.")
    if not files or len(files) > MAX_UPLOAD_FILES:
        raise IntegrationError(f"Select between 1 and {MAX_UPLOAD_FILES} files.")
    base_path = _clean_repo_path(target_path)
    clean_files: list[tuple[str, bytes]] = []
    skipped_paths: list[str] = []
    seen: set[str] = set()
    total = 0
    for raw_path, content in files:
        reason = upload_exclusion_reason(raw_path)
        if reason:
            if len(skipped_paths) < 200:
                skipped_paths.append(str(raw_path)[:300])
            continue
        rel = _clean_upload_path(raw_path)
        repo_path = "/".join(x for x in (base_path, rel) if x)
        if repo_path in seen:
            raise IntegrationError(f"Duplicate upload path: {repo_path}")
        seen.add(repo_path)
        blob = bytes(content)
        if len(blob) > MAX_UPLOAD_FILE_BYTES:
            raise IntegrationError(f"{rel} is larger than the {MAX_UPLOAD_FILE_BYTES // (1024 * 1024)} MB per-file limit.")
        total += len(blob)
        if total > MAX_UPLOAD_TOTAL_BYTES:
            raise IntegrationError(f"Upload exceeds the {MAX_UPLOAD_TOTAL_BYTES // (1024 * 1024)} MB total limit.")
        clean_files.append((repo_path, blob))
    if not clean_files:
        raise IntegrationError("No eligible files remain. Runtime, dependency, secret and database files are excluded.")
    msg = re.sub(r"[\r\n\x00-\x1f]+", " ", str(message or "").strip())[:120]
    if not msg:
        msg = "Update website from Matrix Glory Admin"

    async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0)) as client:
        ref = await _github_request(client, "GET", f"{GITHUB_API}/repos/{quote(cfg['owner'])}/{quote(cfg['repo'])}/git/ref/heads/{quote(cfg['branch'], safe='/')}", cfg["token"])
        parent_sha = str((ref.get("object") or {}).get("sha") or "")
        if not parent_sha:
            raise IntegrationError("Could not resolve the current GitHub branch commit.")
        parent = await _github_request(client, "GET", f"{GITHUB_API}/repos/{quote(cfg['owner'])}/{quote(cfg['repo'])}/git/commits/{parent_sha}", cfg["token"])
        base_tree = str((parent.get("tree") or {}).get("sha") or "")
        if not base_tree:
            raise IntegrationError("Could not resolve the current repository tree.")

        semaphore = __import__("asyncio").Semaphore(4)
        async def make_blob(path: str, content: bytes) -> dict:
            async with semaphore:
                payload = await _github_request(client, "POST", f"{GITHUB_API}/repos/{quote(cfg['owner'])}/{quote(cfg['repo'])}/git/blobs", cfg["token"], json={"content": base64.b64encode(content).decode("ascii"), "encoding": "base64"})
                return {"path": path, "mode": "100644", "type": "blob", "sha": payload.get("sha")}
        entries = await __import__("asyncio").gather(*(make_blob(path, content) for path, content in clean_files))
        tree = await _github_request(client, "POST", f"{GITHUB_API}/repos/{quote(cfg['owner'])}/{quote(cfg['repo'])}/git/trees", cfg["token"], json={"base_tree": base_tree, "tree": entries})
        tree_sha = str(tree.get("sha") or "")
        if not tree_sha:
            raise IntegrationError("GitHub did not return a new repository tree.")
        commit = await _github_request(client, "POST", f"{GITHUB_API}/repos/{quote(cfg['owner'])}/{quote(cfg['repo'])}/git/commits", cfg["token"], json={"message": msg, "tree": tree_sha, "parents": [parent_sha]})
        commit_sha = str(commit.get("sha") or "")
        if not commit_sha:
            raise IntegrationError("GitHub did not return a new commit.")
        # No force push: if somebody updated the branch concurrently, the update is rejected safely.
        await _github_request(client, "PATCH", f"{GITHUB_API}/repos/{quote(cfg['owner'])}/{quote(cfg['repo'])}/git/refs/heads/{quote(cfg['branch'], safe='/')}", cfg["token"], json={"sha": commit_sha, "force": False})
    return {"ok": True, "commit_sha": commit_sha, "short_sha": commit_sha[:12], "parent_sha": parent_sha, "branch": cfg["branch"], "owner": cfg["owner"], "repo": cfg["repo"], "files": len(clean_files), "paths": [x[0] for x in clean_files], "skipped_count": len(skipped_paths), "skipped_paths": skipped_paths, "html_url": f"https://github.com/{cfg['owner']}/{cfg['repo']}/commit/{commit_sha}"}



async def namefi_domain_check() -> dict:
    """Read the domain's Namefi parking and DNS state; this endpoint is read-only."""
    cfg = namefi_config()
    if not cfg["token"]:
        raise IntegrationError("Configure NAMEFI_API_KEY in Railway Variables first. The key is used only on the server and is never shown in this panel.")
    if not cfg["domain"]:
        raise IntegrationError("Configure NAMEFI_DOMAIN (for example matrix-cheats.xyz) in Railway Variables.")

    headers = {"x-api-key": cfg["token"], "Accept": "application/json", "User-Agent": "Matrix-Glory-Namefi-Domain-Check"}
    params = {"normalizedDomainName": cfg["domain"]}
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(22.0, connect=8.0)) as client:
            parked_response = await client.get(f"{NAMEFI_API}/dns/parked", params=params, headers=headers)
            try:
                parked_payload = parked_response.json()
            except Exception:
                parked_payload = None
            if parked_response.status_code == 401:
                raise IntegrationError("Namefi rejected NAMEFI_API_KEY (401). Create a fresh API key in the Namefi account that owns this domain, then update the Railway variable.")
            if parked_response.status_code == 403:
                raise IntegrationError("Namefi denied access to this domain (403). Confirm the API key belongs to the wallet/account that owns matrix-cheats.xyz.")
            if parked_response.status_code == 404:
                raise IntegrationError("Namefi domain-check endpoint was not found. Check NAMEFI_DOMAIN and try again later.")
            if parked_response.status_code == 429:
                raise IntegrationError("Namefi rate limit reached. Wait briefly before checking the domain again.")
            if parked_response.is_error:
                raise IntegrationError(f"Namefi domain check failed (HTTP {parked_response.status_code}).")

            if isinstance(parked_payload, bool):
                parked = parked_payload
            elif isinstance(parked_payload, dict):
                value = parked_payload.get("parked")
                if value is None:
                    value = (parked_payload.get("data") or {}).get("parked") if isinstance(parked_payload.get("data"), dict) else None
                if isinstance(value, str):
                    parked = value.strip().lower() in ("true", "1", "yes")
                elif isinstance(value, bool):
                    parked = value
                else:
                    raise IntegrationError("Namefi replied, but the parking status was not in the expected format.")
            elif isinstance(parked_payload, str) and parked_payload.strip().lower() in ("true", "false"):
                parked = parked_payload.strip().lower() == "true"
            else:
                raise IntegrationError("Namefi returned an unexpected domain status response.")

            # DNS records provide useful diagnostics. A successful parking check remains
            # valid even if the account's DNS read scope does not expose record details.
            records_count = None
            web_records = []
            try:
                records_response = await client.get(
                    f"{NAMEFI_API}/dns/records",
                    params={"zoneName": cfg["domain"]},
                    headers=headers,
                )
                if not records_response.is_error:
                    records_payload = records_response.json()
                    if isinstance(records_payload, list):
                        records = records_payload
                    elif isinstance(records_payload, dict):
                        records = records_payload.get("records") or records_payload.get("data") or records_payload.get("result") or []
                        if isinstance(records, dict):
                            records = records.get("records") or []
                    else:
                        records = []
                    if isinstance(records, list):
                        records_count = len(records)
                        for item in records:
                            if not isinstance(item, dict):
                                continue
                            record_type = str(item.get("type") or "").upper()
                            if record_type not in {"A", "AAAA", "CNAME"}:
                                continue
                            name = str(item.get("name") or "@")[:160]
                            target = str(item.get("rdata") or "")[:220]
                            web_records.append({"name": name, "type": record_type, "target": target})
            except (httpx.HTTPError, ValueError, TypeError):
                pass

    except IntegrationError:
        raise
    except httpx.HTTPError as exc:
        raise IntegrationError(f"Could not reach Namefi API: {type(exc).__name__}") from exc

    status = "parked" if parked else "not_parked"
    return {
        "ok": True,
        "domain": cfg["domain"],
        "parked": parked,
        "status": status,
        "records_count": records_count,
        "web_records": web_records[:30],
        "message": (
            f"{cfg['domain']} is currently using Namefi parking records. Update the web DNS records to your Cloudflare/Railway destination."
            if parked else f"Namefi reports that {cfg['domain']} is not parked. Check the A/CNAME records and nameservers if the site still does not resolve correctly."
        ),
    }


def cloudflare_ready() -> bool:
    cfg = cloudflare_config()
    return bool(cfg["token"] and cfg["zone_id"] and cfg["domain"])


async def cloudflare_zone_check() -> dict:
    cfg = cloudflare_config()
    if not cloudflare_ready():
        raise IntegrationError("Configure CLOUDFLARE_API_TOKEN and CLOUDFLARE_ZONE_ID in Railway Variables.")
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(20.0, connect=8.0)) as client:
            response = await client.get(f"{CLOUDFLARE_API}/zones/{quote(cfg['zone_id'])}", headers={"Authorization": f"Bearer {cfg['token']}", "Accept": "application/json"})
    except httpx.HTTPError as exc:
        raise IntegrationError(f"Could not reach Cloudflare API: {type(exc).__name__}") from exc
    payload = response.json()
    if response.is_error or not payload.get("success"):
        raise IntegrationError("Cloudflare zone/token validation failed. Check Zone ID and Zone:Read / Zone WAF:Edit permissions.")
    result = payload.get("result") or {}
    return {"ok": True, "zone_name": result.get("name"), "status": result.get("status"), "domain": cfg["domain"], "zone_id": cfg["zone_id"]}


async def cloudflare_apply_managed_challenge() -> dict:
    cfg = cloudflare_config()
    zone = await cloudflare_zone_check()
    if str(zone.get("status") or "").lower() != "active":
        raise IntegrationError("Cloudflare zone is not active yet. Update the domain nameservers at Namefi and wait for Cloudflare activation before applying the WAF challenge.")
    expression = f'((http.host eq "{cfg["domain"]}" or http.host eq "www.{cfg["domain"]}") and not cf.client.bot)'
    description = "Matrix Glory - Managed Challenge - Admin Deployment Center"
    rule = {"description": description, "expression": expression, "action": "managed_challenge", "enabled": True}
    headers = {"Authorization": f"Bearer {cfg['token']}", "Accept": "application/json", "Content-Type": "application/json"}
    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=8.0)) as client:
        url = f"{CLOUDFLARE_API}/zones/{quote(cfg['zone_id'])}/rulesets/phases/http_request_firewall_custom/entrypoint"
        try:
            response = await client.get(url, headers=headers)
            payload = response.json()
        except httpx.HTTPError as exc:
            raise IntegrationError(f"Could not read Cloudflare WAF rules: {type(exc).__name__}") from exc
        if response.status_code == 404:
            create_payload = {"name": "Matrix Glory Security", "description": "Managed challenge for Matrix Glory web traffic", "kind": "zone", "phase": "http_request_firewall_custom", "rules": [rule]}
            created = await client.post(f"{CLOUDFLARE_API}/zones/{quote(cfg['zone_id'])}/rulesets", headers=headers, json=create_payload)
            created_data = created.json()
            if created.is_error or not created_data.get("success"):
                raise IntegrationError("Could not create the Cloudflare WAF entry ruleset. Ensure Zone WAF/Rulesets Edit permission is granted.")
            ruleset = created_data.get("result") or {}
            return {"ok": True, "already_configured": False, "rule_id": ((ruleset.get("rules") or [{}])[0]).get("id"), "ruleset_id": ruleset.get("id"), "zone": zone.get("zone_name"), "message": "Managed Challenge rule created and enabled."}
        if response.is_error or not payload.get("success"):
            raise IntegrationError("Could not read the Cloudflare WAF entry ruleset. Check Zone Rulesets Read permission.")
        ruleset = payload.get("result") or {}
        existing = next((item for item in (ruleset.get("rules") or []) if item.get("description") == description), None)
        if existing:
            if existing.get("enabled") and existing.get("action") == "managed_challenge":
                return {"ok": True, "already_configured": True, "rule_id": existing.get("id"), "ruleset_id": ruleset.get("id"), "zone": zone.get("zone_name"), "message": "Managed Challenge is already enabled."}
            update = await client.patch(f"{CLOUDFLARE_API}/zones/{quote(cfg['zone_id'])}/rulesets/{quote(ruleset['id'])}/rules/{quote(existing['id'])}", headers=headers, json=rule)
            update_data = update.json()
            if update.is_error or not update_data.get("success"):
                raise IntegrationError("Could not update the existing Matrix Glory WAF rule.")
            return {"ok": True, "already_configured": False, "rule_id": existing.get("id"), "ruleset_id": ruleset.get("id"), "zone": zone.get("zone_name"), "message": "Existing Managed Challenge rule updated and enabled."}
        added = await client.post(f"{CLOUDFLARE_API}/zones/{quote(cfg['zone_id'])}/rulesets/{quote(ruleset['id'])}/rules", headers=headers, json=rule)
        added_data = added.json()
        if added.is_error or not added_data.get("success"):
            raise IntegrationError("Could not add the Managed Challenge rule. Check Zone WAF/Rulesets Edit permission.")
        res = added_data.get("result") or {}
        return {"ok": True, "already_configured": False, "rule_id": res.get("id"), "ruleset_id": ruleset.get("id"), "zone": zone.get("zone_name"), "message": "Managed Challenge rule added and enabled."}


async def validate_turnstile(token: str, remote_ip: str = "", expected_action: str = "auth") -> dict:
    cfg = cloudflare_config()
    if not (cfg["site_key"] and cfg["secret_key"]):
        if cfg["required"]:
            raise IntegrationError("Cloudflare Turnstile is required but not configured. Set both TURNSTILE_SITE_KEY and TURNSTILE_SECRET_KEY.")
        # Pre-configuration/local compatibility. Production should set both keys
        # and TURNSTILE_REQUIRED=1 so login fails closed if the keys are removed.
        return {"ok": True, "configured": False}
    value = str(token or "").strip()
    if not value or len(value) > 2048:
        raise IntegrationError("Complete the Cloudflare human verification and try again.")
    form = {"secret": cfg["secret_key"], "response": value}
    if remote_ip:
        form["remoteip"] = remote_ip
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(12.0, connect=5.0)) as client:
            response = await client.post("https://challenges.cloudflare.com/turnstile/v0/siteverify", data=form)
            result = response.json()
    except httpx.HTTPError as exc:
        raise IntegrationError("Cloudflare verification service is temporarily unavailable. Try again.") from exc
    if not result.get("success"):
        raise IntegrationError("Cloudflare human verification failed or expired. Please verify again.")
    host = str(result.get("hostname") or "").lower()
    expected_hosts = {x.strip().lower() for x in _env("TURNSTILE_ALLOWED_HOSTNAMES", cfg["domain"]).split(",") if x.strip()}
    expected_hosts.update({"www." + x for x in list(expected_hosts) if not x.startswith("www.")})
    if expected_hosts and host not in expected_hosts:
        raise IntegrationError("Cloudflare verification hostname did not match this website.")
    action = str(result.get("action") or "")
    if action != expected_action:
        raise IntegrationError("Cloudflare verification action did not match this request.")
    return {"ok": True, "configured": True, "hostname": host, "action": action}
