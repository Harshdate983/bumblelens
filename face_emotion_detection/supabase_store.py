"""Supabase REST client for BumbleLens (uses only `requests`).

Services:
  * Auth      /auth/v1/...    signup, login, refresh, logout, user, recovery
  * PostgREST /rest/v1/...    profiles + emotion_logs (RLS applies with user JWT)
  * Storage   /storage/v1/... private `emotion-photos` bucket

Env vars (.env locally, Space secrets in the cloud):
  SUPABASE_URL
  SUPABASE_ANON_KEY  (or SUPABASE_PUBLISHABLE_KEY)
  SUPABASE_SERVICE_ROLE_KEY  (or SUPABASE_SECRET_KEY)
"""

from __future__ import annotations

import os
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote

import requests

BASE_DIR = Path(__file__).resolve().parent
BUCKET = "emotion-photos"
SIGNED_URL_TTL = 6 * 60 * 60   # 6 hours
TIMEOUT = 30
UPLOAD_TIMEOUT = 60


class SupabaseError(Exception):
    def __init__(self, message: str, status: int = 0, code: str | None = None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code


class AuthError(SupabaseError):
    """The caller's token is missing, expired or invalid."""


def load_env_file(path: Path | None = None) -> None:
    """Load KEY=VALUE lines from .env into os.environ (existing env vars win)."""
    env_path = path or (BASE_DIR / ".env")
    if not env_path.is_file():
        return
    for raw in env_path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key and key not in os.environ:
            os.environ[key] = value


load_env_file()


def _env(*names: str) -> str:
    for name in names:
        value = (os.environ.get(name) or "").strip()
        if value:
            return value
    return ""


@dataclass(frozen=True)
class Config:
    url: str
    anon_key: str
    service_key: str

    @property
    def host(self) -> str:
        return self.url.split("://", 1)[-1].split("/", 1)[0]


def get_config() -> Config | None:
    url = _env("SUPABASE_URL").rstrip("/")
    for suffix in ("/rest/v1", "/auth/v1", "/storage/v1"):
        if url.endswith(suffix):
            url = url[: -len(suffix)]
    anon = _env("SUPABASE_ANON_KEY", "SUPABASE_PUBLISHABLE_KEY")
    service = _env("SUPABASE_SERVICE_ROLE_KEY", "SUPABASE_SECRET_KEY", "SUPABASE_SERVICE_KEY")
    if not url or not anon:
        return None
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return Config(url=url, anon_key=anon, service_key=service)


def is_configured() -> bool:
    return get_config() is not None


def _cfg() -> Config:
    cfg = get_config()
    if cfg is None:
        raise SupabaseError(
            "Supabase is not configured: set SUPABASE_URL and SUPABASE_ANON_KEY in .env.",
            code="not_configured",
        )
    return cfg


def _headers(token: str | None = None, *, service: bool = False,
             extra: dict[str, str] | None = None) -> dict[str, str]:
    cfg = _cfg()
    if service:
        if not cfg.service_key:
            raise SupabaseError("SUPABASE_SERVICE_ROLE_KEY is required for admin features.",
                                code="service_key_missing")
        headers = {"apikey": cfg.service_key}
        if not cfg.service_key.startswith("sb_"):
            # Legacy service_role key is a JWT; PostgREST/Storage also need it as Bearer.
            headers["Authorization"] = f"Bearer {cfg.service_key}"
    else:
        headers = {"apikey": cfg.anon_key}
        if token:
            headers["Authorization"] = f"Bearer {token}"
    if extra:
        headers.update(extra)
    return headers


def _json(resp: requests.Response) -> Any:
    if not resp.content:
        return None
    try:
        return resp.json()
    except ValueError:
        return None


def _error(resp: requests.Response, payload: Any) -> SupabaseError:
    code = msg = None
    if isinstance(payload, dict):
        raw_code = (payload.get("error_code") or payload.get("code")
                    or payload.get("error") or payload.get("statusCode"))
        raw_msg = (payload.get("error_description") or payload.get("msg")
                   or payload.get("message") or payload.get("error") or payload.get("hint"))
        code = str(raw_code) if isinstance(raw_code, (str, int)) else None
        msg = str(raw_msg) if isinstance(raw_msg, (str, int)) else None
    return SupabaseError(msg or f"Supabase request failed ({resp.status_code}).",
                         status=resp.status_code, code=code)


def _request(method: str, path: str, *, headers: dict[str, str],
             params: dict[str, Any] | None = None, json_body: Any = None,
             data: bytes | None = None, timeout: int = TIMEOUT) -> Any:
    url = _cfg().url + path
    try:
        resp = requests.request(method, url, headers=headers, params=params,
                                json=json_body, data=data, timeout=timeout)
    except requests.RequestException as exc:
        raise SupabaseError(f"Could not reach Supabase ({type(exc).__name__}).",
                            code="network") from exc
    payload = _json(resp)
    if resp.status_code >= 400:
        raise _error(resp, payload)
    return payload


def _user_request(method: str, path: str, token: str, *,
                  params: dict[str, Any] | None = None, json_body: Any = None,
                  extra: dict[str, str] | None = None) -> Any:
    try:
        return _request(method, path, headers=_headers(token, extra=extra),
                        params=params, json_body=json_body)
    except SupabaseError as exc:
        if exc.status in (401, 403):
            raise AuthError("Your session expired. Please log in again.",
                            status=401, code="invalid_token") from exc
        raise


def _normalize_session(data: Any) -> dict[str, Any] | None:
    if not isinstance(data, dict) or not data.get("access_token"):
        return None
    try:
        expires_in = int(data.get("expires_in") or 3600)
    except (TypeError, ValueError):
        expires_in = 3600
    try:
        expires_at = int(data.get("expires_at") or (time.time() + expires_in))
    except (TypeError, ValueError):
        expires_at = int(time.time() + expires_in)
    return {
        "access_token": data["access_token"],
        "refresh_token": data.get("refresh_token") or "",
        "expires_at": expires_at,
        "token_type": data.get("token_type") or "bearer",
    }


# ── Auth (GoTrue) ───────────────────────────────────────────────────
def auth_signup(email: str, password: str, name: str) -> dict[str, Any]:
    data = _request(
        "POST", "/auth/v1/signup",
        headers=_headers(extra={"Content-Type": "application/json"}),
        json_body={"email": email, "password": password,
                   "data": {"username": name, "name": name}},
    )
    session = user = None
    if isinstance(data, dict):
        if data.get("access_token"):
            session, user = _normalize_session(data), data.get("user")
        elif isinstance(data.get("session"), dict) and data["session"].get("access_token"):
            session = _normalize_session(data["session"])
            user = data.get("user") or data["session"].get("user")
        elif isinstance(data.get("user"), dict):
            user = data["user"]
        else:
            user = data
    return {
        "session": session,
        "auth_user": user if isinstance(user, dict) else None,
        "needs_confirmation": session is None,
    }


def auth_signin(email: str, password: str) -> dict[str, Any]:
    data = _request(
        "POST", "/auth/v1/token", params={"grant_type": "password"},
        headers=_headers(extra={"Content-Type": "application/json"}),
        json_body={"email": email, "password": password},
    )
    session = _normalize_session(data)
    if not session:
        raise AuthError("Supabase did not return a session.", status=401, code="no_session")
    return {"session": session,
            "auth_user": data.get("user") if isinstance(data, dict) else None}


def auth_refresh(refresh_token: str) -> dict[str, Any]:
    data = _request(
        "POST", "/auth/v1/token", params={"grant_type": "refresh_token"},
        headers=_headers(extra={"Content-Type": "application/json"}),
        json_body={"refresh_token": refresh_token},
    )
    session = _normalize_session(data)
    if not session:
        raise AuthError("Supabase did not return a session.", status=401, code="no_session")
    return {"session": session,
            "auth_user": data.get("user") if isinstance(data, dict) else None}


def auth_logout(token: str) -> None:
    _request("POST", "/auth/v1/logout", headers=_headers(token))


def auth_get_user(token: str) -> dict[str, Any]:
    try:
        data = _request("GET", "/auth/v1/user", headers=_headers(token))
    except SupabaseError as exc:
        if exc.status in (401, 403):
            raise AuthError("Your session expired. Please log in again.",
                            status=401, code="invalid_token") from exc
        raise
    if not isinstance(data, dict) or not data.get("id"):
        raise AuthError("Your session expired. Please log in again.",
                        status=401, code="invalid_token")
    return data


def auth_recover(email: str, redirect_to: str | None = None) -> None:
    params = {"redirect_to": redirect_to} if redirect_to else None
    _request(
        "POST", "/auth/v1/recover",
        headers=_headers(extra={"Content-Type": "application/json"}),
        params=params, json_body={"email": email},
    )


def auth_update_password(token: str, password: str) -> None:
    try:
        _request(
            "PUT", "/auth/v1/user",
            headers=_headers(token, extra={"Content-Type": "application/json"}),
            json_body={"password": password},
        )
    except SupabaseError as exc:
        if exc.status in (401, 403):
            raise AuthError("Your session expired. Please log in again.",
                            status=401, code="invalid_token") from exc
        raise


def _auth_update_metadata(token: str, metadata: dict[str, Any]) -> None:
    # Non-critical: profiles.username is the source of truth for display names.
    try:
        _request(
            "PUT", "/auth/v1/user",
            headers=_headers(token, extra={"Content-Type": "application/json"}),
            json_body={"data": metadata},
        )
    except SupabaseError:
        pass


# ── Profiles (PostgREST + RLS) ──────────────────────────────────────
PROFILE_COLS = "id,email,username,role,created_at"


def _profile_from_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row.get("id"),
        "email": row.get("email") or "",
        "name": row.get("username") or "Honey",
        "role": row.get("role") or "user",
        "joined": row.get("created_at") or "",
    }


