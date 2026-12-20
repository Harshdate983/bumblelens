# Face & Emotion Detection System

Detects faces and reads emotions with OpenCV + DeepFace.
Two apps:
- **Desktop** (`app.py`) — webcam loop with voice + CSV logging
- **Web** (`streamlit_app.py`) — snapshot capture, history, analytics

## Requirements
- Python 3.11 (required for tensorflow 2.13.1 compatibility)
- Webcam / browser camera permission

## Install
```powershell
py -3.11 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt