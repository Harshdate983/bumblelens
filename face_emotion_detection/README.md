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

## Deploy to Hugging Face Spaces (free, no Docker)

The web app runs on Hugging Face Spaces with the **Gradio SDK** as a managed Python 3.11
host — no Dockerfile and no Docker locally. The Space gets a trusted HTTPS URL
(`https://<your-space>.hf.space`), so live camera works on phones without certificate
warnings.

```powershell
# 1. Create a free Hugging Face account + WRITE token: https://huggingface.co/settings/tokens
# 2. From this folder (face_emotion_detection/):
venv\Scripts\pip install -r requirements-deploy.txt
venv\Scripts\python.exe deploy_hf.py --watch
```

`deploy_hf.py` asks for the token the first time (or reads `HF_TOKEN` / a saved
`hf auth login`), builds `.hf_space_build/` from an explicit allow-list of app files,
creates the Space and uploads the bundle. It prints the Space page and the live app URL.
Useful flags: `--dry-run` (build the bundle only), `--name <space>` (default
`bumblelens`), `--private`, `--watch` (wait for the build to reach RUNNING).

How the Space is wired:

| File | Role in the Space |
| --- | --- |
| `hf_app.py` | Entry point Hugging Face runs — starts the FastAPI app on port `7860` (no Gradio UI) |
| `requirements-hf.txt` | Cloud-only Linux pins, uploaded as the Space's `requirements.txt` |
| `hf_packages.txt` | apt packages for OpenCV (`libgl1`, `libglib2.0-0`), uploaded as `packages.txt` |
| `deploy_hf.py` | Builds the bundle and creates/uploads the Space via `huggingface_hub` |

Notes:

- `requirements-hf.txt` pins FastAPI 0.103.2, pydantic 1.10 and Gradio 3.50.2 because
  TensorFlow 2.13.1 requires `typing-extensions<4.6` — this keeps the whole Space
  resolvable in one `pip install` while running the same DeepFace/TF stack as locally.
- The Space filesystem is **ephemeral**: the album and demo accounts reset on restart or
  rebuild. Real accounts + persistent storage (Supabase) are the next phase.
- Free CPU Spaces sleep after inactivity; the first visit wakes them (~30–60 s).
- `data/`, `certs/`, `logs/` and `venv/` are never copied into `.hf_space_build/`.

## Data

Scans are stored locally in `data/history.json` and `data/images/` (original + annotated
photos). Logs go to `logs/`. Both are git-ignored — nothing personal leaves your machine.
On the hosted Space the same folder holds the demo album until the container restarts.
