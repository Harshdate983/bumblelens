/* BumbleLens — Admin panel: all users, all logs, global mix (Supabase backend). */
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

  const userBody = qs("#adUserBody");
  const logBody = qs("#adLogBody");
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

  function roleChipHtml(role) {
    const isAdmin = role === "admin";
    const bg = isAdmin ? "rgba(255,143,199,0.12)" : "rgba(124,227,255,0.12)";
    const fg = isAdmin ? "#ff8fc7" : "#7de3ff";
    return `<span class="chip" style="display:inline-block;background:${bg};color:${fg}">${isAdmin ? "👑 Admin" : "🌱 User"}</span>`;
  }

  async function deleteEntry(entry) {
    const ok = await blConfirm({
      emoji: "🥺",
      title: "Delete this log?",
      message: `${cap(entry.dominant_emotion || "This")} from ${fmtDateTime(entry.created_at)} will be removed from all albums and charts.`,
      confirmText: "Delete",
      cancelText: "Keep it",
      danger: true,
    });
    if (!ok) return;
    try {
      await apiJson(`/api/admin/logs/${encodeURIComponent(entry.id)}`, { method: "DELETE" });
      toast("Log deleted", "ok");
      load();
    } catch (err) {
      toast((err && err.message) || "Couldn't delete that log", "error");
    }
  }

  async function changeRole(targetId, targetName, newRole) {
    if (targetId === user.id) {
      toast("You can't change your own role — ask another admin.", "error");
      return;
    }
    const verb = newRole === "admin" ? "Promote" : "Demote";
    const ok = await blConfirm({
      emoji: "🎭",
      title: `${verb} ${esc(targetName)}?`,
      message: `Set ${esc(targetName)} to ${newRole === "admin" ? "admin" : "user"}? They will ${newRole === "admin" ? "gain" : "lose"} access to the admin panel.`,
      confirmText: `${verb} now`,
      cancelText: "Cancel",
      danger: newRole === "admin",
    });
    if (!ok) return;
    try {
      const data = await apiJson(`/api/admin/users/${encodeURIComponent(targetId)}/role`, {
        method: "PATCH",
        body: { role: newRole },
      });
      toast(`${esc(targetName)} is now a ${data.user.role}.`, "ok");
      load();
    } catch (err) {
      toast((err && err.message) || "Couldn't change that role.", "error");
    }
  }

  async function load() {
    const btn = qs("#refreshBtn");
    btn.disabled = true;
    try {
      const data = await apiJson("/api/admin/overview");
      qs("#adminBody").hidden = false;

      // Stats
      qs("#adTotalUsers").textContent = data.total_users ?? 0;
      qs("#adTotalLogs").textContent = data.total_logs ?? 0;
      qs("#adTotalFaces").textContent = data.total_faces ?? 0;

      // Users table
      const users = Array.isArray(data.users) ? data.users : [];
      userBody.innerHTML = users.map((u) => {
        const isSelf = u.id === user.id;
        return `<tr data-id="${esc(u.id)}"${isSelf ? ' title="Your own account"' : ""}>
          <td><span class="avatar" aria-hidden="true">${esc(initials(u.name || "U"))}</span></td>
          <td>${esc(u.name || "User")}</td>
          <td>${esc(u.email || "")}</td>
          <td>${roleChipHtml(u.role)}</td>
          <td>
            <button class="btn btn-secondary btn-sm" data-id="${esc(u.id)}" data-name="${esc(u.name || "User")}" data-role="${u.role}"${isSelf ? " disabled" : ""}>
              ${u.role === "admin" ? "Demote" : "Promote"}
            </button>
          </td>
        </tr>`;
      }).join("");
      qs("#adUserEmpty").hidden = users.length > 0;

      // Logs table (all accounts)
      entries = Array.isArray(data.entries) ? data.entries : [];
      logBody.innerHTML = entries.map((e) => {
        const m = mood(e.dominant_emotion);
        const ownerName = esc(e.user_name || "Member");
        const ownerEmail = e.user_email ? ` · ${esc(e.user_email)}` : "";
        return `<tr data-id="${esc(e.id)}" tabindex="0" style="cursor:pointer" aria-label="Inspect ${esc(cap(e.dominant_emotion || "unknown"))} log from ${esc(fmtDateTime(e.created_at))}">
          <td><img class="log-thumb" src="${esc(e.annotated_url || e.image_url || "")}" data-fallback="${esc(e.image_url || "")}" alt="" loading="lazy"></td>
          <td><span class="mood-chip" style="--mood:${m.color}">${m.emoji} ${esc(cap(e.dominant_emotion || "unknown"))}</span></td>
          <td>${Math.round(Number(e.confidence) || 0)}%</td>
          <td>${Math.max(1, Number(e.face_count) || 1)}</td>
          <td>${ownerName}${ownerEmail}</td>
          <td>${esc(fmtDateTime(e.created_at))}</td>
          <td>
            <button class="btn btn-secondary btn-sm" data-view="${esc(e.id)}">Inspect</button>
            <button class="btn btn-danger btn-sm" data-del="${esc(e.id)}">Delete</button>
          </td>
        </tr>`;
      }).join("");
      qsa("img[data-fallback]", logBody).forEach((img) => {
        img.addEventListener("error", () => {
          const fb = img.dataset.fallback;
          if (fb && img.getAttribute("src") !== fb) img.src = fb;
        }, { once: true });
      });
      qs("#adLogEmpty").hidden = entries.length > 0;
      qs("#adTableWrap").hidden = entries.length === 0;
      qs("#adLogCount").textContent = entries.length > 0 ? `${entries.length} total` : "no logs";

      // Global mix
      const mix = qs("#adMix");
      const an = data.analytics || {};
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

  // Users table: promote/demote
  userBody.addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-id][data-role]");
    if (!btn) return;
    changeRole(btn.dataset.id, btn.dataset.name, btn.dataset.role === "admin" ? "user" : "admin");
  });

  // Logs table: inspect or delete
  logBody.addEventListener("click", (e) => {
    const viewBtn = e.target.closest("button[data-view]");
    const delBtn = e.target.closest("button[data-del]");
    const row = e.target.closest("tr[data-id]");
    if (!row) return;
    const entry = entries.find((en) => en.id === row.dataset.id);
    if (!entry) return;
    if (viewBtn) openMemoryDialog(entry, { onDelete: deleteEntry });
    if (delBtn) deleteEntry(entry);
  });
  logBody.addEventListener("keydown", (e) => {
    if (e.key !== "Enter" && e.key !== " ") return;
    const row = e.target.closest("tr[data-id]");
    if (!row) return;
    e.preventDefault();
    const entry = entries.find((en) => en.id === row.dataset.id);
    if (entry) openMemoryDialog(entry, { onDelete: deleteEntry });
  });

  qs("#refreshBtn").addEventListener("click", load);
  load();
})();
