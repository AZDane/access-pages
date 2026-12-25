import {t, initializeLanguages, translatedPage, guestLanguage, configureGuestLanguage} from "./guest-i18n.js";
import {AccessConnectionError, createAccessApi} from "./access-api.js";

const title = document.getElementById("title");
const description = document.getElementById("description");
const resources = document.getElementById("resources");
const guestBranding = document.getElementById("guest-branding");
const deviceDetails = document.getElementById("device-details");
const deviceDetailsTitle = document.getElementById("device-details-title");
const deviceDetailsContent = document.getElementById("device-details-content");
const deviceDetailsClose = document.getElementById("device-details-close");
const deviceDetailsStatus = document.getElementById("device-details-status");
const statusBox = document.getElementById("status");
const actionFeedback = document.getElementById("action-feedback");
const actionFeedbackMessage = document.getElementById("action-feedback-message");
const actionFeedbackDismiss = document.getElementById("action-feedback-dismiss");
const previewToolbar = document.getElementById("preview-toolbar");
const previewBackButton = document.getElementById("preview-back");
const proximityDialog = document.getElementById("proximity-dialog");
const proximityCancelButton = document.getElementById("proximity-cancel");
const proximityContinueButton = document.getElementById("proximity-continue");
const verificationDialog = document.getElementById("verification-dialog");
const verificationForm = document.getElementById("verification-form");
const verificationCode = document.getElementById("verification-code");
const verificationMessage = document.getElementById("verification-message");
const verificationStatus = document.getElementById("verification-status");
const sendVerificationButton = document.getElementById("send-verification");
const pasteVerificationButton = document.getElementById("paste-verification");

const isWallTablet = document.documentElement.dataset.wallTablet === "true";
let tabletVisit = "", tabletFreshTimer = null;
const qrExpanded = new Map();
function clearTabletQr() {
  if (!isWallTablet) return;
  clearTimeout(tabletFreshTimer);
  tabletVisit = "";
  resources.querySelectorAll(".wall-qr-content").forEach(node => node.replaceChildren());
  if (lastLayoutPage) lastLayoutPage = null;
}
function renderQrCard(card, resource) {
  card.classList.add("wall-qr-card");
  const title = document.createElement("h2"); title.textContent = t(resource.name);
  const content = document.createElement("div"); content.className = "wall-qr-content";
  const note = document.createElement("p"); note.textContent = resource.id === "wall-wifi" && resource.qr ? resource.message : t(resource.message);
  if (resource.qr) {
    const qr = window.qrcodegen.QrCode.encodeText(resource.qr, window.qrcodegen.QrCode.Ecc.MEDIUM);
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", `0 0 ${qr.size + 8} ${qr.size + 8}`);
    svg.setAttribute("role", "img"); svg.setAttribute("aria-label", t(resource.name));
    let pathData = "";
    for (let y = 0; y < qr.size; y++) for (let x = 0; x < qr.size; x++) {
      if (qr.getModule(x, y)) pathData += `M${x + 4},${y + 4}h1v1h-1z `;
    }
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path"); path.setAttribute("d", pathData); path.setAttribute("fill", "black");
    svg.append(path); content.append(svg);
  } else {
    content.classList.add("wall-qr-placeholder");
    content.textContent = resource.message === "QR appears on the paired tablet" ? "▦" : "";
  }
  content.append(note);
  if (resource.qr || resource.message === "QR appears on the paired tablet") {
    const button = document.createElement("button"); button.type = "button";
    button.className = "wall-qr-toggle";
    const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    icon.setAttribute("aria-hidden", "true");icon.setAttribute("viewBox", "0 0 24 24");icon.setAttribute("width", "20");icon.setAttribute("height", "20");
    const shape = document.createElementNS("http://www.w3.org/2000/svg", "path");
    shape.setAttribute("d", resource.id === "wall-wifi" ? "M2 8 Q12 -1 22 8 M5 12 Q12 6 19 12 M8 16 Q12 12 16 16 M12 20 h.01" : "M7 2 h10 v20 H7 Z M10 18 h4");
    shape.setAttribute("fill", "none");shape.setAttribute("stroke", "currentColor");shape.setAttribute("stroke-width", "2");shape.setAttribute("stroke-linecap", "round");icon.append(shape);
    button.append(icon, document.createTextNode(t(resource.name)));
    button.setAttribute("aria-label", t(resource.name));
    content.id = `qr-content-${resource.id}`;
    const expanded = qrExpanded.get(resource.id) ?? resource.qr_expanded === true;
    content.hidden = !expanded; button.setAttribute("aria-expanded", String(expanded));
    button.setAttribute("aria-controls", content.id);
    button.addEventListener("click", () => {
      const next = content.hidden; content.hidden = !next;
      button.setAttribute("aria-expanded", String(next)); qrExpanded.set(resource.id, next);
    });
    card.append(button, content);
  } else card.append(title, content);
}
const POLL_INTERVAL_MS = 3000;
const accessApi = createAccessApi(undefined, guestLanguage);

let currentPageId = "";
let pollTimer = null;
let commandInProgress = false;
let accessEnded = false;
let connectionUnavailable = false;
let statusRequest = null;
let stateGeneration = 0;
let controlsFresh = false;
let connectionFailures = 0;
let verificationPending = false;
let lastStatusCheckedAt = 0;
let wasHidden = document.hidden;
let verificationCodeRequested = false;
let verificationSubmitting = false;
let resendConfirmationTimer = null;
let resendRevealTimer = null;
let resendCountdownTimer = null;
let resendAvailableAt = 0;
let proximityPolicy = {required: false, verification_ttl_seconds: 300};
let cachedProximity = null;
let proximityDisclosureAccepted = false;
const parameterDrafts = new Map();
const cameraFrames = new Map();
let detailPanels = new Map();
let openDetailsId = null;
let detailsSignature = null;
const cardSizeObserver = new ResizeObserver(entries => {
  updateCardSpans(entries.map(entry => entry.target));
});
const homeAssistantAppearance = document.documentElement.dataset.theme === "home_assistant";

// Fixed, decorative outlines. Entity data never supplies SVG markup or a path.
const themeIconPaths = Object.freeze({
  light: "M9 18h6m-5 3h4m-6-5c0-2-3-3.5-3-7a7 7 0 0 1 14 0c0 3.5-3 5-3 7H8Z",
  switch: "M7 4h10a3 3 0 0 1 3 3v10a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3V7a3 3 0 0 1 3-3Zm5 3v10",
  sensor: "M10 14V5a2 2 0 0 1 4 0v9a4 4 0 1 1-4 0Zm2 2V9",
  binary_sensor: "M4 12h4l2-5 4 10 2-5h4",
  lock: "M5 10h14v11H5V10Zm3 0V7a4 4 0 0 1 8 0v3m-4 5v2",
  climate: "M10 14V5a2 2 0 0 1 4 0v9a4 4 0 1 1-4 0Zm2 2V9",
  fan: "M12 12c-1-3-4-5-2-8 2-3 6 0 5 3m-3 5c3-1 5-4 8-2 3 2 0 6-3 5m-5-3c1 3 4 5 2 8-2 3-6 0-5-3m3-5c-3 1-5 4-8 2-3-2 0-6 3-5m5 2a1 1 0 1 0 0 2a1 1 0 0 0 0-2",
  cover: "M4 20V5h16v15M4 9h16M4 13h16M4 17h16",
  media_player: "M5 4h14v16H5V4Zm5 4 6 4-6 4V8Z",
  remote: "M8 2h8a3 3 0 0 1 3 3v14a3 3 0 0 1-3 3H8a3 3 0 0 1-3-3V5a3 3 0 0 1 3-3Zm4 4v5m-3-2h6m-3 6a2 2 0 1 0 0 4 2 2 0 0 0 0-4Z",
  camera: "M4 7h4l2-2h4l2 2h4v12H4V7Zm8 3a3 3 0 1 0 0 6a3 3 0 0 0 0-6Z",
});

function createThemeIcon(domain) {
  const icon = document.createElement("span");
  icon.className = "ha-entity-icon";
  icon.setAttribute("aria-hidden", "true");
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", Object.hasOwn(themeIconPaths, domain)
    ? themeIconPaths[domain]
    : "M4 5h16v14H4V5Zm0 5h16m-8-5v14");
  svg.appendChild(path);
  icon.appendChild(svg);
  return icon;
}

class AccessEndedError extends Error {}

async function responseData(response) {
  const text = await response.text();
  if (!text.trim()) {
    return {};
  }

  try {
    return JSON.parse(text);
  } catch {
    return {error: text.trim()};
  }
}

function responseError(
  response,
  data,
  fallback,
  accessEndedStatuses = [401, 410],
) {
  const message = typeof data.error === "string" && data.error.trim()
    ? data.error.trim()
    : fallback;

  if (accessEndedStatuses.includes(response.status)) {
    return new AccessEndedError(t(message));
  }
  if (response.status >= 500) {
    return new AccessConnectionError(t(message));
  }
  return new Error(t(message));
}

function clearActionFeedback() {
  actionFeedback.classList.add("hidden");
  actionFeedbackMessage.textContent = "";
}

function showActionFeedback(actionName, error) {
  actionFeedbackMessage.textContent = t("{action} failed: {message}", {action: actionName, message: t(error.message)});
  actionFeedback.classList.remove("hidden");
}

actionFeedbackDismiss.addEventListener("click", clearActionFeedback);

function clearCachedControls() {
  closeDeviceDetails();
  detailPanels.clear();
  cardSizeObserver.disconnect();
  resources.replaceChildren();
  parameterDrafts.clear();
  cameraFrames.forEach(({image, timer, imageUrl}) => {
    clearTimeout(timer);
    image.removeAttribute("src");
    if (imageUrl) URL.revokeObjectURL(imageUrl);
  });
  cameraFrames.clear();
  setPageButtonsDisabled(true);
}

