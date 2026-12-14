const DEFAULT_PARAMS = {
  method: "P1_Proposed_CLAHE_Lab_K2",
  clip_limit: 2.0,
  tile_grid: 8,
  median_k: 5,
  close_k: 7,
  open_k: 5,
  alpha_grad: 0.5,
};

const LAYER_LABELS = {
  overlay: "Overlay Kontur",
  morph: "Mask Morfologi",
  kmeans: "Klaster K-Means",
  clahe: "CIE L*a*b* + CLAHE",
  error_map: "Error Map TP/FP/FN",
};

const LAYER_KEYS = ["overlay", "morph", "kmeans", "clahe", "error_map"];

const STAGE_CARDS_META = [
  { key: "orig", num: "01", short: "Asli", title: "Citra Asli", desc: "Input RGB diseragamkan ke 512 x 512 piksel." },
  { key: "median", num: "02", short: "Median", title: "Median Filter", desc: "Menghaluskan riak air dan bintik derau impulsif tanpa memburamkan tepi." },
  { key: "clahe", num: "03", short: "CLAHE L*", title: "CIE L*a*b* + CLAHE", desc: "Kontras lokal kanal kecerahan L* ditingkatkan tanpa mengubah kromatisitas a*b*." },
  { key: "kmeans", num: "04", short: "K-Means", title: "Klaster K-Means", desc: "Pengelompokan piksel otomatis berbasis profil kalibrasi warna dan gradien." },
  { key: "morph", num: "05", short: "Morfologi", title: "Mask Morfologi", desc: "Closing menambal lubang pantulan; Opening menghapus bintik salah deteksi." },
  { key: "overlay", num: "06", short: "Overlay", title: "Overlay Kontur", desc: "Peta batas genangan banjir ditumpangkan langsung ke citra udara." },
];

const state = {
  catalog: null,
  activeView: "inspect",
  canvasMode: "slider",
  sourceTab: "presets",
  sourceType: "dataset",
  selectedDatasetImage: "25.jpg",
  filteredDatasetImages: [],
  uploadedFileName: "",
  uploadedImageB64: null,
  uploadedMaskB64: null,
  rightLayer: "overlay",
  compareMode: "overlay",
  lastProcessData: null,
  lastCompareData: null,
  lastCompareSignature: "",
  isLoading: false,
  lastFocusedBeforeModal: null,
};

const el = {
  workbench: document.getElementById("workbench"),
  telemetryRail: document.getElementById("telemetry-rail"),
  tabInspect: document.getElementById("tab-inspect"),
  tabPipeline: document.getElementById("tab-pipeline"),
  tabCompare: document.getElementById("tab-compare"),
  viewInspect: document.getElementById("view-inspect"),
  viewPipeline: document.getElementById("view-pipeline"),
  viewCompare: document.getElementById("view-compare"),
  btnDownload: document.getElementById("btn-download-overlay"),
  sourceTabs: document.querySelectorAll("[data-source-tab]"),
  panelPresets: document.getElementById("source-panel-presets"),
  panelDataset: document.getElementById("source-panel-dataset"),
  panelUpload: document.getElementById("source-panel-upload"),
  presetList: document.getElementById("preset-list"),
  datasetSearch: document.getElementById("dataset-search"),
  datasetSelect: document.getElementById("dataset-select"),
  datasetCounter: document.getElementById("dataset-counter"),
  btnPrevImg: document.getElementById("btn-prev-img"),
  btnNextImg: document.getElementById("btn-next-img"),
  uploadImageInput: document.getElementById("upload-image-input"),
  uploadMaskInput: document.getElementById("upload-mask-input"),
  uploadImageStatus: document.getElementById("upload-image-status"),
  uploadMaskStatus: document.getElementById("upload-mask-status"),
  btnClearUpload: document.getElementById("btn-clear-upload"),
  btnEmptyPickFile: document.getElementById("btn-empty-pick-file"),
  emptyUploadState: document.getElementById("empty-upload-state"),
  methodSelect: document.getElementById("method-select"),
  paramClip: document.getElementById("param-clip"),
  paramMedian: document.getElementById("param-median"),
  paramClose: document.getElementById("param-close"),
  paramOpen: document.getElementById("param-open"),
  paramAlpha: document.getElementById("param-alpha"),
  valClip: document.getElementById("val-clip"),
  valMedian: document.getElementById("val-median"),
  valClose: document.getElementById("val-close"),
  valOpen: document.getElementById("val-open"),
  valAlpha: document.getElementById("val-alpha"),
  btnRun: document.getElementById("btn-run"),
  btnReset: document.getElementById("btn-reset"),
  statusBanner: document.getElementById("status-banner"),
  errorBanner: document.getElementById("error-banner"),
  activeSourceName: document.getElementById("active-source-name"),
  activeSourceBadge: document.getElementById("active-source-badge"),
  activeMethodSubtitle: document.getElementById("active-method-subtitle"),
  runtimeChip: document.getElementById("runtime-chip"),
  btnModeSlider: document.getElementById("btn-mode-slider"),
  btnModeSide: document.getElementById("btn-mode-side"),
  btnZoomRight: document.getElementById("btn-zoom-right"),
  layerButtons: document.querySelectorAll("[data-layer]"),
  btnLayerError: document.getElementById("btn-layer-error"),
  sliderCanvasWrap: document.getElementById("slider-canvas-wrap"),
  sideBySideWrap: document.getElementById("side-by-side-wrap"),
  imgBefore: document.getElementById("img-before"),
  imgAfter: document.getElementById("img-after"),
  imgSideBefore: document.getElementById("img-side-before"),
  imgSideAfter: document.getElementById("img-side-after"),
  sideCaptionRight: document.getElementById("side-caption-right"),
  compareAfterClip: document.getElementById("compare-after-clip"),
  compareDivider: document.getElementById("compare-divider"),
  compareSlider: document.getElementById("compare-slider"),
  captionRight: document.getElementById("caption-right"),
  errorLegend: document.getElementById("error-legend"),
  filmstripList: document.getElementById("filmstrip-list"),
  pipelineSourceName: document.getElementById("pipeline-source-name"),
  pipelineGallery: document.getElementById("pipeline-gallery"),
  metricFcrPred: document.getElementById("metric-fcr-pred"),
  fcrBarPred: document.getElementById("fcr-bar-pred"),
  fcrGtMarker: document.getElementById("fcr-gt-marker"),
  fcrGtCompare: document.getElementById("fcr-gt-compare"),
  gtSummaryBox: document.getElementById("gt-summary-box"),
  metricFrMed: document.getElementById("metric-fr-med"),
  metricFrClahe: document.getElementById("metric-fr-clahe"),
  glcmTbody: document.getElementById("glcm-tbody"),
  glcmBiasNote: document.getElementById("glcm-bias-note"),
  compareSourceName: document.getElementById("compare-source-name"),
  compareGrid: document.getElementById("compare-grid"),
  compareModeBtns: document.querySelectorAll("[data-cmp-mode]"),
  btnCmpError: document.getElementById("btn-cmp-error"),
  lightbox: document.getElementById("lightbox"),
  lightboxTitle: document.getElementById("lightbox-title"),
  lightboxImg: document.getElementById("lightbox-img"),
  lightboxCaption: document.getElementById("lightbox-caption"),
  btnCloseLightbox: document.getElementById("btn-close-lightbox"),
};

