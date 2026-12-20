# Face & Emotion Detection System

Detects faces and reads emotions with OpenCV + DeepFace. Two apps share one detection
pipeline:

- **Web** (`server.py`) — FastAPI backend + the BumbleLens HTML/CSS/JS UI: live or phone
  camera, mood album, analytics, profile and owner-only admin. See `web_ui/README.md`.
- **Desktop** (`app.py`) — webcam loop with voice announcements and CSV logging.

## Requirements

- Python 3.11 (required for TensorFlow 2.13.1 compatibility)
- Webcam, or a browser with camera permission

## Install

```powershell
py -3.11 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```powershell
# Web app → http://localhost:8000
.\venv\Scripts\python.exe server.py

# Web app with HTTPS (live camera preview on your phone over Wi-Fi)
.\venv\Scripts\python.exe server.py --https

# Desktop app
.\venv\Scripts\python.exe app.py
```

The first scan downloads/loads the DeepFace model and can take ~30 seconds; later scans
are fast.

## Data

Scans are stored locally in `data/history.json` and `data/images/` (original + annotated
photos). Logs go to `logs/`. Both are git-ignored — nothing personal leaves your machine.
