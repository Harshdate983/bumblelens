import os
if hasattr(os, 'add_dll_directory'):
    os.add_dll_directory(r"C:\Windows\System32")

import cv2
import sys
from config import (
    CAMERA_INDEX,
    FRAME_WIDTH,
    FRAME_HEIGHT,
    COLOR_WHITE,
    COLOR_BLACK,
    COLOR_GREEN,
    COLOR_RED,
    FONT,
    FONT_SCALE,
    FONT_THICKNESS,
)
from detector import EmotionDetector
from voice import VoiceFeedback
from logger import EmotionLogger

def put_hud(frame, face_count, status):
    lines = [
        f"Faces detected: {face_count}",
        f"Status: {status}",
        "Controls: [S] Speak emotion  [Q] Quit",
    ]
    y = 30
    for line in lines:
        cv2.putText(frame, line, (10, y), FONT, 0.6, COLOR_WHITE, 2)
        y += 30

def main():
    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print("[Error] Cannot open webcam.")
        sys.exit(1)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

    detector = EmotionDetector()
    voice = VoiceFeedback()
    logger = EmotionLogger()

    last_spoken_emotion = None
    status = "Initializing DeepFace..."
    print("[App] Press 'S' to speak emotion, 'Q' to quit.")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("[Error] Failed to grab frame.")
                break

            faces = detector.detect_faces(frame)

            emotions = []
            for (x, y, w, h) in faces:
                face_roi = frame[y:y+h, x:x+w]
                result = detector.analyze_emotion(face_roi)
                emotions.append(result)

            frame = detector.draw_results(frame, faces, emotions)

            status = "Ready" if detector.deepface_ready else "Loading model..."
            put_hud(frame, len(faces), status)

            cv2.imshow("Face & Emotion Detection", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q") or key == ord("Q"):
                break
            elif key == ord("s") or key == ord("S"):
                if emotions and emotions[0]:
                    emo = emotions[0]["dominant_emotion"]
                    conf = emotions[0]["confidence"]
                    text = f"You look {emo} with {conf} percent confidence."
                    voice.speak(text)
                    last_spoken_emotion = emo

                    logger.log(
                        dominant_emotion=emo,
                        confidence=conf,
                        face_count=len(faces),
                        all_emotions=emotions[0].get("all_emotions"),
                    )
                    print(f"[Logged] {emo} ({conf}%)")

    finally:
        cap.release()
        cv2.destroyAllWindows()
        voice.stop()
        print("[App] Closed.")

if __name__ == "__main__":
    main()