function pauseCameraRefresh() {
  cameraFrames.forEach((frame) => {
    clearTimeout(frame.timer);
    frame.timer = null;
  });
}

function resumeCameraRefresh() {
  cameraFrames.forEach((frame) => frame.resume?.());
}

function invalidateState({clear = true} = {}) {
  clearTabletQr();
  stateGeneration++;
  statusRequest = null;
  controlsFresh = false;
  if (clear) cachedProximity = null;
  pauseCameraRefresh();
  if (clear) clearCachedControls();
  else setPageButtonsDisabled(true);
}

function stateIsCurrent(generation) {
  return generation === stateGeneration && !accessEnded &&
    !document.hidden && navigator.onLine;
}

function showConnectionUnavailable(error) {
  if (accessEnded) return;
  // Retain the layout while recovering so a failed command cannot collapse
  // the page and move the guest away from the control they just pressed.
  invalidateState({clear: false});
  connectionUnavailable = true;
  connectionFailures = Math.min(connectionFailures + 1, 5);
  statusBox.className = "status error";
  statusBox.textContent = t("{message} Controls are unavailable. Retrying status…", {message: t(error.message)});
}

function endAccess() {
  invalidateState();
  if (isWallTablet) {
    // A visit/projection can change during a refresh without revoking the
    // tablet's persistent enrollment. Clear everything and retry through the
    // same server authorization checks; never replay a failed command.
    connectionUnavailable = true;
    connectionFailures = Math.min(connectionFailures + 1, 5);
    statusBox.className = "status error";
    statusBox.textContent = t("Waiting for a fresh tablet connection…");
    schedulePoll();
    return;
  }
  accessEnded = true;
  clearTimeout(pollTimer);
  statusBox.className = "status error";
  statusBox.textContent =
    t("This access link has expired or been revoked.");
}

function adminRootUrl() {
  const accessMarker = "/access/";
  const markerIndex = window.location.pathname.lastIndexOf(accessMarker);
  const rootPath = markerIndex >= 0
    ? window.location.pathname.slice(0, markerIndex + 1)
    : "/";
  return new URL(rootPath, window.location.origin).toString();
}

function configurePreviewToolbar() {
  const isPreview = new URLSearchParams(window.location.search)
    .has("preview_token");

  previewToolbar.classList.toggle("hidden", !isPreview);
  if (!isPreview) {
    return;
  }

  previewBackButton.addEventListener("click", () => {
    if (document.referrer) {
      const referrer = new URL(document.referrer);
      if (referrer.origin === window.location.origin) {
        window.history.back();
        return;
      }
    }

    window.location.assign(adminRootUrl());
  });
}

let previewLayout = {apply: page => page, decorate: () => {}, active: false, dragging: false};
let lastLayoutPage = null;
async function initializePreviewLayout() {
  if (!new URLSearchParams(window.location.search).has("preview_token")) return;
  const {createPreviewLayout} = await import("./preview-layout.js");
  previewLayout = createPreviewLayout({
    rootUrl: adminRootUrl(),
    pageId: pageIdFromPath(),
    redraw: () => { if (lastLayoutPage) render(lastLayoutPage); },
    refresh: () => fetchPage(),
  });
}
configurePreviewToolbar();


function pageIdFromPath() {
  const boundPageId = document.documentElement.dataset.pageId || "";
  if (boundPageId) return boundPageId;
  const parts = window.location.pathname
    .split("/")
    .filter(Boolean);
  const accessIndex = parts.lastIndexOf("access");

  return accessIndex >= 0 && accessIndex === parts.length - 2
    ? parts[accessIndex + 1]
    : "";
}

function renderCameraFrame(page, resource, card) {
  if (resource.domain !== "camera") return;

  let frame = cameraFrames.get(resource.id);
  if (!frame) {
    const image = document.createElement("img");
    image.className = "camera-image";
    image.alt = t("Current view from {name}", {name: resource.name});
    image.decoding = "async";
    const feedback = document.createElement("span");
    feedback.className = "camera-refresh-status";
    feedback.setAttribute("role", "status");
    frame = {image, feedback, timer: null, loading: false, interval: null};
    image.addEventListener("load", () => {
      frame.loading = false;
      frame.feedback.textContent = t("Image refreshed");
    });
    image.addEventListener("error", () => {
      frame.loading = false;
      frame.feedback.textContent = t("Image refresh failed; try again shortly");
    });
    cameraFrames.set(resource.id, frame);
  }

  const interval = resource.camera_refresh_interval ?? 30;
  const refreshImage = async () => {
    if (frame.loading || !controlsFresh || commandInProgress || accessEnded || document.hidden || !navigator.onLine || cameraFrames.get(resource.id) !== frame) return;
    const generation = stateGeneration;
    frame.loading = true;
    frame.feedback.textContent = t("Refreshing image…");
    try {
      const response = await accessApi.cameraFrame(page.id, resource.id, Date.now());
      if (!stateIsCurrent(generation) || cameraFrames.get(resource.id) !== frame) return;
      if (!response.ok) throw responseError(response, {}, "Image refresh failed");
      const blob = await response.blob();
      if (!stateIsCurrent(generation) || cameraFrames.get(resource.id) !== frame) return;
      if (frame.imageUrl) URL.revokeObjectURL(frame.imageUrl);
      frame.imageUrl = URL.createObjectURL(blob);
      frame.image.src = frame.imageUrl;
    } catch (error) {
      if (!stateIsCurrent(generation) || cameraFrames.get(resource.id) !== frame) return;
      if (error instanceof AccessEndedError) endAccess();
      else if (error instanceof AccessConnectionError) showConnectionUnavailable(error);
      else frame.feedback.textContent = t("Image refresh failed; try again shortly");
    } finally {
      frame.loading = false;
    }
  };
  if (!frame.image.getAttribute("src")) refreshImage();
  const schedule = () => {
    if (frame.timer || frame.interval <= 0 || document.hidden || !controlsFresh || commandInProgress || accessEnded ||
        !cameraFrames.has(resource.id)) return;
    frame.timer = setTimeout(() => {
      frame.timer = null;
      refreshImage();
      schedule();
    }, frame.interval * 1000);
  };
  frame.resume = () => {
    if (!frame.image.getAttribute("src")) refreshImage();
    schedule();
  };
  if (frame.interval !== interval) {
    clearTimeout(frame.timer);
    frame.timer = null;
    frame.interval = interval;
    schedule();
  }

  const figure = document.createElement("figure");
  figure.className = "camera-frame";
  figure.appendChild(frame.image);
  const caption = document.createElement("figcaption");
  const labels = new Map([
    [0, "manually"], [15, "every 15 seconds"], [30, "every 30 seconds"],
    [60, "every 1 minute"], [120, "every 2 minutes"], [300, "every 5 minutes"],
  ]);
  caption.textContent = t("Still image · refreshes {interval} · not stored", {interval: t(labels.get(interval))});
  figure.appendChild(caption);
  const refreshButton = document.createElement("button");
  refreshButton.type = "button";
  refreshButton.className = "secondary camera-refresh";
  refreshButton.textContent = t("Refresh image");
  refreshButton.setAttribute("aria-label", t("Refresh image from {name}", {name: resource.name}));
  refreshButton.addEventListener("click", refreshImage);
  figure.appendChild(refreshButton);
  figure.appendChild(frame.feedback);
  card.appendChild(figure);
}

function humanize(value) {
  return t(String(value || "")
    .replaceAll("_", " ")
    .replace(/\b\w/g, (character) => character.toUpperCase()));
}

function statusDetails(resource) {
  const state = resource.state || "unavailable";
  const attributes = resource.state_attributes || {};
  let primary = t(humanize(state));
  let secondary = "";

  if (resource.domain === "cover") {
    const position = attributes.current_position;
    if (Number.isFinite(position)) {
      secondary = t("{value}% open", {value: position});
    }
  }

  if (resource.domain === "fan") {
    const percentage = attributes.percentage;
    if (Number.isFinite(percentage)) {
      secondary = t("{value}% speed", {value: percentage});
    }
  }

  if (resource.domain === "sensor") {
    const unit = attributes.unit_of_measurement || "";
    primary = `${state}${unit ? ` ${unit}` : ""}`;
    secondary = attributes.device_class
      ? humanize(attributes.device_class)
      : "";
  }

  if (resource.domain === "climate") {
    const current = attributes.current_temperature;
    const target = attributes.temperature;
    const unit = attributes.temperature_unit || attributes.unit_of_measurement || "°";

    if (Number.isFinite(current)) {
      primary = `${current}${unit}`;
    }

    const details = [];
    if (attributes.hvac_action) {
      details.push(humanize(attributes.hvac_action));
    }
    if (Number.isFinite(target)) {
      details.push(t("Set to {value}", {value: `${target}${unit}`}));
    }
    secondary = details.join(" · ");
  }

  if (resource.domain === "binary_sensor") {
    const active = state === "on";
    const labels = {
      door: [t("Open"), t("Closed")],
      garage_door: [t("Open"), t("Closed")],
      window: [t("Open"), t("Closed")],
      opening: [t("Open"), t("Closed")],
      lock: [t("Unlocked"), t("Locked")],
      motion: [t("Motion detected"), t("Clear")],
      occupancy: [t("Occupied"), t("Clear")],
      presence: [t("Present"), t("Away")],
      moisture: [t("Wet"), t("Dry")],
      smoke: [t("Smoke detected"), t("Clear")],
      gas: [t("Gas detected"), t("Clear")],
      problem: [t("Problem"), t("OK")],
      safety: [t("Unsafe"), t("Safe")],
      connectivity: [t("Connected"), t("Disconnected")],
      battery: [t("Low"), t("Normal")],
      running: [t("Running"), t("Stopped")],
    };
    const pair = labels[attributes.device_class] || [t("On"), t("Off")];
    primary = active ? pair[0] : pair[1];
  }

  if (resource.domain === "calendar") {
    primary = attributes.message || humanize(state);
    secondary = [attributes.start_time, attributes.end_time]
      .filter(Boolean)
      .map((value) => {
        const date = new Date(value);
        return Number.isNaN(date.getTime()) ? value : date.toLocaleString(guestLanguage());
      })
      .join(" – ");
  }

  if (resource.domain === "person" || resource.domain === "device_tracker") {
    primary = attributes.location_name || humanize(state);
    if (
      Number.isFinite(attributes.latitude) &&
      Number.isFinite(attributes.longitude)
    ) {
      secondary = `${attributes.latitude.toFixed(4)}, ${attributes.longitude.toFixed(4)}`;
    }
  }

  if (resource.domain === "weather") {
    const temperature = attributes.temperature;
    const unit = attributes.temperature_unit || attributes.unit_of_measurement || "";
    secondary = Number.isFinite(temperature)
      ? `${temperature}${unit}`
      : "";
  }

  if (resource.domain === "media_player") {
    const useful = (value) => typeof value === "string" && value.trim()
      && !["unknown", "unavailable"].includes(value.trim().toLowerCase());
    primary = useful(attributes.media_title) ? attributes.media_title : humanize(state);
    secondary = [attributes.media_artist, attributes.source]
      .filter(useful)
      .filter((value) => value !== primary)
      .join(" · ");
  }

  if (
    (resource.domain === "script" || resource.domain === "scene") &&
    attributes.last_triggered
  ) {
    const date = new Date(attributes.last_triggered);
    if (!Number.isNaN(date.getTime())) {
      secondary = t("Last run {time}", {time: date.toLocaleString(guestLanguage())});
    }
  }

  return {
    primary,
    secondary,
    stateClass: String(state)
      .toLowerCase()
      .replace(/[^a-z0-9_-]/g, "-"),
  };
}

