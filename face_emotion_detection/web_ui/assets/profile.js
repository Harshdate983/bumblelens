/* BumbleLens — Profile: Supabase account, album stats, edit display name and wipe. */
(function () {
  const user = requireAuth("../profile/Profile.html");
  if (!user) return;
  mountNav("profile");

  function joinedLabel(iso) {
    const d = new Date(String(iso || "") + "T00:00:00");
    if (isNaN(d.getTime())) return "recently";
    return d.toLocaleDateString(undefined, { month: "short", year: "numeric" });
  }

  function fillProfile() {
    const u = getUser() || user;
    qs("#profileAvatar").textContent = initials(u.name);
    qs("#profileName").textContent = u.name;
    qs("#profileEmail").textContent = u.email;
    qs("#profileRole").textContent = u.role === "admin" ? "👑 Owner" : "🌱 Member";
    qs("#profileJoined").textContent = "Joined " + joinedLabel(u.joined);
    qs("#editName").value = u.name;
    qs("#editEmail").value = u.email;
  }

  async function loadStats() {
    try {
      const [hist, an] = await Promise.all([
        apiJson("/api/history"),
        apiJson("/api/analytics?range=all"),
      ]);
      const entries = Array.isArray(hist.entries) ? hist.entries : [];
      qs("#pTotal").textContent = entries.length;
      if (Number(an.total) > 0) {
        const m = mood(an.top_mood);
        qs("#pTopMood").textContent = `${m.emoji} ${cap(an.top_mood)}`;
      } else {
        qs("#pTopMood").textContent = "–";
      }
      qs("#pLast").textContent = entries.length ? fmtDate(entries[0].created_at) : "–";
    } catch (err) {
      qs("#pTotal").textContent = "–";
      qs("#pTopMood").textContent = "–";
      qs("#pLast").textContent = "–";
    }
  }

  qs("#editName, #editEmail").forEach((el) => el.addEventListener("input", () => el.classList.remove("is-invalid")));

  /* edit display name (PATCH /api/profile) — email is read-only, set by Supabase */
  qs("#profileForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const err = qs("#profileError");
    err.hidden = true;
    const name = qs("#editName").value.trim();
    let msg = "";
    if (name.length < 2) {
      msg = "Pick a display name with at least 2 characters.";
      qs("#editName").classList.add("is-invalid");
    }
    if (msg) { err.textContent = msg; err.hidden = false; return; }

    const btn = qs("#profileSaveBtn");
    setBusy(btn, true, "Saving…");
    try {
      const data = await apiJson("/api/profile", { method: "PATCH", body: { name } });
      setUser(data.user || { ...getUser(), name });
      fillProfile();
      mountNav("profile");
      toast("Profile updated ✨", "ok");
    } catch (err) {
      qs("#profileError").textContent = (err && err.message) || "Couldn't save changes.";
      qs("#profileError").hidden = false;
    } finally {
      setBusy(btn, false);
    }
  });

  qs("#logoutBtn2").addEventListener("click", (e) => { e.preventDefault(); logout(); });

  qs("#wipeBtn").addEventListener("click", async () => {
    const ok = await blConfirm({
      emoji: "😭",
      title: "Delete all your data?",
      message: "Every saved snap, annotated photo and mood chart will be wiped from your private album forever. This can't be undone.",
      confirmText: "Yes, delete all",
      cancelText: "Nevermind",
      danger: true,
    });
    if (!ok) return;
    try {
      const res = await apiJson("/api/history", { method: "DELETE" });
      toast(`All ${Number(res.deleted || 0) || 0} memories deleted`, "ok");
      loadStats();
    } catch (err) {
      toast((err && err.message) || "Couldn't delete your data", "error");
    }
  });

  fillProfile();
  loadStats();
})();