def _get_profile_row(token: str | None, user_id: str, *,
                     service: bool = False) -> dict[str, Any] | None:
    params = {"select": PROFILE_COLS, "id": f"eq.{user_id}", "limit": "1"}
    if service:
        data = _request("GET", "/rest/v1/profiles",
                        headers=_headers(service=True), params=params)
    else:
        data = _user_request("GET", "/rest/v1/profiles", token or "", params=params)
    return data[0] if isinstance(data, list) and data else None


def get_profile(token: str, auth_user: dict[str, Any]) -> dict[str, Any]:
    row = _get_profile_row(token, str(auth_user.get("id")))
    if row is None:
        raise SupabaseError(
            "Your profile is missing. Run supabase/schema.sql to install the signup trigger.",
            status=404,
        )
    return _profile_from_row(row)


def update_profile(token: str, user_id: str, name: str) -> dict[str, Any]:
    try:
        data = _user_request(
            "PATCH", "/rest/v1/profiles", token,
            params={"id": f"eq.{user_id}", "select": PROFILE_COLS},
            json_body={"username": name},
            extra={"Content-Type": "application/json", "Prefer": "return=representation"},
        )
    except AuthError:
        raise
    except SupabaseError as exc:
        if exc.status == 409 or exc.code == "23505":
            raise SupabaseError("That display name is already taken — try a different one.",
                                status=409, code="duplicate_name") from exc
        raise
    row = data[0] if isinstance(data, list) and data else None
    if not row:
        raise SupabaseError("Your profile could not be updated.", status=404)
    _auth_update_metadata(token, {"username": name, "name": name})
    return _profile_from_row(row)


