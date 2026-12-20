/* BumbleLens — Admin overview: real logs, model health and global mood mix for this local instance. */
(function () {
  const user = requireAuth("../admin-panel/AdminPanel.html");
  if (!user) return;
  mountNav("admin");

  if (user.role !== "admin") {
    qs("#adminBody").hidden = true;
    qs("#adminDenied").hidden = false;
    qs("#refreshBtn").hidden = true;
    return;
  }

  const body = qs("#adminBody");
  const tbody = qs("#adLogBody");
  let entries = [];
  let healthTimer = null;

  function setModelPill(health) {
    const el = qs("#adModel"), sub = qs("#adModelSub");
    if (!health) {
      el.innerHTML = '<span class="status-dot is-off"></span> Offline';
      sub.textContent = "Couldn't reach the server";
    } else if (health.model_ready) {
      el.innerHTML = '<span class="status-dot"></span> Ready';
      sub.textContent = "DeepFace emotion model loaded";
    } else {
      el.innerHTML = '<span class="status-dot is-warn"></span> Warming up';
      sub.textContent = "Model loads on the first scan";
    }
  }

  async function loadHealth() {
    clearTimeout(healthTimer);
    let health = null;
    try { health = await apiJson("/api/health"); } catch (err) { health = null; }
    setModelPill(health);
    if (health && !health.model_ready) healthTimer = setTimeout(loadHealth, 4000);
  }

  async function deleteEntry(entry) {
    const ok = await blConfirm({
      emoji: "🥺",
      title: "Delete this log?",
      message: `${cap(entry.dominant_emotion || "This")} from ${fmtDateTime(entry.created_at)} will be removed from the album and all charts.`,
      confirmText: "Delete",
      cancelText: "Keep it",
      danger: true,
    });
    if (!ok) return;
    try {
      await apiJson(`/api/history/${encodeURIComponent(entry.id)}`, { method: "DELETE" });
      toast("Log deleted", "ok");
      load();
    } catch (err) {
      toast((err && err.message) || "Couldn't delete that log", "error");
    }
  }

  async function load() {
    const btn = qs("#refreshBtn");
    btn.disabled = true;
    try {
      const [hist, an] = await Promise.all([
        apiJson("/api/history"),
        apiJson("/api/analytics?range=all"),
      ]);
      entries = Array.isArray(hist.entries) ? hist.entries : [];
      body.hidden = false;

      // Stats
      qs("#adTotal").textContent = entries.length;
      qs("#adTotalSub").textContent = entries.length ? `latest ${fmtDateTime(entries[0].created_at)}` : "no snaps yet";
      const faces = entries.reduce((sum, e) => sum + Math.max(1, Number(e.face_count) || 0), 0);
      qs("#adFaces").textContent = faces;
      qs("#adFacesSub").textContent = entries.length ? "saved from analyzed photos" : "waiting for the first face";
      if (entries.length && Number(an.total) > 0) {
        const m = mood(an.top_mood);
        qs("#adMood").innerHTML = `<span class="stat-emoji" aria-hidden="true">${m.emoji}</span> ${esc(cap(an.top_mood))}`;
        qs("#adMoodSub").textContent = `${Math.round((Number(an.top_n) || 0) / Math.max(1, an.total) * 100)}% of all snaps`;
      } else {
        qs("#adMood").textContent = "–";
        qs("#adMoodSub").textContent = "no moods yet";
      }

      // Logs table
      tbody.innerHTML = entries.slice(0, 12).map((e) => {
        const m = mood(e.dominant_emotion);
        return `<tr data-id="${esc(e.id)}" tabindex="0" style="cursor:pointer" aria-label="Inspect ${esc(cap(e.dominant_emotion || "unknown"))} log from ${esc(fmtDateTime(e.created_at))}">
          <td><img class="log-thumb" src="${esc(e.annotated_url || e.image_url || "")}" data-fallback="${esc(e.image_url || "")}" alt="" loading="lazy"></td>
          <td><span class="mood-chip" style="--mood:${m.color}">${m.emoji} ${esc(cap(e.dominant_emotion || "unknown"))}</span></td>
          <td>${Math.round(Number(e.confidence) || 0)}%</td>
          <td>${Math.max(1, Number(e.face_count) || 1)}</td>
          <td>${esc(fmtDateTime(e.created_at))}</td>
        </tr>`;
      }).join("");
      qsa("img[data-fallback]", tbody).forEach((img) => {
        img.addEventListener("error", () => {
          const fb = img.dataset.fallback;
          if (fb && img.getAttribute("src") !== fb) img.src = fb;
        }, { once: true });
      });
      qs("#adLogEmpty").hidden = entries.length > 0;
      qs("#adTableWrap").hidden = entries.length === 0;
      qs("#adLogCount").textContent = entries.length > 12 ? `showing 12 of ${entries.length}` : `${entries.length} total`;

      // Global mix
      const mix = qs("#adMix");
      if (Number(an.total) > 0 && Array.isArray(an.donut)) {
        mix.innerHTML = an.donut.map((d) => {
          const m = mood(d.emotion);
          return `<div class="mix-row">
            <span class="bar-label"><span>${m.emoji}</span> ${esc(cap(d.emotion))}</span>
            <div class="bar-track"><div class="bar-fill" style="width:${Number(d.pct).toFixed(1)}%;background:${m.color}"></div></div>
            <span class="bar-pct">${Number(d.pct).toFixed(0)}%</span>
          </div>`;
        }).join("");
      } else {
        mix.innerHTML = '<p class="muted" style="font-size:13.5px;line-height:1.55">No emotion data yet — the mix will appear after the first scan.</p>';
      }

      loadHealth();
    } catch (err) {
      toast((err && err.message) || "Couldn't load admin data", "error");
    } finally {
      btn.disabled = false;
    }
  }

  function findEntry(id) { return entries.find((e) => e.id === id); }

  tbody.addEventListener("click", (e) => {
    const row = e.target.closest("tr[data-id]");
    if (!row) return;
    const entry = findEntry(row.dataset.id);
    if (entry) openMemoryDialog(entry, { onDelete: deleteEntry });
  });
  tbody.addEventListener("keydown", (e) => {
    if (e.key !== "Enter" && e.key !== " ") return;
    const row = e.target.closest("tr[data-id]");
    if (!row) return;
    e.preventDefault();
    const entry = findEntry(row.dataset.id);
    if (entry) openMemoryDialog(entry, { onDelete: deleteEntry });
  });

  qs("#refreshBtn").addEventListener("click", load);
  load();
})();
