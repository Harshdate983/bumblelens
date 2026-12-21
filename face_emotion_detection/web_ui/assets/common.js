/* BumbleLens — shared frontend helpers (nav, auth, API, mood display, dialogs). */

const MOODS = {
  happy:    { emoji: "😊", label: "Certified cutie",      color: "#FFD93D", verdict: "Bumble's verdict: Certified cutie — keep glowing! ✨" },
  sad:      { emoji: "😢", label: "Big feelings",         color: "#6CA8FF", verdict: "Bumble's verdict: Big feelings — warm hug incoming 🫂" },
  angry:    { emoji: "😠", label: "Danger! Bring snacks", color: "#FF6B6B", verdict: "Bumble's verdict: Send chocolate immediately 🍫" },
  fear:     { emoji: "😨", label: "Spooked",              color: "#B388FF", verdict: "Bumble's verdict: Spooked! Blanket fort time 🛏️" },
  surprise: { emoji: "😲", label: "Whoa, plot twist!",    color: "#FFA94D", verdict: "Bumble's verdict: Whoa, plot twist — tell me everything 🎬" },
  disgust:  { emoji: "🤢", label: "Yikes",                color: "#A8E063", verdict: "Bumble's verdict: Yikes — something smells fishy 🐟" },
  neutral:  { emoji: "😐", label: "Chill vibes",          color: "#B8C0CC", verdict: "Bumble's verdict: Chill vibes only 😌" },
  unknown:  { emoji: "❔", label: "Mystery mood",          color: "#B8C0CC", verdict: "Bumble's verdict: Mystery mood — try another snap ❔" },
};
const MOOD_ORDER = ["happy", "surprise", "angry", "sad", "fear", "disgust", "neutral"];
const BL_USER_KEY = "bumblelens.user.v1";
const BL_SESSION_KEY = "bumblelens.session.v1";

const ICONS = {
  camera: '<path d="M4.5 8h2.6l1.4-2.2h7L16.9 8h2.6A1.5 1.5 0 0 1 21 9.5v8A1.5 1.5 0 0 1 19.5 19h-15A1.5 1.5 0 0 1 3 17.5v-8A1.5 1.5 0 0 1 4.5 8Z"/><circle cx="12" cy="13.3" r="3.4"/>',
  album: '<rect x="3" y="4.5" width="18" height="15" rx="3"/><circle cx="8.6" cy="9.8" r="1.5"/><path d="m21 15.2-4.6-4.2L7.2 19.5"/>',
  chart: '<path d="M3 20h18"/><path d="M6 20v-6"/><path d="M12 20V6"/><path d="M18 20v-9"/>',
  shield: '<path d="M12 3 5 6v6c0 4.3 2.9 7.4 7 9 4.1-1.6 7-4.7 7-9V6l-7-3Z"/><path d="m9 12 2.1 2.1L15.2 10"/>',
  user: '<circle cx="12" cy="8" r="3.6"/><path d="M4.5 20c1.2-3.4 4-5 7.5-5s6.3 1.6 7.5 5"/>',
  logout: '<path d="M10 4H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h4"/><path d="m15 16 4-4-4-4"/><path d="M19 12H9"/>',
  menu: '<path d="M4 7h16"/><path d="M4 12h16"/><path d="M4 17h16"/>',
  close: '<path d="M6 6l12 12"/><path d="M18 6 6 18"/>',
  chevron: '<path d="m6 9 6 6 6-6"/>',
  trash: '<path d="M4 7h16"/><path d="M9 7V4.5h6V7"/><path d="M6.5 7l.8 12a1.5 1.5 0 0 0 1.5 1.4h6.4a1.5 1.5 0 0 0 1.5-1.4l.8-12"/><path d="M10 11v5.5"/><path d="M14 11v5.5"/>',
  download: '<path d="M12 4v11"/><path d="m7.5 11 4.5 4.5 4.5-4.5"/><path d="M4.5 19.5h15"/>',
  upload: '<path d="M12 16V5"/><path d="m7.5 9.5 4.5-4.5 4.5 4.5"/><path d="M4.5 19.5h15"/>',
  refresh: '<path d="M21 4v6h-6"/><path d="M20.5 15a9 9 0 1 1-2.1-9.4L21 10"/>',
  check: '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
  alert: '<path d="M12 4 2.8 19.5h18.4L12 4Z"/><path d="M12 10v4"/><path d="M12 17.2v.1"/>',
  lock: '<rect x="5" y="10.5" width="14" height="9.5" rx="2.5"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/>',
  heart: '<path d="M12 20s-7.5-4.4-7.5-10A4.3 4.3 0 0 1 12 7.6 4.3 4.3 0 0 1 19.5 10c0 5.6-7.5 10-7.5 10Z"/>',
  bolt: '<path d="M13 3 5 13.5h5.5L10.5 21 19 10.5h-5.5L13 3Z"/>',
  flame: '<path d="M12 21c3.9 0 6.5-2.5 6.5-6.2 0-3-1.8-5.1-4-7.3-.6 1.3-1.4 2-2.2 2.4.2-2.6-.9-5.1-3.3-6.9.1 2.8-1.3 4.9-2.6 6.9A6.4 6.4 0 0 0 5.5 15c.1 3.6 2.7 6 6.5 6Z"/>',
  arrowRight: '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
  arrowLeft: '<path d="M19 12H5"/><path d="m11 6-6 6 6 6"/>',
  flip: '<path d="M4 8.5h3l1.4-2h7.2l1.4 2h3a1.5 1.5 0 0 1 1.5 1.5v7.5A1.5 1.5 0 0 1 20 19H4a1.5 1.5 0 0 1-1.5-1.5V10A1.5 1.5 0 0 1 4 8.5Z"/><path d="M9.5 14a2.8 2.8 0 0 1 4.8-2"/><path d="M14.3 10.5v1.7h-1.7"/><path d="M9.7 17.5v-1.7h1.7"/>',
  smile: '<circle cx="12" cy="12" r="9"/><path d="M8.5 14.2a4.2 4.2 0 0 0 7 0"/><path d="M9 9.6v.1"/><path d="M15 9.6v.1"/>',
  eye: '<path d="M2.5 12S6 5.8 12 5.8 21.5 12 21.5 12 18 18.2 12 18.2 2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="3"/>',
  eyeOff: '<path d="M3 3l18 18"/><path d="M10.6 6.1A9.6 9.6 0 0 1 12 6c6 0 9.5 6 9.5 6a16 16 0 0 1-2.8 3.5"/><path d="M6.3 7.7A16 16 0 0 0 2.5 12S6 18 12 18a9.4 9.4 0 0 0 3.6-.7"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>',
  calendar: '<rect x="4" y="5.5" width="16" height="14.5" rx="3"/><path d="M8 3.5v4"/><path d="M16 3.5v4"/><path d="M4 10h16"/>',
  clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 1.8"/>',
};

const BRAND_MARK = '<svg class="brand-mark" viewBox="0 0 64 64" fill="none" aria-hidden="true"><ellipse cx="17" cy="21" rx="10" ry="7" transform="rotate(-24 17 21)" fill="#7DE3FF" fill-opacity="0.8" stroke="#fff" stroke-width="2"/><ellipse cx="47" cy="21" rx="10" ry="7" transform="rotate(24 47 21)" fill="#7DE3FF" fill-opacity="0.8" stroke="#fff" stroke-width="2"/><circle cx="32" cy="37" r="20" fill="#FFD166"/><circle cx="32" cy="34" r="11" fill="#2A1B4D" stroke="#FF8FC7" stroke-width="3"/><circle cx="32" cy="34" r="6" fill="#7DE3FF"/><circle cx="29" cy="31" r="2.4" fill="#fff"/></svg>';

/* ---------- basics ---------- */
function qs(sel, root = document) { return root.querySelector(sel); }
function qsa(sel, root = document) { return Array.from(root.querySelectorAll(sel)); }
function cap(text) { const s = String(text ?? ""); return s.charAt(0).toUpperCase() + s.slice(1); }
function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function icon(name, cls = "") {
  return `<svg class="icon ${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name] || ""}</svg>`;
}
function mood(key) { return MOODS[String(key || "").toLowerCase()] || MOODS.unknown; }

