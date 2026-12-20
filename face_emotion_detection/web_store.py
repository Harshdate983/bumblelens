import json
import os
import uuid
from datetime import datetime

from config import BASE_DIR

DATA_DIR = os.path.join(BASE_DIR, "data")
IMAGES_DIR = os.path.join(DATA_DIR, "images")
HISTORY_FILE = os.path.join(DATA_DIR, "history.json")


def _ensure_dirs():
    os.makedirs(IMAGES_DIR, exist_ok=True)


def _load():
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save(entries):
    _ensure_dirs()
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2)


def _write_image(entry_id, suffix, image_bytes):
    _ensure_dirs()
    filename = f"{entry_id}{suffix}.jpg"
    with open(os.path.join(IMAGES_DIR, filename), "wb") as f:
        f.write(image_bytes)
    return filename


def save_entry(image_bytes, annotated_bytes, analysis):
    """Persist one analysis. Mirrors the SRS emotion_logs row shape."""
    _ensure_dirs()
    entry_id = str(uuid.uuid4())
    faces = analysis.get("faces", [])
    primary = faces[0] if faces else {}

    entry = {
        "id": entry_id,
        "image_file": _write_image(entry_id, "", image_bytes),
        "annotated_file": _write_image(entry_id, "_annotated", annotated_bytes),
        "dominant_emotion": primary.get("dominant_emotion", "unknown"),
        "confidence": primary.get("confidence", 0.0),
        "all_emotions": primary.get("all_emotions", {}),
        "face_count": analysis.get("face_count", len(faces)),
        "faces": faces,
        "processing_time_ms": analysis.get("processing_time_ms", 0),
        # Timezone-aware ISO timestamp so browsers show the correct local time
        # even when the server runs in another timezone (e.g. Hugging Face Spaces).
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }

    entries = _load()
    entries.append(entry)
    _save(entries)
    return entry


def list_entries():
    """Return all entries, newest first."""
    return sorted(_load(), key=lambda e: e.get("created_at", ""), reverse=True)


def get_image_path(filename):
    return os.path.join(IMAGES_DIR, filename)


def delete_entry(entry_id):
    entries = _load()
    kept, removed = [], None

    for e in entries:
        if e.get("id") == entry_id:
            removed = e
        else:
            kept.append(e)

    if removed is None:
        return False

    _save(kept)
    for key in ("image_file", "annotated_file"):
        path = os.path.join(IMAGES_DIR, removed.get(key, ""))
        if os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass
    return True


def delete_all_entries():
    """Remove every saved scan (JSON entries + image files). Returns count removed."""
    entries = _load()
    for e in entries:
        for key in ("image_file", "annotated_file"):
            path = os.path.join(IMAGES_DIR, e.get(key, ""))
            if os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    pass
    _save([])
    return len(entries)