function normalizedActionId(action) {
  return String(action.id || "")
    .toLowerCase()
    .replaceAll("-", "_");
}

function isUnavailableState(state) {
  return state === "unavailable" || state === "unknown";
}

function actionVisibility(resource, action) {
  const state = String(resource.state || "unknown").toLowerCase();
  const domain = String(resource.domain || "").toLowerCase();
  const actionId = normalizedActionId(action);

  if (domain === "button" || domain === "input_button") {
    return {
      visible: true,
      disabled: false,
    };
  }

  if (isUnavailableState(state)) {
    return {
      visible: true,
      disabled: true,
      reason: t("Entity unavailable"),
    };
  }

  if (domain === "lock") {
    if (state === "locked") {
      return {
        visible: true,
        disabled: actionId === "lock",
        reason: actionId === "lock" ? t("Already locked") : "",
      };
    }

    if (state === "unlocked") {
      return {
        visible: true,
        disabled: actionId === "unlock",
        reason: actionId === "unlock" ? t("Already unlocked") : "",
      };
    }

    if (state === "locking" || state === "unlocking") {
      return {
        visible: true,
        disabled: true,
        reason: humanize(state),
      };
    }
  }

  if (
    domain === "light" ||
    domain === "switch" ||
    domain === "input_boolean" ||
    domain === "fan"
  ) {
    if (state === "on") {
      return {
        visible: true,
        disabled: actionId === "turn_on" || actionId === "on",
        reason:
          actionId === "turn_on" || actionId === "on"
            ? t("Already on")
            : "",
      };
    }

    if (state === "off") {
      return {
        visible: true,
        disabled: actionId === "turn_off" || actionId === "off",
        reason:
          actionId === "turn_off" || actionId === "off"
            ? t("Already off")
            : "",
      };
    }
  }

  if (domain === "media_player") {
    if (actionId === "turn_on" || actionId === "turn_off") {
      return {visible: state === "off" ? actionId === "turn_on" : actionId === "turn_off", disabled: false};
    }
    if (state === "playing" && actionId === "media_play") {
      return {visible: false, disabled: false};
    }
    if (["paused", "idle", "off"].includes(state) && actionId === "media_pause") {
      return {visible: false, disabled: false};
    }
    if (state === "off" && ["media_next_track", "media_previous_track", "media_stop"].includes(actionId)) {
      return {visible: false, disabled: false};
    }
  }

  if (domain === "cover") {
    // Lift motion/state does not describe tilt motion. Keep approved tilt
    // controls usable, including Stop, unless their own position proves a limit.
    if (actionId.endsWith("_cover_tilt")) {
      const tilt = resource.capabilities?.cover?.tilt_position;
      const atLimit = (actionId === "open_cover_tilt" && tilt === 100)
        || (actionId === "close_cover_tilt" && tilt === 0);
      return {visible: true, disabled: atLimit, reason: atLimit ? t("Already at tilt limit") : ""};
    }
    const isOpen = actionId === "open_cover" || actionId === "open";
    const isClose = actionId === "close_cover" || actionId === "close";
    const isStop = actionId === "stop_cover" || actionId === "stop";

    if (state === "open") {
      return {
        visible: true,
        disabled: isOpen || isStop,
        reason: isOpen ? t("Already open") : (isStop ? t("Not moving") : ""),
      };
    }

    if (state === "closed") {
      return {
        visible: true,
        disabled: isClose || isStop,
        reason: isClose ? t("Already closed") : (isStop ? t("Not moving") : ""),
      };
    }

    if (state === "opening" || state === "closing") {
      return {
        visible: true,
        disabled: !isStop,
        reason: isStop ? "" : humanize(state),
      };
    }
  }

  if (domain === "vacuum") {
    if (state === "cleaning" || state === "returning") {
      return {
        visible: true,
        disabled:
          actionId !== "stop" &&
          actionId !== "pause" &&
          actionId !== "return_to_base",
        reason:
          actionId !== "stop" &&
          actionId !== "pause" &&
          actionId !== "return_to_base"
            ? humanize(state)
            : "",
      };
    }

    if (state === "docked" || state === "idle" || state === "paused") {
      return {
        visible: true,
        disabled:
          actionId !== "start" &&
          actionId !== "clean_spot",
        reason:
          actionId !== "start" && actionId !== "clean_spot"
            ? humanize(state)
            : "",
      };
    }
  }

  // Scripts, scenes, buttons, climate actions, and any domain without
  // a safe state rule continue to use the administrator-approved list.
  return {
    visible: true,
    disabled: false,
  };
}

function visibleActions(resource) {
  const parameterizedActions = new Set([
    "set_percentage",
    "set_value",
    "select_option",
    "volume_set",
    "volume_mute",
    "select_source",
    "set_color",
    "set_color_temperature",
    "set_preset_mode",
    "set_fan_mode",
    "set_swing_mode",
  ]);
  return resource.actions
    .filter((action) => normalizedActionId(action) !== "view")
    .filter((action) => !parameterizedActions.has(normalizedActionId(action)))
    .filter((action) => !(
      resource.domain === "fan" &&
      resource.capabilities?.fan_percentage &&
      ["turn_on", "turn_off"].includes(normalizedActionId(action))
    ))
    .map((action) => ({
      action,
      behavior: actionVisibility(resource, action),
    }))
    .filter((item) => item.behavior.visible);
}