function fmtDateTime(iso) {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return String(iso || "");
  return d.toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
}
function fmtDate(iso) {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return "";
  return d.toLocaleString(undefined, { month: "short", day: "numeric" });
}
function fmtTime(iso) {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return "";
  return d.toLocaleString(undefined, { hour: "numeric", minute: "2-digit" });
}
function fmtDay(iso) {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return "";
  return d.toLocaleDateString(undefined, { weekday: "long" });
}
function dateKey(d) {
  const dt = d instanceof Date ? d : new Date(d);
  const m = String(dt.getMonth() + 1).padStart(2, "0");
  const day = String(dt.getDate()).padStart(2, "0");
  return `${dt.getFullYear()}-${m}-${day}`;
}

/* ---------- toast ---------- */
let _toastTimer = null;
function toast(message, tone = "") {
  let el = document.getElementById("toast");
  if (!el) {
    el = document.createElement("div");
    el.id = "toast";
    el.className = "toast";
    el.setAttribute("role", "status");
    el.setAttribute("aria-live", "polite");
    document.body.appendChild(el);
  }
  el.textContent = message;
  el.className = `toast is-show${tone ? " is-" + tone : ""}`;
  clearTimeout(_toastTimer);
  _toastTimer = setTimeout(() => { el.className = "toast"; }, 3200);
}

/* ---------- session storage (Supabase tokens) ---------- */
function _readStored(key) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : null;
  } catch (err) { return null; }
}
function _writeStored(key, value) {
  try {
    if (value == null) localStorage.removeItem(key);
    else localStorage.setItem(key, JSON.stringify(value));
  } catch (err) { /* storage blocked */ }
}
function getSession() {
  const s = _readStored(BL_SESSION_KEY);
  return s && typeof s === "object" && s.access_token ? s : null;
}
function getUser() {
  const u = _readStored(BL_USER_KEY);
  if (!u || typeof u !== "object" || !u.name || !u.email) return null;
  // A cached profile without a real Supabase session is an old local-only account.
  if (!getSession()) return null;
  return u;
}
function setUser(user) {
  _writeStored(BL_USER_KEY, user);
  return user;
}
function setSession(data) {
  if (!data || !data.session || !data.session.access_token) return null;
  const s = data.session;
  _writeStored(BL_SESSION_KEY, {
    access_token: s.access_token,
    refresh_token: s.refresh_token || "",
    expires_at: Number(s.expires_at) || 0,
    token_type: s.token_type || "bearer",
  });
  if (data.user) _writeStored(BL_USER_KEY, data.user);
  return data.user || getUser();
}
function clearSession() {
  _writeStored(BL_SESSION_KEY, null);
  _writeStored(BL_USER_KEY, null);
}
function clearUser() { clearSession(); } // kept for older callers

/* ---------- authenticated API ---------- */
let _refreshPromise = null;
async function refreshSession() {
  const sess = getSession();
  if (!sess || !sess.refresh_token) return false;
  if (_refreshPromise) return _refreshPromise;
  _refreshPromise = (async () => {
    try {
      const res = await fetch("/api/auth/refresh", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: sess.refresh_token }),
      });
      if (!res.ok) return false;
      const data = await res.json();
      if (!data || !data.session || !data.session.access_token) return false;
      setSession(data);
      return true;
    } catch (err) {
      return false;
    } finally {
      _refreshPromise = null;
    }
  })();
  return _refreshPromise;
}

function _loginUrlForPage() {
  const path = location.pathname;
  const marker = "/pages/";
  const idx = path.indexOf(marker);
  const rel = idx >= 0 ? "../" + path.slice(idx + marker.length) : "../capture/Capture.html";
  return "../login-signup/LoginSignUp.html?next=" + encodeURIComponent(rel);
}
function handleAuthFailure() {
  clearSession();
  if (!location.pathname.endsWith("/LoginSignUp.html")) location.replace(_loginUrlForPage());
}

function _apiError(data, res) {
  let msg = data && (data.detail || data.error || data.message);
  if (Array.isArray(msg)) msg = msg.map((m) => (m && m.msg) || String(m)).join(" ");
  if (msg && typeof msg === "object") msg = msg.message || "";
  return new Error(msg || `Request failed (${res.status})`);
}