function normalizeOdd(val) {
  const n = Number(val);
  if (n <= 1) return 0;
  return n % 2 === 1 ? n : n + 1;
}

function formatKernel(val) {
  const k = normalizeOdd(val);
  return k === 0 ? "Nonaktif" : `${k} x ${k}`;
}

function formatNum(val, digits = 2, suffix = "") {
  if (val === null || val === undefined || Number.isNaN(val)) return "-";
  return `${Number(val).toFixed(digits)}${suffix}`;
}

function getCurrentParams() {
  return {
    method: el.methodSelect.value || DEFAULT_PARAMS.method,
    clip_limit: Number(el.paramClip.value),
    tile_grid: DEFAULT_PARAMS.tile_grid,
    median_k: normalizeOdd(el.paramMedian.value),
    close_k: normalizeOdd(el.paramClose.value),
    open_k: normalizeOdd(el.paramOpen.value),
    alpha_grad: Number(el.paramAlpha.value),
  };
}

function syncSliderOutputs() {
  el.valClip.textContent = Number(el.paramClip.value).toFixed(1);
  el.valMedian.textContent = formatKernel(el.paramMedian.value);
  el.valClose.textContent = formatKernel(el.paramClose.value);
  el.valOpen.textContent = formatKernel(el.paramOpen.value);
  el.valAlpha.textContent = Number(el.paramAlpha.value).toFixed(2);
}

function showStatus(msg) {
  if (!msg) {
    el.statusBanner.classList.add("is-hidden");
    el.statusBanner.textContent = "";
    return;
  }
  el.statusBanner.textContent = msg;
  el.statusBanner.classList.remove("is-hidden");
}

function showError(msg) {
  if (!msg) {
    el.errorBanner.classList.add("is-hidden");
    el.errorBanner.textContent = "";
    return;
  }
  el.errorBanner.textContent = msg;
  el.errorBanner.classList.remove("is-hidden");
}

function setLoading(loading, label = "") {
  state.isLoading = loading;
  el.btnRun.disabled = loading;
  el.btnReset.disabled = loading;
  el.btnPrevImg.disabled = loading;
  el.btnNextImg.disabled = loading;
  showStatus(loading ? label : "");
}

function updateCompareSliderPosition(pct) {
  const clamped = Math.max(0, Math.min(100, Number(pct)));
  el.compareAfterClip.style.clipPath = `inset(0 0 0 ${clamped}%)`;
  el.compareDivider.style.left = `${clamped}%`;
}

