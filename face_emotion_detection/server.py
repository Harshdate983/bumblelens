"""
BumbleLens web server — FastAPI backend for the HTML UI in web_ui/.

Run:
    .\\venv\\Scripts\\python.exe server.py                # http://localhost:8000 + LAN http://<ip>:8000
    .\\venv\\Scripts\\python.exe server.py --https        # same, but HTTPS (needed for live phone camera)
    .\\venv\\Scripts\\python.exe server.py --port 8080    # or set the PORT environment variable
    .\\venv\\Scripts\\python.exe hf_app.py                # Hugging Face Spaces entry -> port 7860

Endpoints
    GET  /                           -> web_ui/index.html (redirects to landing page)
    POST /api/analyze                -> analyze an uploaded photo (multipart field "file")
    GET  /api/history                -> all saved scans, newest first
    DELETE /api/history/{id}         -> delete one scan (entry + images)
    GET  /api/history/export.csv     -> CSV export of the album
    GET  /api/analytics?range=7|30|all -> stats, donut, timeline, insights
    GET  /api/images/{filename}      -> saved scan image (original / annotated)
    GET  /api/health                 -> server + model status
"""

import argparse
import asyncio
import csv
import io
import os
import socket
import threading
from collections import Counter
from contextlib import asynccontextmanager
from datetime import datetime, timedelta

import uvicorn
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

import emotion_service as _es
import web_store as _ws

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(BASE_DIR, "web_ui")
MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB
NOT_FOUND_MSG = "No face detected in image. Make sure your face is well-lit and centered."

_model_ready = False
_engine_lock = threading.Lock()  # serialize DeepFace inference (one model, many requests)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global _model_ready
    try:
        await asyncio.to_thread(_es.warmup)
        _model_ready = True
        print("[BumbleLens] DeepFace model ready.")
    except Exception as exc:  # keep the server up even if warmup fails
        print(f"[BumbleLens] Model warmup failed (will retry on first request): {exc}")
    yield


app = FastAPI(title="BumbleLens API", version="1.0.0", lifespan=lifespan)


# ── helpers ────────────────────────────────────────────────────────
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


def _public_entry(entry: dict) -> dict:
    """Entry as returned by the API (adds image URLs, drops local filenames)."""
    out = dict(entry)
    out["image_url"] = f"/api/images/{entry.get('image_file', '')}"
    out["annotated_url"] = f"/api/images/{entry.get('annotated_file', '')}"
    out.pop("image_file", None)
    out.pop("annotated_file", None)
    return out


def _parse_dt(iso):
    try:
        dt = datetime.fromisoformat(str(iso))
    except Exception:
        return None
    if dt.tzinfo is None:
        # Entries written before timezone-aware timestamps are server-local time.
        dt = dt.astimezone()
    return dt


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


def _compute_analytics(range_key: str) -> dict:
    all_entries = _ws.list_entries()  # newest first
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


# ── API ────────────────────────────────────────────────────────────
@app.get("/api/health")
def health():
    return {"status": "ok", "model_ready": _model_ready}


@app.post("/api/analyze")
def analyze(file: UploadFile = File(...)):
    """Analyze one uploaded photo, annotate it and save it to the local album."""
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

    entry = _ws.save_entry(compressed, annotated, analysis)
    return {"success": True, "entry": _public_entry(entry)}


@app.get("/api/history")
def history():
    return {"entries": [_public_entry(e) for e in _ws.list_entries()]}


@app.get("/api/history/export.csv")
def history_csv():
    cols = ["timestamp", "dominant_emotion", "confidence", "face_count", "all_emotions"]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=cols)
    writer.writeheader()
    for e in reversed(_ws.list_entries()):  # oldest first, like the desktop CSV log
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
def delete_history_all():
    """Wipe every saved scan (Profile -> Delete all my data)."""
    removed = _ws.delete_all_entries()
    return {"success": True, "deleted": removed}


@app.delete("/api/history/{entry_id}")
def delete_history(entry_id: str):
    if not _ws.delete_entry(entry_id):
        raise HTTPException(status_code=404, detail="That memory was already deleted.")
    return {"success": True}


@app.get("/api/analytics")
def analytics(range: str = Query("all", pattern="^(7|30|all)$")):
    return _compute_analytics(range)


@app.get("/api/images/{filename}")
def image(filename: str):
    if filename != os.path.basename(filename) or not filename.lower().endswith((".jpg", ".jpeg", ".png")):
        raise HTTPException(status_code=404, detail="Image not found")
    path = os.path.join(_ws.IMAGES_DIR, filename)
    if not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=86400"})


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

    ip = local_ip()
    print("\n  BumbleLens is starting up...\n")
    print(f"  On this computer :  {scheme}://localhost:{args.port}")
    print(f"  On your phone    :  {scheme}://{ip}:{args.port}")
    if scheme == "http":
        print("  Phone note       :  live camera needs HTTPS or localhost.")
        print("                      On http:// phone link use the 'Take Photo' button, or restart with --https.")
    else:
        print("  HTTPS note       :  self-signed certificate -> tap 'Advanced / Proceed' once on the phone.")
    print("\n  Press Ctrl+C to stop.\n")

    uvicorn.run(app, host=args.host, port=args.port, log_level="info", **ssl_args)


if __name__ == "__main__":
    main()
