/* BumbleLens — login / sign up (local demo account stored in this browser). */
(function () {
  const params = new URLSearchParams(location.search);
  const nextParam = params.get("next");
  const dest = nextParam && /^\.\.\/[\w./-]+$/.test(nextParam) && !nextParam.includes("//")
    ? nextParam
    : "../capture/Capture.html";

  if (getUser()) { location.replace(dest); return; }

  const tabs = qsa(".auth-tabs button");
  const loginForm = qs("#loginForm");
  const signupForm = qs("#signupForm");

  function clearErrors() {
    qsa(".form-error").forEach((el) => { el.hidden = true; el.textContent = ""; });
    qsa(".input").forEach((el) => el.classList.remove("is-invalid"));
  }
  function showTab(name) {
    const isLogin = name !== "signup";
    tabs.forEach((t) => {
      const on = t.dataset.tab === (isLogin ? "login" : "signup");
      t.classList.toggle("is-active", on);
      t.setAttribute("aria-selected", String(on));
    });
    loginForm.hidden = !isLogin;
    signupForm.hidden = isLogin;
    clearErrors();
  }
  tabs.forEach((t) => t.addEventListener("click", () => showTab(t.dataset.tab)));
  showTab(params.get("tab") === "signup" ? "signup" : "login");

  const emailOk = (v) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v);
  const today = () => dateKey(new Date());
  function nameFromEmail(email) {
    const local = email.split("@")[0].replace(/[._-]+/g, " ").trim();
    return local.split(/\s+/).filter(Boolean).map(cap).join(" ").slice(0, 24) || "Honey";
  }
  function showError(id, msg) {
    const el = qs(id);
    el.textContent = msg;
    el.hidden = false;
  }

  qsa(".pass-toggle").forEach((btn) => btn.addEventListener("click", () => {
    const input = qs("#" + btn.dataset.for);
    const show = input.type === "password";
    input.type = show ? "text" : "password";
    btn.innerHTML = icon(show ? "eyeOff" : "eye");
    btn.setAttribute("aria-label", show ? "Hide password" : "Show password");
  }));

  // Demo owner account
  qs("#demoBtn").addEventListener("click", () => {
    setUser({ name: "Honey", email: "honey@bumblelens.app", role: "admin", joined: today() });
    toast("Welcome back, Honey 💛", "ok");
    setTimeout(() => location.replace(dest), 300);
  });

  loginForm.addEventListener("submit", (e) => {
    e.preventDefault();
    clearErrors();
    const email = qs("#loginEmail").value.trim().toLowerCase();
    const pass = qs("#loginPass").value;
    let bad = false;
    if (!emailOk(email)) { qs("#loginEmail").classList.add("is-invalid"); bad = true; }
    if (pass.length < 4) { qs("#loginPass").classList.add("is-invalid"); bad = true; }
    if (bad) { showError("#loginError", "Enter a valid email and a password of at least 4 characters."); return; }

    const isOwner = email.startsWith("honey");
    setUser({
      name: isOwner ? "Honey" : nameFromEmail(email),
      email,
      role: isOwner ? "admin" : "user",
      joined: today(),
    });
    toast("Welcome back, cutie 💛", "ok");
    setTimeout(() => location.replace(dest), 300);
  });

  signupForm.addEventListener("submit", (e) => {
    e.preventDefault();
    clearErrors();
    const name = qs("#suName").value.trim();
    const email = qs("#suEmail").value.trim().toLowerCase();
    const pass = qs("#suPass").value;
    const pass2 = qs("#suPass2").value;
    let msg = "";
    if (name.length < 2) { qs("#suName").classList.add("is-invalid"); msg = "Pick a display name with at least 2 characters."; }
    else if (!emailOk(email)) { qs("#suEmail").classList.add("is-invalid"); msg = "That email doesn't look right — check it once more."; }
    else if (pass.length < 6) { qs("#suPass").classList.add("is-invalid"); msg = "Use a password of at least 6 characters."; }
    else if (pass !== pass2) { qs("#suPass2").classList.add("is-invalid"); msg = "Those two passwords don't match."; }
    if (msg) { showError("#signupError", msg); return; }

    setUser({ name, email, role: "user", joined: today() });
    toast("Welcome to BumbleLens, " + name + " ✨", "ok");
    setTimeout(() => location.replace(dest), 300);
  });
})();
