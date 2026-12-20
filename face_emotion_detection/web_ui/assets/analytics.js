/* BumbleLens — Analytics: stats, donut, daily mood flow and weekday insights from real scans. */
(function () {
  const user = requireAuth("../analytics/PersonalAnalytics.html");
  if (!user) return;
  mountNav("analytics");

  const RANGE_LABEL = { "7": "the last 7 days", "30": "the last 30 days", "all": "all time" };
  const body = qs("#analyticsBody");
  const loading = qs("#loadingState");
  const empty = qs("#emptyState");
  const errBox = qs("#errorState");
  const state = { range: "all" };
  let reqSeq = 0;

  function setRangeUI() {
    qsa("#rangeSeg button").forEach((b) => {
      const on = b.dataset.range === state.range;
      b.classList.toggle("is-active", on);
      b.setAttribute("aria-pressed", String(on));
    });
  }

  function showEmpty(data) {
    loading.hidden = true;
    body.hidden = true;
    errBox.hidden = true;
    empty.hidden = false;
    const btn = qs("#emptyActionBtn");
    if (!data.has_any) {
      qs("#emptyEmoji").textContent = "📊";
      qs("#emptyTitle").textContent = "No mood data yet";
      qs("#emptyText").textContent = "Take your first snap and your mood charts will bloom here.";
      btn.textContent = "Open camera";
      btn.dataset.action = "capture";
    } else {
      qs("#emptyEmoji").textContent = "🗓️";
      qs("#emptyTitle").textContent = "No snaps in this range";
      qs("#emptyText").textContent = `You have memories in your album, just none in ${RANGE_LABEL[state.range] || "this range"}. Try all time.`;
      btn.textContent = "Show all time";
      btn.dataset.action = "all";
    }
  }

  function render(data) {
    // Stats
    qs("#statTotal").textContent = data.total;
    qs("#statTotalSub").textContent = data.this_week
      ? `${data.this_week} in the last 7 days`
      : `across ${RANGE_LABEL[data.range] || "this range"}`;
    const topMood = String(data.top_mood || "unknown").toLowerCase();
    const tm = mood(topMood);
    qs("#statMood").innerHTML = `<span class="stat-emoji" aria-hidden="true">${tm.emoji}</span> ${esc(cap(topMood))}`;
    qs("#statMoodSub").textContent = `${Math.round((Number(data.top_n) || 0) / Math.max(1, data.total) * 100)}% of snaps in this range`;
    qs("#statConf").textContent = `${Math.round(Number(data.avg_confidence) || 0)}%`;
    qs("#statConfSub").textContent = "average match score per snap";
    const streak = Number(data.streak) || 0;
    qs("#statStreak").textContent = `${streak} ${streak === 1 ? "day" : "days"}`;
    qs("#statStreakSub").textContent = "best daily snapping streak";

    // Donut
    const R = 46;
    const C = 2 * Math.PI * R;
    const donut = Array.isArray(data.donut) ? data.donut : [];
    let offset = 0;
    const segs = donut.map((d) => {
      const m = mood(d.emotion);
      const len = (Number(d.pct) || 0) / 100 * C;
      const gap = donut.length > 1 ? Math.min(2.6, len * 0.25) : 0;
      const dash = Math.max(0, len - gap);
      const seg = `<circle cx="60" cy="60" r="${R}" fill="none" stroke="${m.color}" stroke-width="13" stroke-dasharray="${dash.toFixed(2)} ${(C - dash).toFixed(2)}" stroke-dashoffset="${(-offset).toFixed(2)}"><title>${esc(cap(d.emotion))}: ${d.pct}% (${d.count})</title></circle>`;
      offset += len;
      return seg;
    }).join("");
    qs("#donutSvg").innerHTML = `<circle cx="60" cy="60" r="${R}" fill="none" stroke="rgba(255,255,255,0.07)" stroke-width="13"/>${segs}`;
    qs("#donutTotal").textContent = data.total;
    qs("#donutLegend").innerHTML = donut.map((d) => {
      const m = mood(d.emotion);
      return `<div class="legend-row">
        <span class="legend-dot" style="background:${m.color}"></span>
        <span class="legend-name">${m.emoji} ${esc(cap(d.emotion))}</span>
        <span class="legend-count">${d.count}</span>
        <span class="legend-pct">${Number(d.pct).toFixed(0)}%</span>
      </div>`;
    }).join("");

    // Mood flow (daily stacked bars, last 14 active days)
    const days = new Map();
    (data.timeline || []).forEach((p) => {
      const d = new Date(p.time);
      if (isNaN(d.getTime())) return;
      const key = dateKey(d);
      if (!days.has(key)) days.set(key, { date: d, total: 0, counts: {} });
      const bucket = days.get(key);
      const emo = String(p.emotion || "unknown").toLowerCase();
      bucket.total += 1;
      bucket.counts[emo] = (bucket.counts[emo] || 0) + 1;
    });
    const sorted = Array.from(days.entries()).sort((a, b) => a[0].localeCompare(b[0])).slice(-14);
    const flow = qs("#flowChart");
    if (!sorted.length) {
      flow.innerHTML = '<div class="chart-empty" style="flex:1">No timeline data in this range yet.</div>';
    } else {
      const max = Math.max(1, ...sorted.map(([, b]) => b.total));
      const todayKey = dateKey(new Date());
      flow.innerHTML = sorted.map(([key, b]) => {
        const h = Math.max(16, Math.round((b.total / max) * 150));
        const entries = Object.entries(b.counts).sort((x, y) => y[1] - x[1]);
        const segs = entries.map(([emo, n]) => `<span class="flow-seg" style="flex:${n} 1 0;background:${mood(emo).color}"></span>`).join("");
        const title = `${fmtDate(b.date)}: ${b.total} ${b.total === 1 ? "snap" : "snaps"} — ${entries.map(([emo, n]) => `${cap(emo)} ${n}`).join(", ")}`;
        return `<div class="flow-col" title="${esc(title)}">
          <div class="flow-area"><div class="flow-stack" style="height:${h}px">${segs}</div></div>
          <span class="flow-label${key === todayKey ? " is-today" : ""}">${esc(key === todayKey ? "Today" : fmtDate(b.date))}</span>
        </div>`;
      }).join("");
    }

    // Insights
    const ins = data.insights || {};
    const grid = qs("#insightsGrid");
    if (ins.best_day) {
      const same = ins.best_day === ins.worst_day;
      grid.innerHTML = `
        <article class="card insight">
          <div class="insight-emoji" aria-hidden="true">🎉</div>
          <div>
            <div class="insight-label">Happiest day</div>
            <strong>${esc(ins.best_day)}s are your brightest</strong>
            <p>${Math.round(Number(ins.best_conf) || 0)}% average confidence across ${esc(ins.best_day)} snaps.</p>
          </div>
        </article>
        <article class="card insight is-low">
          <div class="insight-emoji" aria-hidden="true">${same ? "📅" : "🍫"}</div>
          <div>
            <div class="insight-label">${same ? "Keep exploring" : "Snack-alert day"}</div>
            <strong>${same ? "Only " + esc(ins.best_day) + "s so far" : esc(ins.worst_day) + "s need snacks"}</strong>
            <p>${same
              ? "Take snaps on a few more weekdays to compare your moods across the week."
              : Math.round(Number(ins.worst_conf) || 0) + "% average confidence — keep the chocolate handy."}</p>
          </div>
        </article>`;
    } else {
      grid.innerHTML = "";
    }
  }

  async function load(range) {
    state.range = range;
    setRangeUI();
    const seq = ++reqSeq;
    loading.hidden = false;
    body.hidden = true;
    empty.hidden = true;
    errBox.hidden = true;
    try {
      const data = await apiJson("/api/analytics?range=" + encodeURIComponent(range));
      if (seq !== reqSeq) return;
      loading.hidden = true;
      if (!data.total) { showEmpty(data); return; }
      body.hidden = false;
      render(data);
    } catch (err) {
      if (seq !== reqSeq) return;
      loading.hidden = true;
      errBox.hidden = false;
      qs("#analyticsErrorText").textContent = (err && err.message) || "Please check the server and try again.";
    }
  }

  qs("#rangeSeg").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-range]");
    if (btn) load(btn.dataset.range);
  });
  qs("#retryBtn").addEventListener("click", () => load(state.range));
  qs("#emptyActionBtn").addEventListener("click", (e) => {
    if (e.currentTarget.dataset.action === "all") load("all");
    else location.href = "../capture/Capture.html";
  });

  setRangeUI();
  load("all");
})();
