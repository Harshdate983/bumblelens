#!/usr/bin/env python3
"""Deploy BumbleLens to Hugging Face Spaces (Gradio SDK — no Dockerfile).

Usage (from face_emotion_detection/):
    .\\venv\\Scripts\\python.exe deploy_hf.py --dry-run   # build the bundle only
    .\\venv\\Scripts\\python.exe deploy_hf.py             # create/update the Space
    .\\venv\\Scripts\\python.exe deploy_hf.py --watch     # ...and wait until it is live

The script:
  1. Assembles a clean Space bundle in `.hf_space_build/` containing only the
     web app (server.py, emotion_service.py, web_store.py, config.py, hf_app.py,
     web_ui/) plus:
         requirements.txt  <- requirements-hf.txt (Linux / Python 3.11 pins)
         packages.txt      <- hf_packages.txt     (apt libs for OpenCV)
         README.md         <- Hugging Face Space metadata + description
     Local albums, certificates, logs and the venv are never copied.
  2. Creates the Gradio-SDK Space if it does not exist yet.
  3. Uploads the bundle with huggingface_hub and prints the live URL.

Authentication:
  Pass --token, set HF_TOKEN, or log in once with `hf auth login`.
  Create a WRITE token at https://huggingface.co/settings/tokens
"""

from __future__ import annotations

import argparse
import getpass
import os
import shutil
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
BUILD_DIR = BASE_DIR / ".hf_space_build"

# Only these files are copied into the Space — an explicit allow-list so local
# data (photos, history.json, certs, logs, venv) can never leak into the deploy.
BUNDLE_FILES = (
    "server.py",
    "emotion_service.py",
    "web_store.py",
    "config.py",
    "hf_app.py",
)
BUNDLE_DIRS = ("web_ui",)
BUNDLE_RENAMES = {
    "requirements-hf.txt": "requirements.txt",
    "hf_packages.txt": "packages.txt",
}
IGNORE_PATTERNS = ("__pycache__", "*.pyc", "*.pyo", ".DS_Store", "Thumbs.db")

# sdk_version is pinned because TensorFlow 2.13.1 requires
# typing-extensions<4.6.0, which is incompatible with newer Gradio/FastAPI.
# Gradio is only used as Hugging Face's managed Python runtime; the UI is our
# own HTML/CSS/JS served by FastAPI.
SPACE_README = """---
title: BumbleLens
emoji: 🐝
colorFrom: pink
colorTo: purple
sdk: gradio
sdk_version: 3.50.2
python_version: "3.11"
app_file: hf_app.py
pinned: false
short_description: Face & emotion detection with DeepFace
---

# BumbleLens 🐝💛

A face & emotion detection demo: snap a photo with your camera (or upload one),
read all 7 emotions with DeepFace, keep a mood album and explore mood analytics.

- **UI:** hand-written HTML/CSS/JS (`web_ui/`) served by FastAPI
- **Backend:** FastAPI + DeepFace 0.79 / TensorFlow 2.13
- **Runtime:** Hugging Face Spaces Gradio SDK, used only as a managed Python 3.11
  host — no Gradio UI and no Dockerfile

## Try it

1. Open the direct app URL (the `*.hf.space` link on this Space) — live camera
   works on your phone because Hugging Face serves trusted HTTPS.
2. Click **Try the demo as Honey** (owner) or sign up with any name and email.
3. Go to **Capture**, allow camera access and snap a photo.
4. The first scan downloads/loads the model (~30 s); later scans are fast.

## Good to know

- The album and demo accounts live on the Space's ephemeral disk, so they reset
  when the Space restarts or rebuilds. Real accounts + persistent storage are the
  next phase.
- Free CPU Spaces sleep after inactivity; the first visit wakes the app in about
  30–60 seconds.
- Source code, desktop app and local setup:
  https://github.com/Harshdate983/bumblelens
"""