function renderParameterControls(page, resource, card) {
  const capabilities = resource.capabilities || {};
  const controls = document.createElement("div");
  controls.className = "parameter-controls";

  const addChoices = ({
    labelText,
    values,
    currentValue,
    action,
    payloadKey,
    format = (value) => String(value),
    offAction = null,
    isOff = false,
  }) => {
    if (!action || !values.length) return;
    const group = document.createElement("div");
    group.className = "parameter-group discrete-parameter";
    const label = document.createElement("span");
    label.textContent = t(labelText);
    const choices = document.createElement("div");
    choices.className = "choice-buttons";

    if (offAction) {
      const off = document.createElement("button");
      off.type = "button";
      off.textContent = t("Off");
      off.disabled = isOff;
      off.classList.toggle("active", isOff);
      off.addEventListener("click", () => {
        runAction(page.id, resource.id, offAction.id, off, {});
      });
      choices.appendChild(off);
    }

    values.forEach((choice) => {
      const selected = !isOff && (
        typeof choice === "number"
          ? Number(choice) === Number(currentValue)
          : choice === currentValue
      );
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = format(choice);
      button.disabled = selected;
      button.classList.toggle("active", selected);
      button.addEventListener("click", () => {
        runAction(
          page.id,
          resource.id,
          action.id,
          button,
          {[payloadKey]: choice},
        );
      });
      choices.appendChild(button);
    });

    if (resource.domain === "fan" && choices.childElementCount === 4) {
      choices.classList.add("fan-speed-four-choices");
    }

    group.append(label, choices);
    controls.appendChild(group);
  };

  const addRange = ({
    action,
    labelText,
    minimum,
    maximum,
    step,
    value,
    payloadKey,
    payloadValue = (raw) => Number(raw),
    displayValue = (raw) => String(raw),
    quickStep = 0,
  }) => {
    if (!action) return;
    const known = Number.isFinite(value);
    const draftKey =
      `${page.id}:${resource.id}:${action.id}:${payloadKey}`;
    const draft = parameterDrafts.get(draftKey);
    const initialValue = draft ?? value;
    const group = document.createElement("div");
    group.className = "parameter-group range-parameter";
    group.classList.toggle("dirty", draft !== undefined);
    const label = document.createElement("label");
    label.textContent = t(labelText);
    const output = document.createElement("output");
    output.textContent = initialValue == null ? t("Current value unavailable") : displayValue(initialValue);
    const input = document.createElement("input");
    input.type = known ? "range" : "number";
    input.setAttribute("aria-label", `${resource.name} ${labelText}`);
    input.placeholder = t("Choose a value");
    input.min = String(minimum);
    input.max = String(maximum);
    input.step = String(step);
    input.value = initialValue == null ? "" : String(initialValue);
    const actions = document.createElement("div");
    actions.className = "parameter-actions";
    input.addEventListener("input", () => {
      parameterDrafts.set(draftKey, input.value);
      group.classList.add("dirty");
      cancel.disabled = false;
      apply.disabled = input.value === "" || !input.validity.valid;
      if (quickStep) {
        decrease.hidden = true;
        increase.hidden = true;
        apply.hidden = false;
        cancel.hidden = false;
      }
      output.textContent = displayValue(input.value);
    });
    const apply = document.createElement("button");
    apply.type = "button";
    apply.textContent = t("Apply");
    apply.disabled = initialValue == null;
    apply.addEventListener("click", () => {
      if (!input.value || !input.validity.valid) return;
      runAction(
        page.id,
        resource.id,
        action.id,
        apply,
        {[payloadKey]: payloadValue(input.value)},
        {
          onSuccess: () => parameterDrafts.delete(draftKey),
        },
      );
    });
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.className = "secondary";
    cancel.textContent = t("Cancel");
    cancel.disabled = draft === undefined;
    cancel.addEventListener("click", () => {
      parameterDrafts.delete(draftKey);
      input.value = known ? String(value) : "";
      output.textContent = known ? displayValue(value) : t("Current value unavailable");
      apply.disabled = !known;
      group.classList.remove("dirty");
      cancel.disabled = true;
      if (quickStep) {
        decrease.hidden = false;
        increase.hidden = false;
        apply.hidden = true;
        cancel.hidden = true;
      }
    });
    label.append(" ", output);
    let decrease;
    let increase;
    if (quickStep) {
      const stepButton = (direction, text) => {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = text;
        button.setAttribute("aria-label", t(direction < 0 ? "Lower {label} by {value}%" : "Raise {label} by {value}%", {label: labelText, value: quickStep}));
        const target = Math.max(minimum, Math.min(maximum, value + direction * quickStep));
        button.disabled = target === value;
        button.addEventListener("click", () => {
          runAction(page.id, resource.id, action.id, button, {
            [payloadKey]: payloadValue(target),
          });
        });
        return button;
      };
      decrease = stepButton(-1, `− ${quickStep}%`);
      increase = stepButton(1, `+ ${quickStep}%`);
      decrease.hidden = draft !== undefined;
      increase.hidden = draft !== undefined;
      apply.hidden = draft === undefined;
      cancel.hidden = draft === undefined;
      actions.append(decrease, increase);
    }
    actions.append(apply, cancel);
    group.append(label, input, actions);
    controls.appendChild(group);
  };

  if (resource.domain === "number" || resource.domain === "input_number") {
    const number = capabilities.number;
    if (!number) return false;
    const action = approvedAction(resource, "set_value");
    if (number.values?.length) {
      addChoices({
        action,
        labelText: t("Value"),
        values: number.values,
        currentValue: number.value,
        payloadKey: "value",
      });
    } else {
      addRange({
        action,
        labelText: t("Value"),
        minimum: number.min,
        maximum: number.max,
        step: number.step,
        value: number.value,
        payloadKey: "value",
      });
    }
  }

  if (resource.domain === "fan") {
    const percentageAction = approvedAction(resource, "set_percentage");
    const fan = capabilities.fan_percentage;
    if (percentageAction && fan && fan.values.length) {
      if (fan.values.length <= 6) {
        addChoices({
          action: percentageAction,
          labelText: t("Speed"),
          values: fan.values,
          currentValue: fan.value,
          payloadKey: "percentage",
          format: (value) => `${value}%`,
          offAction: approvedAction(resource, "turn_off"),
          isOff: resource.state === "off",
        });
      } else {
        const selectedIndex = fan.values.reduce(
          (best, level, index) => (
            Math.abs(level - fan.value) <
            Math.abs(fan.values[best] - fan.value)
              ? index
              : best
          ),
          0,
        );
        addRange({
          action: percentageAction,
          labelText: t("Speed %"),
          minimum: 1,
          maximum: fan.values.length,
          step: 1,
          value: selectedIndex + 1,
          payloadKey: "percentage",
          payloadValue: (raw) => (
            fan.values[Number.parseInt(raw, 10) - 1]
          ),
          displayValue: (raw) => (
            `${fan.values[Number.parseInt(raw, 10) - 1]}`
          ),
        });
      }
    }
  }

  if (resource.domain === "light" && approvedAction(resource, "turn_on")) {
    const brightness = capabilities.brightness;
    if (brightness) {
      addRange({
        action: approvedAction(resource, "turn_on"),
        labelText: t("Brightness %"),
        minimum: brightness.min,
        maximum: brightness.max,
        step: brightness.step,
        value: brightness.value,
        payloadKey: "brightness_pct",
        payloadValue: (raw) => Number.parseInt(raw, 10),
      });
    }
  }

  if (resource.domain === "media_player") {
    const muteAction = approvedAction(resource, "volume_mute");
    if (muteAction) {
      const muted = capabilities.muted;
      addChoices({
        action: muteAction,
        labelText: t("Sound"),
        values: typeof muted === "boolean" ? [!muted] : [true, false],
        currentValue: null,
        payloadKey: "is_volume_muted",
        format: (value) => value ? t("Mute") : t("Unmute"),
      });
    }
    const volume = capabilities.volume;
    if (volume) {
      addRange({
        action: approvedAction(resource, "volume_set"),
        labelText: t("Volume %"),
        minimum: volume.min,
        maximum: volume.max,
        step: volume.step,
        value: volume.value,
        payloadKey: "volume_level",
        payloadValue: (raw) => Number(raw) / 100,
        quickStep: 5,
      });
    }
    const sourceAction = approvedAction(resource, "select_source");
    const source = capabilities.source;
    if (sourceAction && source?.options?.length) {
      const group = document.createElement("label");
      group.className = "parameter-group media-source-parameter";
      group.textContent = t("Input / source");
      const select = document.createElement("select");
      select.setAttribute("aria-label", `${resource.name} ${t("Input / source")}`);
      select.dataset.sourceDefinition = JSON.stringify([
        page.id, resource.id, resource.name, sourceAction, source.options, guestLanguage(),
      ]);
      const placeholder = document.createElement("option");
      placeholder.value = "";
      placeholder.textContent = t("Choose a source");
      placeholder.disabled = true;
      placeholder.selected = source.value === null;
      select.appendChild(placeholder);
      source.options.forEach((value) => {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = value;
        option.selected = value === source.value;
        select.appendChild(option);
      });
      select.addEventListener("change", () => {
        runAction(page.id, resource.id, sourceAction.id, select, {source: select.value});
      });
      group.appendChild(select);
      controls.appendChild(group);
    }
  }

  if (resource.domain === "select" || resource.domain === "input_select") {
    const action = approvedAction(resource, "select_option");
    const selectCapability = capabilities.select;
    const options = selectCapability?.options || [];
    if (action && options.length) {
      if (options.length <= 6) {
        addChoices({
          action,
          labelText: t("Option"),
          values: options,
          currentValue: selectCapability.value,
          payloadKey: "option",
        });
        if (!controls.childElementCount) return false;
        card.appendChild(controls);
        return true;
      }
      const group = document.createElement("label");
      group.className = "parameter-group";
      group.textContent = t("Option");
      const select = document.createElement("select");
      select.setAttribute("aria-label", `${resource.name} ${t("Option")}`);
      options.forEach((value) => {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = value;
        option.selected = value === selectCapability.value;
        select.appendChild(option);
      });
      select.addEventListener("change", () => {
        runAction(
          page.id,
          resource.id,
          action.id,
          select,
          {option: select.value},
        );
      });
      group.appendChild(select);
      controls.appendChild(group);
    }
  }

  if (!controls.childElementCount) return false;
  card.appendChild(controls);
  return true;
}

function createActionButton(pageId, resource, action, behavior) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = t(action.name);
  button.disabled = Boolean(behavior?.disabled);

  if (behavior?.reason) {
    button.title = behavior.reason;
    button.setAttribute("aria-label", `${t(action.name)}: ${behavior.reason}`);
  }

  button.addEventListener("click", () => {
    runAction(pageId, resource.id, action.id, button, {});
  });

  return button;
}

function approvedAction(resource, service) {
  return resource.actions.find(
    (action) => normalizedActionId(action) === service,
  );
}

function renderRemoteControls(page, resource, card) {
  const keys = [
    ["command_up", "↑", t("Up")],
    ["command_left", "←", t("Left")],
    ["command_select", t("OK"), t("Select")],
    ["command_right", "→", t("Right")],
    ["command_down", "↓", t("Down")],
  ];
  const pad = document.createElement("div");
  pad.className = "remote-pad";
  keys.forEach(([service, text, label]) => {
    const action = approvedAction(resource, service);
    if (!action) return;
    const button = createActionButton(page.id, resource, action, {});
    button.className = `remote-key ${service}`;
    button.textContent = text;
    button.setAttribute("aria-label", `${resource.name}: ${label}`);
    pad.appendChild(button);
  });
  if (pad.childElementCount) card.appendChild(pad);

  const extras = document.createElement("div");
  extras.className = "remote-extras";
  [
    [t("Navigation"), "command_back", "command_home"],
    [t("Playback"), "command_play_pause", "command_mute"],
    [t("Volume"), "command_volume_down", "command_volume_up"],
  ].forEach(([label, ...services]) => {
    const group = document.createElement("div");
    group.className = "remote-extra-group";
    group.setAttribute("role", "group");
    group.setAttribute("aria-label", label);
    services.forEach((service) => {
      const action = approvedAction(resource, service);
      if (action) group.appendChild(createActionButton(page.id, resource, action, {}));
    });
    if (group.childElementCount) extras.appendChild(group);
  });
  if (extras.childElementCount) card.appendChild(extras);
}

