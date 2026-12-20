import os
import sys

# --- Add System32 to PATH before TensorFlow/DeepFace import ---
if r"C:\Windows\System32" not in os.environ.get("PATH", ""):
    os.environ["PATH"] = r"C:\Windows\System32" + os.pathsep + os.environ.get("PATH", "")

import cv2
import time

try:
    from deepface import DeepFace
    DEEPFACE_AVAILABLE = True
except Exception as _e:
    DEEPFACE_AVAILABLE = False
    print(f"[Detector] DeepFace not available: {_e}")

from config import (
    HAAR_CASCADE_PATH,
    FACE_SCALE_FACTOR,
    FACE_MIN_NEIGHBORS,
    FACE_MIN_SIZE,
    DEEPFACE_DETECTOR_BACKEND,
    ANALYZE_COOLDOWN,
    COLOR_GREEN,
    COLOR_WHITE,
    COLOR_BLACK,
    FONT,
    FONT_SCALE,
    FONT_THICKNESS,
)

class EmotionDetector:
    def __init__(self):
        self.face_cascade = cv2.CascadeClassifier(HAAR_CASCADE_PATH)
        self.last_analyze_time = 0
        self.deepface_ready = DEEPFACE_AVAILABLE
        if DEEPFACE_AVAILABLE:
            self._warmup_deepface()

    def _warmup_deepface(self):
        try:
            import numpy as np
            dummy = np.zeros((100, 100, 3), dtype=np.uint8)
            DeepFace.analyze(
                img_path=dummy,
                actions=["emotion"],
                enforce_detection=False,
                detector_backend=DEEPFACE_DETECTOR_BACKEND,
            )
            print("[Detector] DeepFace model ready.")
        except Exception as e:
            print(f"[Detector] DeepFace warm-up failed: {e}")
            self.deepface_ready = False

    def detect_faces(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=FACE_SCALE_FACTOR,
            minNeighbors=FACE_MIN_NEIGHBORS,
            minSize=FACE_MIN_SIZE,
        )
        return faces

    def analyze_emotion(self, face_roi):
        if not self.deepface_ready:
            return None

        now = time.time()
        if now - self.last_analyze_time < ANALYZE_COOLDOWN:
            return None

        self.last_analyze_time = now

        try:
            result = DeepFace.analyze(
                img_path=face_roi,
                actions=["emotion"],
                enforce_detection=False,
                detector_backend=DEEPFACE_DETECTOR_BACKEND,
                silent=True,
            )

            if isinstance(result, list):
                result = result[0]

            dominant_emotion = result.get("dominant_emotion", "unknown")
            emotion_scores = result.get("emotion", {})
            confidence = emotion_scores.get(dominant_emotion, 0.0)

            return {
                "dominant_emotion": dominant_emotion,
                "confidence": round(confidence, 2),
                "all_emotions": {k: round(v, 2) for k, v in emotion_scores.items()},
            }
        except Exception as e:
            print(f"[Detector] Analysis error: {e}")
            return None

    def draw_results(self, frame, faces, emotions):
        for i, (x, y, w, h) in enumerate(faces):
            cv2.rectangle(frame, (x, y), (x + w, y + h), COLOR_GREEN, 2)

            label = "Analyzing..."
            if i < len(emotions) and emotions[i]:
                emo = emotions[i]["dominant_emotion"].upper()
                conf = emotions[i]["confidence"]
                label = f"{emo} ({conf}%)"

            (text_w, text_h), _ = cv2.getTextSize(label, FONT, FONT_SCALE, FONT_THICKNESS)
            cv2.rectangle(
                frame,
                (x, y - text_h - 10),
                (x + text_w, y),
                COLOR_GREEN,
                -1,
            )
            cv2.putText(
                frame,
                label,
                (x, y - 5),
                FONT,
                FONT_SCALE,
                COLOR_BLACK,
                FONT_THICKNESS,
            )

        return frame