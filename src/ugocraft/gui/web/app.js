"use strict";

const $ = (id) => document.getElementById(id);

const elements = {
  version: $("version"),
  appHeader: $("app-header"),
  toggleHeader: $("toggle-header"),
  message: $("message"),
  messageTitle: $("message-title"),
  messageBody: $("message-body"),
  messageDetailsWrap: $("message-details-wrap"),
  messageDetails: $("message-details"),
  inputPath: $("input-path"),
  outputPath: $("output-path"),
  inputDropZone: $("input-drop-zone"),
  preset: $("preset"),
  scale: $("scale"),
  width: $("width"),
  fps: $("fps"),
  colors: $("colors"),
  maxFrames: $("max-frames"),
  start: $("start"),
  duration: $("duration"),
  overwrite: $("overwrite"),
  videoPreview: $("video-preview"),
  previewPlaceholder: $("preview-placeholder"),
  previewName: $("preview-name"),
  previewMeta: $("preview-meta"),
  planPlaceholder: $("plan-placeholder"),
  planContent: $("plan-content"),
  planInput: $("plan-input"),
  planOutput: $("plan-output"),
  planFrames: $("plan-frames"),
  planDuration: $("plan-duration"),
  planWarnings: $("plan-warnings"),
  progressPanel: $("progress-panel"),
  progressPhase: $("progress-phase"),
  progressPercent: $("progress-percent"),
  progressBar: $("progress-bar"),
  convertButton: $("convert-button"),
  cancelButton: $("cancel-button"),
  openButton: $("open-button"),
};

const state = {
  ready: false,
  presets: new Map(),
  scaleOverridden: false,
  media: null,
  plan: null,
  jobId: null,
  running: false,
  pollTimer: null,
  planTimer: null,
  dragDepth: 0,
  previewRequestId: 0,
};

function showMessage(title, body, details = "", success = false) {
  elements.messageTitle.textContent = title;
  elements.messageBody.textContent = body;
  elements.messageDetails.textContent = details || "";
  elements.messageDetailsWrap.classList.toggle("hidden", !details);
  elements.message.classList.toggle("success", success);
  elements.message.classList.remove("hidden");
}

function hideMessage() {
  elements.message.classList.add("hidden");
}

function setHeaderCollapsed(collapsed) {
  elements.appHeader.classList.toggle("is-collapsed", collapsed);
  document.body.classList.toggle("header-collapsed", collapsed);
  elements.toggleHeader.setAttribute("aria-expanded", String(!collapsed));
  elements.toggleHeader.title = collapsed ? "ヘッダーを展開する" : "ヘッダーを折りたたむ";
  elements.toggleHeader.querySelector("span").textContent = collapsed ? "▼" : "▲";
}

function handleFailure(response) {
  const error = response?.error || {};
  showMessage("処理できませんでした", error.message || "不明なエラーです。", error.details || "");
}

function numberOrNull(element) {
  return element.value.trim() === "" ? null : Number(element.value);
}

function suggestedOutputPath(inputPath) {
  const separator = Math.max(inputPath.lastIndexOf("/"), inputPath.lastIndexOf("\\"));
  const extension = inputPath.lastIndexOf(".");
  return extension > separator
    ? `${inputPath.slice(0, extension)}.gif`
    : `${inputPath}.gif`;
}

function inputFileName(path) {
  const parts = path.split(/[\\/]/);
  return parts.at(-1) || path;
}

function showPreviewPlaceholder(message, loading = false) {
  elements.videoPreview.classList.add("hidden");
  elements.videoPreview.removeAttribute("src");
  elements.previewPlaceholder.textContent = message;
  elements.previewPlaceholder.classList.toggle("is-loading", loading);
  elements.previewPlaceholder.classList.remove("hidden");
}

function resetPreview() {
  state.previewRequestId += 1;
  elements.previewName.textContent = "入力動画";
  elements.previewMeta.textContent = "未選択";
  showPreviewPlaceholder("動画を選択するとプレビューが表示されます。");
}

function beginPreview(path) {
  const requestId = ++state.previewRequestId;
  elements.previewName.textContent = inputFileName(path);
  elements.previewMeta.textContent = "動画を解析しています";
  showPreviewPlaceholder("プレビューを準備しています…", true);
  return requestId;
}

function setPreviewMetadata(media) {
  const codec = media.video_codec ? ` · ${media.video_codec}` : "";
  elements.previewMeta.textContent = `${media.width}×${media.height} · ${media.duration_seconds.toFixed(2)}秒${codec}`;
}

async function loadPreview(path, requestId) {
  const response = await window.pywebview.api.create_preview(path);
  if (requestId !== state.previewRequestId) return;
  if (!response.ok) {
    showPreviewPlaceholder("プレビューを生成できませんでした。");
    return;
  }

  elements.videoPreview.onload = () => {
    if (requestId !== state.previewRequestId) return;
    elements.previewPlaceholder.classList.add("hidden");
    elements.previewPlaceholder.classList.remove("is-loading");
    elements.videoPreview.classList.remove("hidden");
  };
  elements.videoPreview.onerror = () => {
    if (requestId !== state.previewRequestId) return;
    showPreviewPlaceholder("プレビューを表示できませんでした。");
  };
  elements.videoPreview.src = response.data.data_url;
}