function setCanvasMode(mode) {
  state.canvasMode = mode;
  const isSlider = mode === "slider";
  el.btnModeSlider.classList.toggle("is-active", isSlider);
  el.btnModeSlider.setAttribute("aria-pressed", String(isSlider));
  el.btnModeSide.classList.toggle("is-active", !isSlider);
  el.btnModeSide.setAttribute("aria-pressed", String(!isSlider));
  el.sliderCanvasWrap.classList.toggle("is-hidden", !isSlider);
  el.sideBySideWrap.classList.toggle("is-hidden", isSlider);
}

function switchMainView(viewName) {
  state.activeView = viewName;
  const tabs = [
    [el.tabInspect, "inspect"],
    [el.tabPipeline, "pipeline"],
    [el.tabCompare, "compare"],
  ];
  tabs.forEach(([node, name]) => {
    const active = name === viewName;
    node.classList.toggle("is-active", active);
    node.setAttribute("aria-selected", String(active));
  });

  const showTelemetry = viewName === "inspect";
  el.telemetryRail.classList.toggle("is-hidden", !showTelemetry);
  el.workbench.classList.toggle("is-wide-sheet", !showTelemetry);

  if (state.sourceType === "upload" && !state.uploadedImageB64) {
    el.viewInspect.classList.add("is-hidden");
    el.viewPipeline.classList.add("is-hidden");
    el.viewCompare.classList.add("is-hidden");
    el.emptyUploadState.classList.remove("is-hidden");
    return;
  }

  el.emptyUploadState.classList.add("is-hidden");
  el.viewInspect.classList.toggle("is-hidden", viewName !== "inspect");
  el.viewPipeline.classList.toggle("is-hidden", viewName !== "pipeline");
  el.viewCompare.classList.toggle("is-hidden", viewName !== "compare");

  if (viewName === "compare") {
    runComparisonIfNeeded();
  }
}

function switchSourceTab(tabName) {
  state.sourceTab = tabName;
  el.sourceTabs.forEach((btn) => {
    const active = btn.dataset.sourceTab === tabName;
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-selected", String(active));
  });
  el.panelPresets.classList.toggle("is-hidden", tabName !== "presets");
  el.panelDataset.classList.toggle("is-hidden", tabName !== "dataset");
  el.panelUpload.classList.toggle("is-hidden", tabName !== "upload");

  if (tabName === "upload") {
    state.sourceType = "upload";
    if (!state.uploadedImageB64) {
      el.viewInspect.classList.add("is-hidden");
      el.viewPipeline.classList.add("is-hidden");
      el.viewCompare.classList.add("is-hidden");
      el.emptyUploadState.classList.remove("is-hidden");
      el.btnDownload.disabled = true;
    } else {
      el.emptyUploadState.classList.add("is-hidden");
      switchMainView(state.activeView);
    }
  } else {
    state.sourceType = "dataset";
    el.emptyUploadState.classList.add("is-hidden");
    switchMainView(state.activeView);
    if (!state.lastProcessData || state.lastProcessData.source !== state.selectedDatasetImage) {
      runActivePipeline();
    }
  }
}

function renderPresets() {
  el.presetList.innerHTML = "";
  state.catalog.presets.forEach((preset) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "specimen-row";
    btn.dataset.image = preset.image;
    if (state.sourceType === "dataset" && state.selectedDatasetImage === preset.image) {
      btn.classList.add("is-active");
    }

    const markClass = preset.category === "good" ? "specimen-mark-good" : "specimen-mark-failure";
    const markLabel = preset.category === "good" ? "Berhasil" : "Gagal";
    const thumbHtml = preset.thumb
      ? `<img class="specimen-thumb" src="${preset.thumb}" alt="Pratinjau ${preset.image}" width="44" height="44">`
      : "";

    btn.innerHTML = `
      ${thumbHtml}
      <span class="specimen-row-body">
        <span class="specimen-row-top">
          <span class="specimen-file">${preset.image}</span>
          <span class="specimen-mark ${markClass}">${markLabel}</span>
        </span>
        <span class="specimen-caption">${preset.label}</span>
      </span>
    `;
    btn.addEventListener("click", () => {
      state.sourceType = "dataset";
      state.selectedDatasetImage = preset.image;
      syncDatasetSelectionUI();
      runActivePipeline();
    });
    el.presetList.appendChild(btn);
  });
}

function renderDatasetDropdown(query = "") {
  const q = query.trim().toLowerCase();
  const all = state.catalog.test_images;
  state.filteredDatasetImages = q
    ? all.filter((item) => item.image.toLowerCase().includes(q))
    : all.slice();

  el.datasetSelect.innerHTML = "";
  if (state.filteredDatasetImages.length === 0) {
    const opt = document.createElement("option");
    opt.value = "";
    opt.textContent = "Tidak ada citra uji yang cocok";
    el.datasetSelect.appendChild(opt);
    el.datasetCounter.textContent = "0 dari 232 citra uji cocok dengan pencarian.";
    return;
  }

  state.filteredDatasetImages.forEach((item) => {
    const opt = document.createElement("option");
    opt.value = item.image;
    const f1Text = item.p1_f1 !== null ? ` | F1 ${item.p1_f1.toFixed(1)}%` : "";
    opt.textContent = `${item.image} (GT ${item.gt_fcr_pct.toFixed(1)}%${f1Text})`;
    el.datasetSelect.appendChild(opt);
  });

  if (state.filteredDatasetImages.some((i) => i.image === state.selectedDatasetImage)) {
    el.datasetSelect.value = state.selectedDatasetImage;
  }
  updateDatasetCounter();
}

function updateDatasetCounter() {
  const list = state.filteredDatasetImages;
  if (!list.length) return;
  const idx = list.findIndex((i) => i.image === state.selectedDatasetImage);
  el.datasetCounter.textContent =
    idx >= 0 ? `Citra ${idx + 1} dari ${list.length} citra uji.` : `${list.length} citra uji tersedia.`;
}

function syncDatasetSelectionUI() {
  document.querySelectorAll(".specimen-row").forEach((btn) => {
    btn.classList.toggle(
      "is-active",
      state.sourceType === "dataset" && btn.dataset.image === state.selectedDatasetImage
    );
  });
  if (state.filteredDatasetImages.some((i) => i.image === state.selectedDatasetImage)) {
    el.datasetSelect.value = state.selectedDatasetImage;
  }
  updateDatasetCounter();
}

function renderMethodOptions() {
  el.methodSelect.innerHTML = "";
  state.catalog.methods.forEach((m) => {
    const opt = document.createElement("option");
    opt.value = m.id;
    opt.textContent = m.name;
    el.methodSelect.appendChild(opt);
  });
  el.methodSelect.value = DEFAULT_PARAMS.method;
}

function setRightLayer(layerKey) {
  const data = state.lastProcessData;
  if (!data) return;
  if (layerKey === "error_map" && !data.has_gt) {
    layerKey = "overlay";
  }
  state.rightLayer = layerKey;
  el.layerButtons.forEach((btn) => {
    btn.classList.toggle("is-active", btn.dataset.layer === layerKey);
  });
  const src = data.stages[layerKey];
  const label = LAYER_LABELS[layerKey] || layerKey;
  el.imgAfter.src = src;
  el.imgSideAfter.src = src;
  el.captionRight.textContent = label;
  el.sideCaptionRight.textContent = label;
  el.errorLegend.classList.toggle("is-hidden", layerKey !== "error_map");
}

function renderProcessResult(data) {
  state.lastProcessData = data;
  el.emptyUploadState.classList.add("is-hidden");
  if (state.activeView === "inspect") {
    el.viewInspect.classList.remove("is-hidden");
  } else if (state.activeView === "pipeline") {
    el.viewPipeline.classList.remove("is-hidden");
  }

  const methodInfo = state.catalog.methods.find((m) => m.id === data.method);
  const presetInfo = state.catalog.presets.find((p) => p.image === data.source);

  el.activeSourceName.textContent = data.source;
  el.pipelineSourceName.textContent = data.source;

  if (presetInfo) {
    el.activeSourceBadge.textContent = presetInfo.category === "good" ? "Kasus Berhasil" : "Kasus Gagal";
    el.activeSourceBadge.className = `specimen-status ${
      presetInfo.category === "good" ? "specimen-mark-good" : "specimen-mark-failure"
    }`;
  } else {
    el.activeSourceBadge.className = "specimen-status is-hidden";
  }

  el.activeMethodSubtitle.textContent = presetInfo
    ? `${methodInfo ? methodInfo.name : data.method} · ${presetInfo.note}`
    : `${methodInfo ? methodInfo.name : data.method}`;
  el.runtimeChip.textContent = `${data.elapsed_ms} ms`;

  el.imgBefore.src = data.stages.orig;
  el.imgSideBefore.src = data.stages.orig;
  el.btnLayerError.disabled = !data.has_gt;
  if (!data.has_gt && state.rightLayer === "error_map") {
    state.rightLayer = "overlay";
  }
  setRightLayer(state.rightLayer);
  el.btnDownload.disabled = false;

  el.filmstripList.innerHTML = "";
  el.pipelineGallery.innerHTML = "";
  STAGE_CARDS_META.forEach((meta) => {
    const src = data.stages[meta.key];

    const tile = document.createElement("button");
    tile.type = "button";
    tile.className = "film-tile";
    tile.innerHTML = `
      <img src="${src}" alt="Tahap ${meta.num}: ${meta.title}">
      <span class="film-tile-label">${meta.num} ${meta.short}</span>
    `;
    tile.addEventListener("click", () => {
      openLightbox(`${meta.num}. ${meta.title} (${data.source})`, src, meta.desc);
    });
    el.filmstripList.appendChild(tile);

    const plate = document.createElement("article");
    plate.className = "plate-card";
    plate.innerHTML = `
      <div class="plate-head">
        <h3 class="plate-title">${meta.title}</h3>
        <span class="plate-num">TAHAP ${meta.num}</span>
      </div>
      <button type="button" class="plate-btn" aria-label="Perbesar tahap ${meta.num}: ${meta.title}">
        <img src="${src}" alt="Tahap ${meta.num}: ${meta.title}">
      </button>
      <p class="plate-desc">${meta.desc}</p>
    `;
    plate.querySelector(".plate-btn").addEventListener("click", () => {
      openLightbox(`${meta.num}. ${meta.title} (${data.source})`, src, meta.desc);
    });
    el.pipelineGallery.appendChild(plate);
  });

  el.metricFcrPred.textContent = `${data.fcr_pred.toFixed(2)}%`;
  el.fcrBarPred.style.width = `${Math.max(0, Math.min(100, data.fcr_pred))}%`;

  if (data.has_gt && data.gt_metrics) {
    const gm = data.gt_metrics;
    el.fcrGtMarker.style.left = `${Math.max(0, Math.min(100, gm.fcr_gt))}%`;
    el.fcrGtMarker.classList.remove("is-hidden");
    const diff = data.fcr_pred - gm.fcr_gt;
    const sign = diff >= 0 ? "+" : "";
    el.fcrGtCompare.innerHTML = `Aktual GT: <strong>${gm.fcr_gt.toFixed(2)}%</strong> &middot; Selisih: <strong>${sign}${diff.toFixed(2)} pp</strong>`;

    const unionPx = gm.tp + gm.fp + gm.fn;
    const tpPct = unionPx > 0 ? (gm.tp / unionPx) * 100 : 0;
    const fpPct = unionPx > 0 ? (gm.fp / unionPx) * 100 : 0;
    const fnPct = unionPx > 0 ? (gm.fn / unionPx) * 100 : 0;

    el.gtSummaryBox.innerHTML = `
      <div class="metric-ledger">
        <div class="metric-cell">
          <span class="metric-cell-label">F1-Score</span>
          <span class="metric-cell-val">${gm.f1.toFixed(2)}%</span>
        </div>
        <div class="metric-cell">
          <span class="metric-cell-label">IoU</span>
          <span class="metric-cell-val">${gm.iou.toFixed(2)}%</span>
        </div>
        <div class="metric-cell">
          <span class="metric-cell-label">Recall</span>
          <span class="metric-cell-val">${gm.recall.toFixed(2)}%</span>
        </div>
        <div class="metric-cell">
          <span class="metric-cell-label">Precision</span>
          <span class="metric-cell-val">${gm.precision.toFixed(2)}%</span>
        </div>
      </div>
      <div class="pixel-share-wrap">
        <div class="pixel-share-head">Proporsi area deteksi (TP / FP / FN)</div>
        <div class="pixel-share-bar" aria-hidden="true">
          <div class="share-tp" style="width:${tpPct.toFixed(1)}%"></div>
          <div class="share-fp" style="width:${fpPct.toFixed(1)}%"></div>
          <div class="share-fn" style="width:${fnPct.toFixed(1)}%"></div>
        </div>
        <div class="pixel-share-labels">
          <span>TP ${tpPct.toFixed(1)}%</span>
          <span>FP ${fpPct.toFixed(1)}%</span>
          <span>FN ${fnPct.toFixed(1)}%</span>
        </div>
      </div>
    `;
  } else {
    el.fcrGtMarker.classList.add("is-hidden");
    el.fcrGtCompare.textContent = "Tidak ada mask Ground-Truth untuk citra ini.";
    el.gtSummaryBox.innerHTML = `
      <p class="gt-empty-note">Citra unggahan tanpa Ground-Truth: menampilkan estimasi luas genangan (FCR) dan fitur tekstur Masked GLCM secara langsung.</p>
    `;
  }

  const fr = data.preprocessing_fr;
  el.metricFrMed.textContent = `${formatNum(fr.median_psnr, 2, " dB")} / ${formatNum(fr.median_ssim, 3)}`;
  el.metricFrClahe.textContent = `${formatNum(fr.clahe_psnr, 2, " dB")} / ${formatNum(fr.clahe_ssim, 3)}`;

  const gmMasked = data.glcm.masked;
  const gmUnmasked = data.glcm.unmasked;
  const rows = [
    ["Contrast", gmMasked.contrast, gmUnmasked.contrast],
    ["Correlation", gmMasked.correlation, gmUnmasked.correlation],
    ["Energy", gmMasked.energy, gmUnmasked.energy],
    ["Homogeneity", gmMasked.homogeneity, gmUnmasked.homogeneity],
  ];
  el.glcmTbody.innerHTML = rows
    .map(
      ([label, mVal, uVal]) => `
        <tr>
          <td>${label}</td>
          <td class="num num-masked">${formatNum(mVal, 4)}</td>
          <td class="num">${formatNum(uVal, 4)}</td>
        </tr>
      `
    )
    .join("");

  if (gmMasked.energy && gmUnmasked.energy && gmMasked.energy > 0) {
    const inflation = ((gmUnmasked.energy - gmMasked.energy) / gmMasked.energy) * 100;
    const sign = inflation >= 0 ? "+" : "";
    el.glcmBiasNote.innerHTML = `Bias metode Naif pada Energy: <strong>${sign}${inflation.toFixed(1)}%</strong> akibat kontaminasi piksel latar belakang nol.`;
  } else {
    el.glcmBiasNote.textContent = "Masked GLCM membuang piksel latar belakang nol agar tekstur permukaan air tidak bias.";
  }
}

