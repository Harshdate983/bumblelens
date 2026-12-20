import csv
import os
from datetime import datetime
from config import LOG_FILE, LOGS_DIR

class EmotionLogger:
    def __init__(self):
        os.makedirs(LOGS_DIR, exist_ok=True)
        self._ensure_header()

    def _ensure_header(self):
        if not os.path.exists(LOG_FILE) or os.path.getsize(LOG_FILE) == 0:
            with open(LOG_FILE, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "timestamp",
                    "dominant_emotion",
                    "confidence",
                    "face_count",
                    "all_emotions",
                ])

    def log(self, dominant_emotion, confidence, face_count, all_emotions=None):
        """Append one row to the CSV log."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        all_emotions_str = str(all_emotions) if all_emotions else "{}"

        with open(LOG_FILE, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                timestamp,
                dominant_emotion,
                confidence,
                face_count,
                all_emotions_str,
            ])

    def get_recent(self, limit=10):
        """Return the last `limit` rows from the log."""
        if not os.path.exists(LOG_FILE):
            return []
        with open(LOG_FILE, mode="r", encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)
        if len(rows) <= 1:
            return []
        return rows[-limit:]