function buildRequest() {
  return {
    input_path: elements.inputPath.value.trim(),
    output_path: elements.outputPath.value.trim(),
    preset: elements.preset.value || "small",
    start_seconds: numberOrNull(elements.start) ?? 0,
    duration_seconds: numberOrNull(elements.duration),
    scale_percent: state.scaleOverridden ? numberOrNull(elements.scale) : null,
    width: numberOrNull(elements.width),
    fps: numberOrNull(elements.fps),
    colors: numberOrNull(elements.colors),
    max_frames: numberOrNull(elements.maxFrames),
    loop_count: 0,
    overwrite: elements.overwrite.checked,
  };
}

function setBusy(running) {
  state.running = running;
  document.querySelectorAll("input, select, #select-input, #select-output").forEach((element) => {
    element.disabled = running;
  });
  elements.convertButton.disabled = running || !state.plan;
  elements.cancelButton.classList.toggle("hidden", !running);
  if (running) elements.openButton.classList.add("hidden");
}

function applyPreset(id) {
  const preset = state.presets.get(id);
  if (!preset) return;
  state.scaleOverridden = false;
  elements.scale.value = preset.scale_percent;
  elements.width.value = "";
  elements.fps.value = preset.fps;
  elements.colors.value = preset.colors;
  elements.maxFrames.value = preset.max_frames;
  schedulePlan();
}

function renderPlan(plan) {
  state.plan = plan;
  elements.planPlaceholder.classList.add("hidden");
  elements.planContent.classList.remove("hidden");
  elements.planInput.textContent = `${state.media.width}×${state.media.height}`;
  elements.planOutput.textContent = `${plan.width}×${plan.height}（${plan.scale_percent.toFixed(1)}%）`;
  elements.planFrames.textContent = `${plan.frame_count}枚 / ${plan.effective_fps.toFixed(2)} FPS`;
  elements.planDuration.textContent = `${plan.duration_seconds.toFixed(2)}秒`;

  elements.planWarnings.replaceChildren();
  for (const warning of plan.warnings) {
    const item = document.createElement("li");
    item.textContent = warning;
    elements.planWarnings.append(item);
  }
  elements.planWarnings.classList.toggle("hidden", plan.warnings.length === 0);
  elements.convertButton.disabled = state.running;
}

function clearPlan() {
  state.plan = null;
  elements.planPlaceholder.classList.remove("hidden");
  elements.planContent.classList.add("hidden");
  elements.planWarnings.classList.add("hidden");
  elements.convertButton.disabled = true;
}

async function refreshPlan() {
  if (!state.ready || state.running || !elements.inputPath.value.trim()) {
    clearPlan();
    return;
  }
  const response = await window.pywebview.api.create_plan(buildRequest());
  if (!response.ok) {
    clearPlan();
    handleFailure(response);
    return;
  }
  hideMessage();
  renderPlan(response.data);
}

function schedulePlan() {
  window.clearTimeout(state.planTimer);
  state.planTimer = window.setTimeout(refreshPlan, 260);
}

async function selectInput() {
  const response = await window.pywebview.api.select_input_file();
  if (!response.ok) return handleFailure(response);
  if (!response.data) return;
  elements.inputPath.value = response.data.input_path;
  elements.outputPath.value = response.data.suggested_output;
  await loadMedia();
}

window.ugocraftHandleDroppedFiles = async (paths) => {
  state.dragDepth = 0;
  elements.inputDropZone.classList.remove("drag-active");
  if (state.running) {
    showMessage("動画を変更できません", "変換をキャンセルまたは完了してから、別の動画をドロップしてください。");
    return;
  }
  if (!Array.isArray(paths) || paths.length !== 1) {
    showMessage("1つの動画を選んでください", "動画ファイルは1つずつドロップしてください。");
    return;
  }
  const path = String(paths[0]);
  hideMessage();
  elements.inputPath.value = path;
  elements.outputPath.value = suggestedOutputPath(path);
  await loadMedia();
};

async function selectOutput() {
  const response = await window.pywebview.api.select_output_file(elements.outputPath.value.trim());
  if (!response.ok) return handleFailure(response);
  if (!response.data) return;
  elements.outputPath.value = response.data;
  schedulePlan();
}

async function loadMedia() {
  const path = elements.inputPath.value.trim();
  if (!path) {
    state.media = null;
    resetPreview();
    clearPlan();
    return;
  }
  const previewRequestId = beginPreview(path);
  const response = await window.pywebview.api.probe_video(path);
  if (previewRequestId !== state.previewRequestId) return;
  if (!response.ok) {
    state.media = null;
    elements.previewMeta.textContent = "解析できませんでした";
    showPreviewPlaceholder("動画を読み込めませんでした。");
    clearPlan();
    handleFailure(response);
    return;
  }
  state.media = response.data;
  setPreviewMetadata(response.data);
  elements.duration.placeholder = `${response.data.duration_seconds.toFixed(2)}（末尾まで）`;
  void loadPreview(path, previewRequestId);
  await refreshPlan();
}

