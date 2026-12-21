/* BumbleLens — History (mood album): real saved scans, filters, search-less sort, delete, CSV export. */
(function () {
  const user = requireAuth("../history/History.html");
  if (!user) return;
  mountNav("history");

  const PAGE = 12;
  const state = { entries: [], filter: "all", sort: "newest", limit: PAGE, loaded: false };

  const grid = qs("#albumGrid");
  const loadingGrid = qs("#loadingGrid");
  const empty = qs("#emptyState");
  const errBox = qs("#errorState");
  const loadMoreBtn = qs("#loadMoreBtn");
  const countText = qs("#countText");

  const TRASH = '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16"/><path d="M9 7V4.5h6V7"/><path d="M6.5 7l.8 12a1.5 1.5 0 0 0 1.5 1.4h6.4a1.5 1.5 0 0 0 1.5-1.4l.8-12"/><path d="M10 11v5.5"/><path d="M14 11v5.5"/></svg>';

  function showSkeleton() {
    loadingGrid.innerHTML = Array.from({ length: 6 }, () => (
      '<div class="skeleton-card"><div class="sk-img skeleton"></div><div class="sk-line skeleton"></div><div class="sk-line short skeleton"></div></div>'
    )).join("");
    loadingGrid.hidden = false;
  }

  function renderFilters() {
    const counts = {};
    state.entries.forEach((e) => {
      const k = String(e.dominant_emotion || "unknown").toLowerCase();
      counts[k] = (counts[k] || 0) + 1;
    });
    const items = [{ key: "all", emoji: "✨", label: "All", count: state.entries.length }]
      .concat(MOOD_ORDER.map((k) => ({ key: k, emoji: mood(k).emoji, label: cap(k), count: counts[k] || 0 })));
    qs("#moodFilters").innerHTML = items.map((it) => (
      `<button type="button" class="filter-chip${it.key === state.filter ? " is-active" : ""}" data-filter="${it.key}" aria-pressed="${it.key === state.filter}">${it.emoji} ${esc(it.label)} <span class="filter-count">${it.count}</span></button>`
    )).join("");
  }

  function filtered() {
    let list = state.entries.slice();
    if (state.filter !== "all") {
      list = list.filter((e) => String(e.dominant_emotion || "").toLowerCase() === state.filter);
    }
    const ts = (e) => { const t = new Date(e.created_at).getTime(); return isNaN(t) ? 0 : t; };
    if (state.sort === "oldest") list.sort((a, b) => ts(a) - ts(b));
    else if (state.sort === "confidence") list.sort((a, b) => Number(b.confidence || 0) - Number(a.confidence || 0));
    else list.sort((a, b) => ts(b) - ts(a));
    return list;
  }

  function cardHtml(entry) {
    const m = mood(entry.dominant_emotion);
    const faces = Math.max(1, Number(entry.face_count) || 1);
    const emo = String(entry.dominant_emotion || "unknown").toLowerCase();
    const src = entry.annotated_url || entry.image_url || "";
    return `<article class="album-card" data-id="${esc(entry.id)}">
      <button type="button" class="album-thumb" data-view="${esc(entry.id)}" aria-label="View ${esc(cap(emo))} memory from ${esc(fmtDateTime(entry.created_at))}">
        <img src="${esc(src)}" data-fallback="${esc(entry.image_url || "")}" alt="${esc(cap(emo))} memory" loading="lazy">
        <span class="album-badge"><span class="mood-chip" style="--mood:${m.color}">${m.emoji} ${esc(cap(emo))}</span></span>
        <span class="album-score">${Math.round(Number(entry.confidence) || 0)}%</span>
      </button>
      <div class="album-body">
        <div class="album-meta">
          <strong>${esc(m.label)}</strong>
          <span>${esc(fmtDateTime(entry.created_at))} · ${faces} ${faces === 1 ? "face" : "faces"}</span>
        </div>
        <button type="button" class="icon-btn danger" data-del="${esc(entry.id)}" aria-label="Delete memory from ${esc(fmtDateTime(entry.created_at))}" title="Delete memory">${TRASH}</button>
      </div>
    </article>`;
  }

  function render() {
    if (!state.loaded) return;
    const list = filtered();
    const visible = list.slice(0, state.limit);
    const hasAny = state.entries.length > 0;

    countText.textContent = hasAny
      ? (state.filter === "all"
          ? `${state.entries.length} ${state.entries.length === 1 ? "memory" : "memories"}`
          : `${list.length} of ${state.entries.length} memories`)
      : "";

    grid.hidden = visible.length === 0;
    if (visible.length) {
      grid.innerHTML = visible.map(cardHtml).join("");
      qsa("img[data-fallback]", grid).forEach((img) => {
        img.addEventListener("error", () => {
          const fb = img.dataset.fallback;
          if (fb && img.getAttribute("src") !== fb) img.src = fb;
        }, { once: true });
      });
      qsa(".album-card", grid).forEach((card, i) => { card.style.animationDelay = `${Math.min(i, 8) * 35}ms`; });
    }

    empty.hidden = visible.length !== 0;
    if (!empty.hidden) {
      const isFiltered = hasAny && state.filter !== "all";
      qs("#emptyEmoji").textContent = isFiltered ? "🔍" : "📸";
      qs("#emptyTitle").textContent = isFiltered ? `No ${cap(state.filter)} memories yet` : "No photos yet";
      qs("#emptyText").textContent = isFiltered
        ? "Try another mood filter, or take a fresh snap to fill this space."
        : "Your mood album is waiting for its first memory. Strike a pose and Bumble will do the rest.";
      qs("#emptyActionBtn").textContent = isFiltered ? "Take a new snap" : "Open camera";
      qs("#clearFilterBtn").hidden = !isFiltered;
    }

    loadMoreBtn.hidden = list.length <= state.limit;
    loadMoreBtn.textContent = list.length > state.limit
      ? `Load more memories (${list.length - state.limit} left)`
      : "Load more memories";
  }

  async function load() {
    errBox.hidden = true;
    empty.hidden = true;
    grid.hidden = true;
    loadMoreBtn.hidden = true;
    countText.textContent = "Loading…";
    showSkeleton();
    try {
      const data = await apiJson("/api/history");
      state.entries = Array.isArray(data.entries) ? data.entries : [];
      state.loaded = true;
      if (state.filter !== "all" && !state.entries.some((e) => String(e.dominant_emotion || "").toLowerCase() === state.filter)) {
        state.filter = "all";
      }
      loadingGrid.hidden = true;
      loadingGrid.innerHTML = "";
      renderFilters();
      render();
    } catch (err) {
      loadingGrid.hidden = true;
      loadingGrid.innerHTML = "";
      countText.textContent = "";
      errBox.hidden = false;
      qs("#errorText").textContent = (err && err.message) || "Please check the server and try again.";
    }
  }

  async function deleteMemory(entry) {
    const ok = await blConfirm({
      emoji: "🥺",
      title: "Delete this memory?",
      message: `${cap(entry.dominant_emotion || "This")} from ${fmtDateTime(entry.created_at)} will be removed from your album for good.`,
      confirmText: "Delete",
      cancelText: "Keep it",
      danger: true,
    });
    if (!ok) return;
    try {
      await apiJson(`/api/history/${encodeURIComponent(entry.id)}`, { method: "DELETE" });
      state.entries = state.entries.filter((e) => e.id !== entry.id);
      if (state.filter !== "all" && !state.entries.some((e) => String(e.dominant_emotion || "").toLowerCase() === state.filter)) {
        state.filter = "all";
      }
      toast("Memory deleted", "ok");
      renderFilters();
      render();
    } catch (err) {
      toast((err && err.message) || "Couldn't delete that memory", "error");
    }
  }

  /* ---------- events ---------- */
  qs("#moodFilters").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-filter]");
    if (!btn) return;
    state.filter = btn.dataset.filter;
    state.limit = PAGE;
    renderFilters();
    render();
  });
  qs("#sortSelect").addEventListener("change", (e) => { state.sort = e.target.value; state.limit = PAGE; render(); });
  loadMoreBtn.addEventListener("click", () => { state.limit += PAGE; render(); });
  qs("#clearFilterBtn").addEventListener("click", () => { state.filter = "all"; state.limit = PAGE; renderFilters(); render(); });
  qs("#retryBtn").addEventListener("click", load);
  qs("#exportBtn").addEventListener("click", async (e) => {
    if (!state.entries.length) { e.preventDefault(); toast("Nothing to export yet — take your first snap!", "error"); return; }
    try {
      await apiDownload("/api/history/export.csv", "emotion_history.csv");
    } catch (err) {
      toast((err && err.message) || "Couldn't export your album.", "error");
    }
  });
  grid.addEventListener("click", (e) => {
    const del = e.target.closest("[data-del]");
    const view = e.target.closest("[data-view]");
    const id = del ? del.dataset.del : view ? view.dataset.view : null;
    if (!id) return;
    const entry = state.entries.find((en) => en.id === id);
    if (!entry) return;
    if (del) deleteMemory(entry);
    else openMemoryDialog(entry, { onDelete: deleteMemory });
  });

  load();
})();
