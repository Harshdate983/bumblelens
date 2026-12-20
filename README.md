# BumbleLens 🐝💛

A face & emotion detection system with a playful BumbleLens interface. It reads faces
with **DeepFace** (7 emotions: happy, sad, angry, fear, surprise, disgust, neutral),
saves every scan to a private local album, and turns them into mood charts.

Two apps share one detection pipeline:

| App | Stack | Entry point |
| --- | --- | --- |
| Web app (portfolio UI) | FastAPI + vanilla HTML/CSS/JS | `face_emotion_detection/server.py` |
| Desktop app | OpenCV + Tkinter | `face_emotion_detection/app.py` |

## Features

- **Capture** — live camera on desktop/HTTPS, or your phone's native camera as a fallback
  on plain HTTP; upload from gallery; annotated result with all 7 emotion bars.
- **Mood album** — every scan saved locally (original + annotated photo), mood filters,
  sorting, detail view, delete, CSV export.
- **Analytics** — 7/30/all-time totals, confidence, streaks, SVG donut, daily mood flow,
  happiest/snarkiest weekday insights.
- **Profile & admin** — local demo accounts, editable profile, wipe-all-data, owner-only
  admin overview with model health and global emotion mix.
- **Phone camera** — `make_cert.py` generates a self-signed HTTPS cert (SANs include your
  LAN IP) so `getUserMedia` works on your phone over Wi-Fi.

## Quick start (web app)

```powershell
cd face_emotion_detection
python -m venv venv
.\venv\Scripts\pip install -r requirements.txt

# PC (live camera on localhost)
.\venv\Scripts\python.exe server.py

# Phone with live camera over Wi-Fi (accept the self-signed cert once)
.\venv\Scripts\python.exe server.py --https
```

Open `http://localhost:8000`. The terminal prints the LAN URL for your phone.
The first scan downloads/loads the DeepFace model and can take ~30 s; later scans are fast.

On a plain `http://<lan-ip>:8000` phone link the browser blocks live preview, so the UI
automatically offers **Take Photo** (native camera app) and **Choose Photo** instead.

## Project structure

```
emotion app/
├── .gitignore
├── README.md
├── srs/                                  requirements & design document (+ PDF)
└── face_emotion_detection/
    ├── server.py                         FastAPI backend + static web host
    ├── make_cert.py                      self-signed HTTPS cert helper (phone camera)
    ├── emotion_service.py                DeepFace wrapper: warmup, analyze, annotate
    ├── web_store.py                      local JSON album storage
    ├── app.py / detector.py / config.py  desktop OpenCV app
    ├── streamlit_app.py                  legacy Streamlit UI
    ├── requirements.txt
    └── web_ui/                           HTML/CSS/JS frontend (see web_ui/README.md)
        ├── pages/                        landing, auth, capture, album, analytics, profile, admin
        ├── assets/                       design system + page scripts
        └── images/                       Bumble mascots only
```

## Privacy

`data/` (your photos + `history.json`), `logs/`, `certs/` (private key) and the virtual
environment are **git-ignored** — scans never leave your machine and are never committed.
The web UI uses only mascot images; there are no stock or personal photos in the repo.

## Notes

- Analysis runs locally via DeepFace/TensorFlow; no cloud APIs and no API keys.
- Auth in the web UI is a local demo (`localStorage`) until a hosted backend is connected.
- The desktop app (`app.py`) is untouched and still works independently of the web app.
