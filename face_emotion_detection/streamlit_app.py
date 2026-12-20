import base64
import hashlib
import math
import os
from collections import Counter
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

import emotion_service as _es
import web_store as _ws

st.set_page_config(
    page_title="BumbleLens — Face & Emotion Detection",
    page_icon="🐝",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Theme constants ────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(BASE_DIR, "assets")

EMOTION_COLORS = {
    "happy": "#FFD93D",
    "sad": "#6CA8FF",
    "angry": "#FF6B6B",
    "fear": "#B388FF",
    "surprise": "#FFA94D",
    "disgust": "#A8E063",
    "neutral": "#B8C0CC",
}
EMOTION_EMOJI = {
    "happy": "😊",
    "sad": "😢",
    "angry": "😠",
    "fear": "😨",
    "surprise": "😲",
    "disgust": "🤢",
    "neutral": "😐",
    "unknown": "❔",
}
EMOTION_LABELS = {
    "happy": "Certified cutie",
    "sad": "Big feelings",
    "angry": "Danger! Bring snacks",
    "fear": "Spooked",
    "surprise": "Whoa, plot twist!",
    "disgust": "Yikes",
    "neutral": "Chill vibes",
    "unknown": "Mystery mood",
}
VERDICTS = {
    "happy": "Certified cutie! Keep smiling 💛",
    "sad": "Sending virtual hugs 🫂",
    "angry": "Send chocolate immediately 🍫",
    "fear": "You're safe, Bumble's here 🐝",
    "surprise": "Whoa, plot twist of the day 😲",
    "disgust": "Yikes, that's a strong reaction 🤢",
    "neutral": "Cool, calm and collected 😐",
    "unknown": "Bumble is still figuring it out 🤔",
}
FILTER_OPTIONS = {
    "All moods": None,
    "😊 Happy": "happy",
    "😢 Sad": "sad",
    "😠 Angry": "angry",
    "😨 Fear": "fear",
    "😲 Surprise": "surprise",
    "🤢 Disgust": "disgust",
    "😐 Neutral": "neutral",
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&family=Nunito:wght@600;700;800&display=swap');

.stApp {
    background:
        radial-gradient(circle at 88% 6%, rgba(125,227,255,.15), transparent 42%),
        radial-gradient(circle at 6% 94%, rgba(255,143,199,.20), transparent 46%),
        linear-gradient(135deg, #2A1B4D 0%, #35215E 48%, #5B2A6E 100%);
    background-attachment: fixed;
    color: #FFFFFF;
}
[data-testid="stHeader"] { display: none; }
[data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none; }
#MainMenu, footer { visibility: hidden; }
.block-container { max-width: 1240px; padding-top: 1.4rem; padding-bottom: 2.5rem; }

h1, h2, h3, h4, h5, h6 { font-family: 'Fredoka', sans-serif !important; color: #FFFFFF; }
.stApp p, .stApp li, .stButton button, .stDownloadButton button,
.stApp label, [data-testid="stFileUploaderDropzone"] { font-family: 'Nunito', sans-serif; }

::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-thumb { background: #5B2A6E; border-radius: 8px; }
::-webkit-scrollbar-track { background: #2A1B4D; }

/* ── Buttons ── */
.stButton > button, .stDownloadButton > button {
    min-height: 46px;
    border-radius: 999px;
    font-weight: 800;
    font-size: 14px;
    background: rgba(62,40,107,.75);
    color: #FFFFFF !important;
    border: 1px solid rgba(255,255,255,.22);
    transition: all .18s cubic-bezier(.34,1.56,.64,1);
}
.stButton > button:hover, .stDownloadButton > button:hover {
    background: rgba(78,52,130,.9);
    color: #FFFFFF !important;
    border-color: rgba(255,255,255,.4);
    transform: translateY(-1px);
}
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
    background: linear-gradient(90deg, #FF8FC7, #B79CFF);
    color: #2A1B4D !important;
    border: none;
    box-shadow: 0 8px 24px rgba(255,143,199,.4), inset 0 2px 4px rgba(255,255,255,.5);
}
.stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover {
    color: #2A1B4D !important;
    filter: brightness(1.06);
    box-shadow: 0 12px 30px rgba(255,143,199,.55);
}
.stButton > button:focus, .stDownloadButton > button:focus { box-shadow: none !important; }
.stButton > button p, .stDownloadButton > button p {
    white-space: nowrap !important;
    overflow: visible !important;
    text-overflow: clip !important;
}

/* ── Pills (filter chips + range selector) ── */
[data-testid="stButtonGroup"] { gap: 8px; flex-wrap: wrap; }
[data-testid="stButtonGroup"] button {
    min-height: 40px; border-radius: 999px; padding: 6px 16px;
    font-family: 'Nunito', sans-serif; font-weight: 800; font-size: 13px;
    background: rgba(62,40,107,.8); color: #FFFFFF;
    border: 1px solid rgba(255,255,255,.2);
    transition: all .18s ease;
}
[data-testid="stButtonGroup"] button:hover {
    background: rgba(78,52,130,.95); border-color: rgba(255,255,255,.4);
}
[data-testid="stButtonGroup"] button[kind="pillsActive"],
[data-testid="stButtonGroup"] button[aria-checked="true"],
[data-testid="stButtonGroup"] button[aria-pressed="true"] {
    background: linear-gradient(90deg, #FF8FC7, #B79CFF);
    color: #2A1B4D;
    border-color: transparent;
    box-shadow: 0 4px 16px rgba(255,143,199,.4);
}

/* ── Camera ── */
[data-testid="stCameraInput"] {
    background: rgba(62,40,107,.6);
    border: 2px solid rgba(255,143,199,.5);
    border-radius: 28px;
    padding: 14px;
    backdrop-filter: blur(18px);
    box-shadow: 0 24px 60px rgba(16,6,42,.45), 0 0 36px rgba(255,143,199,.16);
}
[data-testid="stCameraInput"] img, [data-testid="stCameraInput"] video { border-radius: 20px; }
[data-testid="stCameraInput"] button {
    background: linear-gradient(90deg, #FF8FC7, #B79CFF) !important;
    color: #2A1B4D !important;
    border: none !important;
    border-radius: 999px !important;
    font-weight: 800 !important;
    min-height: 46px;
    box-shadow: 0 8px 24px rgba(255,143,199,.4) !important;
}

/* ── Uploader ── */
[data-testid="stFileUploaderDropzone"] {
    background: rgba(62,40,107,.45);
    border: 1.5px dashed rgba(255,255,255,.28);
    border-radius: 24px;
    padding: 16px;
}
[data-testid="stFileUploaderDropzone"]:hover {
    border-color: #FF8FC7;
    background: rgba(62,40,107,.65);
}
[data-testid="stFileUploaderDropzone"] button {
    background: rgba(62,40,107,.9) !important;
    color: #FFFFFF !important;
    border: 1px solid rgba(255,255,255,.25) !important;
    border-radius: 999px !important;
    font-weight: 800 !important;
    white-space: nowrap !important;
    padding: 8px 16px !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] div span { color: #D9CCFF !important; }
[data-testid="stFileUploaderDropzoneInstructions"] small { color: #B79CFF !important; }
[data-testid="stFileUploaderFileName"] { color: #FFFFFF !important; }
[data-testid="stFileUploaderFile"] { color: #FFFFFF !important; }

/* ── Selectbox / dropdowns ── */
[data-baseweb="select"] > div {
    background: rgba(62,40,107,.8) !important;
    border-radius: 999px !important;
    border: 1px solid rgba(255,255,255,.22) !important;
    min-height: 46px;
    color: #FFFFFF !important;
    font-weight: 800;
}
[data-baseweb="select"] span { color: #FFFFFF !important; font-family: 'Nunito', sans-serif; font-weight: 800; }
[data-baseweb="popover"] [role="listbox"] { background: #35215E !important; border-radius: 18px !important; }
[data-baseweb="popover"] [role="option"] { color: #FFFFFF !important; font-family: 'Nunito', sans-serif; font-weight: 700; }
[data-baseweb="popover"] [role="option"]:hover { background: #4E3482 !important; }

/* ── Alerts / misc widgets ── */
[data-testid="stAlert"] {
    background: rgba(62,40,107,.72);
    border: 1px solid rgba(255,255,255,.22);
    border-radius: 20px;
}
[data-testid="stAlert"] p, [data-testid="stAlert"] div { color: #FFFFFF !important; }
[data-testid="stAlert"] svg { fill: #FFD166; }
[data-testid="stToast"] {
    background: #3E286B; color: #FFFFFF;
    border: 1px solid rgba(255,255,255,.22);
    border-radius: 16px;
}
[data-testid="stSpinner"] p, [data-testid="stSpinner"] span { color: #D9CCFF !important; }
[data-testid="stCaptionContainer"], .stApp small { color: #B79CFF !important; }
[data-testid="stDataFrame"] {
    border-radius: 20px; overflow: hidden;
    border: 1px solid rgba(255,255,255,.15);
}
[data-testid="stWidgetLabel"] p { color: #D9CCFF; font-weight: 800; }
hr { border-color: rgba(255,255,255,.15) !important; }

/* ── Brand / nav ── */
.bl-logo { display: flex; align-items: center; gap: 10px; padding-top: 4px; }
.bl-logo img {
    width: 42px; height: 42px; border-radius: 50%;
    border: 2px solid rgba(255,255,255,.35); object-fit: cover;
}
.bl-logo span {
    font-family: 'Fredoka', sans-serif; font-size: 22px; font-weight: 700;
    background: linear-gradient(90deg, #FF8FC7, #FFD166);
    -webkit-background-clip: text; background-clip: text; color: transparent;
}
.bl-avatar {
    display: flex; align-items: center; gap: 8px; justify-content: flex-end;
    background: rgba(67,43,115,.8); border: 1px solid rgba(255,255,255,.20);
    border-radius: 999px; padding: 4px 14px 4px 4px;
}
.bl-avatar img {
    width: 34px; height: 34px; border-radius: 50%;
    object-fit: cover; border: 2px solid #FF8FC7;
}
.bl-avatar span { font-size: 13px; font-weight: 800; color: #FFFFFF; white-space: nowrap; }

/* ── Page headers ── */
.bl-page-head { display: flex; align-items: center; gap: 16px; margin: 0; }
.bl-page-head img {
    width: 60px; height: 60px; border-radius: 50%; object-fit: cover;
    border: 2px solid #FFD166; box-shadow: 0 0 26px rgba(255,209,102,.35);
}
.bl-h1 { font-family: 'Fredoka', sans-serif; font-size: 34px; line-height: 1.15; font-weight: 600; margin: 0; color: #FFFFFF; }
.bl-sub { margin: 2px 0 0; color: #D9CCFF; font-size: 16px; font-weight: 600; }

/* ── Home: hero ── */
.bl-badge {
    display: inline-flex; align-items: center; gap: 6px;
    padding: 6px 16px; border-radius: 999px;
    background: rgba(62,40,107,.8); border: 1px solid rgba(255,255,255,.25);
    color: #FFD166; font-size: 13px; font-weight: 800;
    box-shadow: 0 0 20px rgba(255,209,102,.2);
}
.bl-hero-title {
    font-family: 'Fredoka', sans-serif; font-size: 47px; line-height: 1.1;
    font-weight: 700; color: #FFFFFF; margin: 18px 0 14px;
}
.bl-grad {
    background: linear-gradient(90deg, #FF8FC7, #FFD166, #B79CFF);
    -webkit-background-clip: text; background-clip: text; color: transparent;
}
.bl-hero-text { color: #D9CCFF; font-size: 18px; font-weight: 600; line-height: 1.65; margin: 0 0 6px; max-width: 520px; }

.bl-visual {
    position: relative; background: rgba(62,40,107,.7);
    border: 1px solid rgba(255,255,255,.22); border-radius: 28px;
    padding: 26px; backdrop-filter: blur(18px);
    box-shadow: 0 24px 60px rgba(16,6,42,.55), 0 0 40px rgba(255,143,199,.2);
}
.bl-stick {
    position: absolute; width: 46px; height: 46px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 22px; box-shadow: 0 8px 20px rgba(0,0,0,.3);
    animation: bl-float 4s ease-in-out infinite; z-index: 2;
}
@keyframes bl-float { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-9px); } }
.bl-scanbox {
    position: relative; border-radius: 20px; background: rgba(42,27,77,.7);
    border: 1px solid rgba(125,227,255,.3); padding: 28px 20px 22px;
    display: flex; align-items: center; justify-content: center;
}
.bl-holo {
    width: 190px; height: 190px; border-radius: 20px;
    border: 2px solid #22C55E; box-shadow: 0 0 26px rgba(34,197,94,.45);
    background: rgba(53,33,94,.5);
    display: flex; align-items: center; justify-content: center; position: relative;
}
.bl-holo svg { width: 150px; height: 150px; animation: bl-float 4s ease-in-out infinite; }
.bl-scanlabel {
    position: absolute; top: -14px; left: 50%; transform: translateX(-50%);
    white-space: nowrap; padding: 5px 14px; border-radius: 999px;
    background: #22C55E; color: #0B2915; font-size: 12.5px; font-weight: 800;
    box-shadow: 0 6px 16px rgba(0,0,0,.3); z-index: 1;
}
.bl-medallion {
    margin-top: 18px; display: flex; align-items: center; gap: 14px;
    background: rgba(67,43,115,.8); border: 1px solid rgba(255,255,255,.15);
    border-radius: 20px; padding: 10px 14px;
}
.bl-medallion img { width: 56px; height: 56px; border-radius: 50%; object-fit: cover; border: 2px solid #FFD166; }
.bl-med-title { display: block; font-family: 'Fredoka', sans-serif; font-size: 18px; font-weight: 600; color: #FFFFFF; }
.bl-med-sub { display: block; font-size: 12.5px; font-weight: 800; color: #D9CCFF; }

/* ── Home: steps / features / preview ── */
.bl-step3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 22px; }
.bl-stepcard {
    background: rgba(62,40,107,.62); border: 1px solid rgba(255,255,255,.18);
    border-radius: 28px; padding: 24px 20px; text-align: center;
    backdrop-filter: blur(18px); box-shadow: 0 14px 32px rgba(16,6,42,.4);
    display: flex; flex-direction: column; align-items: center; gap: 10px;
}
.bl-stepcard .bl-step-ico {
    width: 56px; height: 56px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center; font-size: 26px;
}
.bl-stepcard h3 { font-family: 'Fredoka', sans-serif; font-size: 24px; font-weight: 600; margin: 4px 0 0; }
.bl-stepcard p { color: #D9CCFF; font-size: 15px; font-weight: 600; margin: 0; line-height: 1.55; }

.bl-feat {
    display: flex; align-items: flex-start; gap: 16px;
    background: rgba(62,40,107,.62); border: 1px solid rgba(255,255,255,.18);
    border-radius: 28px; padding: 20px 22px; backdrop-filter: blur(18px);
    margin-bottom: 16px;
}
.bl-feat-ico {
    width: 48px; height: 48px; border-radius: 50%; flex-shrink: 0;
    display: flex; align-items: center; justify-content: center; font-size: 22px;
}
.bl-feat h3 { font-family: 'Fredoka', sans-serif; font-size: 20px; font-weight: 600; margin: 0 0 4px; }
.bl-feat p { color: #D9CCFF; font-size: 15px; font-weight: 600; margin: 0; line-height: 1.5; }

.bl-preview {
    background: rgba(53,33,94,.9); border: 1px solid rgba(255,255,255,.25);
    border-radius: 28px; padding: 20px; box-shadow: 0 24px 60px rgba(14,4,36,.65);
}
.bl-preview-top { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 14px; }
.bl-preview-top span:first-child { color: #D9CCFF; font-size: 13px; font-weight: 800; }
.bl-preview-shot {
    position: relative; border-radius: 20px; overflow: hidden;
    border: 2px solid #22C55E; box-shadow: 0 0 22px rgba(34,197,94,.3);
    background: linear-gradient(135deg, #43187A, #2A1B4D 60%, #5B2A6E);
    aspect-ratio: 16 / 10;
}
.bl-preview-shot img { width: 100%; height: 100%; object-fit: cover; display: block; }
.bl-preview-ph {
    width: 100%; height: 100%; display: flex; flex-direction: column;
    align-items: center; justify-content: center; gap: 6px;
    color: #D9CCFF; font-weight: 800; font-size: 13px;
}
.bl-preview-ph span { font-size: 64px; line-height: 1; animation: bl-float 4s ease-in-out infinite; }
.bl-shot-badge {
    position: absolute; top: 12px; left: 12px; padding: 5px 12px;
    border-radius: 999px; background: #22C55E; color: #0B2915;
    font-size: 12px; font-weight: 800; box-shadow: 0 6px 16px rgba(0,0,0,.3);
}
.bl-preview-foot { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-top: 16px; }
.bl-preview-foot b { font-size: 14.5px; font-weight: 800; color: #FFFFFF; }
.bl-preview-foot em { font-style: normal; font-size: 12.5px; font-weight: 800; color: #8FF0C4; white-space: nowrap; }

.bl-chiprow { display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 16px; }
.bl-chip {
    padding: 12px 26px; border-radius: 999px; background: rgba(62,40,107,.8);
    font-family: 'Fredoka', sans-serif; font-size: 19px; font-weight: 600;
}
.bl-cta {
    background: rgba(62,40,107,.72); border: 1px solid rgba(255,255,255,.25);
    border-radius: 28px; padding: 42px 28px; text-align: center;
    backdrop-filter: blur(18px); box-shadow: 0 24px 60px rgba(16,6,42,.55);
    display: flex; flex-direction: column; align-items: center; gap: 12px;
}
.bl-cta-ico {
    width: 62px; height: 62px; border-radius: 50%;
    background: #432B73; border: 2px solid #FF8FC7; font-size: 26px;
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 0 32px rgba(255,143,199,.55); animation: bl-float 4s ease-in-out infinite;
}
.bl-cta h2 { font-family: 'Fredoka', sans-serif; font-size: 32px; font-weight: 600; margin: 4px 0 0; }
.bl-cta p { color: #D9CCFF; font-size: 16px; font-weight: 600; margin: 0; max-width: 520px; line-height: 1.6; }

/* ── Emotion bars ── */
.bl-bars { display: flex; flex-direction: column; gap: 10px; margin-top: 4px; }
.bl-bar-row { display: flex; align-items: center; gap: 10px; }
.bl-bar-name { width: 88px; font-size: 13px; font-weight: 800; color: #FFFFFF; white-space: nowrap; }
.bl-bar-track { flex: 1; height: 15px; border-radius: 999px; background: rgba(53,33,94,.95); overflow: hidden; border: 1px solid rgba(255,255,255,.08); }
.bl-bar-fill { height: 100%; border-radius: 999px; box-shadow: 0 0 12px rgba(255,255,255,.2); min-width: 4px; }
.bl-bar-val { width: 46px; text-align: right; font-size: 13px; font-weight: 800; color: #FFFFFF; }

/* ── Capture result ── */
.bl-result {
    display: grid; grid-template-columns: 1fr 1fr; gap: 30px; align-items: center;
    background: rgba(62,40,107,.7); border: 1px solid rgba(255,255,255,.22);
    border-radius: 28px; padding: 26px; backdrop-filter: blur(18px);
    box-shadow: 0 24px 60px rgba(16,6,42,.5);
}
.bl-shot {
    position: relative; border-radius: 24px; overflow: hidden;
    border: 2px solid #22C55E; box-shadow: 0 0 26px rgba(34,197,94,.35);
    background: #2A1B4D;
}
.bl-shot img { width: 100%; display: block; }
.bl-saved-row { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px; margin-top: 14px; }
.bl-saved {
    display: inline-flex; align-items: center; gap: 6px; padding: 7px 14px;
    border-radius: 999px; background: rgba(34,197,94,.18);
    border: 1px solid rgba(34,197,94,.5); color: #8FF0C4; font-size: 13px; font-weight: 800;
}
.bl-saved-meta { color: #D9CCFF; font-size: 13px; font-weight: 700; }
.bl-mood {
    display: flex; align-items: center; justify-content: space-between; gap: 14px;
    background: rgba(53,33,94,.75); border: 1px solid rgba(255,255,255,.15);
    border-radius: 20px; padding: 14px 16px; margin-bottom: 18px;
}
.bl-mood-left { display: flex; align-items: center; gap: 14px; min-width: 0; }
.bl-mood-emoji {
    width: 60px; height: 60px; border-radius: 50%; flex-shrink: 0;
    display: flex; align-items: center; justify-content: center; font-size: 30px;
}
.bl-mood h3 { font-family: 'Fredoka', sans-serif; font-size: 23px; font-weight: 600; margin: 0; line-height: 1.2; }
.bl-mood-meta { font-size: 12.5px; font-weight: 800; margin-top: 3px; display: block; }
.bl-ring { position: relative; width: 68px; height: 68px; flex-shrink: 0; display: flex; align-items: center; justify-content: center; }
.bl-ring svg { position: absolute; inset: 0; }
.bl-ring span { position: relative; font-size: 13px; font-weight: 800; color: #FFFFFF; }
.bl-faces { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; margin-top: 16px; }
.bl-face {
    background: rgba(62,40,107,.7); border: 1px solid rgba(255,255,255,.2);
    border-radius: 24px; padding: 16px 18px;
}
.bl-face-top { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 10px; }
.bl-face-top b { font-size: 14px; }
.bl-pill {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 4px 11px; border-radius: 999px;
    font-size: 12px; font-weight: 800; color: #2A1B4D; white-space: nowrap;
}
.bl-emptycard {
    background: rgba(62,40,107,.6); border: 1px solid rgba(255,255,255,.2);
    border-radius: 28px; padding: 34px 26px; text-align: center; backdrop-filter: blur(18px);
}
.bl-emptycard img {
    width: 130px; height: 130px; object-fit: cover; border-radius: 50%;
    border: 2px solid rgba(255,255,255,.25);
    box-shadow: 0 0 46px rgba(255,143,199,.4); margin-bottom: 14px;
}
.bl-emptycard h3 { font-family: 'Fredoka', sans-serif; font-size: 24px; font-weight: 600; margin: 0 0 8px; }
.bl-emptycard p { color: #D9CCFF; font-size: 15px; font-weight: 600; margin: 0 0 12px; }
.bl-emptycard ul { display: inline-block; text-align: left; color: #B79CFF; font-size: 14px; font-weight: 700; line-height: 1.9; margin: 0; padding-left: 18px; }

/* ── Album (history) ── */
.bl-polaroid {
    background: rgba(62,40,107,.72); border: 1px solid rgba(255,255,255,.22);
    border-radius: 28px; padding: 14px; backdrop-filter: blur(18px);
    box-shadow: 0 16px 40px rgba(16,6,42,.5);
    transition: transform .24s cubic-bezier(.22,1,.36,1);
}
.bl-polaroid:hover { transform: rotate(-1.6deg) translateY(-3px); }
.bl-polaroid img { width: 100%; aspect-ratio: 4 / 3; object-fit: cover; border-radius: 20px; display: block; margin-bottom: 12px; }
.bl-polaroid-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.bl-polaroid-conf { font-size: 13px; font-weight: 800; white-space: nowrap; }
.bl-polaroid-foot {
    display: flex; align-items: center; justify-content: space-between;
    padding-top: 11px; margin-top: 11px; border-top: 1px solid rgba(255,255,255,.12);
    color: #D9CCFF; font-size: 12.5px; font-weight: 800;
}
.bl-polaroid-bars { display: flex; flex-direction: column; gap: 5px; margin-top: 11px; }
.bl-mini-row { display: flex; align-items: center; gap: 8px; font-size: 11.5px; font-weight: 800; color: #D9CCFF; }
.bl-mini-row span:first-child { width: 60px; }
.bl-mini-row span:last-child { width: 36px; text-align: right; }
.bl-mini-track { flex: 1; height: 7px; border-radius: 999px; background: rgba(42,27,77,.9); overflow: hidden; }
.bl-mini-fill { height: 100%; border-radius: 999px; }

/* ── Analytics ── */
.bl-card {
    background: rgba(62,40,107,.65); border: 1px solid rgba(255,255,255,.2);
    border-radius: 28px; padding: 24px; backdrop-filter: blur(18px);
}
.bl-card h3 { font-family: 'Fredoka', sans-serif; font-size: 21px; font-weight: 600; margin: 0 0 18px; }
.bl-stat {
    background: rgba(62,40,107,.62); border: 1px solid rgba(255,255,255,.2);
    border-radius: 28px; padding: 18px 20px; backdrop-filter: blur(18px);
    display: flex; flex-direction: column; gap: 3px;
}
.bl-stat-label { font-size: 13px; font-weight: 800; color: #D9CCFF; }
.bl-stat-value { font-family: 'Fredoka', sans-serif; font-size: 28px; font-weight: 600; line-height: 1.2; white-space: nowrap; }
.bl-stat-sub { font-size: 13px; font-weight: 800; color: #D9CCFF; }

.bl-donut-wrap { display: flex; align-items: center; gap: 16px; flex-wrap: wrap; justify-content: center; }
.bl-donut { position: relative; width: 160px; height: 160px; flex-shrink: 0; }
.bl-donut svg { width: 160px; height: 160px; display: block; filter: drop-shadow(0 0 16px rgba(255,143,199,.22)); }
.bl-donut-center {
    position: absolute; inset: 0; display: flex; flex-direction: column;
    align-items: center; justify-content: center;
}
.bl-donut-pct { font-family: 'Fredoka', sans-serif; font-size: 24px; font-weight: 700; line-height: 1.1; }
.bl-donut-lab { font-size: 11.5px; font-weight: 800; margin-top: 2px; }
.bl-legend { list-style: none; padding: 0; margin: 0; flex: 1; min-width: 148px; display: flex; flex-direction: column; gap: 7px; }
.bl-legend li { display: flex; align-items: center; justify-content: space-between; gap: 10px; font-size: 13px; font-weight: 800; color: #FFFFFF; }
.bl-legend .bl-dot { width: 11px; height: 11px; border-radius: 50%; display: inline-block; margin-right: 8px; }

.bl-chartbox {
    background: rgba(42,27,77,.5); border: 1px solid rgba(255,255,255,.15);
    border-radius: 20px; padding: 18px 18px 12px;
}
.bl-chartbox svg { width: 100%; height: auto; display: block; }
.bl-chart-labels { display: flex; justify-content: space-between; gap: 8px; margin-top: 6px; color: #D9CCFF; font-size: 12.5px; font-weight: 800; }
.bl-chart-note { color: #B79CFF; font-size: 12.5px; font-weight: 700; margin: 10px 0 0 2px; }

.bl-insight {
    display: flex; gap: 14px; align-items: center;
    background: rgba(62,40,107,.72); border: 1px solid rgba(255,209,102,.4);
    border-radius: 28px; padding: 20px; box-shadow: 0 12px 32px rgba(255,209,102,.12);
}
.bl-insight-ico {
    width: 56px; height: 56px; border-radius: 50%; flex-shrink: 0;
    display: flex; align-items: center; justify-content: center; font-size: 26px;
    background: rgba(255,217,61,.16);
}
.bl-insight h3 { font-family: 'Fredoka', sans-serif; font-size: 20px; font-weight: 600; margin: 0 0 4px; }
.bl-insight p { color: #D9CCFF; font-size: 14.5px; font-weight: 600; margin: 0; line-height: 1.5; }

.bl-foot { text-align: center; color: #B79CFF; font-size: 13.5px; font-weight: 700; margin-top: 36px; }
.bl-foot code { color: #D9CCFF; }

@media (max-width: 900px) {
    .bl-result { grid-template-columns: 1fr; }
    .bl-step3 { grid-template-columns: 1fr; }
    .bl-faces { grid-template-columns: 1fr; }
    .bl-hero-title { font-size: 38px; }
}
</style>
"""

st.markdown(CSS, unsafe_allow_html=True)


# ── Helpers ────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def asset_b64(filename):
    with open(os.path.join(ASSETS, filename), "rb") as f:
        return base64.b64encode(f.read()).decode()


@st.cache_data(show_spinner=False)
def file_b64(path, _mtime):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def bytes_b64(data):
    return base64.b64encode(data).decode()


def emo_color(emotion):
    return EMOTION_COLORS.get(str(emotion).lower(), "#B8C0CC")


def emo_emoji(emotion):
    return EMOTION_EMOJI.get(str(emotion).lower(), "❔")


def emo_label(emotion):
    return EMOTION_LABELS.get(str(emotion).lower(), "Mystery mood")


def bumble_img(cls="", px=None):
    style = f' style="width:{px}px;height:{px}px"' if px else ""
    return f'<img class="{cls}"{style} src="data:image/png;base64,{asset_b64("bumble_small.png")}" alt="Bumble">'


def page_header(title, subtitle, with_mascot=True):
    mascot = bumble_img(px=60) if with_mascot else ""
    style = "" if with_mascot else ' style="margin-bottom:0"'
    st.markdown(
        f'<div class="bl-page-head"{style}>{mascot}'
        f'<div><h1 class="bl-h1">{title}</h1><p class="bl-sub">{subtitle}</p></div></div>',
        unsafe_allow_html=True,
    )


def stat_card(label, value, sub, value_color="#FFFFFF", sub_color="#D9CCFF", size=28):
    return (
        f'<div class="bl-stat"><span class="bl-stat-label">{label}</span>'
        f'<span class="bl-stat-value" style="color:{value_color};font-size:{size}px">{value}</span>'
        f'<span class="bl-stat-sub" style="color:{sub_color}">{sub}</span></div>'
    )


def emotion_bars(scores, compact=False):
    if not scores:
        return '<p style="color:#B79CFF;font-weight:700;margin:0">No emotion scores available.</p>'
    ordered = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    rows = []
    for emotion, value in ordered:
        value = max(0.0, min(100.0, float(value)))
        rows.append(
            f'<div class="bl-bar-row">'
            f'<span class="bl-bar-name">{emo_emoji(emotion)} {str(emotion).capitalize()}</span>'
            f'<div class="bl-bar-track"><div class="bl-bar-fill" '
            f'style="width:{value:.1f}%;background:{emo_color(emotion)}"></div></div>'
            f'<span class="bl-bar-val">{value:.0f}%</span></div>'
        )
    return '<div class="bl-bars">' + "".join(rows) + "</div>"


def mini_bars(scores, top=3):
    ordered = sorted((scores or {}).items(), key=lambda kv: kv[1], reverse=True)[:top]
    rows = "".join(
        f'<div class="bl-mini-row"><span>{emo_emoji(k)} {str(k).capitalize()}</span>'
        f'<div class="bl-mini-track"><div class="bl-mini-fill" '
        f'style="width:{float(v):.1f}%;background:{emo_color(k)}"></div></div>'
        f'<span>{float(v):.0f}%</span></div>'
        for k, v in ordered
    )
    return f'<div class="bl-polaroid-bars">{rows}</div>'


def ring_svg(conf, color):
    conf = max(0.0, min(100.0, float(conf)))
    circ = 2 * math.pi * 26
    off = circ * (1 - conf / 100)
    return (
        f'<div class="bl-ring"><svg viewBox="0 0 64 64" width="68" height="68">'
        f'<circle cx="32" cy="32" r="26" stroke="#35215E" stroke-width="6" fill="none"/>'
        f'<circle cx="32" cy="32" r="26" stroke="{color}" stroke-width="6" fill="none" '
        f'stroke-dasharray="{circ:.1f}" stroke-dashoffset="{off:.1f}" stroke-linecap="round" '
        f'transform="rotate(-90 32 32)"/></svg><span>{conf:.0f}%</span></div>'
    )


def empty_card(title, text, tips=None, mascot=True, px=130):
    tips_html = ""
    if tips:
        tips_html = "<ul>" + "".join(f"<li>{t}</li>" for t in tips) + "</ul>"
    mascot_html = bumble_img(px=px) if mascot else ""
    return (
        f'<div class="bl-emptycard">{mascot_html}<h3>{title}</h3>'
        f'<p>{text}</p>{tips_html}</div>'
    )


def short_time(iso):
    try:
        dt = datetime.fromisoformat(str(iso))
        return dt.strftime("%b %d, %I:%M %p").replace(" 0", " ")
    except Exception:
        return str(iso)


def short_date(iso):
    try:
        return datetime.fromisoformat(str(iso)).strftime("%b %d")
    except Exception:
        return str(iso)


def best_streak(entries):
    days = sorted({str(e.get("created_at", ""))[:10] for e in entries if e.get("created_at")})
    best = cur = 0
    prev = None
    for day in days:
        try:
            d = datetime.strptime(day, "%Y-%m-%d").date()
        except ValueError:
            continue
        if prev is not None and (d - prev).days == 1:
            cur += 1
        else:
            cur = 1
        best = max(best, cur)
        prev = d
    return best


@st.cache_resource(show_spinner="Waking up Bumble — first load may take ~30 seconds...")
def get_engine():
    _es.warmup()
    return _es


engine = get_engine()

for _key, _default in (
    ("page", "home"),
    ("last_hash", ""),
    ("last_result", None),
    ("cam_key", 0),
    ("album_limit", 8),
):
    if _key not in st.session_state:
        st.session_state[_key] = _default


def set_page(key):
    st.session_state.page = key


def snap_again():
    st.session_state.cam_key += 1
    st.session_state.last_hash = ""
    st.session_state.last_result = None


def delete_entry(entry_id):
    _ws.delete_entry(entry_id)
    st.session_state.last_hash = ""
    st.session_state.last_result = None


def load_more():
    st.session_state.album_limit += 8


# ── Home ───────────────────────────────────────────────────────────
HOLO_FACE_SVG = """
<svg viewBox="0 0 120 120" fill="none" aria-hidden="true">
  <circle cx="60" cy="60" r="48" stroke="#7DE3FF" stroke-width="2" stroke-dasharray="4 4"/>
  <circle cx="60" cy="60" r="38" fill="#B79CFF" fill-opacity="0.22" stroke="#FF8FC7" stroke-width="2"/>
  <circle cx="46" cy="52" r="5" fill="#7DE3FF"/>
  <circle cx="74" cy="52" r="5" fill="#7DE3FF"/>
  <circle cx="37" cy="64" r="5" fill="#FF8FC7" fill-opacity="0.7"/>
  <circle cx="83" cy="64" r="5" fill="#FF8FC7" fill-opacity="0.7"/>
  <path d="M44 70C49 79 71 79 76 70" stroke="#FFD93D" stroke-width="4" stroke-linecap="round"/>
  <circle cx="18" cy="28" r="2.5" fill="#FFD166"/>
  <circle cx="100" cy="34" r="2" fill="#8FF0C4"/>
  <circle cx="94" cy="94" r="3" fill="#FF8FC7"/>
</svg>
"""


def show_home():
    left, right = st.columns([1.08, 1], gap="large")

    with left:
        st.markdown(
            '<span class="bl-badge">✨ Made to read your mood</span>'
            '<h1 class="bl-hero-title">Let\'s See How <span class="bl-grad">Honey</span> Is Feeling 💛</h1>'
            '<p class="bl-hero-text">Snap a selfie and let BumbleLens read your mood — 7 emotions, '
            'confidence scores, and mood charts, all private on your device.</p>',
            unsafe_allow_html=True,
        )
        b1, b2, _sp = st.columns([1.15, 1.05, 0.35])
        with b1:
            st.button(
                "📸 Start Scanning",
                key="home_start_hero",
                use_container_width=True,
                type="primary",
                on_click=set_page,
                args=("capture",),
            )
        with b2:
            st.button(
                "🖼️ Our Album",
                key="home_album_hero",
                use_container_width=True,
                on_click=set_page,
                args=("history",),
            )

    with right:
        st.markdown(
            f'<div class="bl-visual">'
            f'<span class="bl-stick" style="top:-16px;left:-14px;background:#FFD93D">😊</span>'
            f'<span class="bl-stick" style="top:-18px;right:26px;background:#FF8FC7;animation-delay:.8s">💖</span>'
            f'<span class="bl-stick" style="bottom:-16px;right:34px;background:#FFA94D;animation-delay:1.4s">😲</span>'
            f'<div class="bl-scanbox">'
            f'<div class="bl-scanlabel">Happy (87%) Certified cutie</div>'
            f'<div class="bl-holo">{HOLO_FACE_SVG}</div></div>'
            f'<div class="bl-medallion">{bumble_img(px=56)}'
            f'<div><span class="bl-med-title">Bumble is ready!</span>'
            f'<span class="bl-med-sub">7 cute moods • instant vibes</span></div></div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)

    # 3-step row: Snap, Guess, Giggle
    st.markdown(
        '<div class="bl-step3">'
        '<div class="bl-stepcard">'
        '<div class="bl-step-ico" style="background:rgba(255,143,199,.18);border:1px solid rgba(255,143,199,.5)">📸</div>'
        '<h3>1. Snap</h3><p>Strike a pose solo or squeeze together for a group selfie.</p></div>'
        '<div class="bl-stepcard">'
        '<div class="bl-step-ico" style="background:rgba(255,209,102,.18);border:1px solid rgba(255,209,102,.5)">🧠</div>'
        '<h3>2. Guess</h3><p>BumbleLens scans every face and scores all 7 moods.</p></div>'
        '<div class="bl-stepcard">'
        '<div class="bl-step-ico" style="background:rgba(143,240,196,.16);border:1px solid rgba(143,240,196,.5)">😄</div>'
        '<h3>3. Giggle</h3><p>Get playful verdicts like "Danger! Bring snacks" and save the memory.</p></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)

    entries = _ws.list_entries()
    latest = entries[0] if entries else None

    # Feature cards + preview mockup
    feat_col, prev_col = st.columns([1.05, 1], gap="large")
    with feat_col:
        st.markdown(
            '<div class="bl-feat">'
            '<span class="bl-feat-ico" style="background:rgba(255,217,61,.16);color:#FFD93D">⚡</span>'
            '<div><h3>Instant Mood Reading</h3><p>Real-time face detection with playful emotion verdicts and confidence scores.</p></div></div>'
            '<div class="bl-feat">'
            '<span class="bl-feat-ico" style="background:rgba(255,143,199,.16);color:#FF8FC7">🖼️</span>'
            '<div><h3>Our Cute Photo Album</h3><p>Every goofy grin and dramatic pout saved in a private polaroid-style album.</p></div></div>'
            '<div class="bl-feat">'
            '<span class="bl-feat-ico" style="background:rgba(125,227,255,.16);color:#7DE3FF">📊</span>'
            '<div><h3>Mood Charts</h3><p>See which day you smile the most and when snacks are urgently required.</p></div></div>',
            unsafe_allow_html=True,
        )

    with prev_col:
        if latest:
            emo = latest.get("dominant_emotion", "neutral")
            conf = float(latest.get("confidence", 0))
            img_path = _ws.get_image_path(latest.get("annotated_file") or latest.get("image_file", ""))
            if os.path.exists(img_path):
                shot = (
                    f'<img src="data:image/jpeg;base64,{file_b64(img_path, os.path.getmtime(img_path))}" '
                    f'alt="Latest annotated snapshot">'
                )
            else:
                shot = f'<div class="bl-preview-ph"><span>{emo_emoji(emo)}</span>Saved snapshot</div>'
            top_pill = (
                f'<span class="bl-pill" style="background:{emo_color(emo)}">'
                f'{emo_emoji(emo)} {emo_label(emo)}</span>'
            )
            badge = f"{emo_emoji(emo)} {emo.capitalize()} ({conf:.0f}%)"
            verdict = VERDICTS.get(str(emo).lower(), VERDICTS["unknown"])
        else:
            shot = '<div class="bl-preview-ph"><span>😊</span>Your first scan appears here</div>'
            top_pill = '<span class="bl-pill" style="background:#FFA94D">😲 Whoa, plot twist!</span>'
            badge = "Bumble is waiting for a snap"
            verdict = "Take your first snap to see Bumble's verdict 🐝"

        st.markdown(
            f'<div class="bl-preview">'
            f'<div class="bl-preview-top"><span>Preview • Mood Scan</span>{top_pill}</div>'
            f'<div class="bl-preview-shot">{shot}<span class="bl-shot-badge">{badge}</span></div>'
            f'<div class="bl-preview-foot"><b>Bumble\'s verdict: {verdict}</b><em>Saved 💾</em></div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)

    # Sticker strip
    st.markdown(
        '<div class="bl-chiprow">'
        '<span class="bl-chip" style="border:1px solid rgba(255,209,102,.45);color:#FFD166">✨ 7 moods</span>'
        '<span class="bl-chip" style="border:1px solid rgba(125,227,255,.45);color:#7DE3FF">⚡ Under 5 seconds</span>'
        '<span class="bl-chip" style="border:1px solid rgba(255,143,199,.45);color:#FF8FC7">🔒 Just for us, private</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)

    # Final CTA
    st.markdown(
        '<div class="bl-cta"><div class="bl-cta-ico">💖</div>'
        '<h2>Ready to make Honey smile?</h2>'
        '<p>Open the camera, strike your cutest face, and start building your mood album.</p></div>',
        unsafe_allow_html=True,
    )
    c1, c2, c3 = st.columns([1.5, 1.1, 1.5])
    with c2:
        st.button(
            "📸 Start Scanning",
            key="home_start_cta",
            use_container_width=True,
            type="primary",
            on_click=set_page,
            args=("capture",),
        )


# ── Capture ────────────────────────────────────────────────────────
def capture_result_html(result):
    analysis = result["analysis"]
    faces = analysis.get("faces", [])
    primary = faces[0] if faces else {}
    emo = primary.get("dominant_emotion", "unknown")
    color = emo_color(emo)
    conf = float(primary.get("confidence", 0))
    img_data = bytes_b64(result["annotated"])
    badge = f"{emo_emoji(emo)} {str(emo).capitalize()} ({conf:.0f}%)"
    n_faces = analysis.get("face_count", len(faces))
    ms = analysis.get("processing_time_ms", 0)

    return (
        f'<div class="bl-result">'
        f'<div>'
        f'<div class="bl-shot"><img src="data:image/jpeg;base64,{img_data}" alt="Annotated scan">'
        f'<span class="bl-shot-badge">{badge}</span></div>'
        f'<div class="bl-saved-row"><span class="bl-saved">Saved to our album 💾</span>'
        f'<span class="bl-saved-meta">Just now • {n_faces} face(s) • {ms} ms</span></div>'
        f'</div>'
        f'<div>'
        f'<div class="bl-mood"><div class="bl-mood-left">'
        f'<span class="bl-mood-emoji" style="background:{color}33;border:2px solid {color}88">{emo_emoji(emo)}</span>'
        f'<div><h3>{emo_label(emo)}</h3>'
        f'<span class="bl-mood-meta" style="color:{color}">Dominant mood: {str(emo).capitalize()}</span></div>'
        f'</div>{ring_svg(conf, color)}</div>'
        f'{emotion_bars(primary.get("all_emotions", {}))}'
        f'</div></div>'
    )


def show_capture():
    page_header("Mood Camera", "Say cheese! Good lighting makes you glow ✨")

    _l, mid, _r = st.columns([1, 2.35, 1])
    with mid:
        st.markdown(
            '<div class="bl-sub" style="margin:0 0 8px 6px;font-weight:800;color:#FFFFFF">'
            '📷 Snap a selfie</div>',
            unsafe_allow_html=True,
        )
        photo = st.camera_input("Snap a selfie", key=f"camera_{st.session_state.cam_key}")
        st.markdown(
            '<div style="text-align:center;color:#B79CFF;font-size:11px;font-weight:800;'
            'letter-spacing:2px;text-transform:uppercase;margin:14px 0 10px">— or upload a photo —</div>',
            unsafe_allow_html=True,
        )
        uploaded = st.file_uploader(
            "Upload a photo",
            type=["jpg", "jpeg", "png"],
            label_visibility="collapsed",
            key="uploader",
        )

    source = photo if photo is not None else uploaded

    if source is None:
        st.session_state.last_result = None
        st.session_state.last_hash = ""
        st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
        st.markdown(
            empty_card(
                "Waiting for a snap…",
                "Bumble is ready when you are.",
                [
                    "Use the camera above, or upload a JPG / PNG",
                    "Face the light, keep your face centered",
                    "One or many faces — Bumble finds them all",
                ],
                px=110,
            ),
            unsafe_allow_html=True,
        )
        return

    try:
        raw_bytes = source.getvalue()
    except Exception as exc:
        st.session_state.last_result = {"error": f"Could not read the camera frame: {exc}"}
        st.session_state.last_hash = ""
        raw_bytes = None

    if raw_bytes is not None:
        img_hash = hashlib.md5(raw_bytes).hexdigest()
        if st.session_state.last_hash != img_hash:
            with st.spinner("Reading your vibes… Bumble is scanning your expression 🐝"):
                compressed = _es.compress_image(raw_bytes)
                analysis = engine.analyze_image(compressed)

                if analysis["success"]:
                    annotated = engine.annotate_image(compressed, analysis)
                    entry = _ws.save_entry(compressed, annotated, analysis)
                    st.session_state.last_result = {
                        "analysis": analysis,
                        "annotated": annotated,
                        "entry_id": entry["id"],
                    }
                    st.toast("Saved to our album ✅", icon="🐝")
                else:
                    st.session_state.last_result = {
                        "error": analysis.get("error", "Something went wrong.")
                    }
            st.session_state.last_hash = img_hash

    result = st.session_state.last_result
    if not result:
        return

    if "error" in result:
        st.markdown(
            f'<div class="bl-emptycard" style="border-color:rgba(255,107,107,.45)">'
            f'<div style="font-size:56px">🙈</div>'
            f'<h3 style="color:#FF6B6B">Oops, no face found!</h3>'
            f'<p>{result["error"]}</p>'
            f'<p style="color:#B79CFF">Come closer, fix the lighting and make sure your lovely face is in the frame.</p>'
            f'</div>',
            unsafe_allow_html=True,
        )
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        c1, c2, c3 = st.columns([1.4, 1.1, 1.4])
        with c2:
            st.button("📸 Try Again", use_container_width=True, type="primary", on_click=snap_again)
        return

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
    st.markdown(capture_result_html(result), unsafe_allow_html=True)

    faces = result["analysis"].get("faces", [])
    if len(faces) > 1:
        st.markdown(
            '<h3 style="font-family:Fredoka,sans-serif;font-size:22px;margin:22px 0 0">'
            '👥 All detected faces</h3>',
            unsafe_allow_html=True,
        )
        faces_html = []
        for face in faces:
            f_emo = face.get("dominant_emotion", "unknown")
            faces_html.append(
                f'<div class="bl-face">'
                f'<div class="bl-face-top"><b>Face {face.get("face_id", 0) + 1}</b>'
                f'<span class="bl-pill" style="background:{emo_color(f_emo)}">'
                f'{emo_emoji(f_emo)} {str(f_emo).capitalize()} · {float(face.get("confidence", 0)):.1f}%</span></div>'
                f'{emotion_bars(face.get("all_emotions", {}))}</div>'
            )
        st.markdown(f'<div class="bl-faces">{"".join(faces_html)}</div>', unsafe_allow_html=True)

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns([1.2, 1.1, 1.1, 1.2])
    with c2:
        st.button("📸 Snap Again", use_container_width=True, type="primary", on_click=snap_again)
    with c3:
        st.button("🖼️ Our Album", use_container_width=True, on_click=set_page, args=("history",))


# ── History (Our Mood Album) ───────────────────────────────────────
def polaroid_html(entry):
    emo = entry.get("dominant_emotion", "unknown")
    color = emo_color(emo)
    conf = float(entry.get("confidence", 0))
    img_path = _ws.get_image_path(entry.get("annotated_file") or entry.get("image_file", ""))
    img_html = ""
    if os.path.exists(img_path):
        img_html = (
            f'<img src="data:image/jpeg;base64,{file_b64(img_path, os.path.getmtime(img_path))}" '
            f'alt="Analyzed photo">'
        )
    created = str(entry.get("created_at", "")).replace("T", " · ")
    return (
        f'<div class="bl-polaroid">{img_html}'
        f'<div class="bl-polaroid-row">'
        f'<span class="bl-pill" style="background:{color}">{emo_emoji(emo)} {emo_label(emo)}</span>'
        f'<span class="bl-polaroid-conf" style="color:{color}">{conf:.0f}%</span></div>'
        f'{mini_bars(entry.get("all_emotions", {}))}'
        f'<div class="bl-polaroid-foot"><span>📅 {created}</span>'
        f'<span>👤 {entry.get("face_count", 0)}</span></div>'
        f'</div>'
    )


def show_history():
    all_entries = _ws.list_entries()

    h_left, h_sort, h_dl = st.columns([2.3, 1.25, 0.85], vertical_alignment="bottom")
    with h_left:
        st.markdown(
            '<h1 class="bl-h1" style="font-size:34px">Our Mood Album</h1>'
            '<p class="bl-sub">Every goofy grin, plot twist, and snack-emergency memory.</p>',
            unsafe_allow_html=True,
        )
    with h_sort:
        sort_by = st.selectbox(
            "Sort memories",
            ["Newest first", "Oldest first", "Highest confidence"],
            label_visibility="collapsed",
            key="album_sort",
        )
    with h_dl:
        rows = [{
            "timestamp": e.get("created_at", ""),
            "dominant_emotion": e.get("dominant_emotion", ""),
            "confidence": e.get("confidence", 0.0),
            "face_count": e.get("face_count", 0),
            "all_emotions": str(e.get("all_emotions", {})),
        } for e in all_entries]
        df_csv = pd.DataFrame(
            rows,
            columns=["timestamp", "dominant_emotion", "confidence", "face_count", "all_emotions"],
        )
        st.download_button(
            "⬇️ Export CSV",
            data=df_csv.to_csv(index=False).encode("utf-8"),
            file_name="emotion_history.csv",
            mime="text/csv",
            use_container_width=True,
        )

    if not all_entries:
        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
        st.markdown(
            empty_card(
                "No photos yet, take your first one!",
                "Your mood album is waiting for its first memory.",
                [
                    "Head to the camera and take your first snap",
                    "Every analysis is saved to your album automatically",
                    "Filter and sort your memories here anytime",
                ],
            ),
            unsafe_allow_html=True,
        )
        c1, c2, c3 = st.columns([1.5, 1.1, 1.5])
        with c2:
            st.button("📸 Open Camera", use_container_width=True, type="primary", on_click=set_page, args=("capture",))
        return

    chosen = st.pills(
        "Filter moods",
        list(FILTER_OPTIONS.keys()),
        default="All moods",
        key="mood_filter",
        label_visibility="collapsed",
    )
    chosen = chosen or "All moods"
    wanted = FILTER_OPTIONS.get(chosen)

    entries = [
        e for e in all_entries
        if wanted is None or str(e.get("dominant_emotion", "")).lower() == wanted
    ]
    if sort_by == "Oldest first":
        entries = list(reversed(entries))
    elif sort_by == "Highest confidence":
        entries = sorted(entries, key=lambda e: float(e.get("confidence", 0)), reverse=True)

    if not entries:
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        st.markdown(
            empty_card(
                f"No {emoji_for_filter(wanted)} {str(wanted).capitalize()} memories yet",
                "Try another mood filter, or take a fresh snap.",
                px=100,
            ),
            unsafe_allow_html=True,
        )
        return

    limit = st.session_state.album_limit
    visible = entries[:limit]

    for start in range(0, len(visible), 4):
        cols = st.columns(4, gap="medium")
        for offset, entry in enumerate(visible[start:start + 4]):
            with cols[offset]:
                st.markdown(polaroid_html(entry), unsafe_allow_html=True)
                st.button(
                    "🗑️ Delete",
                    key=f"delete_{entry['id']}",
                    use_container_width=True,
                    on_click=delete_entry,
                    args=(entry["id"],),
                )

    if len(entries) > limit:
        c1, c2, c3 = st.columns([1.3, 1.1, 1.3])
        with c2:
            remaining = len(entries) - limit
            st.button(
                f"Load more memories ({remaining})",
                use_container_width=True,
                on_click=load_more,
                key="load_more_btn",
            )


def emoji_for_filter(emotion):
    return EMOTION_EMOJI.get(str(emotion).lower(), "📷")


# ── Analytics (Mood Charts) ────────────────────────────────────────
def donut_svg(ordered, total):
    circ = 2 * math.pi * 46
    r = 46
    segs = [f'<circle cx="60" cy="60" r="{r}" stroke="#3A2566" stroke-width="16" fill="none"/>']
    acc = 0.0
    for emo, count in ordered:
        length = count / total * circ
        gap = 1.5 if len(ordered) > 1 else 0
        seg_len = max(length - gap, 0.5)
        segs.append(
            f'<circle cx="60" cy="60" r="{r}" stroke="{emo_color(emo)}" stroke-width="16" fill="none" '
            f'stroke-dasharray="{seg_len:.2f} {circ - seg_len:.2f}" '
            f'stroke-dashoffset="{-acc:.2f}" stroke-linecap="round" '
            f'transform="rotate(-90 60 60)"/>'
        )
        acc += length
    return (
        '<svg viewBox="0 0 120 120" aria-label="Emotion distribution donut chart">'
        + "".join(segs)
        + "</svg>"
    )


def timeline_svg(df_time):
    w, h = 500, 150
    pad_x, top, bottom = 10, 12, 18
    n = len(df_time)
    pts = []
    for i, row in enumerate(df_time.itertuples(index=False)):
        x = w / 2 if n == 1 else pad_x + i * (w - 2 * pad_x) / (n - 1)
        conf = max(0.0, min(100.0, float(row.confidence)))
        y = top + (1 - conf / 100) * (h - top - bottom)
        pts.append((x, y, conf, row.emotion, row.time))

    if n == 1:
        x, y, *_ = pts[0]
        line_d = f"M {pad_x:.1f} {y:.1f} L {w - pad_x:.1f} {y:.1f}"
        area_d = f"{line_d} L {w - pad_x:.1f} {h} L {pad_x:.1f} {h} Z"
    else:
        line_d = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y, *_ in pts)
        area_d = f"{line_d} L {pts[-1][0]:.1f} {h} L {pts[0][0]:.1f} {h} Z"

    dots = "".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{emo_color(emotion)}" '
        f'stroke="#2A1B4D" stroke-width="2"><title>{time.strftime("%b %d, %H:%M")} · '
        f'{str(emotion).capitalize()} · {conf:.0f}%</title></circle>'
        for x, y, conf, emotion, time in pts
    )

    return (
        f'<div class="bl-chartbox">'
        f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="none" aria-label="Mood timeline area chart">'
        f'<defs><linearGradient id="blAreaGrad" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="#FF8FC7" stop-opacity="0.5"/>'
        f'<stop offset="100%" stop-color="#FF8FC7" stop-opacity="0"/></linearGradient></defs>'
        f'<path d="{area_d}" fill="url(#blAreaGrad)"/>'
        f'<path d="{line_d}" stroke="#FF8FC7" stroke-width="4" fill="none" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
        f'{dots}</svg></div>'
    )


def timeline_labels(df_time):
    n = len(df_time)
    if n == 0:
        return ""
    if n <= 4:
        idxs = list(range(n))
    else:
        idxs = sorted({0, round((n - 1) * 0.25), round((n - 1) * 0.5), round((n - 1) * 0.75), n - 1})
    same_day = df_time["time"].dt.date.nunique() == 1
    fmt = "%H:%M" if same_day else "%b %d"
    labels = []
    for i in idxs:
        t = df_time.iloc[i]["time"]
        labels.append(f'<span>{t.strftime(fmt)}</span>')
    return '<div class="bl-chart-labels">' + "".join(labels) + "</div>"


def show_analytics():
    all_entries = _ws.list_entries()

    head_l, head_r = st.columns([2.2, 1.4], vertical_alignment="bottom")
    with head_l:
        st.markdown(
            f'<div class="bl-page-head">{bumble_img(px=60)}'
            f'<div><h1 class="bl-h1">Mood Charts</h1>'
            f'<p class="bl-sub">Your happiness stats &amp; snack-alert trends.</p></div></div>',
            unsafe_allow_html=True,
        )
    with head_r:
        date_range = st.pills(
            "Date range",
            ["Last 7 days", "Last 30 days", "All time"],
            default="All time",
            key="analytics_range",
            label_visibility="collapsed",
        )
        date_range = date_range or "All time"

    now = datetime.now()
    if date_range == "Last 7 days":
        cutoff = now - timedelta(days=7)
    elif date_range == "Last 30 days":
        cutoff = now - timedelta(days=30)
    else:
        cutoff = None

    def in_range(iso):
        if cutoff is None:
            return True
        try:
            return datetime.fromisoformat(str(iso)) >= cutoff
        except Exception:
            return False

    entries = [e for e in all_entries if in_range(e.get("created_at"))]

    if not entries:
        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
        reason = "No snaps in this range yet." if all_entries else "No charts yet."
        st.markdown(
            empty_card(
                reason,
                "Take a few snaps and the mood charts will wake up.",
                [
                    "Head to the Mood Camera and take a photo",
                    "A few snaps make the trends more fun",
                    "Everything updates instantly",
                ],
                px=110,
            ),
            unsafe_allow_html=True,
        )
        c1, c2, c3 = st.columns([1.5, 1.1, 1.5])
        with c2:
            st.button("📸 Take a Snap", use_container_width=True, type="primary", on_click=set_page, args=("capture",))
        return

    emotions = [str(e.get("dominant_emotion", "unknown")).lower() for e in entries]
    counts = Counter(emotions)
    total = len(entries)
    top, top_n = counts.most_common(1)[0]
    avg_conf = sum(float(e.get("confidence", 0)) for e in entries) / total
    week_ago = now - timedelta(days=7)
    this_week = sum(
        1 for e in all_entries
        if (lambda iso: _safe_dt(iso) is not None and _safe_dt(iso) >= week_ago)(e.get("created_at"))
    )
    streak = best_streak(entries)

    s1, s2, s3, s4 = st.columns(4, gap="medium")
    with s1:
        st.markdown(
            stat_card("Total Snaps", total, f"+{this_week} this week", "#FFFFFF", "#8FF0C4"),
            unsafe_allow_html=True,
        )
    with s2:
        st.markdown(
            stat_card(
                "Top Mood",
                f"{emo_emoji(top)} {top.capitalize()}",
                f"{top_n / total * 100:.0f}% of all snaps",
                emo_color(top),
                size=24,
            ),
            unsafe_allow_html=True,
        )
    with s3:
        st.markdown(
            stat_card("Average Confidence", f"{avg_conf:.0f}%", "Super clear selfies", "#7DE3FF"),
            unsafe_allow_html=True,
        )
    with s4:
        st.markdown(
            stat_card("Snap Streak 🔥", f"{streak} day{'s' if streak != 1 else ''}", "Personal best!", "#FFD166", "#FF8FC7"),
            unsafe_allow_html=True,
        )

    ordered = counts.most_common()
    top_pct = top_n / total * 100
    legend = "".join(
        f'<li><span><span class="bl-dot" style="background:{emo_color(emo)}"></span>'
        f'{emo_emoji(emo)} {str(emo).capitalize()}</span>'
        f'<span>{count / total * 100:.0f}% · {count}</span></li>'
        for emo, count in ordered
    )
    donut_html = (
        f'<div class="bl-card" style="height:100%">'
        f'<h3>Emotion Distribution</h3>'
        f'<div class="bl-donut-wrap">'
        f'<div class="bl-donut">{donut_svg(ordered, total)}'
        f'<div class="bl-donut-center"><span class="bl-donut-pct">{top_pct:.0f}%</span>'
        f'<span class="bl-donut-lab" style="color:{emo_color(top)}">{emo_emoji(top)} {top.capitalize()}</span></div>'
        f'</div>'
        f'<ul class="bl-legend">{legend}</ul>'
        f'</div></div>'
    )

    df_time = pd.DataFrame({
        "time": pd.to_datetime([e.get("created_at") for e in entries]),
        "emotion": [str(e.get("dominant_emotion", "unknown")).capitalize() for e in entries],
        "confidence": [float(e.get("confidence", 0.0)) for e in entries],
    }).sort_values("time").reset_index(drop=True)

    timeline_html = (
        f'<div class="bl-card" style="height:100%">'
        f'<h3>Moods Over Time</h3>'
        f'{timeline_svg(df_time)}'
        f'{timeline_labels(df_time)}'
        f'<p class="bl-chart-note">Each dot is a scan · dot color = detected mood · '
        f'taller = higher confidence</p>'
        f'</div>'
    )

    left, right = st.columns([5, 7], gap="large")
    with left:
        st.markdown(donut_html, unsafe_allow_html=True)
    with right:
        st.markdown(timeline_html, unsafe_allow_html=True)

    # Insights
    df_time["weekday"] = df_time["time"].dt.day_name()
    weekday_conf = df_time.groupby("weekday")["confidence"].mean()
    best_day = weekday_conf.idxmax()
    worst_day = weekday_conf.idxmin()

    i1, i2 = st.columns(2, gap="large")
    with i1:
        st.markdown(
            f'<div class="bl-insight">'
            f'<span class="bl-insight-ico">🎉</span>'
            f'<div><h3>You were happiest on {best_day}s 🎉</h3>'
            f'<p>{weekday_conf.max():.0f}% average confidence — certified cutie energy.</p></div></div>',
            unsafe_allow_html=True,
        )
    with i2:
        st.markdown(
            f'<div class="bl-insight" style="border-color:rgba(255,107,107,.4);'
            f'box-shadow:0 12px 32px rgba(255,107,107,.12)">'
            f'<span class="bl-insight-ico" style="background:rgba(255,107,107,.16)">🍫</span>'
            f'<div><h3>Grumpiest on {worst_day}s, send snacks 🍫</h3>'
            f'<p>{weekday_conf.min():.0f}% average confidence — maybe send snacks.</p></div></div>',
            unsafe_allow_html=True,
        )

    # Records
    st.markdown(
        '<h3 style="font-family:Fredoka,sans-serif;font-size:22px;margin:26px 0 0">📋 All records</h3>',
        unsafe_allow_html=True,
    )
    records = pd.DataFrame({
        "Time": df_time["time"].dt.strftime("%Y-%m-%d %H:%M"),
        "Mood": [f"{emo_emoji(str(e).lower())} {e}" for e in df_time["emotion"]],
        "Confidence (%)": df_time["confidence"].round(1),
        "Faces": [int(e.get("face_count", 0)) for e in entries],
    }).sort_values("Time", ascending=False)
    st.dataframe(records, use_container_width=True, hide_index=True)


def _safe_dt(iso):
    try:
        return datetime.fromisoformat(str(iso))
    except Exception:
        return None


# ── Top navigation ─────────────────────────────────────────────────
nav_logo, nav_home, nav_cap, nav_hist, nav_ana, nav_user = st.columns(
    [2.2, 0.8, 1.0, 1.0, 1.08, 1.45],
    gap="small",
    vertical_alignment="center",
)

with nav_logo:
    st.markdown(
        f'<div class="bl-logo">{bumble_img(px=42)}<span>BumbleLens</span></div>',
        unsafe_allow_html=True,
    )

for col, label, key in (
    (nav_home, "Home", "home"),
    (nav_cap, "📸 Capture", "capture"),
    (nav_hist, "🖼️ History", "history"),
    (nav_ana, "📊 Analytics", "analytics"),
):
    with col:
        st.button(
            label,
            key=f"nav_{key}",
            use_container_width=True,
            type="primary" if st.session_state.page == key else "secondary",
            on_click=set_page,
            args=(key,),
        )

with nav_user:
    st.markdown(
        f'<div class="bl-avatar">'
        f'<img src="data:image/png;base64,{asset_b64("avatar_small.png")}" alt="Honey">'
        f'<span>Honey</span></div>',
        unsafe_allow_html=True,
    )

st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)

# ── Route ──────────────────────────────────────────────────────────
PAGE_FUNCS = {
    "home": show_home,
    "capture": show_capture,
    "history": show_history,
    "analytics": show_analytics,
}
PAGE_FUNCS.get(st.session_state.page, show_home)()

st.markdown(
    '<p class="bl-foot">BumbleLens, made with 💛 for Honey · '
    'data stays local in <code>data/history.json</code> and <code>data/images/</code></p>',
    unsafe_allow_html=True,
)
