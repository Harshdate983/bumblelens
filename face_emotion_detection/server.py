"""
BumbleLens web server — FastAPI backend for the HTML UI in web_ui/.

Data backend: Supabase
    * Auth      -> accounts, sessions, password recovery
    * Postgres  -> profiles + emotion_logs (Row Level Security with user JWT)
    * Storage   -> private `emotion-photos` bucket + signed image URLs

Run:
    .\\venv\\Scripts\\python.exe server.py                # http://localhost:8000 + LAN http://<ip>:8000
    .\\venv\\Scripts\\python.exe server.py --https        # same, but HTTPS (needed for live phone camera)
    .\\venv\\Scripts\\python.exe server.py --port 8080    # or set the PORT environment variable
    .\\venv\\Scripts\\python.exe hf_app.py                # Hugging Face Spaces entry -> port 7860

Endpoints
    POST   /api/auth/signup | /login | /demo | /refresh | /logout
    POST   /api/auth/recover | /update-password
    GET    /api/auth/me
    PATCH  /api/profile
    POST   /api/analyze                     -> DeepFace + Storage + emotion_logs
    GET    /api/history                     -> caller's own scan history
    GET    /api/history/export.csv          -> CSV export of caller's album
    DELETE /api/history | /api/history/{id} -> delete caller's scans
    GET    /api/analytics?range=7|30|all    -> stats, donut, timeline, insights
    GET    /api/admin/overview              -> admin: users + all logs + global analytics
    PATCH  /api/admin/users/{id}/role       -> admin: promote/demote
    DELETE /api/admin/logs/{id}             -> admin: delete any log
    GET    /api/config | /api/health
"""

import argparse
import asyncio
import csv
import io
import os
import re
import socket
import threading
import uuid
from collections import Counter
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

import uvicorn
from fastapi import Body, Depends, FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

import emotion_service as _es
import supabase_store as _sb

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(BASE_DIR, "web_ui")
MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

_model_ready = False
_engine_lock = threading.Lock()  # serialize DeepFace inference (one model, many requests)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global _model_ready
    if not _sb.is_configured():
        raise RuntimeError(
            "Supabase is not configured. Create face_emotion_detection/.env with "
            "SUPABASE_URL and SUPABASE_ANON_KEY, then restart the server."
        )
    try:
        await asyncio.to_thread(_es.warmup)
        _model_ready = True
        print("[BumbleLens] DeepFace model ready.")
    except Exception as exc:  # keep the server up even if warmup fails
        print(f"[BumbleLens] Model warmup failed (will retry on first request): {exc}")
    yield


app = FastAPI(title="BumbleLens API", version="2.0.0", lifespan=lifespan)