def admin_list_profiles() -> list[dict[str, Any]]:
    data = _request(
        "GET", "/rest/v1/profiles", headers=_headers(service=True),
        params={"select": PROFILE_COLS, "order": "created_at.asc"},
    )
    return [_profile_from_row(row) for row in (data if isinstance(data, list) else [])]


def admin_get_profile(user_id: str) -> dict[str, Any] | None:
    row = _get_profile_row(None, user_id, service=True)
    return _profile_from_row(row) if row else None


def admin_set_role(user_id: str, role: str) -> dict[str, Any] | None:
    data = _request(
        "PATCH", "/rest/v1/profiles",
        headers=_headers(service=True, extra={
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        }),
        params={"id": f"eq.{user_id}", "select": PROFILE_COLS},
        json_body={"role": role},
    )
    row = data[0] if isinstance(data, list) and data else None
    return _profile_from_row(row) if row else None


# ── Emotion logs (PostgREST + RLS) ──────────────────────────────────
LOG_COLS = (
    "id,user_id,image_url,annotated_url,storage_bucket,dominant_emotion,"
    "confidence,all_emotions,face_count,faces,processing_time_ms,created_at"
)


def insert_log(token: str, row: dict[str, Any]) -> dict[str, Any]:
    data = _user_request(
        "POST", "/rest/v1/emotion_logs", token,
        params={"select": LOG_COLS}, json_body=row,
        extra={"Content-Type": "application/json", "Prefer": "return=representation"},
    )
    if not isinstance(data, list) or not data:
        raise SupabaseError("The scan could not be saved to your album.", status=500)
    return data[0]


def list_logs(token: str, user_id: str) -> list[dict[str, Any]]:
    data = _user_request(
        "GET", "/rest/v1/emotion_logs", token,
        params={"select": LOG_COLS, "user_id": f"eq.{user_id}",
                "order": "created_at.desc"},
    )
    return data if isinstance(data, list) else []


def get_log(token: str, entry_id: str, user_id: str) -> dict[str, Any] | None:
    data = _user_request(
        "GET", "/rest/v1/emotion_logs", token,
        params={"select": LOG_COLS, "id": f"eq.{entry_id}",
                "user_id": f"eq.{user_id}", "limit": "1"},
    )
    return data[0] if isinstance(data, list) and data else None