function renderClimateControls(page, resource, card) {
  const climate = resource.capabilities?.climate || {};
  const temperatureAction = approvedAction(resource, "set_temperature");
  const modeAction = approvedAction(resource, "set_hvac_mode");
  const temperature = climate.temperature;
  const unit = temperature?.unit || "°";

  const controls = document.createElement("div");
  controls.className = "climate-controls";

  if (temperatureAction && temperature) {
    const minimum = temperature.min;
    const maximum = temperature.max;
    const step = temperature.step;
    const target = temperature.value;

    const group = document.createElement("div");
    group.className = "climate-group";

    const label = document.createElement("span");
    label.className = "climate-label";
    label.textContent = t("Target temperature");

    const adjuster = document.createElement("div");
    adjuster.className = "temperature-adjuster";

    const minus = document.createElement("button");
    minus.type = "button";
    minus.className = "temperature-button";
    minus.textContent = "−";
    minus.setAttribute("aria-label", t("Decrease target temperature"));

    const value = document.createElement("strong");
    value.className = "temperature-value";
    value.textContent = Number.isFinite(target) ? `${target}${unit}` : `—${unit}`;

    const plus = document.createElement("button");
    plus.type = "button";
    plus.className = "temperature-button";
    plus.textContent = "+";
    plus.setAttribute("aria-label", t("Increase target temperature"));

    const sendTemperature = (direction, button) => {
      const current = target;
      if (!Number.isFinite(current)) return;
      let next = current + (direction * step);
      if (Number.isFinite(minimum)) next = Math.max(minimum, next);
      if (Number.isFinite(maximum)) next = Math.min(maximum, next);
      const decimals = String(step).includes(".")
        ? String(step).split(".")[1].length
        : 0;
      next = Number(next.toFixed(decimals));
      runAction(
        page.id,
        resource.id,
        temperatureAction.id,
        button,
        {temperature: next},
      );
    };

    minus.addEventListener("click", () => sendTemperature(-1, minus));
    plus.addEventListener("click", () => sendTemperature(1, plus));

    adjuster.append(minus, value, plus);
    group.append(label, adjuster);
    controls.appendChild(group);
  }

  if (modeAction) {
    const modes = Array.isArray(climate.hvac_modes)
      ? climate.hvac_modes
      : [];

    if (modes.length) {
      const group = document.createElement("div");
      group.className = "climate-group";

      const label = document.createElement("span");
      label.className = "climate-label";
      label.textContent = t("Mode");

      if (modes.length <= 6) {
        const choices = document.createElement("div");
        choices.className = "choice-buttons";
        modes.forEach((mode) => {
          const selected = mode === resource.state;
          const button = document.createElement("button");
          button.type = "button";
          button.textContent = t(humanize(mode));
          button.disabled = selected;
          button.classList.toggle("active", selected);
          button.addEventListener("click", () => {
            runAction(
              page.id,
              resource.id,
              modeAction.id,
              button,
              {hvac_mode: mode},
            );
          });
          choices.appendChild(button);
        });
        group.append(label, choices);
      } else {
        const select = document.createElement("select");
        select.className = "climate-select";
        select.setAttribute("aria-label", t("HVAC mode"));

        modes.forEach((mode) => {
          const option = document.createElement("option");
          option.value = mode;
          option.textContent = t(humanize(mode));
          option.selected = mode === resource.state;
          select.appendChild(option);
        });

        select.addEventListener("change", () => {
          runAction(
            page.id,
            resource.id,
            modeAction.id,
            select,
            {hvac_mode: select.value},
          );
        });
        group.append(label, select);
      }
      controls.appendChild(group);
    }
  }

  if (controls.childElementCount) {
    card.appendChild(controls);
    return true;
  }

  return false;
}

function closeDeviceDetails() {
  const resourceId = openDetailsId;
  openDetailsId = null;
  detailsSignature = null;
  if (deviceDetails.open) deviceDetails.close();
  deviceDetailsContent.replaceChildren();
  // Polling replaces cards; the original opener may no longer be connected.
  [...resources.querySelectorAll(".device-details-open")]
    .find(button => button.dataset.resourceId === resourceId)?.focus({preventScroll: true});
}

deviceDetailsClose.addEventListener("click", closeDeviceDetails);
deviceDetails.addEventListener("cancel", (event) => {
  event.preventDefault();
  closeDeviceDetails();
});
function updateDeviceDetailsStatus() {
  // Announce connection/command changes, not every polling timestamp.
  const message = statusBox.classList.contains("connected")
    ? t("Live status connected") : statusBox.textContent;
  if (deviceDetailsStatus.textContent !== message) deviceDetailsStatus.textContent = message;
}
new MutationObserver(updateDeviceDetailsStatus)
  .observe(statusBox, {childList: true, characterData: true, subtree: true});

function replaceKeepingSourcePicker(container, content) {
  const focused = document.activeElement;
  const definition = focused?.dataset?.sourceDefinition;
  if (!definition || commandInProgress || focused.disabled || !container.contains(focused)) {
    container.replaceChildren(content);
    return;
  }
  const next = document.createDocumentFragment();
  next.appendChild(content);
  const replacement = [...next.querySelectorAll("select[data-source-definition]")]
    .find(select => select.dataset.sourceDefinition === definition);
  const pathTo = (node, root) => {
    const path = [];
    for (; node && node !== root; node = node.parentNode) path.push(node);
    return path;
  };
  const currentPath = pathTo(focused, container);
  const nextPath = pathTo(replacement, next);
  const layoutClass = node => node.className.replace(/\bstacked-cards\b/g, "").trim();
  if (!replacement || currentPath.length !== nextPath.length ||
      currentPath.some((node, index) => node.tagName !== nextPath[index].tagName ||
        layoutClass(node) !== layoutClass(nextPath[index]))) {
    container.replaceChildren(next);
    return;
  }
  currentPath.push(container);
  nextPath.push(next);
  // Keep the native select AND its ancestors attached while refreshing siblings.
  // Moving the select or restoring focus after replacement closes native pickers.
  // A changed source action/options definition takes the normal replacement path.
  for (let index = 1; index < currentPath.length; index++) {
    const parent = currentPath[index];
    const kept = currentPath[index - 1];
    const nextKept = nextPath[index - 1];
    [...parent.childNodes].filter(node => node !== kept).forEach(node => node.remove());
    let before = true;
    [...nextPath[index].childNodes].forEach(node => {
      if (node === nextKept) before = false;
      else parent.insertBefore(node, before ? kept : null);
    });
  }
  return true;
}

function refreshDeviceDetails() {
  if (openDetailsId === null) return;
  const details = detailPanels.get(openDetailsId);
  if (!details) {
    closeDeviceDetails();
    return;
  }
  deviceDetailsTitle.textContent = t("{name} settings", {name: details.name});
  if (detailsSignature === details.signature) return;
  const focusedLabel = deviceDetailsContent.contains(document.activeElement)
    ? document.activeElement.getAttribute("aria-label") : null;
  const keptPicker = replaceKeepingSourcePicker(deviceDetailsContent, details.panel);
  // Reconcile the deferred source value on the next refresh after focus leaves.
  detailsSignature = keptPicker ? null : details.signature;
  if (focusedLabel) {
    [...deviceDetailsContent.querySelectorAll("[aria-label]")]
      .find(control => control.getAttribute("aria-label") === focusedLabel)
      ?.focus({preventScroll: true});
  }
}