# ── generic helpers ────────────────────────────────────────────────
def local_ip() -> str:
    """Best-effort LAN IPv4 of this machine (no packets are actually sent)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
        finally:
            s.close()
    except OSError:
        return "127.0.0.1"


def _safe_float(value, default=0.0):
    try:
        return round(float(value), 2)
    except (TypeError, ValueError):
        return default


def _parse_dt(iso):
    try:
        dt = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except Exception:
        return None
    if dt.tzinfo is None:
        dt = dt.astimezone()
    return dt


def _bearer(request: Request):
    header = request.headers.get("authorization") or ""
    if header.lower().startswith("bearer "):
        token = header[7:].strip()
        return token or None
    return None


def _public_user(user: dict) -> dict:
    return {
        "id": user.get("id"),
        "email": user.get("email") or "",
        "name": user.get("name") or "Honey",
        "role": user.get("role") or "user",
        "joined": user.get("joined") or "",
    }


def _json_body(payload) -> dict:
    if not isinstance(payload, dict):
        raise HTTPException(400, "Invalid request body.")
    return payload


def _clean_name(raw) -> str:
    name = " ".join(str(raw or "").split()).strip()
    if len(name) < 2:
        raise HTTPException(400, "Pick a display name with at least 2 characters.")
    if len(name) > 24:
        raise HTTPException(400, "Keep your display name to 24 characters or fewer.")
    return name


def _clean_email(raw) -> str:
    email = str(raw or "").strip().lower()
    if not EMAIL_RE.match(email):
        raise HTTPException(400, "That email doesn't look right — check it once more.")
    return email


def _clean_password(raw, min_len: int = 6) -> str:
    password = str(raw or "")
    if len(password) < min_len:
        raise HTTPException(400, f"Use a password of at least {min_len} characters.")
    return password


def _base_url(request: Request) -> str:
    app_url = (os.environ.get("APP_URL") or "").strip().rstrip("/")
    if app_url:
        return app_url
    proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "http").split(",")[0].strip()
    host = request.headers.get("x-forwarded-host") or request.headers.get("host") or request.url.netloc
    return f"{proto}://{host}"


def _require_service_key() -> None:
    cfg = _sb.get_config()
    if not cfg or not cfg.service_key:
        raise HTTPException(503, "Admin features need SUPABASE_SERVICE_ROLE_KEY on the server.")


# ── error translation ──────────────────────────────────────────────
def _supabase_auth_http(exc: _sb.SupabaseError) -> HTTPException:
    code = (exc.code or "").lower()
    msg = str(exc.message or "")
    low = msg.lower()
    if code in ("invalid_credentials", "invalid_grant") or "invalid login credentials" in low:
        return HTTPException(401, "That email and password don't match. Check them and try again.")
    if code == "email_not_confirmed" or "email not confirmed" in low:
        return HTTPException(403, "Please confirm your email first — check your inbox for the confirmation link.")
    if (code in ("user_already_exists", "email_exists", "user_already_registered")
            or "already registered" in low or "already been registered" in low):
        return HTTPException(409, "An account with that email already exists — try logging in instead.")
    if code == "weak_password" or "password should be at least" in low:
        return HTTPException(400, "Use a password of at least 6 characters.")
    if code in ("over_request_rate_limit", "over_email_send_rate_limit") or exc.status == 429:
        return HTTPException(429, "Too many attempts — please wait a minute and try again.")
    if exc.status in (400, 422):
        return HTTPException(400, msg or "That didn't work — check the details and try again.")
    return HTTPException(502, "BumbleLens couldn't reach the account service. Please try again.")


# ── auth dependency ────────────────────────────────────────────────
def _viewer_from_token(token: str) -> dict:
    """Verify a Supabase access token and load the caller's profile (role etc.)."""
    try:
        auth_user = _sb.auth_get_user(token)
        profile = _sb.get_profile(token, auth_user)
    except _sb.AuthError:
        raise HTTPException(401, "Your session expired. Please log in again.")
    except _sb.SupabaseError as exc:
        if exc.status in (401, 403):
            raise HTTPException(401, "Your session expired. Please log in again.")
        if exc.status == 404:
            raise HTTPException(503, exc.message)
        raise HTTPException(502, "Couldn't load your account right now. Please try again.")
    viewer = _public_user(profile)
    viewer["token"] = token  # internal only; stripped by _session_response
    return viewer


def get_current_user(request: Request) -> dict:
    token = _bearer(request)
    if not token:
        raise HTTPException(401, "Please log in to continue.")
    return _viewer_from_token(token)


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(403, "Admins only.")
    return user


def _session_response(session: dict, user: dict) -> dict:
    sess = dict(session)
    public = _public_user(user)
    sess["user"] = public
    return {"success": True, "session": sess, "user": public}


# ── analytics ──────────────────────────────────────────────────────
def _best_streak(entries) -> int:
    days = sorted({str(e.get("created_at", ""))[:10] for e in entries if e.get("created_at")})
    best = cur = 0
    prev = None
    for day in days:
        try:
            d = datetime.strptime(day, "%Y-%m-%d").date()
        except ValueError:
            continue
        cur = cur + 1 if (prev is not None and (d - prev).days == 1) else 1
        best = max(best, cur)
        prev = d
    return best