async function _fetchWithAuth(url, options = {}, auth = true, allowRefresh = true) {
  const { token, ...fetchOpts } = options;
  const headers = new Headers(fetchOpts.headers || {});
  let body = fetchOpts.body;
  if (body && typeof body === "object" && !(body instanceof FormData) && !(body instanceof Blob) && !(body instanceof URLSearchParams)) {
    if (!headers.has("Content-Type")) headers.set("Content-Type", "application/json");
    body = JSON.stringify(body);
  }
  const authToken = token !== undefined ? token : (auth ? (getSession() || {}).access_token : null);
  if (authToken) headers.set("Authorization", `Bearer ${authToken}`);

  let res;
  try {
    res = await fetch(url, { ...fetchOpts, headers, body });
  } catch (err) {
    throw new Error("Could not reach the BumbleLens server. Is server.py still running?");
  }
  if (res.status === 401 && auth && allowRefresh && token === undefined) {
    const refreshed = await refreshSession();
    if (refreshed) return _fetchWithAuth(url, options, true, false);
  }
  return res;
}

async function apiJson(url, options = {}) {
  const { auth = true, token, ...rest } = options;
  const res = await _fetchWithAuth(url, { ...rest, token }, auth);
  if (res.status === 401 && auth && token === undefined) {
    handleAuthFailure();
    throw new Error("Please log in to continue.");
  }
  let data = null;
  const text = await res.text();
  if (text) { try { data = JSON.parse(text); } catch (err) { /* non-JSON body */ } }
  if (!res.ok) throw _apiError(data, res);
  return data;
}

async function apiDownload(url, filename) {
  const res = await _fetchWithAuth(url, {}, true);
  if (res.status === 401) {
    handleAuthFailure();
    throw new Error("Please log in to continue.");
  }
  if (!res.ok) {
    let data = null;
    try { data = await res.json(); } catch (err) { /* ignore */ }
    throw _apiError(data, res);
  }
  const blob = await res.blob();
  const objectUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(objectUrl), 1500);
}

function refreshUser() {
  if (!getSession()) return Promise.resolve(null);
  return apiJson("/api/auth/me").then((data) => {
    if (!data || !data.user) return null;
    const prev = getUser();
    const next = setUser(data.user);
    if (prev && prev.role !== next.role) location.reload();
    return next;
  }).catch(() => null);
}

async function logout() {
  const sess = getSession();
  try {
    if (sess && sess.access_token) {
      await fetch("/api/auth/logout", { method: "POST", headers: { Authorization: `Bearer ${sess.access_token}` } });
    }
  } catch (err) { /* clear locally either way */ }
  clearSession();
  location.href = "../landing-page/LandingPage.html";
}

function requireAuth(next = "../capture/Capture.html") {
  const user = getUser();
  if (!user) {
    location.replace("../login-signup/LoginSignUp.html?next=" + encodeURIComponent(next));
    return null;
  }
  refreshUser(); // validates the token + picks up role changes
  return user;
}
function initials(name) {
  const parts = String(name || "H").trim().split(/\s+/).filter(Boolean);
  const letters = (parts[0]?.[0] || "H") + (parts.length > 1 ? parts[parts.length - 1][0] : "");
  return letters.toUpperCase().slice(0, 2);
}
function avatarHtml(user, cls = "avatar") {
  return `<span class="${cls}" aria-hidden="true">${esc(initials(user && user.name))}</span>`;
}