def stage_bundle(build_dir: Path) -> list[tuple[str, int]]:
    """Assemble the Space bundle in *build_dir* and return (path, bytes) entries."""
    if build_dir.exists():
        shutil.rmtree(build_dir)
    build_dir.mkdir(parents=True)

    for name in BUNDLE_FILES:
        src = BASE_DIR / name
        if not src.is_file():
            raise SystemExit(f"Missing bundle file: {src}")
        shutil.copy2(src, build_dir / name)

    for name in BUNDLE_DIRS:
        src = BASE_DIR / name
        if not src.is_dir():
            raise SystemExit(f"Missing bundle folder: {src}")
        shutil.copytree(
            src,
            build_dir / name,
            ignore=shutil.ignore_patterns(*IGNORE_PATTERNS),
        )

    for src_name, dst_name in BUNDLE_RENAMES.items():
        src = BASE_DIR / src_name
        if not src.is_file():
            raise SystemExit(f"Missing bundle file: {src}")
        shutil.copy2(src, build_dir / dst_name)

    (build_dir / "README.md").write_text(SPACE_README, encoding="utf-8", newline="\n")

    files: list[tuple[str, int]] = []
    for path in sorted(build_dir.rglob("*")):
        if path.is_file():
            files.append((path.relative_to(build_dir).as_posix(), path.stat().st_size))

    forbidden = [
        rel for rel, _ in files
        if rel.startswith(("data/", "certs/", "logs/", "venv/", ".deepface/"))
        or rel.endswith((".pem", ".key", ".csv", ".json")) and rel != "metadata.json"
    ]
    if forbidden:
        raise SystemExit("Refusing to deploy private files: " + ", ".join(forbidden))

    return files


def human_size(num_bytes: int) -> str:
    size = float(num_bytes)
    for unit in ("B", "KB", "MB"):
        if size < 1024 or unit == "MB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} MB"


def print_bundle(build_dir: Path, files: list[tuple[str, int]]) -> None:
    total = sum(size for _, size in files)
    print(f"\nSpace bundle ready in {build_dir}")
    print(f"  {len(files)} files, {human_size(total)} total\n")
    for rel, size in files:
        print(f"  {rel:<62} {human_size(size):>9}")


def resolve_token(args: argparse.Namespace) -> str:
    token = (
        args.token
        or os.environ.get("HF_TOKEN")
        or os.environ.get("HUGGING_FACE_HUB_TOKEN")
    )
    if not token:
        try:
            from huggingface_hub import get_token
            token = get_token()
        except Exception:
            token = None
    if not token:
        if not sys.stdin.isatty():
            raise SystemExit(
                "No Hugging Face token found. Set the HF_TOKEN environment variable "
                "or pass --token (create a WRITE token at "
                "https://huggingface.co/settings/tokens)."
            )
        print("No saved Hugging Face login found.")
        print("Create a WRITE token at https://huggingface.co/settings/tokens")
        token = getpass.getpass("Paste your Hugging Face token (hidden): ").strip()
    if not token:
        raise SystemExit("No Hugging Face token provided.")
    return token


def wait_for_space(api, repo_id: str, token: str, timeout_min: int) -> str:
    """Poll the Space runtime until it is running (or fails / times out)."""
    deadline = time.time() + timeout_min * 60
    last = None
    while True:
        try:
            runtime = api.get_space_runtime(repo_id=repo_id, token=token)
            stage = str(getattr(runtime, "stage", None) or "UNKNOWN")
        except Exception as exc:  # network hiccup while building
            stage = f"UNKNOWN ({type(exc).__name__})"
        if stage != last:
            print(f"[Space] {stage}", flush=True)
            last = stage
        if stage == "RUNNING":
            return stage
        if "ERROR" in stage.upper() or stage.upper() in {"PAUSED", "DELETED", "STOPPED"}:
            return stage
        if time.time() > deadline:
            return stage
        time.sleep(10)