def _compute_analytics(all_entries: list[dict], range_key: str) -> dict:
    now = datetime.now().astimezone()

    if range_key == "7":
        cutoff = now - timedelta(days=7)
    elif range_key == "30":
        cutoff = now - timedelta(days=30)
    else:
        cutoff = None

    def in_range(entry):
        if cutoff is None:
            return True
        dt = _parse_dt(entry.get("created_at"))
        return dt is not None and dt >= cutoff

    entries = [e for e in all_entries if in_range(e)]
    total = len(entries)
    if total == 0:
        return {
            "range": range_key,
            "has_any": bool(all_entries),
            "total": 0,
        }

    counts = Counter(str(e.get("dominant_emotion", "unknown")).lower() for e in entries)
    top_mood, top_n = counts.most_common(1)[0]
    avg_conf = sum(_safe_float(e.get("confidence")) for e in entries) / total

    week_ago = now - timedelta(days=7)
    this_week = sum(
        1 for e in all_entries
        if (dt := _parse_dt(e.get("created_at"))) is not None and dt >= week_ago
    )

    timeline = []
    for e in entries:
        dt = _parse_dt(e.get("created_at"))
        if dt is None:
            continue
        timeline.append({
            "time": dt.isoformat(timespec="seconds"),
            "emotion": str(e.get("dominant_emotion", "unknown")).lower(),
            "confidence": _safe_float(e.get("confidence")),
        })
    timeline.sort(key=lambda p: p["time"])

    # weekday insight (mean confidence per weekday)
    by_day = {}
    for point in timeline:
        day = datetime.fromisoformat(point["time"]).strftime("%A")
        by_day.setdefault(day, []).append(point["confidence"])
    day_avg = {d: sum(v) / len(v) for d, v in by_day.items() if v}
    best_day = max(day_avg, key=day_avg.get)
    worst_day = min(day_avg, key=day_avg.get)

    records = []
    for e in entries:
        dt = _parse_dt(e.get("created_at"))
        records.append({
            "id": e.get("id"),
            "time": dt.isoformat(timespec="seconds") if dt else str(e.get("created_at", "")),
            "emotion": str(e.get("dominant_emotion", "unknown")).lower(),
            "confidence": _safe_float(e.get("confidence")),
            "faces": int(e.get("face_count", 0) or 0),
        })

    return {
        "range": range_key,
        "has_any": True,
        "total": total,
        "this_week": this_week,
        "top_mood": top_mood,
        "top_n": top_n,
        "avg_confidence": round(avg_conf, 1),
        "streak": _best_streak(entries),
        "donut": [
            {"emotion": emo, "count": count, "pct": round(count / total * 100, 1)}
            for emo, count in counts.most_common()
        ],
        "timeline": timeline,
        "insights": {
            "best_day": best_day,
            "best_conf": round(day_avg[best_day], 1),
            "worst_day": worst_day,
            "worst_conf": round(day_avg[worst_day], 1),
        },
        "records": records,
    }


# ── entry normalization / signed image URLs ────────────────────────
def _entry_sort_key(entry: dict) -> datetime:
    return _parse_dt(entry.get("created_at")) or datetime.min.replace(tzinfo=timezone.utc)


def _row_to_entry(row: dict) -> dict:
    return {
        "id": row.get("id"),
        "user_id": row.get("user_id"),
        "image_path": row.get("image_url") or "",
        "annotated_path": row.get("annotated_url") or row.get("image_url") or "",
        "dominant_emotion": row.get("dominant_emotion") or "unknown",
        "confidence": _safe_float(row.get("confidence")),
        "all_emotions": row.get("all_emotions") or {},
        "face_count": int(row.get("face_count") or 0),
        "faces": row.get("faces") or [],
        "processing_time_ms": int(row.get("processing_time_ms") or 0),
        "created_at": row.get("created_at") or "",
    }


def _public_entry(entry: dict, signed: dict) -> dict:
    """API shape consumed by the frontend: signed URLs instead of storage paths."""
    out = {
        "id": entry.get("id"),
        "dominant_emotion": entry.get("dominant_emotion") or "unknown",
        "confidence": _safe_float(entry.get("confidence", 0.0)),
        "all_emotions": entry.get("all_emotions") or {},
        "face_count": int(entry.get("face_count") or 0),
        "faces": entry.get("faces") or [],
        "processing_time_ms": int(entry.get("processing_time_ms") or 0),
        "created_at": entry.get("created_at") or "",
    }
    if entry.get("user_id"):
        out["user_id"] = entry["user_id"]
    if entry.get("user_name") is not None:
        out["user_name"] = entry["user_name"]
    if entry.get("user_email") is not None:
        out["user_email"] = entry["user_email"]

    image_url = signed.get(entry.get("image_path"), "")
    out["image_url"] = image_url
    out["annotated_url"] = signed.get(entry.get("annotated_path"), "") or image_url
    return out


def _public_entries(entries: list[dict], *, token: str | None = None, service: bool = False) -> list[dict]:
    paths = []
    for e in entries:
        for key in ("image_path", "annotated_path"):
            if e.get(key):
                paths.append(e[key])
    try:
        signed = _sb.sign_paths(paths, token=token, service=service) if paths else {}
    except _sb.AuthError:
        raise HTTPException(401, "Your session expired. Please log in again.")
    except _sb.SupabaseError:
        raise HTTPException(502, "Couldn't load your photos right now. Please try again.")
    return [_public_entry(e, signed) for e in entries]


