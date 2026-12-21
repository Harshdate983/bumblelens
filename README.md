# BumbleLens 🐝💛

A face & emotion detection system with a playful BumbleLens interface. It reads faces
with **DeepFace** (7 emotions: happy, sad, angry, fear, surprise, disgust, neutral),
saves every scan to a private Supabase album tied to your account, and turns them into mood charts.

Two apps share one detection pipeline:

| App | Stack | Entry point |
| --- | --- | --- |
| Web app (portfolio UI) | FastAPI + vanilla HTML/CSS/JS | `face_emotion_detection/server.py` |
| Desktop app | OpenCV + Tkinter | `face_emotion_detection/app.py` |

## Features

- **Capture** — live camera on desktop/HTTPS, or your phone's native camera as a fallback
  on plain HTTP; upload from gallery; annotated result with all 7 emotion bars.
- **Mood album** — every scan saved privately to your Supabase account (original + annotated photo), mood filters, sorting, detail view, delete, CSV export.
- **Analytics** — 7/30/all-time totals, confidence, streaks, SVG donut, daily mood flow,
  happiest/snarkiest weekday insights.
- **Profile & admin** — Supabase Auth accounts, editable profile, wipe-all-data, owner-only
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

## Deploy to Hugging Face Spaces (free, no Docker)

The web app also runs on **Hugging Face Spaces** using its **Gradio SDK** as a managed
Python 3.11 host — no Dockerfile and no Docker on your machine. The Space serves the
same FastAPI app at `https://<your-space>.hf.space` with trusted HTTPS, so live camera
works on phones.

1. Create a free Hugging Face account and a **WRITE** token
   (<https://huggingface.co/settings/tokens>).
2. From `face_emotion_detection/`, install the deploy helper and push the Space:

   ```powershell
   cd face_emotion_detection
   .\venv\Scripts\pip install -r requirements-deploy.txt
   .\venv\Scripts\python.exe deploy_hf.py --watch
   ```

The script prompts for your token if you are not logged in, builds a clean bundle in
`.hf_space_build/` (app code + `web_ui/` + cloud requirements + Space metadata — never
`data/`, `certs/`, `logs/` or `venv/`), creates the Space on first run and uploads it.
Use `--dry-run` to inspect the bundle without uploading, `--name <space>` to choose a
different Space name, or `HF_TOKEN` / `--token` for non-interactive auth.

Hosted demo notes:

- Persistent accounts + storage via Supabase: albums, roles and analytics survive Space
  restarts because data lives in Supabase Postgres + private Storage, not on the Space disk.
- Free CPU Spaces sleep after inactivity; the first visit wakes the app in ~30–60 s, and
  the first scan warms up the DeepFace model (~30 s).
- `requirements-hf.txt` pins the Space's own stack (Gradio 3.50.2 runtime, FastAPI
  0.103.2, pydantic 1.10) because TensorFlow 2.13.1 requires `typing-extensions<4.6`.

## Project structure

```
emotion app/
├── .gitignore
├── README.md
├── srs/                                  requirements & design document (+ PDF)
└── face_emotion_detection/
    ├── server.py                         FastAPI backend + static web host
    ├── hf_app.py                         Hugging Face Spaces entry (FastAPI on port 7860)
    ├── deploy_hf.py                      builds + uploads the Space bundle (no Docker)
    ├── make_cert.py                      self-signed HTTPS cert helper (phone camera)
    ├── emotion_service.py                DeepFace wrapper: warmup, analyze, annotate
    ├── web_store.py                      local JSON album storage
    ├── app.py / detector.py / config.py  desktop OpenCV app
    ├── requirements.txt                  local web + desktop dependencies (Windows)
    ├── requirements-hf.txt               cloud-only Linux pins for the Hugging Face Space
    ├── requirements-deploy.txt           huggingface_hub for deploy_hf.py
    ├── hf_packages.txt                   apt libs for OpenCV on the Space
    └── web_ui/                           HTML/CSS/JS frontend (see web_ui/README.md)
        ├── pages/                        landing, auth, capture, album, analytics, profile, admin
        ├── assets/                       design system + page scripts
        └── images/                       Bumble mascots only
```

## Privacy

`data/` (your photos + `history.json`), `logs/`, `certs/` (private key), the virtual
environment and the deploy staging folder `.hf_space_build/` are **git-ignored** — scans
never leave your machine and are never committed. `deploy_hf.py` copies only an explicit
allow-list of app files, so local photos can never end up in a Space upload. The web UI
uses only mascot images; there are no stock or personal photos in the repo.

## Notes

- Analysis runs locally via DeepFace/TensorFlow; no cloud APIs and no API keys.
- Auth in the web UI uses Supabase Auth (signup, login, sessions, password reset) backed by
  your Supabase project; no local demo accounts.
- The desktop app (`app.py`) is untouched and still works independently of the web app.
