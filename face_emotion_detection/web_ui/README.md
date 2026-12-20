# BumbleLens Web App 🐝💛

The real BumbleLens interface: clean HTML + CSS + vanilla JS pages served by the FastAPI
backend in `../server.py`, wired to live DeepFace emotion analysis, a local mood album,
charts, profile settings and an owner-only admin overview.

No build step, no Tailwind CDN, no framework. Icons are inline SVG, fonts are Fredoka +
Nunito from Google Fonts (with system fallbacks if you're offline), and the only images
in `images/` are the Bumble mascots — no stock or personal photos anywhere on the
landing or auth pages.

## Quick start

From `face_emotion_detection/`:

```powershell
.\venv\Scripts\python.exe server.py
```

Then open **http://localhost:8000**. The terminal prints both the local URL and the
phone URL on your Wi-Fi (e.g. `http://192.168.1.20:8000`). Press `Ctrl+C` to stop.

> Your phone and computer must be on the same Wi-Fi network. Allow Python through
> Windows Firewall the first time Windows asks.

## Hosted demo (Hugging Face Spaces)

`../deploy_hf.py` uploads this UI together with the FastAPI backend to a free Hugging Face
Space (Gradio SDK, no Docker). The Space URL (`https://<your-space>.hf.space`) is trusted
HTTPS, so the live camera works on phones with no certificate warning. The hosted album is
shared and stored on the Space's ephemeral disk — it resets when the Space restarts.

## Using the camera on your phone 📱

Browsers only allow a **live camera preview** (`getUserMedia`) on secure pages:
`https://…` or `http://localhost`. A plain `http://192.168.x.x` network address is not
secure, so the browser blocks the live preview. BumbleLens handles both cases:

| How you opened it | What happens on the Capture page |
| --- | --- |
| `http://localhost:8000` on your PC | Live camera preview works normally |
| `https://<lan-ip>:8000` on your phone | Live camera preview works (accept the certificate warning once) |
| `http://<lan-ip>:8000` on your phone | Clear notice is shown; **Take Photo** opens your phone's own camera app and analyzes the photo, **Choose Photo** uploads from your gallery |

### Live preview on your phone (HTTPS)

```powershell
.\venv\Scripts\python.exe server.py --https
```

- A self-signed certificate is generated automatically on first run into
  `face_emotion_detection/certs/` (`cert.pem`, `key.pem`) with `localhost`, `127.0.0.1`,
  `::1` and your current LAN IP(s) as Subject Alternative Names.
- On your phone, open the **https** LAN address printed in the terminal and tap
  *Advanced → Proceed* when the browser warns about the self-signed certificate.
- If your Wi-Fi IP changes and the phone shows a certificate error, regenerate:

  ```powershell
  .\venv\Scripts\python.exe make_cert.py --force
  ```

- Camera permission: tap **Allow** when the browser asks. If it was blocked earlier,
  open the site settings (lock icon in the address bar) and allow Camera, then reload.

## Pages

| Page | File | What it does |
| --- | --- | --- |
| Landing | `pages/landing-page/LandingPage.html` | Guest/auth-aware hero with an illustrated mood-read preview (CSS only), steps, features and CTA |
| Log in / Sign up | `pages/login-signup/LoginSignUp.html` | Local accounts, validation, demo login as Honey, safe `next` redirect |
| Capture | `pages/capture/Capture.html` | Live camera or phone-camera fallback, upload, real analysis, annotated result with all 7 mood bars |
| Album | `pages/history/History.html` | All saved memories, mood filter chips with counts, sort, load more, detail dialog, delete, CSV export |
| Analytics | `pages/analytics/PersonalAnalytics.html` | 7-day / 30-day / all-time stats, SVG donut, daily mood-flow chart, weekday insights |
| Profile | `pages/profile/Profile.html` | Account summary with live album stats, edit name/email, logout, delete all data |
| Admin | `pages/admin-panel/AdminPanel.html` | Owner-only: total snaps, faces, top mood, live model health, recent logs table, global emotion mix |

`index.html` redirects to the landing page.

## Accounts (local demo)

Auth is browser-only for now (`localStorage` key `bumblelens.user.v1`) and will be
replaced by Supabase Auth when the online backend is connected.

- **Try the demo as Honey** → owner/admin account (`honey@bumblelens.app`), sees the Admin tab.
- **Sign up** → creates a local member account (`role: "user"`); the Admin tab stays hidden
  and the Admin page shows an "Admins only" card if opened directly.
- Any account starting with `honey` (e.g. `honey@…`) is treated as the owner.

Album data is **not** per-account yet — it is one local album stored by the server. On the
hosted Hugging Face demo the album is shared by all visitors and resets whenever the Space
restarts.

## Backend API (in `../server.py`)

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/api/analyze` | Multipart `file` (≤ 15 MB) → DeepFace emotion analysis, saves original + annotated image to the album |
| `GET` | `/api/history` | All saved entries, newest first (with `image_url` / `annotated_url`) |
| `GET` | `/api/history/export.csv` | CSV download of the whole album |
| `DELETE` | `/api/history/{id}` | Delete one entry and its two image files |
| `DELETE` | `/api/history` | Delete all entries and images (`Profile → Delete all my data`) |
| `GET` | `/api/analytics?range=7\|30\|all` | Totals, streak, average confidence, donut data, timeline, weekday insights |
| `GET` | `/api/images/{filename}` | Serves saved album images |
| `GET` | `/api/health` | `{status, model_ready}` — used by the Admin model status pill |

Analysis logic lives in `../emotion_service.py`, album storage in `../web_store.py`.
Saved data lives in `face_emotion_detection/data/history.json` and
`face_emotion_detection/data/images/` — delete those (or use Profile → Delete all my data)
to reset the app.

## File structure

```
web_ui/
├── index.html                              redirects to the Landing page
├── README.md
├── images/                                 Bumble mascots only (resized, ~150 KB each)
│   ├── bumble_admin.png                    Bumble with the tiny admin crown
│   ├── bumble_camera.png                   Bumble holding a camera
│   └── bumble_wave.png                     Bumble waving
├── assets/
│   ├── app.css                             design tokens, reset, buttons, cards, nav, modal, toast, forms
│   ├── landing.css                         landing nav/hero/preview card/steps/features/CTA + auth split card
│   ├── capture.css                         capture layout, camera frame, notices, result card, mood bars
│   ├── dashboard.css                       stats, album grid, filters, analytics donut/flow/insights, profile, admin
│   ├── common.js                           mood metadata + icons, API helper, toast, auth storage, nav bar, dialogs
│   ├── auth.js                             login / sign-up / demo logic
│   ├── capture.js                          camera lifecycle, fallback, capture, upload, analysis, result rendering
│   ├── history.js                          album loading, filters, sorting, pagination, delete, export guard
│   ├── analytics.js                        stat cards, SVG donut, mood-flow chart, insights
│   ├── profile.js                          edit profile, stats, logout, wipe data
│   └── admin.js                            owner check, logs table, emotion mix, model health polling
└── pages/
    ├── landing-page/LandingPage.html
    ├── login-signup/LoginSignUp.html
    ├── capture/Capture.html
    ├── history/History.html
    ├── analytics/PersonalAnalytics.html
    ├── profile/Profile.html
    └── admin-panel/AdminPanel.html
```

## Design system

Keeping the BumbleLens palette: background gradient `#2A1B4D → #5B2A6E` with soft pink /
cyan / lilac glows, primary `#FF8FC7`, secondary `#FFD166`, tertiary `#B79CFF`, cyan
`#7DE3FF`, mint `#8FF0C4`, lilac text `#D9CCFF`, 28 px card radii, pill nav and glassy
cards. All tokens and shared components live in `assets/app.css`.

## Related files (parent folder)

- `server.py` — FastAPI app + static hosting + API (`PORT` env var supported)
- `hf_app.py` / `deploy_hf.py` / `requirements-hf.txt` — Hugging Face Spaces (Gradio SDK) entry + deploy helper + cloud pins
- `make_cert.py` — self-signed HTTPS certificate helper for phone live preview
- `emotion_service.py` — DeepFace wrapper (`warmup`, `analyze_image`, `annotate_image`, `compress_image`)
- `web_store.py` — JSON album storage (`save_entry`, `load_entries`, `delete_entry`, `delete_all_entries`)
- `app.py`, `detector.py`, `config.py` — the original desktop OpenCV app, untouched