def _own_entries(user: dict) -> list[dict]:
    try:
        rows = _sb.list_logs(user["token"], user["id"])
    except _sb.AuthError:
        raise HTTPException(401, "Your session expired. Please log in again.")
    except _sb.SupabaseError:
        raise HTTPException(502, "Couldn't load your album right now. Please try again.")
    entries = [_row_to_entry(r) for r in rows]
    entries.sort(key=_entry_sort_key, reverse=True)
    return entries


def _cleanup_objects(paths: list[str], *, token: str | None = None, service: bool = False) -> None:
    if not paths:
        return
    try:
        _sb.delete_objects(paths, token=token, service=service)
    except (_sb.SupabaseError, _sb.AuthError):
        pass  # DB rows are already handled; orphaned objects are harmless.


def _delete_log_objects(rows: list[dict], *, token: str | None = None, service: bool = False) -> None:
    paths = []
    for row in rows:
        for key in ("image_url", "annotated_url"):
            if row.get(key):
                paths.append(row[key])
    _cleanup_objects(paths, token=token, service=service)


def _save_entry(user: dict, compressed: bytes, annotated: bytes, analysis: dict) -> dict:
    """Upload the two JPEGs to private Storage, then insert the metadata row."""
    uid = user["id"]
    token = user["token"]
    entry_id = str(uuid.uuid4())
    orig_path = f"{uid}/{entry_id}.jpg"
    ann_path = f"{uid}/{entry_id}_annotated.jpg"
    uploaded: list[str] = []
    try:
        _sb.upload_object(token, orig_path, compressed, "image/jpeg")
        uploaded.append(orig_path)
        _sb.upload_object(token, ann_path, annotated, "image/jpeg")
        uploaded.append(ann_path)

        faces = analysis.get("faces", []) or []
        primary = faces[0] if faces else {}
        row = {
            "id": entry_id,
            "user_id": uid,
            "image_url": orig_path,
            "annotated_url": ann_path,
            "storage_bucket": _sb.BUCKET,
            "dominant_emotion": primary.get("dominant_emotion", "unknown"),
            "confidence": _safe_float(primary.get("confidence", 0.0)),
            "all_emotions": primary.get("all_emotions", {}),
            "face_count": int(analysis.get("face_count", len(faces)) or 0),
            "faces": faces,
            "processing_time_ms": int(analysis.get("processing_time_ms", 0) or 0),
        }
        saved = _sb.insert_log(token, row)
    except _sb.AuthError:
        _cleanup_objects(uploaded, token=token)
        raise HTTPException(401, "Your session expired. Please log in again.")
    except _sb.SupabaseError as exc:
        _cleanup_objects(uploaded, token=token)
        raise HTTPException(502, "BumbleLens couldn't save that scan to your album. Please try again.") from exc
    return _row_to_entry(saved)


# ── auth endpoints ─────────────────────────────────────────────────
@app.post("/api/auth/signup")
def auth_signup(payload: dict = Body(...)):
    data = _json_body(payload)
    name = _clean_name(data.get("name"))
    email = _clean_email(data.get("email"))
    password = _clean_password(data.get("password"), 6)
    try:
        result = _sb.auth_signup(email, password, name)
    except _sb.SupabaseError as exc:
        raise _supabase_auth_http(exc) from exc

    session = result.get("session")
    if not session:
        # Email confirmation is enabled in Supabase: no session until the link is clicked.
        return {
            "success": True,
            "needs_confirmation": True,
            "message": "Check your inbox to confirm your email, then log in.",
            "user": {
                "id": (result.get("auth_user") or {}).get("id"),
                "email": email,
                "name": name,
                "role": "user",
                "joined": "",
            },
        }
    viewer = _viewer_from_token(session["access_token"])
    return _session_response(session, viewer)


@app.post("/api/auth/login")
def auth_login(payload: dict = Body(...)):
    data = _json_body(payload)
    email = _clean_email(data.get("email"))
    password = _clean_password(data.get("password"), 1)
    try:
        result = _sb.auth_signin(email, password)
    except _sb.SupabaseError as exc:
        raise _supabase_auth_http(exc) from exc
    viewer = _viewer_from_token(result["session"]["access_token"])
    return _session_response(result["session"], viewer)