function renderProgress(status) {
  const phaseLabels = {
    analyzing: "動画を解析しています",
    generating_palette: "カラーパレットを生成しています",
    encoding: "GIFを書き出しています",
    completed: "完了しました",
  };
  const percent = Math.max(0, Math.min(100, Number(status.percent) || 0));
  elements.progressPhase.textContent = phaseLabels[status.phase] || "準備しています";
  elements.progressPercent.textContent = `${percent.toFixed(0)}%`;
  elements.progressBar.style.width = `${percent}%`;
}

async function pollJob() {
  if (!state.jobId) return;
  const response = await window.pywebview.api.get_job_status(state.jobId);
  if (!response.ok) {
    finishPolling();
    setBusy(false);
    handleFailure(response);
    return;
  }
  const status = response.data;
  renderProgress(status);
  if (status.state === "queued" || status.state === "running") return;

  finishPolling();
  setBusy(false);
  if (status.state === "completed") {
    elements.openButton.classList.remove("hidden");
    const size = status.result.file_size_bytes / (1024 * 1024);
    showMessage("GIFを作成しました", `${status.result.output_path}（${size.toFixed(2)} MiB）`, "", true);
  } else if (status.state === "cancelled") {
    showMessage("変換をキャンセルしました", "作成途中のファイルは削除されました。");
  } else {
    handleFailure({ ok: false, error: status.error });
  }
}

function finishPolling() {
  if (state.pollTimer) window.clearInterval(state.pollTimer);
  state.pollTimer = null;
}

async function startConversion() {
  hideMessage();
  const response = await window.pywebview.api.start_conversion(buildRequest());
  if (!response.ok) return handleFailure(response);
  state.jobId = response.data.job_id;
  elements.progressPanel.classList.remove("hidden");
  renderProgress({ phase: "analyzing", percent: 0 });
  setBusy(true);
  state.pollTimer = window.setInterval(pollJob, 350);
  await pollJob();
}

async function cancelConversion() {
  if (!state.jobId) return;
  elements.cancelButton.disabled = true;
  const response = await window.pywebview.api.cancel_conversion(state.jobId);
  elements.cancelButton.disabled = false;
  if (!response.ok) handleFailure(response);
}

async function openOutput() {
  if (!state.jobId) return;
  const response = await window.pywebview.api.open_output(state.jobId);
  if (!response.ok) handleFailure(response);
}

async function initialize() {
  const response = await window.pywebview.api.get_app_info();
  if (!response.ok) return handleFailure(response);
  elements.version.textContent = `v${response.data.version}`;
  setHeaderCollapsed(Boolean(response.data.header_collapsed));
  for (const preset of response.data.presets) {
    state.presets.set(preset.id, preset);
    const option = document.createElement("option");
    option.value = preset.id;
    option.textContent = `${preset.label} — ${preset.scale_percent}% / 長辺${preset.max_long_edge}pxまで / ${preset.fps} FPS`;
    elements.preset.append(option);
  }
  state.ready = true;
  applyPreset("small");
}

$("select-input").addEventListener("click", selectInput);
$("select-output").addEventListener("click", selectOutput);
$("dismiss-message").addEventListener("click", hideMessage);
elements.toggleHeader.addEventListener("click", async () => {
  const collapsed = !elements.appHeader.classList.contains("is-collapsed");
  setHeaderCollapsed(collapsed);
  const response = await window.pywebview.api.set_header_collapsed(collapsed);
  if (!response.ok) handleFailure(response);
});
elements.convertButton.addEventListener("click", startConversion);
elements.cancelButton.addEventListener("click", cancelConversion);
elements.openButton.addEventListener("click", openOutput);
elements.preset.addEventListener("change", () => applyPreset(elements.preset.value));
elements.scale.addEventListener("input", () => {
  state.scaleOverridden = true;
  schedulePlan();
});
elements.inputPath.addEventListener("change", loadMedia);
elements.outputPath.addEventListener("change", schedulePlan);

elements.inputDropZone.addEventListener("dragenter", (event) => {
  event.preventDefault();
  state.dragDepth += 1;
  elements.inputDropZone.classList.add("drag-active");
});
elements.inputDropZone.addEventListener("dragover", (event) => {
  event.preventDefault();
});
elements.inputDropZone.addEventListener("dragleave", () => {
  state.dragDepth = Math.max(0, state.dragDepth - 1);
  if (state.dragDepth === 0) elements.inputDropZone.classList.remove("drag-active");
});
elements.inputDropZone.addEventListener("drop", (event) => {
  event.preventDefault();
  state.dragDepth = 0;
  elements.inputDropZone.classList.remove("drag-active");
});

for (const element of [
  elements.width, elements.fps, elements.colors, elements.maxFrames,
  elements.start, elements.duration, elements.overwrite,
]) {
  element.addEventListener("input", schedulePlan);
  element.addEventListener("change", schedulePlan);
}

window.addEventListener("pywebviewready", initialize);
