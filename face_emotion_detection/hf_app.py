"""Hugging Face Spaces entry point for BumbleLens (Gradio SDK — no Dockerfile).

Hugging Face's Gradio SDK runs this file and forwards port 7860. BumbleLens does
not use Gradio's UI: the FastAPI app in server.py serves both the pages in
web_ui/ and the JSON API. The demo is prepared by deploy_hf.py.

Run locally:
    python hf_app.py            # http://localhost:7860
"""

import os

import uvicorn

from server import app

if __name__ == "__main__":
    port = int(os.environ.get("PORT") or os.environ.get("GRADIO_SERVER_PORT") or "7860")
    print(f"[BumbleLens] HF entry point: serving FastAPI on http://0.0.0.0:{port}")
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")
