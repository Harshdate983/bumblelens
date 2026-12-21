/* BumbleLens — login, sign up, demo, forgot password and reset (Supabase Auth). */
(function () {
  const params = new URLSearchParams(location.search);
  const nextParam = params.get("next");
  const dest = nextParam && /^\.\.\/[\w./-]+$/.test(nextParam) && !nextParam.includes("//")
    ? nextParam
    : "../capture/Capture.html";

  const tabsBar = qs(".auth-tabs");
  const tabs = qsa(".auth-tabs button");
  const loginForm = qs("#loginForm");
  const signupForm = qs("#signupForm");
  const recoverForm = qs("#recoverForm");
  const resetForm = qs("#resetForm");

  function hashParams() {
    const out = {};
    const hash = (location.hash || "").replace(/^#/, "");
    if (!hash) return out;
    new URLSearchParams(hash).forEach((value, key) => { out[key] = value; });
    return out;
  }
  const hash = hashParams();
  const recoveryToken = hash.type === "recovery" && hash.access_token ? hash.access_token : null;

  function clearErrors() {
    qsa(".form-error").forEach((el) => { el.hidden = true; el.textContent = ""; });
    qsa(".form-notice").forEach((el) => { el.hidden = true; el.textContent = ""; });
    qsa(".input").forEach((el) => el.classList.remove("is-invalid"));
  }
  function showError(id, msg) {
    const el = qs(id);
    el.textContent = msg;
    el.hidden = false;
  }
  function showNotice(id, msg) {
    const el = qs(id);
    el.textContent = msg;
    el.hidden = false;
  }
  function setActiveTab(name) {
    tabs.forEach((t) => {
      const on = t.dataset.tab === name;
      t.classList.toggle("is-active", on);
      t.setAttribute("aria-selected", String(on));
    });
  }
  function showView(view) {
    tabsBar.hidden = view === "recover" || view === "reset";
    loginForm.hidden = view !== "login";
    signupForm.hidden = view !== "signup";
    recoverForm.hidden = view !== "recover";
    resetForm.hidden = view !== "reset";
    if (view === "login" || view === "signup") setActiveTab(view);
    clearErrors();
  }
  function showTab(name) { showView(name === "signup" ? "signup" : "login"); }

  tabs.forEach((t) => t.addEventListener("click", () => showTab(t.dataset.tab)));

  const emailOk = (v) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v);

  qsa(".pass-toggle").forEach((btn) => btn.addEventListener("click", () => {
    const input = qs("#" + btn.dataset.for);
    const show = input.type === "password";
    input.type = show ? "text" : "password";
    btn.innerHTML = icon(show ? "eyeOff" : "eye");
    btn.setAttribute("aria-label", show ? "Hide password" : "Show password");
  }));

  qsa("[data-back-login]").forEach((btn) => btn.addEventListener("click", () => {
    history.replaceState(null, "", location.pathname + location.search);
    showTab("login");
  }));

  if (!getSession()) clearSession(); // drop old browser-only demo accounts
  if (!recoveryToken && getUser()) { location.replace(dest); return; }

  if (hash.error || hash.error_description) {
    showTab("login");
    showError("#loginError", String(hash.error_description || hash.error).replace(/\+/g, " "));
    history.replaceState(null, "", location.pathname + location.search);
  } else if (recoveryToken) {
    showView("reset");
  } else {
    showTab(params.get("tab") === "signup" ? "signup" : "login");
  }

  /* demo owner */
  qs("#demoBtn").addEventListener("click", async () => {
    clearErrors();
    const btn = qs("#demoBtn");
    setBusy(btn, true, "Opening demo…");
    try {
      const data = await apiJson("/api/auth/demo", { method: "POST", auth: false });
      setSession(data);
      toast(`Welcome back, ${data.user.name} 💛`, "ok");
      setTimeout(() => location.replace(dest), 250);
    } catch (err) {
      showError("#loginError", (err && err.message) || "Demo login isn't available right now.");
    } finally {
      setBusy(btn, false);
    }
  });

  /* log in */
  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearErrors();
    const email = qs("#loginEmail").value.trim().toLowerCase();
    const pass = qs("#loginPass").value;
    let bad = false;
    if (!emailOk(email)) { qs("#loginEmail").classList.add("is-invalid"); bad = true; }
    if (!pass) { qs("#loginPass").classList.add("is-invalid"); bad = true; }
    if (bad) {
      showError("#loginError", "Enter a valid email and your password.");
      return;
    }
    const btn = qs("#loginSubmit");
    setBusy(btn, true, "Logging in…");
    try {
      const data = await apiJson("/api/auth/login", {
        method: "POST",
        body: { email, password: pass },
        auth: false,
      });
      setSession(data);
      toast(`Welcome back, ${data.user.name} 💛`, "ok");
      setTimeout(() => location.replace(dest), 250);
    } catch (err) {
      showError("#loginError", (err && err.message) || "Couldn't log in. Please try again.");
    } finally {
      setBusy(btn, false);
    }
  });

  /* sign up */
  signupForm.addEventListener("submit", async (e) => {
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

    const btn = qs("#signupSubmit");
    setBusy(btn, true, "Creating account…");
    try {
      const data = await apiJson("/api/auth/signup", {
        method: "POST",
        body: { name, email, password: pass },
        auth: false,
      });
      if (data.needs_confirmation) {
        showTab("login");
        qs("#loginEmail").value = email;
        showNotice("#loginNotice", data.message || "Check your inbox to confirm your email, then log in.");
        toast("Check your email to confirm your account ✉️", "ok");
        return;
      }
      setSession(data);
      toast(`Welcome to BumbleLens, ${data.user.name} ✨`, "ok");
      setTimeout(() => location.replace(dest), 250);
    } catch (err) {
      showError("#signupError", (err && err.message) || "Couldn't create your account. Please try again.");
    } finally {
      setBusy(btn, false);
    }
  });

  /* forgot password */
  qs("#forgotBtn").addEventListener("click", () => {
    showView("recover");
    const typed = qs("#loginEmail").value.trim().toLowerCase();
    if (typed) qs("#recoverEmail").value = typed;
  });

  recoverForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearErrors();
    const email = qs("#recoverEmail").value.trim().toLowerCase();
    if (!emailOk(email)) {
      qs("#recoverEmail").classList.add("is-invalid");
      showError("#recoverError", "That email doesn't look right — check it once more.");
      return;
    }
    const btn = qs("#recoverSubmit");
    setBusy(btn, true, "Sending link…");
    try {
      const data = await apiJson("/api/auth/recover", {
        method: "POST",
        body: { email },
        auth: false,
      });
      showNotice("#recoverNotice", data.message || "If that email has an account, a reset link is on its way.");
      toast("Password reset email sent ✉️", "ok");
      recoverForm.reset();
    } catch (err) {
      showError("#recoverError", (err && err.message) || "Couldn't send the reset email. Please try again.");
    } finally {
      setBusy(btn, false);
    }
  });

  /* set new password from recovery link */
  resetForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearErrors();
    const pass = qs("#resetPass").value;
    const pass2 = qs("#resetPass2").value;
    let msg = "";
    if (pass.length < 6) { qs("#resetPass").classList.add("is-invalid"); msg = "Use a password of at least 6 characters."; }
    else if (pass !== pass2) { qs("#resetPass2").classList.add("is-invalid"); msg = "Those two passwords don't match."; }
    if (msg) { showError("#resetError", msg); return; }

    const btn = qs("#resetSubmit");
    setBusy(btn, true, "Updating…");
    try {
      await apiJson("/api/auth/update-password", {
        method: "POST",
        body: { password: pass },
        token: recoveryToken,
      });
      history.replaceState(null, "", location.pathname + location.search);
      showTab("login");
      qs("#loginNotice").textContent = "Password updated. Log in with your new password.";
      qs("#loginNotice").hidden = false;
      toast("Password updated — you can log in now 🔐", "ok");
    } catch (err) {
      showError("#resetError", (err && err.message) || "That reset link expired — request a new one.");
    } finally {
      setBusy(btn, false);
    }
  });
})();