// These controls have separate saved grants. Keep their labels separate from
// integration values: a human-readable option must never become a service value.
function renderAdditionalControls(page, resource, panel) {
  const capabilities = resource.capabilities || {};
  const addMode = (service, key, labelText) => {
    const action = approvedAction(resource, service);
    const capability = capabilities.climate?.[key];
    if (!action || !capability?.options?.length) return;
    const group = document.createElement("label");
    group.className = "parameter-group";
    group.textContent = labelText;
    const select = document.createElement("select");
    select.setAttribute("aria-label", `${resource.name} ${labelText}`);
    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = t("Choose an option");
    placeholder.disabled = true;
    placeholder.selected = !capability.options.includes(capability.value);
    select.appendChild(placeholder);
    capability.options.forEach(value => {
      const option = document.createElement("option");
      option.value = value;
      option.textContent = t(humanize(value));
      option.selected = value === capability.value;
      select.appendChild(option);
    });
    select.addEventListener("change", () => {
      runAction(page.id, resource.id, action.id, select, {[key]: select.value});
    });
    group.appendChild(select);
    panel.appendChild(group);
  };
  if (resource.domain === "climate") {
    addMode("set_preset_mode", "preset_mode", t("Preset"));
    addMode("set_fan_mode", "fan_mode", t("Fan mode"));
    addMode("set_swing_mode", "swing_mode", t("Swing mode"));
  }
  if (resource.domain !== "light") return;
  for (const [service, capKey, key, labelText] of [
    ["set_color", "color", "rgb_color", t("Colour")],
    ["set_color_temperature", "color_temperature", "color_temp_kelvin", t("Colour temperature (K)")],
  ]) {
    const action = approvedAction(resource, service);
    const capability = capabilities[capKey];
    if (!action || !capability) continue;
    const color = capKey === "color";
    const draftKey = `${page.id}:${resource.id}:${action.id}:${key}`;
    const current = color && Array.isArray(capability.value)
      ? `#${capability.value.map(value => value.toString(16).padStart(2, "0")).join("")}`
      : capability.value;
    const draft = parameterDrafts.get(draftKey);
    const group = document.createElement("div");
    group.className = "parameter-group additional-light-setting";
    const label = document.createElement("label");
    label.textContent = t(labelText);
    const input = document.createElement("input");
    input.setAttribute("aria-label", `${resource.name} ${labelText}`);
    input.type = color ? "color" : "number";
    if (!color) {
      input.min = String(capability.min);
      input.max = String(capability.max);
      input.step = "1";
      input.placeholder = `${capability.min}–${capability.max}`;
    }
    input.value = String(draft ?? current ?? (color ? "#ffffff" : ""));
    label.appendChild(input);
    const output = document.createElement("span");
    output.className = "setting-value";
    output.textContent = draft !== undefined ? t("New selection") : current == null ? t("Current value unavailable") : String(current);
    const apply = document.createElement("button");
    apply.type = "button";
    apply.textContent = t("Apply");
    apply.disabled = draft === undefined;
    input.addEventListener("input", () => {
      parameterDrafts.set(draftKey, input.value);
      apply.disabled = !input.value || !input.validity.valid;
      output.textContent = t("New selection");
    });
    apply.addEventListener("click", () => {
      if (!input.value || !input.validity.valid) return;
      const value = color
        ? [1, 3, 5].map(index => Number.parseInt(input.value.slice(index, index + 2), 16))
        : Number(input.value);
      runAction(page.id, resource.id, action.id, apply, {[key]: value}, {
        onSuccess: () => {
          parameterDrafts.delete(draftKey);
          detailsSignature = null;
        },
      });
    });
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.className = "secondary";
    cancel.textContent = t("Cancel");
    cancel.addEventListener("click", () => {
      parameterDrafts.delete(draftKey);
      input.value = String(current ?? (color ? "#ffffff" : ""));
      output.textContent = current == null ? t("Current value unavailable") : String(current);
      apply.disabled = true;
    });
    const actions = document.createElement("div");
    actions.className = "parameter-actions";
    actions.append(apply, cancel);
    group.append(label, output, actions);
    panel.appendChild(group);
  }
}

// Move only already-approved supplementary controls. Temperature, HVAC mode,
// brightness, volume and playback stay in the overview.
function prepareDeviceDetails(page, resource, card) {
  const panel = document.createElement("div");
  panel.className = "parameter-controls";
  const source = page.expandable_details === true && card.querySelector(".media-source-parameter");
  if (source) panel.appendChild(source);
  renderAdditionalControls(page, resource, panel);
  if (!panel.childElementCount) return;
  const inlineControls = card.querySelector(".parameter-controls");
  if (inlineControls && !inlineControls.childElementCount) inlineControls.remove();
  detailPanels.set(resource.id, {
    name: resource.name, panel, signature: JSON.stringify([page.id, resource, guestLanguage()]),
  });
  const button = document.createElement("button");
  button.type = "button";
  button.className = "device-details-open";
  button.dataset.resourceId = resource.id;
  button.textContent = t("More settings");
  button.setAttribute("aria-label", `${resource.name}: ${t("More settings")}`);
  button.setAttribute("aria-haspopup", "dialog");
  button.setAttribute("aria-controls", "device-details");
  button.addEventListener("click", () => {
    if (!controlsFresh || accessEnded || connectionUnavailable || commandInProgress) return;
    openDetailsId = resource.id;
    refreshDeviceDetails();
    updateDeviceDetailsStatus();
    deviceDetails.showModal();
  });
  card.appendChild(button);
}

function updateCardSpans(cards) {
  // One-pixel grid rows let a following card occupy the space below a shorter
  // card. Sparse row placement preserves DOM and top-to-bottom visual order;
  // unlike dense placement, later cards never jump ahead to fill earlier holes.
  const spans = cards.map(card => [card, Math.ceil(card.getBoundingClientRect().height + 12)]);
  spans.forEach(([card, span]) => {
    const value = `span ${span}`;
    if (card.style.gridRowEnd !== value) card.style.gridRowEnd = value;
  });
}

function arrangeCardStacks() {
  cardSizeObserver.disconnect();
  resources.classList.remove("stacked-cards");
  if (resources.dataset.columns === "auto") return;
  const groups = resources.querySelectorAll(".resource-area-grid");
  const grids = groups.length ? [...groups] : [resources];
  grids.forEach(grid => grid.classList.add("stacked-cards"));
  const cards = [...resources.querySelectorAll(".resource-card")];
  updateCardSpans(cards);
  cards.forEach(card => cardSizeObserver.observe(card, {box: "border-box"}));
}

function render(page) {
  lastLayoutPage = page;
  if (previewLayout.dragging) return;
  configureGuestLanguage(page);
  page = translatedPage(previewLayout.apply(page));
  const focused = document.activeElement;
  const focusedCard = focused?.closest(".resource-card");
  const focusKey = focusedCard ? [focusedCard.dataset.resourceId,
    focused.tagName, focused.getAttribute("aria-label"), focused.textContent] : null;
  proximityPolicy = page.proximity || {
    required: false,
    verification_ttl_seconds: 300,
  };
  document.title = page.title;
  title.textContent = page.title;
  description.textContent = page.description || "";
  description.classList.toggle("hidden", !page.description);
  guestBranding.classList.toggle("hidden", page.show_branding === false);
  const columns = ["1", "2", "3", "4"].includes(page.columns) ? page.columns : "auto";
  const shell = resources.closest(".shell");
  shell.classList.toggle("page-columns", columns !== "auto");
  shell.style.setProperty("--maximum-columns", columns === "auto" ? "1" : columns);
  resources.dataset.columns = columns;
  resources.style.setProperty("--maximum-columns", columns === "auto" ? "1" : columns);
  detailPanels = new Map();

  resources.classList.toggle("compact-cards", page.compact_cards === true);
  const activeCameraIds = new Set(
    page.resources
      .filter((resource) => resource.domain === "camera")
      .map((resource) => resource.id),
  );
  cameraFrames.forEach(({image, timer, imageUrl}, resourceId) => {
    if (!activeCameraIds.has(resourceId)) {
      clearTimeout(timer);
      image.removeAttribute("src");
      if (imageUrl) URL.revokeObjectURL(imageUrl);
      cameraFrames.delete(resourceId);
    }
  });

  if (!page.resources.length) {
    cardSizeObserver.disconnect();
    resources.classList.remove("stacked-cards");
    const empty = document.createElement("div");
    empty.className = "empty";
    if (isWallTablet && !page.wall_tablet?.active) {
      for (const message of [
        t("Room controls will appear automatically when a scheduled guest stay begins."),
        t("To activate access, add a guest and select their stay dates in Access Pages."),
      ]) {
        const paragraph = document.createElement("p");
        paragraph.textContent = message;
        empty.append(paragraph);
      }
    } else {
      empty.textContent = t("No controls have been assigned to this access page.");
    }
    resources.replaceChildren(empty);
    closeDeviceDetails();
    return;
  }

  const cards = document.createDocumentFragment();
  const grouped = page.group_by_area === true && page.resources.every(
    (resource) => typeof resource.area_id === "string" &&
      typeof resource.area_name === "string",
  );
  const areaGroups = new Map();
  const cardContainer = (resource) => {
    if (!grouped) return cards;
    const key = resource.area_id || "";
    let group = areaGroups.get(key);
    if (!group) {
      group = document.createElement("section");
      group.className = "resource-area";
      group.dataset.areaId = key;
      const heading = document.createElement("h2");
      heading.textContent = resource.area_id === "wall-tablet" ? t("Wall Tablet") : resource.area_name || t("Unassigned");
      const grid = document.createElement("div");
      grid.className = "resource-area-grid";
      group.append(heading, grid);
      cards.appendChild(group);
      areaGroups.set(key, grid);
      return grid;
    }
    return group;
  };

  page.resources.forEach((resource) => {
    const container = cardContainer(resource);
    const hasCallableAction = resource.actions.some(
      (action) => normalizedActionId(action) !== "view",
    );
    const card = document.createElement("article");
    card.className = "resource-card";
    card.dataset.resourceId = resource.id;
    if (resource.domain === "wall_qr") { renderQrCard(card, resource); container.appendChild(card); return; }
    if (resource.domain === "media_player") card.classList.add("media-player-resource-card");
    if (resource.domain === "remote") card.classList.add("remote-resource-card");
    if (homeAssistantAppearance) card.dataset.domain = resource.domain;
    if (resource.domain === "camera" || resource.domain === "climate") {
      card.classList.add("complex-resource-card");
    }
    if (!hasCallableAction) {
      card.classList.add("read-only-resource");
      if (resource.domain !== "camera") {
        card.classList.add("compact-read-only-resource");
      }
    }

    const header = document.createElement("div");
    header.className = "resource-header";

    const identity = document.createElement("div");
    identity.className = "resource-identity";

    const heading = document.createElement("h2");
    heading.textContent = resource.name;

    if (homeAssistantAppearance) identity.appendChild(createThemeIcon(resource.domain));
    identity.appendChild(heading);

    const details = statusDetails(resource);
    const state = document.createElement("div");
    state.className = `entity-state state-${details.stateClass}`;

    const stateDot = document.createElement("span");
    stateDot.className = "state-dot";
    stateDot.setAttribute("aria-hidden", "true");

    const stateCopy = document.createElement("div");

    const primary = document.createElement("strong");
    primary.textContent = details.primary;

    stateCopy.appendChild(primary);

    if (details.secondary) {
      const secondary = document.createElement("span");
      secondary.textContent = details.secondary;
      stateCopy.appendChild(secondary);
    }

    state.append(stateDot, stateCopy);
    header.append(identity, state);
    card.appendChild(header);

    renderCameraFrame(page, resource, card);

    if (resource.domain === "climate") {
      renderClimateControls(page, resource, card);
      prepareDeviceDetails(page, resource, card);
      container.appendChild(card);
      return;
    }

    if (resource.domain === "remote" && hasCallableAction) {
      renderRemoteControls(page, resource, card);
      container.appendChild(card);
      return;
    }

    const actionGrid = document.createElement("div");
    actionGrid.className = "action-grid";
    const mediaPowerGrid = document.createElement("div");
    mediaPowerGrid.className = "action-grid media-power";
    if (resource.domain === "media_player") actionGrid.classList.add("media-transport");
    const hasParameterControls = renderParameterControls(page, resource, card);
    if (hasParameterControls) {
      card.classList.add("parameter-resource-card");
      if (resource.domain !== "light") card.classList.add("compact-mobile-wide-resource");
    }

    if (!hasCallableAction) {
      container.appendChild(card);
      return;
    }

    const smartActions = visibleActions(resource);

    smartActions.forEach(({action, behavior}) => {
      const target = resource.domain === "media_player"
        && ["turn_on", "turn_off"].includes(normalizedActionId(action))
        ? mediaPowerGrid : actionGrid;
      target.appendChild(
        createActionButton(
          page.id,
          resource,
          action,
          behavior,
        ),
      );
    });

    if (!smartActions.length && !hasParameterControls) {
      const noAction = document.createElement("div");
      noAction.className = "no-action";
      noAction.textContent =
        resource.state === "opening" ||
        resource.state === "closing"
          ? t("This device is currently moving.")
          : t("No action is needed for the current state.");
      actionGrid.appendChild(noAction);
    }

    if (actionGrid.childElementCount) {
      card.appendChild(actionGrid);
      if (resource.domain === "media_player" && hasParameterControls) {
        card.insertBefore(actionGrid, card.querySelector(".parameter-controls"));
      }
    }
    if (mediaPowerGrid.childElementCount) card.appendChild(mediaPowerGrid);
    prepareDeviceDetails(page, resource, card);
    container.appendChild(card);
  });
  const scrollY = window.scrollY;
  const previousHeight = resources.offsetHeight;
  resources.style.minHeight = `${previousHeight}px`;
  replaceKeepingSourcePicker(resources, cards);
  previewLayout.decorate(resources);
  arrangeCardStacks();
  refreshDeviceDetails();
  if (focusKey && !deviceDetails.open) {
    const card = [...resources.querySelectorAll(".resource-card")]
      .find(candidate => candidate.dataset.resourceId === focusKey[0]);
    const controls = [...(card?.querySelectorAll("button, input, select") || [])];
    const replacement = controls.find(control => !control.disabled &&
      control.tagName === focusKey[1] && control.getAttribute("aria-label") === focusKey[2] &&
      control.textContent === focusKey[3]);
    (replacement || controls.find(control => !control.disabled))?.focus({preventScroll: true});
  }
  window.scrollTo(0, scrollY);
  window.requestAnimationFrame(() => {
    resources.style.minHeight = "";
    window.scrollTo(0, scrollY);
  });
}