function getCompareSignature() {
  const p = getCurrentParams();
  const srcKey =
    state.sourceType === "dataset"
      ? `ds:${state.selectedDatasetImage}`
      : `up:${state.uploadedFileName}:${state.uploadedMaskB64 ? 1 : 0}`;
  return JSON.stringify({ srcKey, clip: p.clip_limit, med: p.median_k, cl: p.close_k, op: p.open_k, alpha: p.alpha_grad });
}

function renderCompareCards() {
  const data = state.lastCompareData;
  if (!data) return;
  el.compareSourceName.textContent = data.has_gt
    ? `${data.source} (GT ${data.fcr_gt.toFixed(2)}%)`
    : data.source;
  el.btnCmpError.disabled = !data.has_gt;
  if (!data.has_gt && state.compareMode === "error_map") {
    state.compareMode = "overlay";
  }
  el.compareModeBtns.forEach((btn) => {
    btn.classList.toggle("is-active", btn.dataset.cmpMode === state.compareMode);
  });

  el.compareGrid.innerHTML = "";
  data.methods.forEach((m) => {
    const isProposed = m.id.startsWith("P");
    const imgSrc = m[state.compareMode] || m.overlay;
    const card = document.createElement("article");
    card.className = `cmp-card${isProposed ? " is-proposed" : ""}`;

    const gtLine = m.gt_metrics
      ? `<span>F1 <strong>${m.gt_metrics.f1.toFixed(1)}%</strong></span>
         <span>IoU <strong>${m.gt_metrics.iou.toFixed(1)}%</strong></span>
         <span>Rec <strong>${m.gt_metrics.recall.toFixed(1)}%</strong></span>`
      : `<span>Tanpa Ground-Truth</span>`;

    card.innerHTML = `
      <div class="plate-head">
        <h3 class="plate-title">${m.short}</h3>
        ${isProposed ? '<span class="cmp-tag">Usulan</span>' : ""}
      </div>
      <button type="button" class="plate-btn" aria-label="Perbesar hasil ${m.name}">
        <img src="${imgSrc}" alt="Hasil ${m.name} untuk ${data.source}">
      </button>
      <div class="cmp-metrics">
        <span>FCR <strong>${m.fcr_pred.toFixed(2)}%</strong></span>
        ${gtLine}
      </div>
    `;
    card.querySelector(".plate-btn").addEventListener("click", () => {
      openLightbox(
        `${m.name} (${data.source})`,
        imgSrc,
        `Estimasi Luas Genangan (FCR): ${m.fcr_pred.toFixed(2)}%${
          m.gt_metrics ? ` | F1: ${m.gt_metrics.f1.toFixed(2)}% | IoU: ${m.gt_metrics.iou.toFixed(2)}%` : ""
        }`
      );
    });
    el.compareGrid.appendChild(card);
  });
}

async function runActivePipeline() {
  showError("");
  if (state.sourceType === "upload" && !state.uploadedImageB64) {
    el.viewInspect.classList.add("is-hidden");
    el.viewPipeline.classList.add("is-hidden");
    el.viewCompare.classList.add("is-hidden");
    el.emptyUploadState.classList.remove("is-hidden");
    return;
  }

  const params = getCurrentParams();
  const label = state.sourceType === "dataset" ? state.selectedDatasetImage : state.uploadedFileName;
  setLoading(true, `Memproses segmentasi CIE L*a*b* + K-Means untuk ${label}...`);

  try {
    const endpoint = state.sourceType === "dataset" ? "/api/process/dataset" : "/api/process/upload";
    const payload =
      state.sourceType === "dataset"
        ? { ...params, image_name: state.selectedDatasetImage }
        : {
            ...params,
            filename: state.uploadedFileName || "citra_unggah.png",
            image_b64: state.uploadedImageB64,
            mask_b64: state.uploadedMaskB64,
          };

    const resp = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const body = await resp.json();
    if (!resp.ok) {
      throw new Error(body.detail || "Terjadi kesalahan saat memproses citra.");
    }
    renderProcessResult(body);
    if (state.activeView === "compare") {
      await runComparisonIfNeeded(true);
    }
  } catch (err) {
    showError(`Gagal memproses citra: ${err.message} Periksa berkas atau parameter lalu klik Proses Citra.`);
  } finally {
    setLoading(false);
  }
}