def delete_log(token: str, entry_id: str, user_id: str) -> list[dict[str, Any]]:
    data = _user_request(
        "DELETE", "/rest/v1/emotion_logs", token,
        params={"id": f"eq.{entry_id}", "user_id": f"eq.{user_id}",
                "select": LOG_COLS},
        extra={"Prefer": "return=representation"},
    )
    return data if isinstance(data, list) else []


def delete_all_logs(token: str, user_id: str) -> list[dict[str, Any]]:
    data = _user_request(
        "DELETE", "/rest/v1/emotion_logs", token,
        params={"user_id": f"eq.{user_id}", "select": LOG_COLS},
        extra={"Prefer": "return=representation"},
    )
    return data if isinstance(data, list) else []


def admin_list_logs() -> list[dict[str, Any]]:
    data = _request(
        "GET", "/rest/v1/emotion_logs", headers=_headers(service=True),
        params={"select": LOG_COLS, "order": "created_at.desc"},
    )
    return data if isinstance(data, list) else []


def admin_get_log(entry_id: str) -> dict[str, Any] | None:
    data = _request(
        "GET", "/rest/v1/emotion_logs", headers=_headers(service=True),
        params={"select": LOG_COLS, "id": f"eq.{entry_id}", "limit": "1"},
    )
    return data[0] if isinstance(data, list) and data else None


def admin_delete_log(entry_id: str) -> list[dict[str, Any]]:
    data = _request(
        "DELETE", "/rest/v1/emotion_logs",
        headers=_headers(service=True, extra={"Prefer": "return=representation"}),
        params={"id": f"eq.{entry_id}", "select": LOG_COLS},
    )
    return data if isinstance(data, list) else []

# ── Storage (private bucket) ────────────────────────────────────────
def _storage_path(path: str, action: str = "object") -> str:
    return f"/storage/v1/{action}/{BUCKET}/{quote(path.lstrip('/'), safe='/')}"


def upload_object(token: str, path: str, content: bytes,
                  content_type: str = "image/jpeg") -> None:
    cfg = _cfg()
    headers = _headers(token, extra={
        "Content-Type": content_type, "x-upsert": "false", "Cache-Control": "3600",
    })
    try:
        resp = requests.post(cfg.url + _storage_path(path), headers=headers,
                             data=content, timeout=UPLOAD_TIMEOUT)
    except requests.RequestException as exc:
        raise SupabaseError(f"Could not upload the photo ({type(exc).__name__}).",
                            code="network") from exc
    if resp.status_code >= 400:
        err = _error(resp, _json(resp))
        if resp.status_code in (401, 403):
            raise AuthError(err.message, status=resp.status_code, code=err.code)
        raise err


def delete_objects(paths: list[str], *, token: str | None = None,
                   service: bool = False) -> None:
    clean = [p for p in dict.fromkeys(paths) if p]
    if not clean:
        return
    headers = _headers(token, service=service)

    def _one(path: str) -> None:
        _request("DELETE", _storage_path(path), headers=headers)

    with ThreadPoolExecutor(max_workers=min(8, len(clean))) as pool:
        list(pool.map(_one, clean))


def _absolute_signed_url(cfg: Config, signed: str | None) -> str:
    if not signed:
        return ""
    if signed.startswith(("http://", "https://")):
        return signed
    if signed.startswith("/storage/v1/"):
        return cfg.url + signed
    if signed.startswith("/"):
        return cfg.url + "/storage/v1" + signed
    return cfg.url + "/storage/v1/" + signed


def sign_paths(
    paths: list[str], *, token: str | None = None, service: bool = False,
    expires_in: int = SIGNED_URL_TTL,
) -> dict[str, str]:
    """Create short-lived signed URLs for private objects.

    Album <img> tags can use signed URLs directly without an Authorization header.
    """
    cfg = _cfg()
    clean = list(dict.fromkeys(p for p in paths if p))
    if not clean:
        return {}
    headers = _headers(token, service=service, extra={"Content-Type": "application/json"})

    def _one(path: str) -> tuple[str, str]:
        try:
            data = _request("POST", _storage_path(path, "object/sign"),
                            headers=headers, json_body={"expiresIn": expires_in})
        except AuthError:
            raise
        except SupabaseError as exc:
            if exc.status in (401, 403):
                raise AuthError("Your session expired. Please log in again.",
                                status=401) from exc
            # A single missing object should not break the whole album.
            return path, ""
        signed = data.get("signedURL") if isinstance(data, dict) else None
        return path, _absolute_signed_url(cfg, signed)

    with ThreadPoolExecutor(max_workers=min(8, len(clean))) as pool:
        return dict(pool.map(_one, clean))