function explainProximity() {
  if (proximityDisclosureAccepted) {
    return Promise.resolve(true);
  }
  return new Promise((resolve) => {
    const finish = (accepted) => {
      proximityDialog.close();
      proximityCancelButton.removeEventListener("click", cancel);
      proximityContinueButton.removeEventListener("click", proceed);
      proximityDialog.removeEventListener("cancel", cancel);
      if (accepted) proximityDisclosureAccepted = true;
      resolve(accepted);
    };
    const cancel = (event) => {
      event?.preventDefault();
      finish(false);
    };
    const proceed = () => finish(true);
    proximityCancelButton.addEventListener("click", cancel);
    proximityContinueButton.addEventListener("click", proceed);
    proximityDialog.addEventListener("cancel", cancel);
    proximityDialog.showModal();
  });
}

function browserLocation() {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) {
      reject(new Error(t("This browser does not support location checks.")));
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (position) => resolve({
        latitude: position.coords.latitude,
        longitude: position.coords.longitude,
        accuracy_meters: position.coords.accuracy,
        measured_at: position.timestamp / 1000,
      }),
      (error) => {
        const messages = {
          1: t("Location permission was denied. Enable it to use controls."),
          2: t("Your location is currently unavailable."),
          3: t("The location check timed out. Try again."),
        };
        reject(new Error(messages[error.code] || t("Could not check your location.")));
      },
      {enableHighAccuracy: true, timeout: 10000, maximumAge: 0},
    );
  });
}

async function actionProximity(generation) {
  if (!proximityPolicy.required) return null;
  if (cachedProximity && cachedProximity.expiresAt > Date.now()) {
    return cachedProximity.reading;
  }
  const accepted = await explainProximity();
  if (!stateIsCurrent(generation)) return null;
  if (!accepted) throw new Error(t("Location is required to use controls."));
  statusBox.className = "status";
  statusBox.textContent = t("Checking that you’re near the home…");
  const reading = await browserLocation();
  if (!stateIsCurrent(generation)) return null;
  cachedProximity = {
    reading,
    expiresAt: Date.now() + (
      Number(proximityPolicy.verification_ttl_seconds || 300) * 1000
    ),
  };
  return reading;
}

function setPageButtonsDisabled(disabled) {
  document.querySelectorAll(
    ".action-grid button, .climate-controls button, " +
    ".climate-controls select, .parameter-controls button, " +
    ".parameter-controls select, .parameter-controls input, " +
    ".remote-pad button, .remote-extras button, .device-details-open",
  )
    .forEach((control) => {
      if (disabled) {
        if (control.dataset.commandWasDisabled === undefined) {
          control.dataset.commandWasDisabled = control.disabled ? "1" : "0";
        }
        control.disabled = true;
      } else if (control.dataset.commandWasDisabled !== undefined) {
        control.disabled = control.dataset.commandWasDisabled === "1";
        delete control.dataset.commandWasDisabled;
      }
    });
}

async function fetchPage({showLoading = false, afterAction = false, onFresh = null} = {}) {
  if (statusRequest) return statusRequest;
  if (accessEnded || document.hidden || !navigator.onLine || (commandInProgress && !afterAction)) return false;
  const generation = stateGeneration;
  const request = fetchPageSnapshot({showLoading, generation, onFresh});
  statusRequest = request;
  try {
    return await request;
  } catch (error) {
    // An obsolete failure must not revoke or overwrite a newer browser state.
    if (!stateIsCurrent(generation)) return false;
    throw error;
  } finally {
    if (statusRequest === request) statusRequest = null;
  }
}

async function fetchPageSnapshot({showLoading, generation, onFresh}) {
  if (!currentPageId) return false;
  if (showLoading) {
    statusBox.className = "status";
    statusBox.textContent = t("Loading available controls…");
  }

  const requestStarted = performance.now();
  const response = await accessApi.fetchPage(currentPageId);
  const data = await responseData(response);
  if (!stateIsCurrent(generation)) return false;

  if (!response.ok) {
    if (response.status === 403 && data.verification_required) {
      controlsFresh = false;
      clearCachedControls();
      verificationPending = true;
      clearTimeout(pollTimer);
      verificationMessage.textContent =
        t("A verification code will be sent to {email}.", {email: data.email_hint || t("your email")});
      if (!verificationDialog.open) verificationDialog.showModal();
      if (!verificationCodeRequested) {
        verificationCodeRequested = true;
        requestVerificationCode(false);
      }
      return false;
    }
    throw responseError(response, data, t("Could not load access page"), [401, 403, 404, 410]);
  }

  connectionUnavailable = false;
  connectionFailures = 0;
  lastStatusCheckedAt = Date.now();
  controlsFresh = true;
  verificationPending = false;
  if (verificationDialog.open) verificationDialog.close();
  // A command acknowledgement alone is not fresh, authorized page state.
  onFresh?.();
  if (isWallTablet && tabletVisit !== (data.wall_tablet?.visit || "")) qrExpanded.clear();
  render(data);
  if (isWallTablet) {
    clearTimeout(tabletFreshTimer);
    tabletVisit = data.wall_tablet?.visit || "";
    const remaining = Math.min(15000, Number(data.wall_tablet?.fresh_for || 0) * 1000) - (performance.now() - requestStarted);
    if (!(remaining > 0)) { invalidateState(); return false; }
    tabletFreshTimer = setTimeout(() => { invalidateState(); statusBox.textContent = t("Waiting for a fresh tablet connection…"); }, remaining);
  }
  if (commandInProgress) setPageButtonsDisabled(true);
  else {
    setPageButtonsDisabled(false);
    resumeCameraRefresh();
  }

  const refreshed = data.refreshed_at ? new Date(data.refreshed_at) : null;
  statusBox.className = "status connected";
  statusBox.textContent =
    refreshed && !Number.isNaN(refreshed.getTime())
      ? t("Live status · updated {time}", {time: refreshed.toLocaleTimeString(guestLanguage())})
      : t("Live status connected");
  if (isWallTablet && !data.wall_tablet?.active) statusBox.textContent = t("Tablet ready");
  return true;
}