async function runComparisonIfNeeded(force = false) {
  if (state.sourceType === "upload" && !state.uploadedImageB64) return;
  const sig = getCompareSignature();
  if (!force && state.lastCompareData && state.lastCompareSignature === sig) {
    renderCompareCards();
    return;
  }

  showError("");
  const params = getCurrentParams();
  const label = state.sourceType === "dataset" ? state.selectedDatasetImage : state.uploadedFileName;
  setLoading(true, `Menjalankan perbandingan 6 metode pada ${label}...`);

  try {
    const endpoint = state.sourceType === "dataset" ? "/api/compare/dataset" : "/api/compare/upload";
    const payload =
      state.sourceType === "dataset"
        ? { ...params, image_name: state.selectedDatasetImage }
        : {
            ...params,
            filename: state.uploadedFileName || "citra_unggah.png",
            image_b64: state.uploadedImageB64,
            mask_b64: state.uploadedMaskB64,
          };

    const resp = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const body = await resp.json();
    if (!resp.ok) {
      throw new Error(body.detail || "Gagal menjalankan perbandingan metode.");
    }
    state.lastCompareData = body;
    state.lastCompareSignature = sig;
    renderCompareCards();
  } catch (err) {
    showError(`Gagal membandingkan metode: ${err.message}`);
  } finally {
    setLoading(false);
  }
}

function openLightbox(title, src, caption) {
  state.lastFocusedBeforeModal = document.activeElement;
  el.lightboxTitle.textContent = title;
  el.lightboxImg.src = src;
  el.lightboxImg.alt = title;
  el.lightboxCaption.textContent = caption || "";
  el.lightbox.classList.remove("is-hidden");
  el.btnCloseLightbox.focus();
}

function closeLightbox() {
  if (el.lightbox.classList.contains("is-hidden")) return;
  el.lightbox.classList.add("is-hidden");
  if (state.lastFocusedBeforeModal && typeof state.lastFocusedBeforeModal.focus === "function") {
    state.lastFocusedBeforeModal.focus();
  }
}

function readFileAsDataURL(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(new Error("Gagal membaca berkas dari perangkat."));
    reader.readAsDataURL(file);
  });
}

function stepDatasetImage(delta) {
  const list = state.filteredDatasetImages;
  if (!list.length) return;
  const curIdx = list.findIndex((i) => i.image === state.selectedDatasetImage);
  const nextIdx = curIdx < 0 ? 0 : (curIdx + delta + list.length) % list.length;
  state.sourceType = "dataset";
  state.selectedDatasetImage = list[nextIdx].image;
  syncDatasetSelectionUI();
  runActivePipeline();
}

function downloadCurrentOverlay() {
  if (!state.lastProcessData) return;
  const link = document.createElement("a");
  const cleanName = state.lastProcessData.source.replace(/\.[^.]+$/, "");
  link.href = state.lastProcessData.stages.overlay;
  link.download = `overlay_${cleanName}_${state.lastProcessData.method}.png`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}

function resetDefaultParams() {
  el.methodSelect.value = DEFAULT_PARAMS.method;
  el.paramClip.value = DEFAULT_PARAMS.clip_limit;
  el.paramMedian.value = DEFAULT_PARAMS.median_k;
  el.paramClose.value = DEFAULT_PARAMS.close_k;
  el.paramOpen.value = DEFAULT_PARAMS.open_k;
  el.paramAlpha.value = DEFAULT_PARAMS.alpha_grad;
  syncSliderOutputs();
  runActivePipeline();
}

