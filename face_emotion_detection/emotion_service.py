import os
import time

# --- Keep TensorFlow DLL lookup working on Windows ---
if r"C:\Windows\System32" not in os.environ.get("PATH", ""):
    os.environ["PATH"] = r"C:\Windows\System32" + os.pathsep + os.environ.get("PATH", "")

import cv2
import numpy as np
from deepface import DeepFace

from config import (
    HAAR_CASCADE_PATH,
    FACE_SCALE_FACTOR,
    FACE_MIN_NEIGHBORS,
    FACE_MIN_SIZE,
    DEEPFACE_DETECTOR_BACKEND,
    COLOR_GREEN,
    COLOR_BLACK,
    FONT,
    FONT_SCALE,
    FONT_THICKNESS,
)

_MAX_WIDTH = 800
_JPEG_QUALITY = 75
_face_cascade = None


def _cascade():
    global _face_cascade
    if _face_cascade is None:
        _face_cascade = cv2.CascadeClassifier(HAAR_CASCADE_PATH)
    return _face_cascade


def compress_image(image_bytes, max_width=_MAX_WIDTH, quality=_JPEG_QUALITY):
    """Resize to max 800px wide and re-encode JPEG q75 (NFR-12). Returns bytes."""
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if frame is None:
        return image_bytes

    h, w = frame.shape[:2]
    if w > max_width:
        scale = max_width / w
        frame = cv2.resize(frame, (max_width, int(h * scale)), interpolation=cv2.INTER_AREA)

    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return buf.tobytes() if ok else image_bytes


def warmup():
    """Load DeepFace model weights once so the first real analysis is fast."""
    dummy = np.zeros((100, 100, 3), dtype=np.uint8)
    DeepFace.analyze(
        img_path=dummy,
        actions=["emotion"],
        enforce_detection=False,
        detector_backend=DEEPFACE_DETECTOR_BACKEND,
        silent=True,
    )
    return True


def analyze_image(image_bytes):
    """Analyze all faces in the image. Returns SRS /analyze-compatible dict."""
    start = time.time()
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)

    if frame is None:
        return {
            "success": False,
            "error": "Could not read the image. Please try again.",
            "faces": [],
            "face_count": 0,
            "processing_time_ms": int((time.time() - start) * 1000),
        }

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = _cascade().detectMultiScale(
        gray,
        scaleFactor=FACE_SCALE_FACTOR,
        minNeighbors=FACE_MIN_NEIGHBORS,
        minSize=FACE_MIN_SIZE,
    )

    if len(faces) == 0:
        return {
            "success": False,
            "error": "No face detected in image. Make sure your face is well-lit and centered.",
            "faces": [],
            "face_count": 0,
            "processing_time_ms": int((time.time() - start) * 1000),
        }

    results = []
    for i, (x, y, w, h) in enumerate(faces):
        roi = frame[y:y + h, x:x + w]
        try:
            raw = DeepFace.analyze(
                img_path=roi,
                actions=["emotion"],
                enforce_detection=False,
                detector_backend=DEEPFACE_DETECTOR_BACKEND,
                silent=True,
            )
            if isinstance(raw, list):
                raw = raw[0]

            scores = raw.get("emotion", {}) or {}
            dominant = raw.get("dominant_emotion", "neutral")
            confidence = round(float(scores.get(dominant, 0.0)), 2)

            results.append({
                "face_id": i,
                "bounding_box": {"x": int(x), "y": int(y), "w": int(w), "h": int(h)},
                "dominant_emotion": dominant,
                "confidence": confidence,
                "all_emotions": {k: round(float(v), 2) for k, v in scores.items()},
            })
        except Exception as exc:
            results.append({
                "face_id": i,
                "bounding_box": {"x": int(x), "y": int(y), "w": int(w), "h": int(h)},
                "dominant_emotion": "unknown",
                "confidence": 0.0,
                "all_emotions": {},
                "error": str(exc),
            })

    return {
        "success": True,
        "faces": results,
        "face_count": len(results),
        "processing_time_ms": int((time.time() - start) * 1000),
    }


def annotate_image(image_bytes, analysis):
    """Draw green boxes + 'Happy (87%)' labels. Returns annotated JPEG bytes."""
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if frame is None:
        return image_bytes

    for face in analysis.get("faces", []):
        box = face["bounding_box"]
        x, y, w, h = box["x"], box["y"], box["w"], box["h"]
        cv2.rectangle(frame, (x, y), (x + w, y + h), COLOR_GREEN, 2)

        label = f"{face['dominant_emotion'].capitalize()} ({face['confidence']}%)"
        (tw, th), _ = cv2.getTextSize(label, FONT, FONT_SCALE, FONT_THICKNESS)
        top = max(y - th - 10, 0)
        cv2.rectangle(frame, (x, top), (x + tw + 4, top + th + 10), COLOR_GREEN, -1)
        cv2.putText(frame, label, (x + 2, top + th + 4), FONT, FONT_SCALE, COLOR_BLACK, FONT_THICKNESS)

    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return buf.tobytes() if ok else image_bytes