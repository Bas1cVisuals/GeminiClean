/* AI Meta Chopper Web App Controller — 100% client-side, adaptive UI, touch & desktop friendly */
(function () {
  "use strict";

  const E = window.GeminiCleanEngine;
  const REPO = "Bas1cVisuals/GeminiClean";

  const MODE_TIPS = {
    auto: ["Auto · Best Balance", "Uses calibrated Gemini alpha-inversion on translucent corner sparkles, plus automatic rim polish or fill fallback."],
    alpha: ["Reverse Alpha · Zero Blur", "Solves I = α·L + (1−α)·O with the measured Gemini sparkle map. Adjust Alpha Strength if edges look faint."],
    hybrid: ["Hybrid · Alpha + Rim Polish", "Mathematically inverts the sparkle, then polishes JPEG ringing around the diamond transition rim."],
    fill: ["Smart Fill · Opaque / Colored Logos", "Uses smooth area fill over opaque or colored marks. Alpha Strength is paused; tune Mask Edge Padding instead."],
  };

  const items = [];
  let activeIdx = -1;
  let viewMode = "split";
  let splitRatio = 0.5;
  let showBox = true;
  let brushOn = false;
  let brushRadius = 18;
  let draggingSplit = false;
  let painting = false;
  let lastBrushPt = null;
  let renderTimer = null;
  let lastCleanCanvas = null;

  const $ = (id) => document.getElementById(id);

  function toast(msg) {
    const t = $("toast");
    if (!t) return;
    t.textContent = msg;
    t.classList.add("show");
    clearTimeout(toast._t);
    toast._t = setTimeout(() => t.classList.remove("show"), 2600);
  }

  function currentOpts() {
    return {
      mode: $("selMode").value,
      cornerMode: $("selCorner").value,
      sensitivity: Number($("rngSens").value) / 100,
      alphaStrength: Number($("rngAlpha").value) / 100,
      maskPadding: Number($("rngPad").value),
      forceRemove: $("chkForce").checked,
    };
  }

  function chosenFormat(it) {
    const sel = $("selFmt").value;
    if (sel) return sel;
    if (it && /\.jpe?g$/i.test(it.name)) return "jpg";
    if (it && /\.webp$/i.test(it.name)) return "webp";
    return "png";
  }

  function cleanFileName(origName, ext) {
    const dot = origName.lastIndexOf(".");
    const stem = (dot > 0 ? origName.slice(0, dot) : origName).replace(/[<>:"/\\|?*]+/g, "_");
    return `${stem}_chopped.${ext}`;
  }

  function syncAdaptiveUI() {
    const mode = $("selMode").value;
    const tip = MODE_TIPS[mode] || MODE_TIPS.auto;
    $("modeTipTitle").textContent = tip[0];
    $("modeTipDesc").textContent = tip[1];

    const alphaActive = mode !== "fill";
    $("fldAlpha").classList.toggle("dim", !alphaActive);
    $("rngAlpha").disabled = !alphaActive;
    $("lblAlphaName").textContent = alphaActive ? "Alpha Strength" : "Alpha Strength (paused in Smart Fill)";

    const padActive = mode === "hybrid" || mode === "fill" || mode === "auto" || brushOn;
    $("fldPad").classList.toggle("dim", !padActive);

    $("fldBrush").hidden = !brushOn;
    $("brushCue").hidden = !brushOn;

    const it = activeIdx >= 0 ? items[activeIdx] : null;
    const fmt = chosenFormat(it);
    const lossy = fmt === "jpg" || fmt === "webp";
    $("fldQual").hidden = !lossy;

    const suffix = lossy ? `q${$("rngQual").value}` : "lossless";
    $("fmtPreview").textContent = it
      ? `Output: ${cleanFileName(it.name, fmt)} (${suffix} · 0 AI tags)`
      : `Output pattern: <name>_chopped.${fmt} (${suffix})`;
  }

  function updateRiskPills(meta) {
    const cats = meta.findings.map((f) => f.category.toUpperCase());
    const aiCats = meta.findings.filter((f) => f.isAiFlag).map((f) => f.category.toUpperCase());
    const hasC2pa = cats.some((c) => c.includes("C2PA") || c.includes("JUMBF"));
    const hasXmpAi = aiCats.some((c) => c.includes("XMP"));
    const hasXmp = cats.some((c) => c.includes("XMP"));
    const hasExifAi = aiCats.some((c) => c.includes("EXIF"));
    const hasExif = cats.some((c) => c.includes("EXIF"));
    const otherCnt = cats.filter((c) => !c.includes("C2PA") && !c.includes("JUMBF") && !c.includes("XMP") && !c.includes("EXIF")).length;

    const setPill = (id, text, cls) => {
      const el = $(id);
      el.textContent = text;
      el.className = "pill-stat " + cls;
    };
    setPill("pillC2pa", hasC2pa ? "C2PA Found" : "C2PA Clean", hasC2pa ? "danger" : "ok");
    setPill("pillXmp", hasXmpAi ? "XMP AI" : hasXmp ? "XMP Found" : "XMP Clean", hasXmpAi ? "warn" : hasXmp ? "" : "ok");
    setPill("pillExif", hasExifAi ? "EXIF AI" : hasExif ? "EXIF Found" : "EXIF Clean", hasExifAi ? "warn" : hasExif ? "" : "ok");
    setPill("pillChunks", otherCnt ? `Chunks: ${otherCnt}` : "Chunks Clean", otherCnt ? "warn" : "ok");
  }

  function resetRiskPills() {
    [["pillC2pa", "C2PA: —"], ["pillXmp", "XMP: —"], ["pillExif", "EXIF: —"], ["pillChunks", "Chunks: —"]].forEach(([id, txt]) => {
      const el = $(id);
      el.textContent = txt;
      el.className = "pill-stat";
    });
    $("confFill").style.width = "0%";
    $("lblConf").textContent = "0%";
  }

  function readImageFile(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onerror = () => reject(new Error("Could not read file."));
      reader.onload = () => {
        const ab = reader.result;
        const meta = E.scanImageMetadata(ab, file.name);
        const blob = new Blob([ab], { type: file.type || "image/png" });
        const url = URL.createObjectURL(blob);
        const img = new Image();
        img.onload = () => {
          URL.revokeObjectURL(url);
          const c = document.createElement("canvas");
          c.width = img.naturalWidth;
          c.height = img.naturalHeight;
          const ctx = c.getContext("2d", { willReadFrequently: true });
          ctx.drawImage(img, 0, 0);
          resolve({
            file,
            name: file.name,
            width: img.naturalWidth,
            height: img.naturalHeight,
            srcCanvas: c,
            imageData: ctx.getImageData(0, 0, c.width, c.height),
            meta,
            det: null,
            detKey: "",
            mask: new Uint8Array(c.width * c.height),
          });
        };
        img.onerror = () => {
          URL.revokeObjectURL(url);
          reject(new Error("Unsupported or corrupted image file."));
        };
        img.src = url;
      };
      reader.readAsArrayBuffer(file);
    });
  }

  async function handleFiles(fileList) {
    const valid = Array.from(fileList || []).filter((f) => /\.(png|jpe?g|jfif|webp|bmp|gif|avif|heic|heif|tiff?|ico|svg)$/i.test(f.name) || (f.type && f.type.startsWith("image/")));
    if (!valid.length) {
      toast("Please choose PNG, JPG, JFIF, WEBP, AVIF, TIFF, BMP, GIF, ICO, or SVG images.");
      return;
    }
    let added = 0;
    for (const f of valid) {
      try {
        const entry = await readImageFile(f);
        items.push(entry);
        added++;
      } catch (err) {
        toast(`Skipped ${f.name}: ${err.message}`);
      }
    }
    if (added > 0) {
      renderQueue();
      if (activeIdx < 0) selectItem(0);
      else selectItem(items.length - added);
      toast(`Loaded ${added} image${added === 1 ? "" : "s"} locally (zero uploads)`);
    }
  }

  function renderQueue() {
    const strip = $("queueStrip");
    strip.innerHTML = "";
    strip.hidden = items.length === 0;
    items.forEach((it, idx) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "q-item" + (idx === activeIdx ? " active" : "");
      b.textContent = it.name;
      b.title = `${it.name} (${it.width}×${it.height})`;
      b.addEventListener("click", () => selectItem(idx));
      strip.appendChild(b);
    });
    $("btnDownloadAll").disabled = items.length === 0;
    $("btnDownloadOne").disabled = activeIdx < 0;
    $("btnClear").disabled = items.length === 0;
  }

  function selectItem(idx) {
    if (idx < 0 || idx >= items.length) return;
    activeIdx = idx;
    $("dropZone").hidden = true;
    $("viewerWrap").hidden = false;
    renderQueue();
    renderMetadata(items[idx]);
    updateRiskPills(items[idx].meta);
    syncAdaptiveUI();
    computeAndDraw(items[idx]);
  }

  function renderMetadata(it) {
    const box = $("metaList");
    const head = $("metaSummary");
    box.innerHTML = "";
    head.textContent = `${it.name} (${it.width}×${it.height} ${it.meta.format}) — ${it.meta.summary}`;
    if (!it.meta.findings.length) {
      const d = document.createElement("div");
      d.className = "meta-row";
      d.innerHTML = "<strong>All clean</strong><div>No EXIF, XMP, C2PA/JUMBF, or PNG AI tags detected.</div>";
      box.appendChild(d);
      return;
    }
    it.meta.findings.forEach((f) => {
      const d = document.createElement("div");
      d.className = "meta-row" + (f.isAiFlag ? " ai" : "");
      const st = document.createElement("strong");
      st.textContent = `${f.category} · ${f.key}`;
      const val = document.createElement("div");
      val.textContent = f.value;
      d.append(st, val);
      box.appendChild(d);
    });
  }

  function scheduleRender() {
    clearTimeout(renderTimer);
    if (activeIdx < 0) return;
    renderTimer = setTimeout(() => computeAndDraw(items[activeIdx]), 80);
  }

  async function computeAndDraw(it) {
    if (E.loadReferenceMap) await E.loadReferenceMap();
    const opts = currentOpts();
    const key = `${opts.cornerMode}|${Math.round(opts.sensitivity * 100)}`;
    if (!it.det || it.detKey !== key) {
      it.det = E.detectWatermark(it.imageData, opts.cornerMode, opts.sensitivity);
      it.detKey = key;
    }

    const res = E.removeWatermark(it.imageData, opts, it.mask, it.det);
    const outCanvas = document.createElement("canvas");
    outCanvas.width = it.width;
    outCanvas.height = it.height;
    outCanvas.getContext("2d").putImageData(res.imageData, 0, 0);
    lastCleanCanvas = outCanvas;

    drawPreview(it, outCanvas, res.detection);

    const d = res.detection;
    const confPct = Math.round(d.confidence * 100);
    $("confFill").style.width = `${confPct}%`;
    $("lblConf").textContent = `${confPct}%`;

    const pDet = $("pillDet");
    if (d.found) {
      pDet.textContent = `Sparkle ${confPct}% · ${d.corner} (${d.size}px) · ${res.methodUsed}`;
      pDet.className = "pill-stat " + (res.applied ? "ok" : "warn");
    } else if (res.applied) {
      pDet.textContent = `Applied (${res.methodUsed})`;
      pDet.className = "pill-stat ok";
    } else {
      pDet.textContent = `No sparkle (${confPct}%)`;
      pDet.className = "pill-stat";
    }

    const pMeta = $("pillMeta");
    if (it.meta.aiFlagsCount > 0) {
      pMeta.textContent = `${it.meta.aiFlagsCount} AI tag(s) chopped on export`;
      pMeta.className = "pill-stat warn";
    } else if (it.meta.findings.length > 0) {
      pMeta.textContent = `${it.meta.findings.length} tag(s) stripped on export`;
      pMeta.className = "pill-stat";
    } else {
      pMeta.textContent = "Metadata Clean";
      pMeta.className = "pill-stat ok";
    }
    $("statusText").textContent = `${it.name} · ${it.width}×${it.height} · Processed 100% locally`;
  }

  function drawPreview(it, outCanvas, det) {
    const cv = $("previewCanvas");
    if (cv.width !== it.width || cv.height !== it.height) {
      cv.width = it.width;
      cv.height = it.height;
    }
    const ctx = cv.getContext("2d");
    ctx.clearRect(0, 0, it.width, it.height);

    if (viewMode === "before") {
      ctx.drawImage(it.srcCanvas, 0, 0);
    } else if (viewMode === "after") {
      ctx.drawImage(outCanvas, 0, 0);
    } else {
      const sx = Math.round(it.width * splitRatio);
      ctx.save();
      ctx.beginPath();
      ctx.rect(0, 0, sx, it.height);
      ctx.clip();
      ctx.drawImage(it.srcCanvas, 0, 0);
      ctx.restore();

      ctx.save();
      ctx.beginPath();
      ctx.rect(sx, 0, it.width - sx, it.height);
      ctx.clip();
      ctx.drawImage(outCanvas, 0, 0);
      ctx.restore();
    }

    if (brushOn && it.mask.some((v) => v === 1)) {
      const ov = ctx.createImageData(it.width, it.height);
      for (let i = 0; i < it.mask.length; i++) {
        if (it.mask[i]) {
          const p = i * 4;
          ov.data[p] = 124; ov.data[p + 1] = 130; ov.data[p + 2] = 240; ov.data[p + 3] = 115;
        }
      }
      const tmp = document.createElement("canvas");
      tmp.width = it.width; tmp.height = it.height;
      tmp.getContext("2d").putImageData(ov, 0, 0);
      ctx.drawImage(tmp, 0, 0);
    }

    requestAnimationFrame(() => updateOverlays(det));
  }

  function updateOverlays(det) {
    const cv = $("previewCanvas");
    const stage = $("canvasStage");
    const rect = cv.getBoundingClientRect();
    const sRect = stage.getBoundingClientRect();
    if (!rect.width || !rect.height) return;

    const handle = $("splitHandle"), pb = $("pillBefore"), pa = $("pillAfter");
    if (viewMode === "split") {
      handle.hidden = false; pb.hidden = false; pa.hidden = false;
      handle.style.left = `${rect.left - sRect.left + rect.width * splitRatio}px`;
    } else {
      handle.hidden = true; pb.hidden = true; pa.hidden = true;
    }

    const db = $("detBox");
    if (showBox && det && cv.width > 0) {
      const sx = rect.width / cv.width;
      const sy = rect.height / cv.height;
      db.hidden = false;
      db.style.left = `${rect.left - sRect.left + det.x * sx}px`;
      db.style.top = `${rect.top - sRect.top + det.y * sy}px`;
      db.style.width = `${det.size * sx}px`;
      db.style.height = `${det.size * sy}px`;
      db.style.borderColor = det.found ? "#3fc08a" : "#6b7487";
    } else {
      db.hidden = true;
    }
  }

  function canvasCoords(e) {
    const cv = $("previewCanvas");
    const r = cv.getBoundingClientRect();
    const x = Math.max(0, Math.min(cv.width - 1, Math.round(((e.clientX - r.left) / r.width) * cv.width)));
    const y = Math.max(0, Math.min(cv.height - 1, Math.round(((e.clientY - r.top) / r.height) * cv.height)));
    return { x, y, ratio: Math.max(0.02, Math.min(0.98, (e.clientX - r.left) / r.width)) };
  }

  function paintCircle(mask, w, h, cx, cy, rad) {
    const r2 = rad * rad;
    const x0 = Math.max(0, cx - rad), x1 = Math.min(w - 1, cx + rad);
    const y0 = Math.max(0, cy - rad), y1 = Math.min(h - 1, cy + rad);
    for (let y = y0; y <= y1; y++) {
      for (let x = x0; x <= x1; x++) {
        if ((x - cx) * (x - cx) + (y - cy) * (y - cy) <= r2) mask[y * w + x] = 1;
      }
    }
  }

  function paintLine(mask, w, h, p0, p1, rad) {
    const dx = p1.x - p0.x, dy = p1.y - p0.y;
    const steps = Math.max(1, Math.ceil(Math.hypot(dx, dy) / Math.max(1, rad / 2)));
    for (let i = 0; i <= steps; i++) {
      paintCircle(mask, w, h, Math.round(p0.x + (dx * i) / steps), Math.round(p0.y + (dy * i) / steps), rad);
    }
  }

  const stage = $("canvasStage");
  stage.addEventListener("pointerdown", (e) => {
    if (activeIdx < 0) return;
    const it = items[activeIdx];
    const pt = canvasCoords(e);
    stage.setPointerCapture(e.pointerId);
    if (brushOn) {
      painting = true; lastBrushPt = pt;
      paintCircle(it.mask, it.width, it.height, pt.x, pt.y, brushRadius);
      drawPreview(it, lastCleanCanvas, it.det);
    } else if (viewMode === "split") {
      draggingSplit = true; splitRatio = pt.ratio;
      drawPreview(it, lastCleanCanvas, it.det);
    }
  });
  stage.addEventListener("pointermove", (e) => {
    if (activeIdx < 0) return;
    const it = items[activeIdx];
    const pt = canvasCoords(e);
    if (painting) {
      paintLine(it.mask, it.width, it.height, lastBrushPt || pt, pt, brushRadius);
      lastBrushPt = pt;
      drawPreview(it, lastCleanCanvas, it.det);
    } else if (draggingSplit) {
      splitRatio = pt.ratio;
      drawPreview(it, lastCleanCanvas, it.det);
    }
  });
  const endPointer = () => {
    if (painting) { painting = false; lastBrushPt = null; scheduleRender(); }
    draggingSplit = false;
  };
  stage.addEventListener("pointerup", endPointer);
  stage.addEventListener("pointercancel", endPointer);
  window.addEventListener("resize", () => {
    if (activeIdx >= 0 && items[activeIdx].det) updateOverlays(items[activeIdx].det);
  });

  function canvasToBlob(canvas, format, quality) {
    const mime = format === "jpg" ? "image/jpeg" : format === "webp" ? "image/webp" : "image/png";
    const ext = format === "jpg" ? "jpg" : format === "webp" ? "webp" : "png";
    return new Promise((resolve) => canvas.toBlob((blob) => resolve({ blob, ext }), mime, quality));
  }

  function triggerDownload(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = filename;
    document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 2500);
  }

  $("btnDownloadOne").addEventListener("click", async () => {
    if (activeIdx < 0 || !lastCleanCanvas) return;
    const it = items[activeIdx];
    const fmt = chosenFormat(it);
    const q = Number($("rngQual").value) / 100;
    const { blob, ext } = await canvasToBlob(lastCleanCanvas, fmt, q);
    const outName = cleanFileName(it.name, ext);
    triggerDownload(blob, outName);
    toast(`Saved ${outName} — 0 AI metadata tags`);
    if (window.showSupportPopupOnce) window.showSupportPopupOnce();
  });

  $("btnDownloadAll").addEventListener("click", async () => {
    if (!items.length) return;
    const btn = $("btnDownloadAll");
    btn.disabled = true;
    const origLabel = btn.textContent;
    const opts = currentOpts();
    const q = Number($("rngQual").value) / 100;
    const files = [];
    try {
      for (let i = 0; i < items.length; i++) {
        btn.textContent = `Chopping ${i + 1}/${items.length}…`;
        const it = items[i];
        const res = E.removeWatermark(it.imageData, opts, it.mask, null);
        const c = document.createElement("canvas");
        c.width = it.width; c.height = it.height;
        c.getContext("2d").putImageData(res.imageData, 0, 0);
        const { blob, ext } = await canvasToBlob(c, chosenFormat(it), q);
        files.push({ name: cleanFileName(it.name, ext), bytes: new Uint8Array(await blob.arrayBuffer()) });
      }
      triggerDownload(E.buildZipBlob(files), "AI-Meta-Chopper-Batch.zip");
      toast(`Downloaded ${files.length} chopped images as ZIP`);
    } catch (err) {
      toast(`Batch export failed: ${err.message}`);
    } finally {
      btn.disabled = false;
      btn.textContent = origLabel;
    }
  });

  // Inputs & Drag-Drop
  const dropZone = $("dropZone"), fileInput = $("fileInput");
  dropZone.addEventListener("click", () => fileInput.click());
  $("btnAdd").addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", (e) => { handleFiles(e.target.files); fileInput.value = ""; });

  ["dragenter", "dragover"].forEach((ev) => {
    dropZone.addEventListener(ev, (e) => { e.preventDefault(); dropZone.classList.add("drag"); });
    $("viewerWrap").addEventListener(ev, (e) => e.preventDefault());
  });
  ["dragleave", "drop"].forEach((ev) => {
    dropZone.addEventListener(ev, (e) => { e.preventDefault(); dropZone.classList.remove("drag"); });
  });
  dropZone.addEventListener("drop", (e) => handleFiles(e.dataTransfer.files));
  $("viewerWrap").addEventListener("drop", (e) => { e.preventDefault(); handleFiles(e.dataTransfer.files); });

  const setMode = (m) => {
    viewMode = m;
    $("btnSplit").classList.toggle("active", m === "split");
    $("btnClean").classList.toggle("active", m === "after");
    $("btnOrig").classList.toggle("active", m === "before");
    if (activeIdx >= 0 && lastCleanCanvas) drawPreview(items[activeIdx], lastCleanCanvas, items[activeIdx].det);
  };
  $("btnSplit").addEventListener("click", () => setMode("split"));
  $("btnClean").addEventListener("click", () => setMode("after"));
  $("btnOrig").addEventListener("click", () => setMode("before"));

  $("btnBox").addEventListener("click", () => {
    showBox = !showBox;
    $("btnBox").classList.toggle("active", showBox);
    if (activeIdx >= 0) updateOverlays(items[activeIdx].det);
  });
  $("btnBrush").addEventListener("click", () => {
    brushOn = !brushOn;
    $("btnBrush").classList.toggle("active", brushOn);
    stage.style.cursor = brushOn ? "crosshair" : "ew-resize";
    syncAdaptiveUI();
    if (activeIdx >= 0 && lastCleanCanvas) drawPreview(items[activeIdx], lastCleanCanvas, items[activeIdx].det);
  });
  $("btnClearMask").addEventListener("click", () => {
    if (activeIdx < 0) return;
    items[activeIdx].mask.fill(0);
    scheduleRender();
    toast("Brush mask cleared");
  });
  $("btnClear").addEventListener("click", () => {
    items.length = 0; activeIdx = -1; lastCleanCanvas = null;
    $("viewerWrap").hidden = true; $("dropZone").hidden = false;
    $("metaList").innerHTML = "";
    $("metaSummary").textContent = "Load an image to audit C2PA, JUMBF, XMP, EXIF & PNG AI chunks.";
    resetRiskPills();
    renderQueue();
    syncAdaptiveUI();
  });

  document.querySelectorAll(".tab-btn[data-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const t = btn.getAttribute("data-tab");
      document.querySelectorAll(".tab-btn[data-tab]").forEach((b) => b.classList.toggle("active", b === btn));
      $("paneClean").hidden = t !== "clean";
      $("paneMeta").hidden = t !== "meta";
    });
  });

  [
    ["rngSens", "lblSens", "%"],
    ["rngAlpha", "lblAlpha", "%"],
    ["rngPad", "lblPad", " px"],
    ["rngBrush", "lblBrush", " px"],
    ["rngQual", "lblQual", ""],
  ].forEach(([id, lid, unit]) => {
    $(id).addEventListener("input", () => {
      $(lid).textContent = $(id).value + unit;
      if (id === "rngBrush") { brushRadius = Number($(id).value); return; }
      if (id === "rngQual") { syncAdaptiveUI(); return; }
      scheduleRender();
    });
  });
  ["selMode", "selCorner", "chkForce"].forEach((id) =>
    $(id).addEventListener("change", () => { syncAdaptiveUI(); scheduleRender(); })
  );
  $("selFmt").addEventListener("change", syncAdaptiveUI);

  // Lightbox
  const lb = $("lightbox"), lbImg = $("lbImg"), lbCap = $("lbCap");
  const closeLb = () => { lb.classList.remove("open"); lbImg.src = ""; };
  document.querySelectorAll(".shot-card[data-full]").forEach((c) => {
    c.addEventListener("click", () => {
      lbImg.src = c.getAttribute("data-full");
      lbCap.textContent = c.getAttribute("data-caption") || "";
      lb.classList.add("open");
    });
  });
  $("lbClose").addEventListener("click", closeLb);
  lb.addEventListener("click", (e) => { if (e.target === lb) closeLb(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeLb(); });

  // Live GitHub Release sync (matches both AI-Meta-Chopper-* and legacy GeminiClean-*)
  fetch(`https://api.github.com/repos/${REPO}/releases?per_page=1`)
    .then((r) => (r.ok ? r.json() : null))
    .then((list) => {
      const rel = Array.isArray(list) ? list[0] : null;
      if (!rel || !rel.tag_name) return;
      $("navVer").textContent = rel.tag_name;
      const assets = Array.isArray(rel.assets) ? rel.assets : [];
      const setup = assets.find((a) => /(ai-meta-chopper|geminiclean).*setup.*\.exe$/i.test(a.name || ""));
      const port = assets.find((a) => /(ai-meta-chopper|geminiclean).*portable.*\.exe$/i.test(a.name || ""));
      if (setup) {
        $("winSetupBtn").href = setup.browser_download_url;
        $("winSetupBtn").textContent = `Windows Installer (${rel.tag_name} · ${(setup.size / 1048576).toFixed(0)} MB)`;
      }
      if (port) {
        $("winPortBtn").href = port.browser_download_url;
        $("winPortBtn").textContent = `Portable EXE (${(port.size / 1048576).toFixed(0)} MB)`;
      }
    }).catch(() => {});

  // Ad/Sponsor slots + UPI support box
  const cfg = window.GEMINICLEAN_ADS || { enabled: false };
  const sup = cfg.support || {};
  document.querySelectorAll(".ad-slot[data-slot]").forEach((el) => {
    const meta = (cfg.slots && cfg.slots[el.getAttribute("data-slot")]) || {};
    const url = sup.patreon || "https://www.patreon.com/RiteshBera";
    el.innerHTML = "";
    const lbl = document.createElement("div"); lbl.className = "ad-lbl"; lbl.textContent = meta.label || "Support";
    const row = document.createElement("div"); row.className = "ad-row";
    const sp = document.createElement("span"); sp.textContent = meta.houseTitle || "Keep AI Meta Chopper free & ad-free.";
    const a = document.createElement("a"); a.href = url; a.target = "_blank"; a.rel = "noopener noreferrer sponsored"; a.className = "btn btn-sm btn-sponsor"; a.textContent = "♥ " + (meta.houseCta || "Support on Patreon");
    row.append(sp, a); el.append(lbl, row);
  });

  const upiSlot = $("upiSupportBox");
  if (upiSlot) {
    const upiId = (sup.upiId || "").trim();
    if (upiId) {
      const pn = encodeURIComponent(sup.upiName || "Ritesh Bera (BAS1C VISUALS)");
      const link = `upi://pay?pa=${encodeURIComponent(upiId)}&pn=${pn}&cu=INR`;
      upiSlot.innerHTML = "";
      const info = document.createElement("div");
      info.innerHTML = `<div style="font-size:11px;font-weight:700;color:#82ccf0;text-transform:uppercase;letter-spacing:.08em;">UPI Support (India)</div><div class="upi-id"></div>`;
      info.querySelector(".upi-id").textContent = upiId;
      const acts = document.createElement("div");
      acts.style.cssText = "display:flex;gap:8px;flex-wrap:wrap;";
      const donateBtn = document.createElement("a");
      donateBtn.href = "donate.html"; donateBtn.className = "btn btn-sm btn-primary"; donateBtn.textContent = "QR & Amounts →";
      const openBtn = document.createElement("a");
      openBtn.href = link; openBtn.className = "btn btn-sm btn-ok"; openBtn.textContent = "Pay via UPI App";
      const copyBtn = document.createElement("button");
      copyBtn.type = "button"; copyBtn.className = "btn btn-sm"; copyBtn.textContent = "Copy UPI ID";
      copyBtn.addEventListener("click", () => {
        navigator.clipboard?.writeText(upiId).then(() => toast("UPI ID copied!")).catch(() => toast(upiId));
      });
      acts.append(donateBtn, openBtn, copyBtn);
      upiSlot.append(info, acts);
    } else {
      upiSlot.innerHTML = `<div class="upi-note"><strong style="color:#82ccf0;">UPI Support (India):</strong> Coming soon — owner can add a real UPI ID in <code>docs/assets/ads-config.js</code> (<code>support.upiId</code>) to enable one-click GPay / PhonePe / Paytm links.</div>`;
    }
  }

  syncAdaptiveUI();

  // Floating Support Popup controller (shows after first save or 16s, once per session)
  const supPop = $("supportPopup");
  if (supPop) {
    const upiId = (sup.upiId || "riteshbera@kotakbank").trim();
    if (sup.patreon) $("supPopPatreon").href = sup.patreon;
    $("supPopIdText").textContent = upiId;
    $("supPopIdRow").hidden = !upiId;

    const dismiss = () => {
      supPop.hidden = true;
      try { sessionStorage.setItem("amc_sup_dismissed", "1"); } catch {}
    };
    $("supPopClose").addEventListener("click", dismiss);
    $("supPopNo").addEventListener("click", dismiss);
    $("supPopCopy").addEventListener("click", () => {
      navigator.clipboard?.writeText(upiId).then(() => {
        $("supPopCopy").textContent = "Copied!";
        toast(`Copied ${upiId}`);
        setTimeout(() => { $("supPopCopy").textContent = "Copy"; }, 1800);
      }).catch(() => toast(upiId));
    });

    window.showSupportPopupOnce = () => {
      try { if (sessionStorage.getItem("amc_sup_dismissed") === "1") return; } catch {}
      supPop.hidden = false;
    };
    setTimeout(() => { window.showSupportPopupOnce(); }, 16000);
  }
})();