@app.post("/api/auth/demo")
def auth_demo():
    email = (os.environ.get("DEMO_EMAIL") or "honey@bumblelens.app").strip().lower()
    password = os.environ.get("DEMO_PASSWORD") or ""
    if not password:
        raise HTTPException(503, "Demo login isn't configured on this server. Sign up or log in instead.")
    try:
        result = _sb.auth_signin(email, password)
    except _sb.SupabaseError as exc:
        raise HTTPException(
            503,
            "The demo owner account isn't ready yet. Create it in Supabase, set DEMO_PASSWORD in .env, or log in with your own account.",
        ) from exc
    viewer = _viewer_from_token(result["session"]["access_token"])
    return _session_response(result["session"], viewer)


@app.post("/api/auth/refresh")
def auth_refresh(payload: dict = Body(...)):
    refresh_token = str(_json_body(payload).get("refresh_token") or "").strip()
    if not refresh_token:
        raise HTTPException(400, "Missing refresh token.")
    try:
        result = _sb.auth_refresh(refresh_token)
    except _sb.SupabaseError as exc:
        raise _supabase_auth_http(exc) from exc
    viewer = _viewer_from_token(result["session"]["access_token"])
    return _session_response(result["session"], viewer)


@app.post("/api/auth/logout")
def auth_logout(request: Request):
    token = _bearer(request)
    if token:
        try:
            _sb.auth_logout(token)
        except _sb.SupabaseError:
            pass  # the frontend discards tokens either way
    return {"success": True}


@app.get("/api/auth/me")
def auth_me(user: dict = Depends(get_current_user)):
    return {"success": True, "user": _public_user(user)}


@app.post("/api/auth/recover")
def auth_recover(request: Request, payload: dict = Body(...)):
    email = _clean_email(_json_body(payload).get("email"))
    redirect_to = _base_url(request) + "/pages/login-signup/LoginSignUp.html"
    try:
        _sb.auth_recover(email, redirect_to)
    except _sb.SupabaseError as exc:
        if exc.status == 429 or (exc.code or "") in ("over_request_rate_limit", "over_email_send_rate_limit"):
            raise HTTPException(429, "Too many attempts — please wait a minute and try again.") from exc
        # Don't reveal whether an account exists (or SMTP details) to the caller.
    return {
        "success": True,
        "message": "If that email has an account, a reset link is on its way. Check your inbox (and spam).",
    }


@app.post("/api/auth/update-password")
def auth_update_password(payload: dict = Body(...), user: dict = Depends(get_current_user)):
    password = _clean_password(_json_body(payload).get("password"), 6)
    try:
        _sb.auth_update_password(user["token"], password)
    except _sb.AuthError as exc:
        raise HTTPException(401, "That reset link expired — request a new one.") from exc
    except _sb.SupabaseError as exc:
        raise _supabase_auth_http(exc) from exc
    return {"success": True, "message": "Password updated. You can log in with your new password."}


@app.patch("/api/profile")
def profile_update(payload: dict = Body(...), user: dict = Depends(get_current_user)):
    name = _clean_name(_json_body(payload).get("name"))
    try:
        profile = _sb.update_profile(user["token"], user["id"], name)
    except _sb.AuthError as exc:
        raise HTTPException(401, "Your session expired. Please log in again.") from exc
    except _sb.SupabaseError as exc:
        if exc.status == 409 or exc.code == "duplicate_name":
            raise HTTPException(409, exc.message) from exc
        raise HTTPException(502, "Couldn't update your profile right now. Please try again.") from exc
    return {"success": True, "user": _public_user(profile)}


# ── public config / health ─────────────────────────────────────────
@app.get("/api/config")
def app_config():
    return {
        "mode": "supabase",
        "supabase_enabled": True,
        "demo_enabled": bool(os.environ.get("DEMO_PASSWORD")),
    }


@app.get("/api/health")
def health():
    return {"status": "ok", "model_ready": _model_ready, "mode": "supabase"}


