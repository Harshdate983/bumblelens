/* BumbleLens — Capture page: live camera (HTTPS/localhost) or phone-camera fallback, real AI analysis. */
(function () {
  const user = requireAuth("../capture/Capture.html");
  if (!user) return;
  mountNav("capture");

  const $ = (id) => document.getElementById(id);
  const video = $("video");
  const shotPreview = $("shotPreview");
  const placeholder = $("placeholder");
  const placeholderTitle = $("placeholderTitle");
  const placeholderText = $("placeholderText");
  const placeholderActions = $("placeholderActions");
  const insecureNotice = $("insecureNotice");
  const cameraNotice = $("cameraNotice");
  const cameraNoticeTitle = $("cameraNoticeTitle");
  const cameraNoticeText = $("cameraNoticeText");
  const cameraBadge = $("cameraBadge");
  const cameraBadgeText = $("cameraBadgeText");
  const shutterBar = $("shutterBar");
  const shutterBtn = $("shutterBtn");
  const flipBtn = $("flipBtn");
  const uploadBtn = $("uploadBtn");
  const fallbackActions = $("fallbackActions");
  const cameraInput = $("cameraInput");
  const galleryInput = $("galleryInput");
  const resultCard = $("resultCard");
  const resultMeta = $("resultMeta");
  const states = {
    empty: $("emptyState"),
    loading: $("loadingState"),
    error: $("errorState"),
    result: $("resultState"),
  };

  const s = {
    stream: null,
    facing: "user",
    mode: "idle",          // idle | live | photo | fallback
    previewUrl: null,
    busy: false,
    secure: window.isSecureContext,
    hasGUM: !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia),
    requestId: 0,
    cameraWanted: false,
  };

  /* ---------- UI helpers ---------- */
  function setStatus(text, tone) {
    $("statusText").textContent = text;
    $("statusDot").className = "stage-dot" + (tone === "ok" ? "" : tone === "warn" ? " is-warn" : " is-off");
  }
  function setResultState(name) {
    Object.entries(states).forEach(([key, el]) => { el.hidden = key !== name; });
    resultMeta.hidden = name !== "result";
  }
  function showCameraNotice(title, text) {
    cameraNoticeTitle.textContent = title;
    cameraNoticeText.textContent = text;
    cameraNotice.hidden = false;
  }
  function scrollToResult() {
    if (window.matchMedia("(max-width: 980px)").matches) {
      setTimeout(() => resultCard.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
    }
  }
  function stopCamera() {
    if (s.stream) {
      s.stream.getTracks().forEach((t) => { try { t.stop(); } catch (e) { /* ignore */ } });
      s.stream = null;
    }
    try { video.pause(); } catch (e) { /* ignore */ }
    video.srcObject = null;
  }
  function clearPreview() {
    if (s.previewUrl) { try { URL.revokeObjectURL(s.previewUrl); } catch (e) { /* ignore */ } s.previewUrl = null; }
    shotPreview.hidden = true;
    shotPreview.removeAttribute("src");
  }

  /* ---------- Live camera ---------- */
  async function startCamera() {
    s.cameraWanted = true;
    s.mode = "live";
    const req = ++s.requestId;
    stopCamera();
    insecureNotice.hidden = true;
    cameraNotice.hidden = true;
    video.hidden = true;
    shotPreview.hidden = true;
    placeholder.hidden = false;
    placeholderTitle.textContent = "Getting your camera ready…";
    placeholderText.textContent = "Allow camera access when your browser asks — or use Take Photo / Upload below.";
    placeholderActions.hidden = false;
    shutterBar.hidden = true;
    fallbackActions.hidden = true;
    cameraBadge.hidden = true;
    setStatus("Starting camera…", "warn");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: {
          facingMode: { ideal: s.facing },
          width: { ideal: 1280 },
          height: { ideal: 960 },
        },
      });
      if (req !== s.requestId) {
        stream.getTracks().forEach((t) => t.stop());
        return;
      }
      s.stream = stream;
      video.srcObject = stream;
      video.classList.toggle("is-mirrored", s.facing === "user");
      try { await video.play(); } catch (e) { /* autoplay guard */ }
      video.hidden = false;
      placeholder.hidden = true;
      shotPreview.hidden = true;
      shutterBar.hidden = false;
      cameraBadge.hidden = false;
      cameraBadgeText.textContent = s.facing === "user" ? "Live · Front camera" : "Live · Back camera";
      setStatus("Live", "ok");
      flipBtn.hidden = true;
      if (navigator.mediaDevices.enumerateDevices) {
        try {
          const devices = await navigator.mediaDevices.enumerateDevices();
          flipBtn.hidden = devices.filter((d) => d.kind === "videoinput").length < 2;
        } catch (e) { /* keep flip hidden */ }
      }
    } catch (err) {
      if (req !== s.requestId) return;
      stopCamera();
      s.cameraWanted = false;
      s.mode = "fallback";
      const name = (err && err.name) || "";
      let title = "Camera unavailable";
      let text = "Use Take Photo below to snap with your camera app, or upload a photo instead.";
      if (name === "NotAllowedError" || name === "SecurityError") {
        title = "Camera permission is blocked";
        text = "Allow camera access for this site (tap the lock icon in the address bar → Camera → Allow), then reload — or just use Take Photo below.";
      } else if (name === "NotFoundError" || name === "OverconstrainedError") {
        title = "No camera found";
        text = "This device has no usable camera. You can still upload a photo from your gallery.";
      } else if (name === "NotReadableError" || name === "AbortError") {
        title = "Camera is busy";
        text = "Another app is using the camera. Close it and try again, or use Take Photo below.";
      }
      showFallback(title, text);
    }
  }

  function showFallback(title, text) {
    stopCamera();
    s.mode = "fallback";
    s.cameraWanted = false;
    video.hidden = true;
    shotPreview.hidden = true;
    placeholder.hidden = false;
    placeholderActions.hidden = false;
    shutterBar.hidden = true;
    cameraBadge.hidden = true;
    placeholderTitle.textContent = title;
    placeholderText.textContent = text;
    setStatus("Take Photo", "warn");
  }

  function applyNoLiveMode() {
    stopCamera();
    clearPreview();
    s.mode = "fallback";
    s.cameraWanted = false;
    video.hidden = true;
    shotPreview.hidden = true;
    placeholder.hidden = false;
    placeholderActions.hidden = true;
    fallbackActions.hidden = false;
    shutterBar.hidden = true;
    cameraBadge.hidden = true;
    if (!s.secure) {
      insecureNotice.hidden = false;
      cameraNotice.hidden = true;
      placeholderTitle.textContent = "Use your phone's camera";
      placeholderText.textContent = "Tap Take Photo to snap with your phone's camera app, or upload one from your gallery. Live preview on a phone needs HTTPS — start the server with python server.py --https.";
      setStatus("Take Photo", "warn");
    } else {
      insecureNotice.hidden = true;
      showCameraNotice("Live preview isn't supported here", "This browser can't open a live camera preview. Take a photo with your camera app or upload one from your device.");
      placeholderTitle.textContent = "Take or upload a photo";
      placeholderText.textContent = "Snap with your camera app or choose a photo from your device.";
      setStatus("No live preview", "warn");
    }
  }

  function showPreview(url) {
    s.requestId += 1; // invalidate any still-pending camera request
    s.mode = "photo";
    s.cameraWanted = false;
    stopCamera();
    if (s.previewUrl) { try { URL.revokeObjectURL(s.previewUrl); } catch (e) { /* ignore */ } }
    s.previewUrl = url;
    shotPreview.src = url;
    shotPreview.hidden = false;
    video.hidden = true;
    placeholder.hidden = true;
    shutterBar.hidden = true;
    fallbackActions.hidden = true;
    cameraBadge.hidden = true;
    insecureNotice.hidden = true;
    cameraNotice.hidden = true;
    setStatus("Photo ready", "ok");
  }

  /* ---------- Capture / upload ---------- */
  function captureFrame() {
    if (s.busy) return;
    if (!s.stream || !video.videoWidth) { toast("Camera isn't ready yet — give it a second.", "error"); return; }
    const vw = video.videoWidth, vh = video.videoHeight;
    const scale = Math.min(1, 1280 / vw);
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(vw * scale);
    canvas.height = Math.round(vh * scale);
    const ctx = canvas.getContext("2d");
    if (s.facing === "user") { ctx.translate(canvas.width, 0); ctx.scale(-1, 1); }
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => {
      if (!blob) { toast("Couldn't capture that frame — try again.", "error"); return; }
      showPreview(URL.createObjectURL(blob));
      analyze(blob, "snap.jpg");
    }, "image/jpeg", 0.92);
  }

  function onFilePicked(input) {
    const file = input.files && input.files[0];
    input.value = "";
    if (!file) return;
    if (!file.type.startsWith("image/")) { toast("Please choose an image file 🖼️", "error"); return; }
    if (file.size > 15 * 1024 * 1024) { toast("That photo is bigger than 15 MB — try a smaller one.", "error"); return; }
    clearPreview();
    showPreview(URL.createObjectURL(file));
    analyze(file, file.name || "photo.jpg");
  }

  /* ---------- Analysis ---------- */
  async function analyze(blob, filename) {
    s.busy = true;
    setResultState("loading");
    setStatus("Analyzing…", "warn");
    scrollToResult();
    const fd = new FormData();
    fd.append("file", blob, filename || "photo.jpg");
    try {
      const data = await apiJson("/api/analyze", { method: "POST", body: fd });
      if (!data || !data.success) {
        const code = data && data.code;
        const title = code === "no_face" ? "No face found 🙈" : code === "invalid_image" ? "That photo didn't load" : "Bumble got confused";
        showError(title, (data && data.error) || "Please try another photo.", true);
        return;
      }
      renderResult(data.entry);
      toast("Saved to your album 💾", "ok");
    } catch (err) {
      showError("Couldn't reach Bumble", (err && err.message) || "Check that server.py is running and try again.", true);
    } finally {
      s.busy = false;
    }
  }

  function showError(title, text, retry) {
    $("errorTitle").textContent = title;
    $("errorText").textContent = text;
    $("errorRetryBtn").hidden = !retry;
    setResultState("error");
    setStatus("No result", "warn");
    scrollToResult();
  }

  function renderResult(entry) {
    const m = mood(entry.dominant_emotion);
    const img = $("resultImg");
    img.onerror = () => { img.onerror = null; if (entry.image_url) img.src = entry.image_url; };
    img.src = entry.annotated_url || entry.image_url;
    img.alt = "Analyzed photo — " + cap(entry.dominant_emotion || "unknown") + " detected";
    $("resultEmoji").textContent = m.emoji;
    $("resultCaption").textContent = m.label;
    const chip = $("resultChip");
    chip.textContent = `${m.emoji} ${cap(entry.dominant_emotion || "unknown")}`;
    chip.style.setProperty("--mood", m.color);
    const faces = Math.max(1, Number(entry.face_count) || 1);
    $("resultFaces").textContent = `${faces} ${faces === 1 ? "face" : "faces"} · ${fmtTime(entry.created_at)}`;
    $("resultConf").textContent = Math.round(Number(entry.confidence) || 0) + "%";
    $("resultVerdict").textContent = m.verdict;
    $("resultBars").innerHTML = moodBarsHtml(entry.all_emotions);
    setResultState("result");
    setStatus("Done", "ok");
    scrollToResult();
  }

  function resetCapture() {
    clearPreview();
    setResultState("empty");
    if (s.secure && s.hasGUM) {
      insecureNotice.hidden = true;
      cameraNotice.hidden = true;
      startCamera();
    } else {
      applyNoLiveMode();
    }
  }

  /* ---------- Wire up ---------- */
  $("legendMoods").innerHTML = MOOD_ORDER.map((k) => {
    const m = mood(k);
    return `<span class="mini-mood">${m.emoji} ${esc(cap(k))}</span>`;
  }).join("");

  shutterBtn.addEventListener("click", captureFrame);
  flipBtn.addEventListener("click", () => {
    s.facing = s.facing === "user" ? "environment" : "user";
    startCamera();
  });
  uploadBtn.addEventListener("click", () => galleryInput.click());
  cameraInput.addEventListener("change", () => onFilePicked(cameraInput));
  galleryInput.addEventListener("change", () => onFilePicked(galleryInput));
  $("againBtn").addEventListener("click", resetCapture);
  $("errorRetryBtn").addEventListener("click", resetCapture);

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      if (s.mode === "live" && s.stream) stopCamera();
    } else if (s.mode === "live" && s.cameraWanted && !s.stream && s.secure && s.hasGUM) {
      startCamera();
    }
  });
  window.addEventListener("pagehide", stopCamera);

  setResultState("empty");
  if (s.secure && s.hasGUM) {
    startCamera();
  } else {
    applyNoLiveMode();
  }
})();