function bindEvents() {
  el.tabInspect.addEventListener("click", () => switchMainView("inspect"));
  el.tabPipeline.addEventListener("click", () => switchMainView("pipeline"));
  el.tabCompare.addEventListener("click", () => switchMainView("compare"));
  el.btnDownload.addEventListener("click", downloadCurrentOverlay);

  el.btnModeSlider.addEventListener("click", () => setCanvasMode("slider"));
  el.btnModeSide.addEventListener("click", () => setCanvasMode("side"));

  el.sourceTabs.forEach((btn) => {
    btn.addEventListener("click", () => switchSourceTab(btn.dataset.sourceTab));
  });

  el.datasetSearch.addEventListener("input", (e) => {
    renderDatasetDropdown(e.target.value);
  });

  el.datasetSelect.addEventListener("change", (e) => {
    if (!e.target.value) return;
    state.sourceType = "dataset";
    state.selectedDatasetImage = e.target.value;
    syncDatasetSelectionUI();
    runActivePipeline();
  });

  el.btnPrevImg.addEventListener("click", () => stepDatasetImage(-1));
  el.btnNextImg.addEventListener("click", () => stepDatasetImage(1));

  el.btnEmptyPickFile.addEventListener("click", () => {
    el.uploadImageInput.click();
  });

  el.uploadImageInput.addEventListener("change", async (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    showError("");
    try {
      state.uploadedImageB64 = await readFileAsDataURL(file);
      state.uploadedFileName = file.name;
      state.sourceType = "upload";
      el.uploadImageStatus.textContent = `Dipilih: ${file.name} (${(file.size / 1024).toFixed(0)} KB)`;
      el.btnClearUpload.classList.remove("is-hidden");
      await runActivePipeline();
    } catch (err) {
      showError(err.message);
    }
  });

  el.uploadMaskInput.addEventListener("change", async (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) {
      state.uploadedMaskB64 = null;
      el.uploadMaskStatus.textContent = "Unggah jika ingin melihat Error Map TP/FP/FN.";
      return;
    }
    try {
      state.uploadedMaskB64 = await readFileAsDataURL(file);
      el.uploadMaskStatus.textContent = `Mask GT: ${file.name}`;
      if (state.uploadedImageB64) {
        await runActivePipeline();
      }
    } catch (err) {
      showError(err.message);
    }
  });

  el.btnClearUpload.addEventListener("click", () => {
    state.uploadedImageB64 = null;
    state.uploadedMaskB64 = null;
    state.uploadedFileName = "";
    el.uploadImageInput.value = "";
    el.uploadMaskInput.value = "";
    el.uploadImageStatus.textContent = "Belum ada citra yang dipilih.";
    el.uploadMaskStatus.textContent = "Unggah jika ingin melihat Error Map TP/FP/FN.";
    el.btnClearUpload.classList.add("is-hidden");
    el.btnDownload.disabled = true;
    el.viewInspect.classList.add("is-hidden");
    el.viewPipeline.classList.add("is-hidden");
    el.viewCompare.classList.add("is-hidden");
    el.emptyUploadState.classList.remove("is-hidden");
  });

  el.methodSelect.addEventListener("change", runActivePipeline);

  [el.paramClip, el.paramMedian, el.paramClose, el.paramOpen, el.paramAlpha].forEach((input) => {
    input.addEventListener("input", syncSliderOutputs);
  });

  el.btnRun.addEventListener("click", runActivePipeline);
  el.btnReset.addEventListener("click", resetDefaultParams);

  el.compareSlider.addEventListener("input", (e) => {
    updateCompareSliderPosition(e.target.value);
  });

  el.layerButtons.forEach((btn) => {
    btn.addEventListener("click", () => setRightLayer(btn.dataset.layer));
  });

  el.btnZoomRight.addEventListener("click", () => {
    if (!state.lastProcessData) return;
    const key = state.rightLayer;
    openLightbox(
      `${LAYER_LABELS[key]} (${state.lastProcessData.source})`,
      state.lastProcessData.stages[key],
      `Estimasi Luas Genangan (FCR): ${state.lastProcessData.fcr_pred.toFixed(2)}%`
    );
  });

  el.compareModeBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      state.compareMode = btn.dataset.cmpMode;
      renderCompareCards();
    });
  });

  el.btnCloseLightbox.addEventListener("click", closeLightbox);
  el.lightbox.addEventListener("click", (e) => {
    if (e.target && e.target.dataset && e.target.dataset.closeLightbox === "true") {
      closeLightbox();
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      closeLightbox();
      return;
    }
    const tag = document.activeElement ? document.activeElement.tagName : "";
    if (tag === "INPUT" || tag === "SELECT" || tag === "TEXTAREA") return;
    if (!el.lightbox.classList.contains("is-hidden")) return;

    if (e.key >= "1" && e.key <= "5" && state.activeView === "inspect") {
      const targetLayer = LAYER_KEYS[Number(e.key) - 1];
      if (targetLayer === "error_map" && el.btnLayerError.disabled) return;
      setRightLayer(targetLayer);
    } else if (e.key === "[" && state.sourceType === "dataset") {
      stepDatasetImage(-1);
    } else if (e.key === "]" && state.sourceType === "dataset") {
      stepDatasetImage(1);
    }
  });
}

async function init() {
  syncSliderOutputs();
  updateCompareSliderPosition(el.compareSlider.value);
  bindEvents();
  setLoading(true, "Memuat katalog 232 citra uji dan profil kalibrasi...");

  try {
    const resp = await fetch("/api/catalog");
    if (!resp.ok) {
      throw new Error("Server lokal belum merespons katalog citra.");
    }
    state.catalog = await resp.json();
    renderMethodOptions();
    renderPresets();
    renderDatasetDropdown();
    setLoading(false);
    await runActivePipeline();
  } catch (err) {
    setLoading(false);
    showError(`Gagal memuat katalog awal: ${err.message} Pastikan server run_gui.py berjalan.`);
  }
}

init();