# ── analysis + album ───────────────────────────────────────────────
@app.post("/api/analyze")
def analyze(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    """Analyze one uploaded photo, annotate it and save it to the caller's album."""
    global _model_ready
    raw = file.file.read(MAX_UPLOAD_BYTES + 1)
    if not raw:
        return JSONResponse({"success": False, "code": "invalid_image",
                             "error": "The uploaded file is empty. Please try again."})
    if len(raw) > MAX_UPLOAD_BYTES:
        return JSONResponse({"success": False, "code": "invalid_image",
                             "error": "That image is too large (max 15 MB). Try a smaller photo."})

    try:
        compressed = _es.compress_image(raw)
        with _engine_lock:
            if not _model_ready:
                try:
                    _es.warmup()
                    _model_ready = True
                except Exception:
                    pass
            analysis = _es.analyze_image(compressed)
            if analysis.get("success"):
                annotated = _es.annotate_image(compressed, analysis)
    except Exception as exc:
        return JSONResponse({"success": False, "code": "error",
                             "error": f"Bumble could not analyze that photo ({type(exc).__name__}). Try another one."},
                            status_code=500)

    if not analysis.get("success"):
        message = str(analysis.get("error", "Something went wrong."))
        code = "no_face" if "No face" in message else "invalid_image"
        return JSONResponse({"success": False, "code": code, "error": message,
                             "processing_time_ms": analysis.get("processing_time_ms", 0)})

    entry = _save_entry(user, compressed, annotated, analysis)
    public = _public_entries([entry], token=user["token"])[0]
    return {"success": True, "entry": public}


@app.get("/api/history")
def history(user: dict = Depends(get_current_user)):
    entries = _own_entries(user)
    return {"entries": _public_entries(entries, token=user["token"])}


@app.get("/api/history/export.csv")
def history_csv(user: dict = Depends(get_current_user)):
    entries = _own_entries(user)
    cols = ["timestamp", "dominant_emotion", "confidence", "face_count", "all_emotions"]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=cols)
    writer.writeheader()
    for e in reversed(entries):  # oldest first, like the desktop CSV log
        writer.writerow({
            "timestamp": e.get("created_at", ""),
            "dominant_emotion": e.get("dominant_emotion", ""),
            "confidence": e.get("confidence", ""),
            "face_count": e.get("face_count", 0),
            "all_emotions": e.get("all_emotions", {}),
        })
    data = buf.getvalue().encode("utf-8-sig")  # BOM so Excel opens it cleanly
    return StreamingResponse(
        iter([data]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="emotion_history.csv"'},
    )


@app.delete("/api/history")
def delete_history_all(user: dict = Depends(get_current_user)):
    """Wipe every saved scan owned by the caller (rows + private storage objects)."""
    try:
        rows = _sb.list_logs(user["token"], user["id"])
        deleted = _sb.delete_all_logs(user["token"], user["id"])
    except _sb.AuthError:
        raise HTTPException(401, "Your session expired. Please log in again.")
    except _sb.SupabaseError as exc:
        raise HTTPException(502, "Couldn't delete your data right now. Please try again.") from exc
    _delete_log_objects(rows, token=user["token"])
    return {"success": True, "deleted": len(deleted) if deleted else len(rows)}


@app.delete("/api/history/{entry_id}")
def delete_history(entry_id: str, user: dict = Depends(get_current_user)):
    try:
        row = _sb.get_log(user["token"], entry_id, user["id"])
        if not row:
            raise HTTPException(404, "That memory was already deleted.")
        _sb.delete_log(user["token"], entry_id, user["id"])
    except _sb.AuthError:
        raise HTTPException(401, "Your session expired. Please log in again.")
    except _sb.SupabaseError as exc:
        raise HTTPException(502, "Couldn't delete that memory right now. Please try again.") from exc
    _delete_log_objects([row], token=user["token"])
    return {"success": True}


@app.get("/api/analytics")
def analytics(range: str = Query("all", pattern="^(7|30|all)$"), user: dict = Depends(get_current_user)):
    entries = _own_entries(user)
    return _compute_analytics(entries, range)


# ── admin endpoints (role verified server-side) ────────────────────
@app.get("/api/admin/overview")
def admin_overview(admin: dict = Depends(require_admin)):
    _require_service_key()
    try:
        profiles = _sb.admin_list_profiles()
        rows = _sb.admin_list_logs()
    except _sb.SupabaseError as exc:
        if exc.status in (401, 403):
            raise HTTPException(503, "Supabase rejected the service key. Check SUPABASE_SERVICE_ROLE_KEY in .env.") from exc
        raise HTTPException(502, "Couldn't load admin data right now. Please try again.") from exc

    by_id = {p["id"]: p for p in profiles}
    entries = []
    for row in rows:
        entry = _row_to_entry(row)
        prof = by_id.get(entry.get("user_id")) or {}
        entry["user_name"] = prof.get("name") or "Member"
        entry["user_email"] = prof.get("email") or ""
        entries.append(entry)
    entries.sort(key=_entry_sort_key, reverse=True)

    counts = Counter(e.get("user_id") for e in entries)
    users = [{**p, "log_count": counts.get(p["id"], 0)} for p in profiles]
    payload_entries = _public_entries(entries, service=True)

    return {
        "mode": "supabase",
        "users": users,
        "entries": payload_entries,
        "analytics": _compute_analytics(entries, "all"),
        "total_users": len(users),
        "total_logs": len(entries),
        "total_faces": sum(max(1, int(e.get("face_count") or 0)) for e in entries),
    }


@app.patch("/api/admin/users/{user_id}/role")
def admin_set_role(user_id: str, payload: dict = Body(...), admin: dict = Depends(require_admin)):
    role = str(_json_body(payload).get("role") or "").strip().lower()
    if role not in ("user", "admin"):
        raise HTTPException(400, "Role must be 'user' or 'admin'.")
    if user_id == admin["id"]:
        raise HTTPException(400, "You can't change your own role — ask another admin.")
    _require_service_key()
    try:
        if not _sb.admin_get_profile(user_id):
            raise HTTPException(404, "That user no longer exists.")
        updated = _sb.admin_set_role(user_id, role)
    except _sb.SupabaseError as exc:
        raise HTTPException(502, "Couldn't update that role right now. Please try again.") from exc
    if not updated:
        raise HTTPException(404, "That user no longer exists.")
    return {"success": True, "user": _public_user(updated)}


@app.delete("/api/admin/logs/{entry_id}")
def admin_delete_log(entry_id: str, admin: dict = Depends(require_admin)):
    _require_service_key()
    try:
        row = _sb.admin_get_log(entry_id)
        if not row:
            raise HTTPException(404, "That memory was already deleted.")
        _sb.admin_delete_log(entry_id)
    except _sb.SupabaseError as exc:
        raise HTTPException(502, "Couldn't delete that log right now. Please try again.") from exc
    paths = [row.get("image_url"), row.get("annotated_url")]
    _cleanup_objects([p for p in paths if p], service=True)
    return {"success": True}


# ── static web_ui (must be mounted LAST so /api/* wins) ────────────
if not os.path.isdir(WEB_DIR):
    raise RuntimeError(f"web_ui folder not found: {WEB_DIR}")
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web_ui")


# ── run ────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="BumbleLens web server")
    parser.add_argument("--host", default="0.0.0.0", help="bind address (default 0.0.0.0 = reachable from your phone)")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")),
                        help="port to listen on (default: $PORT or 8000)")
    parser.add_argument("--https", action="store_true", help="serve HTTPS with a self-signed certificate (for live phone camera)")
    args = parser.parse_args()

    scheme = "http"
    ssl_args = {}
    if args.https:
        from make_cert import ensure_cert
        cert_file, key_file = ensure_cert()
        ssl_args = {"ssl_certfile": cert_file, "ssl_keyfile": key_file}
        scheme = "https"

    cfg = _sb.get_config()
    ip = local_ip()
    print("\n  BumbleLens is starting up...\n")
    if cfg:
        print(f"  Data backend     :  Supabase ({cfg.host}) — auth, Postgres + private storage")
        if not cfg.service_key:
            print("  Admin warning    :  SUPABASE_SERVICE_ROLE_KEY is missing — admin page + demo login need it.")
    else:
        print("  Data backend     :  NOT CONFIGURED — create face_emotion_detection/.env first!")
    print(f"  On this computer :  {scheme}://localhost:{args.port}")
    print(f"  On your phone    :  {scheme}://{ip}:{args.port}")
    if scheme == "http":
        print("  Phone note       :  live camera needs HTTPS or localhost.")
        print("                      On http phone link use the 'Take Photo' button, or restart with --https.")
    else:
        print("  HTTPS note       :  self-signed certificate -> tap 'Advanced / Proceed' once on the phone.")
    print("\n  Press Ctrl+C to stop.\n")

    uvicorn.run(app, host=args.host, port=args.port, log_level="info", **ssl_args)


if __name__ == "__main__":
    main()