async function runAction(
  pageId,
  resourceId,
  actionId,
  button,
  payload = {},
  {onSuccess = null} = {},
) {
  if (previewLayout.active || accessEnded || !controlsFresh || connectionUnavailable || commandInProgress || document.hidden || !navigator.onLine) return;
  const detailsFocusLabel = deviceDetailsContent.contains(document.activeElement)
    ? document.activeElement.getAttribute("aria-label") : null;
  const actionVisit = tabletVisit;
  invalidateState({clear: false});
  const generation = stateGeneration;
  const isSelect = button.tagName === "SELECT";
  const originalText = isSelect ? "" : button.textContent;
  commandInProgress = true;
  clearActionFeedback();
  clearTimeout(pollTimer);
  setPageButtonsDisabled(true);

  if (!isSelect) {
    button.textContent = t("Working…");
  }
  statusBox.className = "status";
  statusBox.textContent = t("Sending command to Home Assistant…");

  try {
    const proximity = await actionProximity(generation);
    if (!stateIsCurrent(generation)) return;
    const requestPayload = proximity
      ? {...payload, proximity}
      : payload;
    const response = await accessApi.runAction(
      pageId,
      resourceId,
      actionId,
      isWallTablet ? {...requestPayload, visit: actionVisit} : requestPayload,
    );

    const data = await responseData(response);
    if (!stateIsCurrent(generation)) return;

    if (!response.ok) {
      throw responseError(response, data, t("Command failed"));
    }

    statusBox.className = "status";
    statusBox.textContent = t("Command sent. Refreshing current status…");
    await fetchPage({afterAction: true, onFresh: onSuccess});
  } catch (error) {
    if (!stateIsCurrent(generation)) return;
    if (error instanceof AccessEndedError) {
      endAccess();
    } else if (error instanceof AccessConnectionError) {
      showConnectionUnavailable(error);
      showActionFeedback(originalText || t("Control"), error);
    } else {
      statusBox.className = "status error";
      statusBox.textContent = t("Error: {message}", {message: t(error.message)});
      showActionFeedback(originalText || t("Control"), error);
    }
  } finally {
    commandInProgress = false;
    if (!isSelect) {
      button.textContent = originalText;
    }
    if (!accessEnded) {
      if (controlsFresh && !connectionUnavailable) {
        setPageButtonsDisabled(false);
        resumeCameraRefresh();
        if (detailsFocusLabel && deviceDetails.open &&
            [document.body, deviceDetails].includes(document.activeElement)) {
          [...deviceDetailsContent.querySelectorAll("[aria-label]")]
            .find(control => control.getAttribute("aria-label") === detailsFocusLabel)
            ?.focus({preventScroll: true});
        }
      }
      if (generation !== stateGeneration) resumeStatusChecks();
      else schedulePoll();
    }
  }
}

function schedulePoll() {
  clearTimeout(pollTimer);
  pollTimer = null;
  if (accessEnded || verificationPending || document.hidden || !navigator.onLine) return;
  const delay = Math.min(60000, POLL_INTERVAL_MS * (2 ** connectionFailures));
  pollTimer = setTimeout(poll, delay);
}

async function verificationRequest(action, payload = {}) {
  const response = await accessApi.verification(currentPageId, action, payload);
  const data = await responseData(response);
  if (!response.ok) throw new Error(data.error || t("Verification failed"));
  return data;
}

function updateResendAvailability() {
  clearTimeout(resendCountdownTimer);
  const remaining = Math.max(0, Math.ceil((resendAvailableAt - Date.now()) / 1000));
  sendVerificationButton.classList.remove("confirm-resend");
  sendVerificationButton.disabled = remaining > 0;
  sendVerificationButton.textContent = remaining > 0
    ? t("Send new code in {seconds}s", {seconds: remaining})
    : t("Send new code");
  if (remaining > 0) {
    resendCountdownTimer = window.setTimeout(updateResendAvailability, 1000);
  }
}

function showResendOption() {
  clearTimeout(resendRevealTimer);
  sendVerificationButton.classList.remove("hidden");
  updateResendAvailability();
}

function reconcileResendOption() {
  if (!verificationPending || resendAvailableAt <= 0) return;
  clearTimeout(resendRevealTimer);
  const remaining = resendAvailableAt - Date.now();
  if (remaining <= 0) {
    showResendOption();
    return;
  }
  resendRevealTimer = window.setTimeout(showResendOption, remaining);
}

function scheduleResendOption() {
  resendAvailableAt = Date.now() + 60000;
  sendVerificationButton.classList.add("hidden");
  clearTimeout(resendCountdownTimer);
  reconcileResendOption();
}

async function requestVerificationCode(replace) {
  sendVerificationButton.disabled = true;
  let sent = false;
  verificationStatus.className = "status";
  verificationStatus.textContent = replace
    ? t("Sending a new code…")
    : t("Checking for a verification code…");
  try {
    const result = await verificationRequest("send", {replace});
    sent = result.sent === true;
    verificationStatus.className = "status success";
    verificationStatus.textContent = sent
      ? t("Code sent. It expires in 10 minutes.")
      : t("Use the code already sent to your email. A new code can be requested after one minute.");
    scheduleResendOption();
    verificationCode.focus();
  } catch (error) {
    verificationCodeRequested = false;
    resendAvailableAt = 0;
    showResendOption();
    verificationStatus.className = "status error";
    verificationStatus.textContent = t(error.message);
  } finally {
    if (sent) verificationCodeRequested = true;
  }
}

sendVerificationButton.addEventListener("click", async () => {
  if (!sendVerificationButton.classList.contains("confirm-resend")) {
    sendVerificationButton.classList.add("confirm-resend");
    sendVerificationButton.textContent = t("Tap again to replace code");
    verificationStatus.className = "status warning";
    verificationStatus.textContent =
      t("A new email will invalidate the code you already received.");
    clearTimeout(resendConfirmationTimer);
    resendConfirmationTimer = window.setTimeout(() => {
      sendVerificationButton.classList.remove("confirm-resend");
      sendVerificationButton.textContent = t("Send new code");
    }, 6000);
    return;
  }
  clearTimeout(resendConfirmationTimer);
  sendVerificationButton.classList.remove("confirm-resend");
  await requestVerificationCode(true);
});

pasteVerificationButton.addEventListener("click", async () => {
  if (!navigator.clipboard?.readText) {
    verificationCode.focus();
    verificationStatus.className = "status";
    verificationStatus.textContent =
      t("Press and hold the code field, then choose Paste.");
    return;
  }
  try {
    const value = (await navigator.clipboard.readText()).trim();
    const match = value.match(/(?:^|\D)(\d{6})(?:\D|$)/);
    if (!match) throw new Error(t("The clipboard does not contain a 6-digit code."));
    verificationCode.value = match[1];
    verificationStatus.className = "status success";
    verificationStatus.textContent = t("Code pasted. Verifying…");
    verificationForm.requestSubmit();
  } catch (error) {
    verificationCode.focus();
    verificationStatus.className = "status error";
    verificationStatus.textContent =
      error.message || t("Could not read the clipboard. Paste into the code field instead.");
  }
});

verificationCode.addEventListener("input", () => {
  verificationCode.value = verificationCode.value.replace(/\D/g, "").slice(0, 6);
  if (verificationCode.value.length === 6 && !verificationSubmitting) {
    verificationForm.requestSubmit();
  }
});

verificationForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (verificationSubmitting || !/^\d{6}$/.test(verificationCode.value)) return;
  verificationSubmitting = true;
  verificationStatus.className = "status";
  verificationStatus.textContent = t("Verifying…");
  try {
    await verificationRequest("verify", {code: verificationCode.value});
    verificationCode.value = "";
    verificationPending = false;
    verificationDialog.close();
    await fetchPage({showLoading: true});
    schedulePoll();
  } catch (error) {
    if (verificationPending) {
      verificationStatus.className = "status error";
      verificationStatus.textContent = t(error.message);
      showResendOption();
    } else if (error instanceof AccessEndedError) {
      endAccess();
    } else {
      // Verification succeeded; the failed state read belongs to the page.
      showConnectionUnavailable(error);
      schedulePoll();
    }
  } finally {
    verificationSubmitting = false;
  }
});

async function poll() {
  // Visibility/online events may coincide with a scheduled refresh.
  clearTimeout(pollTimer);
  pollTimer = null;
  if (statusRequest || commandInProgress || verificationPending || document.hidden ||
      !navigator.onLine || accessEnded) return;
  try {
    await fetchPage();
  } catch (error) {
    if (error instanceof AccessEndedError) {
      endAccess();
    } else {
      showConnectionUnavailable(error);
    }
  } finally {
    schedulePoll();
  }
}

async function load() {
  currentPageId = pageIdFromPath();

  if (!currentPageId) {
    statusBox.className = "status error";
    statusBox.textContent = t("Invalid access-page address.");
    return;
  }

  try {
    await initializePreviewLayout();
    await fetchPage({showLoading: true});
    schedulePoll();
  } catch (error) {
    if (error instanceof AccessEndedError) {
      endAccess();
    } else {
      showConnectionUnavailable(error);
      schedulePoll();
    }
  }
}

function resumeStatusChecks() {
  if (accessEnded || verificationPending || document.hidden || !navigator.onLine) return;
  if (!controlsFresh || Date.now() - lastStatusCheckedAt >= POLL_INTERVAL_MS) {
    if (controlsFresh && !statusRequest && !commandInProgress) invalidateState();
    poll();
  } else {
    schedulePoll();
  }
}

document.addEventListener("visibilitychange", () => {
  if (document.hidden === wasHidden) return;
  wasHidden = document.hidden;
  if (document.hidden) {
    invalidateState();
    schedulePoll();
  } else if (!accessEnded) {
    reconcileResendOption();
    poll();
  }
});

for (const event of ["pageshow", "focus"]) {
  window.addEventListener(event, (event = {}) => {
    if (event.persisted) invalidateState();
    reconcileResendOption();
    resumeStatusChecks();
  });
}

window.addEventListener("offline", () => {
  clearTimeout(pollTimer);
  if (!accessEnded) showConnectionUnavailable(new AccessConnectionError(t("You are offline.")));
});
window.addEventListener("online", () => {
  resumeStatusChecks();
});

initializeLanguages(() => {
  if (accessEnded) endAccess();
  else fetchPage().catch(error => showConnectionUnavailable(error));
}).finally(load);