/* ---------- nav ---------- */
function mountNav(active) {
  const host = document.getElementById("appNav");
  const user = getUser();
  if (!host || !user) return;
  const links = [
    { id: "capture", label: "Capture", icon: "camera", href: "../capture/Capture.html" },
    { id: "history", label: "Album", icon: "album", href: "../history/History.html" },
    { id: "analytics", label: "Analytics", icon: "chart", href: "../analytics/PersonalAnalytics.html" },
  ];
  if (user.role === "admin") links.push({ id: "admin", label: "Admin", icon: "shield", href: "../admin-panel/AdminPanel.html" });
  const linkHtml = (l) => `<a class="nav-link${l.id === active ? " is-active" : ""}" href="${l.href}"${l.id === active ? ' aria-current="page"' : ""}>${icon(l.icon)}<span>${l.label}</span></a>`;

  host.innerHTML = `
    <div class="topbar-wrap">
      <nav class="topbar" aria-label="Primary">
        <a class="brand" href="../landing-page/LandingPage.html" aria-label="BumbleLens home">${BRAND_MARK}<span class="brand-name">BumbleLens</span></a>
        <div class="nav-links">${links.map(linkHtml).join("")}</div>
        <div class="nav-right">
          <div class="user-menu">
            <button type="button" class="user-btn" id="userBtn" aria-haspopup="menu" aria-expanded="false" aria-controls="userDropdown">
              ${avatarHtml(user)}<span class="user-name">${esc(user.name)}</span>${icon("chevron")}
            </button>
            <div class="user-dropdown" id="userDropdown" role="menu" hidden>
              <a href="../profile/Profile.html" role="menuitem">${icon("user")} Profile</a>
              <button type="button" id="logoutBtn" role="menuitem">${icon("logout")} Log out</button>
            </div>
          </div>
          <button type="button" class="icon-btn nav-burger" id="mobileMenuBtn" aria-label="Open menu" aria-haspopup="dialog">${icon("menu")}</button>
        </div>
      </nav>
    </div>
    <dialog class="modal mobile-menu" id="mobileMenu" aria-label="Menu">
      <div class="modal-box">
        <div class="modal-head" style="align-items:center;margin-bottom:4px">
          <a class="brand" href="../landing-page/LandingPage.html">${BRAND_MARK}<span class="brand-name">BumbleLens</span></a>
          <button type="button" class="icon-btn" id="mobileCloseBtn" aria-label="Close menu">${icon("close")}</button>
        </div>
        ${links.map(linkHtml).join("")}
        <div class="m-sep"></div>
        <a class="m-link" href="../profile/Profile.html">${icon("user")} Profile</a>
        <button type="button" class="m-link" id="mobileLogoutBtn">${icon("logout")} Log out</button>
      </div>
    </dialog>`;

  const btn = qs("#userBtn", host);
  const dd = qs("#userDropdown", host);
  btn.addEventListener("click", (e) => {
    e.stopPropagation();
    const open = dd.hidden;
    dd.hidden = !open;
    btn.setAttribute("aria-expanded", String(open));
  });
  if (!window.__blNavDocBound) {
    window.__blNavDocBound = true;
    document.addEventListener("click", (e) => {
      const menu = document.querySelector(".user-menu");
      if (menu && !menu.contains(e.target)) {
        const b = document.getElementById("userBtn"), d = document.getElementById("userDropdown");
        if (b && d) { b.setAttribute("aria-expanded", "false"); d.hidden = true; }
      }
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        const b = document.getElementById("userBtn"), d = document.getElementById("userDropdown");
        if (b && d) { b.setAttribute("aria-expanded", "false"); d.hidden = true; }
      }
    });
  }
  qs("#logoutBtn", host).addEventListener("click", (e) => { e.preventDefault(); logout(); });
  qs("#mobileLogoutBtn", host).addEventListener("click", (e) => { e.preventDefault(); logout(); });

  const menu = qs("#mobileMenu", host);
  qs("#mobileMenuBtn", host).addEventListener("click", () => menu.showModal());
  qs("#mobileCloseBtn", host).addEventListener("click", () => menu.close());
  menu.addEventListener("click", (e) => { if (e.target === menu) menu.close(); });
}

/* ---------- mood display builders ---------- */
function moodChipHtml(emotion) {
  const m = mood(emotion);
  return `<span class="mood-chip" style="--mood:${m.color}">${m.emoji} ${esc(cap(emotion || "unknown"))}</span>`;
}
function moodBarsHtml(allEmotions) {
  const entries = Object.entries(allEmotions || {})
    .filter(([k, v]) => k !== "unknown" && Number.isFinite(Number(v)))
    .sort((a, b) => Number(b[1]) - Number(a[1]));
  if (!entries.length) return "";
  return entries.map(([emo, raw], index) => {
    const m = mood(emo);
    const pct = Math.max(0, Math.min(100, Number(raw) || 0));
    return `<div class="bar-row${index === 0 ? " is-top" : ""}">
      <span class="bar-label"><span>${m.emoji}</span> ${esc(cap(emo))}</span>
      <div class="bar-track"><div class="bar-fill" style="width:${pct.toFixed(1)}%;background:${m.color}"></div></div>
      <span class="bar-pct">${Math.round(pct)}%</span>
    </div>`;
  }).join("");
}