def deploy(args: argparse.Namespace, build_dir: Path) -> int:
    try:
        from huggingface_hub import HfApi
    except ImportError:
        raise SystemExit(
            "huggingface_hub is not installed. Run:\n"
            f"  {sys.executable} -m pip install -r requirements-deploy.txt"
        )

    token = resolve_token(args)
    api = HfApi(token=token)

    try:
        who = api.whoami(token=token)
    except Exception as exc:
        raise SystemExit(f"Could not authenticate with Hugging Face: {exc}")

    username = who.get("name") or who.get("user") or who.get("username")
    if not username:
        raise SystemExit(f"Could not read your username from Hugging Face: {who}")

    if args.repo:
        repo_id = args.repo if "/" in args.repo else f"{username}/{args.repo}"
    else:
        repo_id = f"{username}/{args.name}"

    print(f"\nAuthenticated as {username}")
    print(f"Preparing Space: {repo_id}")
    try:
        api.create_repo(
            repo_id=repo_id,
            repo_type="space",
            space_sdk="gradio",
            private=bool(args.private),
            exist_ok=True,
            token=token,
        )
    except Exception as exc:
        raise SystemExit(
            f"Could not create Space {repo_id}: {exc}\n"
            "If that name is taken, pick another with --name <your-space-name>."
        )

    print("Uploading files...")
    api.upload_folder(
        repo_id=repo_id,
        repo_type="space",
        folder_path=str(build_dir),
        commit_message="Deploy BumbleLens (Gradio SDK)",
        token=token,
    )

    space_url = f"https://huggingface.co/spaces/{repo_id}"
    live_url = None
    try:
        info = api.space_info(repo_id=repo_id, token=token)
        subdomain = getattr(info, "subdomain", None)
        host = getattr(info, "host", None)
        if host:
            live_url = host if str(host).startswith("http") else f"https://{host}"
        elif subdomain:
            live_url = f"https://{subdomain}.hf.space"
    except Exception:
        pass
    if not live_url:
        live_url = f"https://{repo_id.replace('/', '-').lower()}.hf.space"

    print(f"\nUploaded! Hugging Face is building the Space now.")
    print(f"  Space page : {space_url}")
    print(f"  Live app   : {live_url}")
    print(f"  Build logs : {space_url} (open the Space page to watch the build)")

    if args.watch:
        print(f"\nWaiting for the Space to start (up to {args.timeout} min)...")
        stage = wait_for_space(api, repo_id, token, args.timeout)
        if stage == "RUNNING":
            print(f"\nBumbleLens is live: {live_url}")
            print("First page load may take ~30-60 s while the model warms up.")
            return 0
        print(f"\nSpace did not reach RUNNING (last stage: {stage}).")
        print(f"Open {space_url} -> Logs to see the build output.")
        return 1

    print("\nTip: add --watch to wait for the build and start-up to finish.")
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Deploy BumbleLens to Hugging Face Spaces (Gradio SDK, no Docker)."
    )
    parser.add_argument("--dry-run", action="store_true",
                        help="only assemble the bundle in .hf_space_build/ and exit")
    parser.add_argument("--name", default="bumblelens",
                        help="Space name under your account (default: bumblelens)")
    parser.add_argument("--repo", default=None,
                        help="full repo id, e.g. yourname/bumblelens (overrides --name)")
    parser.add_argument("--private", action="store_true",
                        help="create the Space as private (default: public)")
    parser.add_argument("--token", default=None,
                        help="Hugging Face WRITE token (default: HF_TOKEN env or saved login)")
    parser.add_argument("--watch", action="store_true",
                        help="poll the Space until it is RUNNING (or fails)")
    parser.add_argument("--timeout", type=int, default=20,
                        help="minutes to wait with --watch (default: 20)")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    build_dir = BUILD_DIR
    files = stage_bundle(build_dir)
    print_bundle(build_dir, files)

    if args.dry_run:
        print("\nDry run: nothing was uploaded. Run without --dry-run to deploy.")
        print("To test the bundle locally:")
        print(f"  cd {build_dir}")
        print(f"  {sys.executable} hf_app.py        # http://localhost:7860")
        return 0

    return deploy(args, build_dir)


if __name__ == "__main__":
    sys.exit(main())