/* ---------- dialogs ---------- */
function blConfirm({ title, message, confirmText = "Confirm", cancelText = "Cancel", danger = false, emoji = "🥺" }) {
  return new Promise((resolve) => {
    const old = document.getElementById("confirmDialog");
    if (old) old.remove();
    const dlg = document.createElement("dialog");
    dlg.id = "confirmDialog";
    dlg.className = "modal";
    dlg.innerHTML = `<div class="modal-box confirm-box">
      <div class="empty-emoji">${esc(emoji)}</div>
      <h2 class="modal-title">${esc(title)}</h2>
      <p class="muted" style="font-size:14px;line-height:1.55">${esc(message)}</p>
      <div class="modal-actions">
        <button type="button" class="btn btn-secondary" data-cancel>${esc(cancelText)}</button>
        <button type="button" class="btn ${danger ? "btn-danger-solid" : "btn-primary"}" data-ok>${esc(confirmText)}</button>
      </div>
    </div>`;
    document.body.appendChild(dlg);
    let settled = false;
    const done = (val) => { if (settled) return; settled = true; resolve(val); if (dlg.open) dlg.close(); };
    dlg.addEventListener("click", (e) => {
      if (e.target === dlg || e.target.closest("[data-cancel]")) done(false);
      if (e.target.closest("[data-ok]")) done(true);
    });
    dlg.addEventListener("cancel", (e) => { e.preventDefault(); done(false); });
    dlg.addEventListener("close", () => { if (!settled) resolve(false); dlg.remove(); });
    dlg.showModal();
  });
}

function openMemoryDialog(entry, { onDelete } = {}) {
  const old = document.getElementById("memoryDialog");
  if (old) old.remove();
  const m = mood(entry.dominant_emotion);
  const faces = Math.max(1, Number(entry.face_count) || 1);
  const owner = entry.user_email || entry.user_name
    ? `<p class="card-sub">By ${esc(entry.user_name || "Member")}${entry.user_email ? " · " + esc(entry.user_email) : ""}</p>`
    : "";
  const dlg = document.createElement("dialog");
  dlg.id = "memoryDialog";
  dlg.className = "modal modal-wide";
  dlg.innerHTML = `<div class="modal-box">
    <div class="modal-head">
      <div>
        <h2 class="modal-title">${m.emoji} ${esc(cap(entry.dominant_emotion || "unknown"))} · ${esc(m.label)}</h2>
        <p class="card-sub">${esc(fmtDateTime(entry.created_at))} · ${faces} ${faces === 1 ? "face" : "faces"} · ${Math.round(Number(entry.confidence) || 0)}% confidence</p>
        ${owner}
      </div>
      <button type="button" class="icon-btn" data-close aria-label="Close">${icon("close")}</button>
    </div>
    <div class="detail-photo"><img id="memoryDialogImg" src="${esc(entry.annotated_url || entry.image_url || "")}" alt="Analyzed memory"></div>
    <div class="bars">${moodBarsHtml(entry.all_emotions)}</div>
    <div class="modal-actions">
      ${onDelete ? `<button type="button" class="btn btn-danger" data-delete>${icon("trash")} Delete memory</button>` : ""}
      <button type="button" class="btn btn-secondary" data-close>Close</button>
    </div>
  </div>`;
  const img = qs("#memoryDialogImg", dlg);
  img.addEventListener("error", () => { if (entry.image_url && img.src !== entry.image_url) img.src = entry.image_url; });
  document.body.appendChild(dlg);
  dlg.addEventListener("click", (e) => {
    if (e.target === dlg || e.target.closest("[data-close]")) dlg.close();
    if (e.target.closest("[data-delete]")) { dlg.close(); if (onDelete) onDelete(entry); }
  });
  dlg.addEventListener("close", () => dlg.remove(), { once: true });
  dlg.showModal();
}

/* ---------- misc ---------- */
function setBusy(btn, busy, busyText) {
  if (!btn) return;
  if (busy) {
    btn.dataset.label = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = busyText || btn.innerHTML;
  } else {
    btn.disabled = false;
    if (btn.dataset.label) { btn.innerHTML = btn.dataset.label; delete btn.dataset.label; }
  }
}