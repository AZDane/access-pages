import {createAdminApi} from "./admin-api.js";

const params = new URLSearchParams(window.location.search);
const tokenFromUrl = params.get("token");
const storedToken = sessionStorage.getItem("adminToken");

if (tokenFromUrl) {
  sessionStorage.setItem("adminToken", tokenFromUrl);
}

const adminToken = tokenFromUrl || storedToken || "";
const adminApi = createAdminApi(adminToken);

if (tokenFromUrl) {
  history.replaceState(null, "", window.location.pathname);
}

const statusBox = document.getElementById("status");
const dashboard = document.getElementById("dashboard");
const editor = document.getElementById("editor");
const users = document.getElementById("users");
const pageList = document.getElementById("page-list");
const newPageButton = document.getElementById("new-page");
const backButton = document.getElementById("back");
const saveButton = document.getElementById("save");
const deleteButton = document.getElementById("delete");
const previewLink = document.getElementById("preview");
const editorUsersButton = document.getElementById("editor-users");
const editorUsersBottomButton =
  document.getElementById("editor-users-bottom");
const saveBottomButton = document.getElementById("save-bottom");
const refreshButton = document.getElementById("refresh");

const titleInput = document.getElementById("title");
const groupByAreaInput = document.getElementById("group-by-area");
const areaGroupingWarning = document.getElementById("area-grouping-warning");
const areaOrderPanel = document.getElementById("area-order-panel");
const areaOrderList = document.getElementById("area-order-list");
const areaOrderUnavailable = document.getElementById("area-order-unavailable");
const compactCardsInput = document.getElementById("compact-cards");
const guestColumnsInput = document.getElementById("guest-columns");
const defaultGuestLanguageInput = document.getElementById("default-guest-language");
const wallTabletInput = document.getElementById("wall-tablet");
const tabletQrExpandedInput = document.getElementById("tablet-qr-expanded");
const tabletWifiInput = document.getElementById("tablet-wifi-enabled");
let tabletCardAreas = {};
const showLanguageSelectorInput = document.getElementById("show-language-selector");
const showBrandingInput = document.getElementById("show-branding");
const expandableDetailsInput = document.getElementById("expandable-details");
const pageIdInput = document.getElementById("page-id");
const descriptionInput = document.getElementById("description");
const proximityEnabledInput = document.getElementById("proximity-enabled");
const proximityRadiusInput = document.getElementById("proximity-radius");
const proximityRadiusField = document.getElementById("proximity-radius-field");
const selectedCount = document.getElementById("selected-count");
const openPickerButton = document.getElementById("open-picker");
const pickerDialog = document.getElementById("entity-picker");
const closePickerButton = document.getElementById("close-picker");
const pickerDoneButton = document.getElementById("picker-done");
const pickerSearchInput = document.getElementById("picker-search");
const pickerTypes = document.getElementById("picker-types");
const pickerResults = document.getElementById("picker-results");
const pickerPolicy = document.getElementById("picker-policy");
const pickerTargetTab = document.getElementById("picker-target-tab");
const pickerTypeTab = document.getElementById("picker-type-tab");
const usersBackButton = document.getElementById("users-back");
const usersEditButton = document.getElementById("users-edit");
const usersPreviewButton = document.getElementById("users-preview");
const usersTitle = document.getElementById("users-title");
const addUserButton = document.getElementById("add-user");
const userDialog = document.getElementById("user-dialog");
const userDialogStatus = document.getElementById("user-dialog-status");
const closeUserDialogButton = document.getElementById("close-user-dialog");
const qurlLabelInput = document.getElementById("qurl-label");
const oneTimeUseInput = document.getElementById("one-time-use");
const verificationRequiredInput = document.getElementById("verification-required");
const activityNotificationsInput = document.getElementById("activity-notifications");
const activityNotificationOptions = document.getElementById("activity-notification-options");
const notificationTargets = document.getElementById("notification-targets");
const configureNotificationsButton = document.getElementById("configure-notifications");
const verificationEmailField = document.getElementById("verification-email-field");
const verificationEmailInput = document.getElementById("verification-email");
const sendInvitationInput = document.getElementById("send-invitation");

function configureInvitationEmail() {
  sendInvitationInput.disabled = !emailConfigured;
  if (!emailConfigured) sendInvitationInput.checked = false;
  if (!emailConfigured || !scopedGuestSupported) verificationRequiredInput.checked = false;
  verificationEmailField.classList.toggle(
    "hidden", !sendInvitationInput.checked && !verificationRequiredInput.checked,
  );
  document.getElementById("verification-option").classList.toggle("hidden", !emailConfigured);
  verificationRequiredInput.disabled = !emailConfigured || !scopedGuestSupported;
  document.getElementById("invitation-email-help").textContent = !emailConfigured
    ? "Configure SMTP to send guest invitations."
    : "Send the guest a link by email.";
}
const verificationHelp = document.getElementById("verification-help");
const customLifetime = document.getElementById("custom-lifetime");
const customLifetimeValue = document.getElementById(
  "custom-lifetime-value",
);
const customLifetimeUnit = document.getElementById(
  "custom-lifetime-unit",
);
const lifetimeLimit = document.getElementById("lifetime-limit");
const generateQurlButton = document.getElementById("generate-qurl");
const revokeQurlsButton = document.getElementById("revoke-qurls");
const qurlResult = document.getElementById("qurl-result");
const grantList = document.getElementById("grant-list");
const grantCount = document.getElementById("grant-count");
const revokedList = document.getElementById("revoked-list");
const revokedCount = document.getElementById("revoked-count");
const securityEventList = document.getElementById("security-event-list");
const securityEventCount = document.getElementById("security-event-count");
const activityDialog = document.getElementById("activity-dialog");
const closeActivityDialogButton =
  document.getElementById("close-activity-dialog");
const activityTitle = document.getElementById("activity-title");
const activitySummary = document.getElementById("activity-summary");
const activityList = document.getElementById("activity-list");
const deleteActivityButton = document.getElementById("delete-activity");
const catalog = document.getElementById("catalog");
const openResetDialogButton = document.getElementById("open-reset-dialog");
const resetDialog = document.getElementById("reset-dialog");
const closeResetDialogButton = document.getElementById("close-reset-dialog");
const cancelResetButton = document.getElementById("cancel-reset");
const confirmResetButton = document.getElementById("confirm-reset");
const resetConfirmationInput =
  document.getElementById("reset-confirmation");
const resetStatus = document.getElementById("reset-status");
const gatewayVersion = document.getElementById("gateway-version");
const gatewayHealth = document.getElementById("gateway-health");
const gatewayLayerV = document.getElementById("gateway-layerv");
const gatewayPages = document.getElementById("gateway-pages");
const gatewayConnectors = document.getElementById("gateway-connectors");
const gatewayGuests = document.getElementById("gateway-guests");
const gatewayEmail = document.getElementById("gateway-email");
const gatewayNotifications = document.getElementById("gateway-notifications");
const configureEmailButton = document.getElementById("configure-email");
const emailDialog = document.getElementById("email-dialog");
const closeEmailDialogButton = document.getElementById("close-email-dialog");
const emailForm = document.getElementById("email-form");
const saveEmailButton = document.getElementById("save-email");
const smtpHost = document.getElementById("smtp-host");
const smtpPort = document.getElementById("smtp-port");
const smtpSecurity = document.getElementById("smtp-security");
const smtpUsername = document.getElementById("smtp-username");
const smtpPassword = document.getElementById("smtp-password");
const smtpSenderEmail = document.getElementById("smtp-sender-email");
const smtpSenderName = document.getElementById("smtp-sender-name");
const smtpAdministratorEmail = document.getElementById("smtp-administrator-email");
const alertMobileTargets = document.getElementById("alert-mobile-targets");
const smtpTestRecipient = document.getElementById("smtp-test-recipient");
const testEmailButton = document.getElementById("test-email");
const emailStatus = document.getElementById("email-status");
let availableMobileAlertTargets = [];
let savedMobileAlertTargets = new Set();
const confirmDialog = document.getElementById("confirm-dialog");
const confirmTitle = document.getElementById("confirm-title");
const confirmMessage = document.getElementById("confirm-message");
const closeConfirmDialogButton = document.getElementById(
  "close-confirm-dialog",
);
const cancelConfirmButton = document.getElementById("cancel-confirm");
const acceptConfirmButton = document.getElementById("accept-confirm");

let pages = [];
let discovery = {entities: []};
let selectedAreaMetadata = null;
let currentPage = null;
let editingExisting = false;
let layerVApiConfigured = false;
let emailConfigured = false;
let scopedGuestSupported = false;

function configureGuestOptions() {
  configureInvitationEmail();
  oneTimeUseInput.disabled = !scopedGuestSupported;
  document.getElementById("one-time-help").textContent = scopedGuestSupported
    ? "LayerV admits this qURL once. Single-use guest access lasts at most 24 hours."
    : "Native single-use invitations require the current LayerV Connector runtime.";
  verificationHelp.textContent = !scopedGuestSupported
    ? "Guest-specific verification requires the current Gateway invitation flow."
    : emailConfigured
      ? "Verify the guest's email at the Gateway after LayerV admission, before showing controls."
      : "Configure email delivery in Gateway health before enabling verification.";
}
let registeredNotificationOptions = [];
let qurlMaxLifetimeDays = 30;
let idWasManuallyEdited = false;
let applicationReady = false;
let activityGuests = [];
let pageSecurityEvents = [];
let selectedActivityGuest = null;
const selections = new Map();
const customNames = new Map();
const cameraRefreshIntervals = new Map();
const remoteProfiles = new Map();
let selectionOrder = [];
let pickerBrowseMode = "type";
let activePickerCategory = null;
let confirmationResolver = null;

function settleConfirmation(accepted) {
  if (!confirmationResolver) return;
  const resolve = confirmationResolver;
  confirmationResolver = null;
  confirmDialog.close();
  resolve(accepted);
}

function confirmAction(message, {title = "Confirm this action", acceptLabel = "Confirm", safeDefault = false} = {}) {
  if (confirmationResolver) {
    return Promise.resolve(false);
  }
  return new Promise((resolve) => {
    confirmationResolver = resolve;
    confirmTitle.textContent = title;
    confirmMessage.textContent = message;
    acceptConfirmButton.textContent = acceptLabel;
    confirmDialog.showModal();
    (safeDefault ? cancelConfirmButton : acceptConfirmButton).focus();
  });
}

closeConfirmDialogButton.addEventListener("click", () => {
  settleConfirmation(false);
});
cancelConfirmButton.addEventListener("click", () => {
  settleConfirmation(false);
});
acceptConfirmButton.addEventListener("click", () => {
  settleConfirmation(true);
});
confirmDialog.addEventListener("cancel", (event) => {
  event.preventDefault();
  settleConfirmation(false);
});
confirmDialog.addEventListener("click", (event) => {
  if (event.target === confirmDialog) {
    settleConfirmation(false);
  }
});

configureEmailButton.addEventListener("click", () => {
  openEmailSettings().catch((error) => setStatus(`Error: ${error.message}`, "error"));
});
closeEmailDialogButton.addEventListener("click", () => emailDialog.close());
emailForm.addEventListener("submit", saveEmailSettings);
testEmailButton.addEventListener("click", sendTestEmail);
verificationRequiredInput.addEventListener("change", () => {
  configureInvitationEmail();
  if (verificationRequiredInput.checked) verificationEmailInput.focus();
});
sendInvitationInput.addEventListener("change", configureInvitationEmail);
activityNotificationsInput.addEventListener("change", () => {
  activityNotificationOptions.classList.toggle(
    "hidden", !activityNotificationsInput.checked,
  );
});
configureNotificationsButton.addEventListener("click", async () => {
  if (!await requestGuestClose(userDialog)) return;
  openEmailSettings().catch((error) => setStatus(`Error: ${error.message}`, "error"));
});

function renderNotificationTargets(options) {
  registeredNotificationOptions = options;
  notificationTargets.replaceChildren();
  for (const option of options) {
    const label = document.createElement("label");
    const input = document.createElement("input");
    input.type = "checkbox";
    input.name = "notification-target";
    input.value = option.value;
    const text = document.createElement("span");
    text.textContent = option.label;
    label.append(input, text);
    notificationTargets.appendChild(label);
  }
  if (!options.length) {
    const note = document.createElement("small");
    note.textContent = "No alert destinations are configured. Add an administrator email below, or register a Home Assistant Companion App device.";
    notificationTargets.appendChild(note);
  }
  configureNotificationsButton.classList.toggle("hidden", options.length > 0);
}

async function loadNotificationOptions() {
  const response = await adminApi.fetch("api/admin/notification-options", {cache: "no-store"});
  const data = await responseJson(response, "Could not load notification options");
  if (!response.ok) throw new Error(data.error || "Could not load notification options");
  const options = [];
  if (data.email?.configured) {
    options.push({value: "email", label: `Email · ${data.email.address}`});
  }
  for (const target of data.mobile_targets || []) {
    options.push({value: target, label: target.replace("notify.mobile_app_", "Mobile · ").replaceAll("_", " ")});
  }
  renderNotificationTargets(options);
  gatewayNotifications.textContent = options.length
    ? `${options.length} configured`
    : "Setup required";
}

async function responseJson(response, fallback) {
  const contentType = response.headers.get("content-type") || "";
  const body = await response.text();

  try {
    return JSON.parse(body);
  } catch (error) {
    const detail = contentType
      ? `HTTP ${response.status} returned ${contentType}`
      : `HTTP ${response.status} returned a non-JSON response`;
    throw new Error(`${fallback}: ${detail}`);
  }
}

async function waitForServiceStatus(expectedStatus, timeoutMs = 60000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const response = await adminApi.fetch(
        `health?transition=${Date.now()}`,
        {cache: "no-store"},
      );
      const result = await response.json();
      if (response.ok && result.status === expectedStatus) {
        return true;
      }
    } catch (_error) {
      // The upstream is expected to be briefly unavailable while it swaps.
    }
    await new Promise((resolve) => window.setTimeout(resolve, 500));
  }
  return false;
}

async function waitForGuestMode(expectedMode, timeoutMs = 60000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const response = await adminApi.fetch(
        `health?mode-transition=${Date.now()}`,
        {cache: "no-store"},
      );
      const result = await response.json();
      if (
        response.ok &&
        // With no saved LayerV key, onboarding is the ready destination.
        ((result.status === "ok" && result.guest_mode === expectedMode) ||
          (expectedMode === "layerv" && result.status === "setup_required"))
      ) {
        return true;
      }
    } catch (_error) {
      // Ingress can briefly return 401/404/503 while its upstream is swapped.
    }
    await new Promise((resolve) => window.setTimeout(resolve, 500));
  }
  return false;
}

function reopenAdminPage() {
  const adminUrl = new URL("admin", document.baseURI);
  adminUrl.searchParams.set("mode", String(Date.now()));
  window.location.replace(adminUrl.toString());
}

function openSetupPage() {
  // Ingress serves a different document in setup mode. A new, uncached
  // /admin request loads that authoritative form into the same Ingress view.
  const setupUrl = new URL("admin", document.baseURI);
  setupUrl.searchParams.set("reset", String(Date.now()));
  window.location.replace(setupUrl.toString());
}

async function resetLayerVConnection() {
  confirmResetButton.disabled = true;
  resetStatus.className = "status";
  resetStatus.textContent =
    "Revoking guests and resetting the LayerV connection…";
  setStatus("Revoking guests and resetting the LayerV connection…");
  try {
    let response;
    try {
      response = await adminApi.fetch("api/admin/connection/reset", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({confirmation: resetConfirmationInput.value}),
      });
    } catch (error) {
      // The supervisor may switch upstreams before Ingress receives the
      // response. Only the new service's health state can confirm success.
      if (await waitForServiceStatus("setup_required")) {
        openSetupPage();
        return;
      }
      throw error;
    }
    if (!response.ok) {
      const data = await responseJson(
        response,
        "Could not reset the LayerV connection",
      );
      throw new Error(data.error || "Could not reset the LayerV connection");
    }
    // The gateway can close while Ingress is forwarding the accepted response.
    // Setup mode is confirmed by /health below, not by this response body.
    let data = {};
    try {
      data = await responseJson(response, "Could not reset the LayerV connection");
    } catch (_error) {
      // The reset was accepted; the supervisor may have replaced the gateway.
    }
    resetDialog.close();
    const cleanupNote = (data.remote_failures || []).length
      ? ` ${data.remote_failures.length} remote qURL cleanup attempt(s) failed; local access is still revoked.`
      : "";
    setStatus(
      `Reset accepted. Reconnecting…${cleanupNote}`,
      "success",
    );
    if (await waitForServiceStatus("setup_required")) {
      openSetupPage();
    } else {
      setStatus(
        "The reset completed, but onboarding is taking longer than expected. " +
        "Reopen Access Pages from the sidebar.",
        "error",
      );
    }
  } catch (error) {
    resetStatus.className = "status error";
    resetStatus.textContent = `Error: ${error.message}`;
    setStatus(`Error: ${error.message}`, "error");
    confirmResetButton.disabled =
      resetConfirmationInput.value !== "RESET";
  }
}

async function openAdminPreview(pageId) {
  const response = await adminApi.fetch(
    `api/admin/pages/${encodeURIComponent(pageId)}/preview`,
    {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: "{}",
    },
  );
  const data = await responseJson(response, "Could not create preview");

  if (!response.ok) {
    throw new Error(data.error || "Could not create preview");
  }

  // Home Assistant's mobile app may open a new window in a separate WebView
  // that does not inherit the authenticated Ingress session. Staying in the
  // current view preserves that session; the Back action returns to admin.
  window.location.assign(data.preview_url);
}

function setStatus(message, kind = "") {
  statusBox.className = `status ${kind}`.trim();
  statusBox.textContent = message;
}

async function loadGatewayStatus() {
  try {
    const response = await adminApi.fetch("health", {cache: "no-store"});
    const data = await responseJson(
      response,
      "Could not load Gateway status",
    );
    if (!response.ok) {
      throw new Error(data.error || "Gateway health check failed");
    }

    gatewayVersion.textContent = data.version || "Unknown";
    gatewayHealth.textContent =
      data.status === "ok" ? "Online" : "Unavailable";
    gatewayLayerV.textContent = data.layerv_recovery_required
      ? "Recovery required — reset LayerV connection"
      : data.layerv_api_configured ? "Configured" : "Setup required";
    gatewayEmail.textContent = data.email_configured
      ? "Configured"
      : "Not configured";
    emailConfigured = Boolean(data.email_configured);
    scopedGuestSupported = Boolean(data.guest_features?.scoped_invitations);
    try {
      await loadNotificationOptions();
    } catch (_error) {
      renderNotificationTargets([]);
      gatewayNotifications.textContent = "Unavailable";
    }
    configureGuestOptions();
    gatewayPages.textContent = String(data.page_count ?? pages.length);
    const connectorTotal = Number(data.connectors?.total ?? 0);
    const connectorActive = Number(data.connectors?.active ?? 0);
    const connectorDormant = Math.max(0, connectorTotal - connectorActive);
    if (data.connectors?.mode === "shared") {
      const endpoints = Number(data.connectors.page_endpoints ?? 0);
      gatewayConnectors.textContent = `Shared Connector · ${endpoints} page endpoints`;
    } else {
      gatewayConnectors.textContent =
        `${connectorActive} active · ${connectorDormant} dormant · ${connectorTotal} total`;
    }
  } catch (_error) {
    gatewayVersion.textContent = "Unknown";
    gatewayHealth.textContent = "Unavailable";
    gatewayLayerV.textContent = "Unknown";
    gatewayEmail.textContent = "Unknown";
    gatewayNotifications.textContent = "Unknown";
    gatewayPages.textContent = String(pages.length);
    gatewayConnectors.textContent = "Unknown";
  }

  updateGatewayCounts();
}

let activeGuestMode = "layerv";
async function loadGuestAccessStatus() {
  const response = await adminApi.fetch("api/admin/guest-access", {cache: "no-store"});
  const data = await responseJson(response, "Could not load guest access status");
  if (!response.ok) throw new Error(data.error || "Could not load guest access status");
  document.getElementById("guest-access-panel").classList.toggle("hidden", !data.local_mode_supported);
  if (!data.local_mode_supported) return;
  activeGuestMode = data.mode;
  const local = data.mode === "local";
  document.getElementById("guest-access-mode-label").textContent =
    local ? "Local-only HTTPS" : data.mode === "transition" ? "Mode transition incomplete" : "LayerV · Recommended";
  document.getElementById("switch-guest-access").textContent =
    local ? "Switch to LayerV (Recommended)" : "Switch to local-only";
  const localSettings = document.getElementById("local-guest-settings");
  localSettings.classList.toggle("hidden", !local);
  if (!local) localSettings.open = false;
  document.querySelector(".connection-panel").classList.toggle("hidden", local);
  const operational = document.getElementById("guest-access-operational");
  const portWarning = document.getElementById("guest-access-port-warning");
  if (!local) {
    operational.textContent = data.mode === "transition"
      ? "Guest access is denied until you complete a mode change."
      : "LayerV is selected. No local guest HTTPS listener runs in this mode.";
    portWarning.textContent = data.mode === "transition" ? "" :
      "LayerV does not use the local guest port. Disable the 8443/tcp mapping in App Configuration if it is still enabled; switching modes cannot change Supervisor port settings.";
  } else {
    const state = data.local_status || {};
    const expiry = state.certificate_expires_at ? new Date(state.certificate_expires_at * 1000).toLocaleString() : "Unavailable";
    operational.textContent = !data.local_config ? "Complete the DuckDNS and HTTPS setup below. Guest access is denied."
      : `HTTPS listener: ${state.listener_running ? "running" : "stopped"}. Supervisor port: ${state.port_mapping_matches ? "matched" : "disabled or mismatched"}. DNS: ${state.dns_verified ? "verified" : "unverified or mismatched"}. Certificate expires: ${expiry}. Provisioner: ${state.provisioner_running ? "running" : "stopped"}.`;
    if (data.local_config) {
      const form = document.getElementById("local-guest-form");
      for (const name of ["hostname", "private_ip", "host_port", "acme_email"]) form.elements[name].value = data.local_config[name] || "";
      form.elements.source_networks.value = (data.local_config.source_networks || []).join(", ");
      form.elements.accept_lets_encrypt_terms.checked = Boolean(data.local_config.accept_lets_encrypt_terms);
    }
    portWarning.textContent =
      "Local-only HTTPS requires an enabled Supervisor 8443/tcp host mapping that matches this setup. Switching modes cannot enable or disable that mapping for you.";
    gatewayLayerV.textContent = "Not running in local-only mode";
    gatewayConnectors.textContent = "Page endpoints only; no LayerV Connector";
  }
}

document.getElementById("switch-guest-access").addEventListener("click", async () => {
  const target = activeGuestMode === "local" ? "layerv" : "local";
  const name = target === "layerv" ? "LayerV (Recommended)" : "local-only HTTPS";
  const portInstruction = target === "local"
    ? "Local-only is for private networks. Port forwarding, public reverse proxies, tunnels, and other internet exposure are unsupported; use LayerV for remote guests. After switching, enable the 8443/tcp mapping in App Configuration and make it match the local HTTPS setup."
    : "After switching, disable the 8443/tcp mapping in App Configuration. LayerV does not use it.";
  if (!await confirmAction(`Switch to ${name}? Every existing guest grant and session will be revoked. Scheduled invitations will pause and will not resume automatically. ${portInstruction} Access Pages cannot change Supervisor port settings automatically.`, {title: "Change guest access model?", acceptLabel: "Revoke guests and switch"})) return;
  const switchButton = document.getElementById("switch-guest-access");
  switchButton.disabled = true;
  try {
    let response;
    try {
      response = await adminApi.fetch("api/admin/guest-access/mode", {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({mode: target, confirmation: "SWITCH"}),
      });
    } catch (error) {
      if (await waitForGuestMode(target)) {
        reopenAdminPage();
        return;
      }
      throw error;
    }
    if (!response.ok) {
      if ([401, 404, 503].includes(response.status) && await waitForGuestMode(target)) {
        reopenAdminPage();
        return;
      }
      const data = await responseJson(response, "Could not change access mode");
      throw new Error(data.error || "Could not change access mode");
    }
    setStatus(`Switching to ${name}. Guest access has been revoked. Waiting for the new mode…`, "success");
    if (await waitForGuestMode(target)) {
      reopenAdminPage();
      return;
    }
    throw new Error("The mode changed, but Access Pages did not become ready. Reopen it from the Home Assistant sidebar.");
  } catch (error) {
    setStatus(error.message, "error");
    switchButton.disabled = false;
  }
});

document.getElementById("local-guest-form").addEventListener("submit", async event => {
  event.preventDefault();
  const form = event.currentTarget;
  const status = document.getElementById("local-guest-form-status");
  const config = {
    hostname: form.elements.hostname.value.trim().toLowerCase(),
    private_ip: form.elements.private_ip.value.trim(),
    host_port: Number(form.elements.host_port.value),
    source_networks: form.elements.source_networks.value.split(",").map(item => item.trim()).filter(Boolean),
    acme_email: form.elements.acme_email.value.trim(),
    accept_lets_encrypt_terms: form.elements.accept_lets_encrypt_terms.checked,
  };
  try {
    const response = await adminApi.fetch("api/admin/guest-access/config", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({config, duckdns_token: form.elements.duckdns_token.value || null}),
    });
    const data = await responseJson(response, "Could not save local setup");
    if (!response.ok) throw new Error(data.error || "Could not save local setup");
    form.elements.duckdns_token.value = "";
    status.textContent = "Setup saved. DNS and certificate checks are running; refresh status shortly.";
    await loadGuestAccessStatus();
  } catch (error) { status.textContent = error.message; }
});

function setEmailStatus(message, kind = "") {
  emailStatus.className = `status ${kind}`.trim();
  emailStatus.textContent = message;
}

async function testMobileAlertTarget(target, button) {
  button.disabled = true;
  const originalText = button.textContent;
  button.textContent = "Sending…";
  try {
    const response = await adminApi.fetch("api/admin/alerts/test", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({target}),
    });
    const data = await responseJson(response, "Could not send mobile test");
    if (!response.ok) throw new Error(data.error || "Could not send mobile test");
    button.textContent = "Sent ✓";
    setEmailStatus(`Test notification sent to ${target}.`, "success");
    setTimeout(() => { button.textContent = originalText; }, 1800);
  } catch (error) {
    button.textContent = originalText;
    setEmailStatus(error.message, "error");
  } finally {
    button.disabled = false;
  }
}

function renderMobileAlertTargets() {
  alertMobileTargets.replaceChildren();
  for (const target of availableMobileAlertTargets) {
    const row = document.createElement("div");
    row.className = "mobile-alert-row";
    const label = document.createElement("label");
    const input = document.createElement("input");
    input.type = "checkbox";
    input.name = "configured-mobile-alert-target";
    input.value = target;
    input.checked = savedMobileAlertTargets.has(target);
    const text = document.createElement("span");
    text.textContent = target.replace("notify.mobile_app_", "Mobile · ").replaceAll("_", " ");
    label.append(input, text);
    const testButton = document.createElement("button");
    testButton.type = "button";
    testButton.className = "secondary";
    testButton.textContent = "Send test";
    testButton.disabled = !savedMobileAlertTargets.has(target);
    testButton.title = testButton.disabled ? "Save this recipient before testing" : "";
    testButton.addEventListener("click", () => testMobileAlertTarget(target, testButton));
    row.append(label, testButton);
    alertMobileTargets.appendChild(row);
  }
  if (!availableMobileAlertTargets.length) {
    const note = document.createElement("small");
    note.textContent = "No notify.mobile_app_* targets were discovered in Home Assistant.";
    alertMobileTargets.appendChild(note);
  }
}

async function openEmailSettings() {
  setEmailStatus("Loading email settings…");
  emailDialog.showModal();
  const response = await adminApi.fetch("api/admin/email/config", {
    cache: "no-store",
  });
  const data = await responseJson(response, "Could not load email settings");
  if (!response.ok) {
    setEmailStatus(data.error || "Could not load email settings", "error");
    return;
  }
  smtpHost.value = data.host || "";
  smtpPort.value = String(data.port || 587);
  smtpSecurity.value = data.security || "starttls";
  smtpUsername.value = data.username || "";
  smtpPassword.value = "";
  smtpSenderEmail.value = data.sender_email || "";
  smtpSenderName.value = data.sender_name || "Access Pages";
  smtpAdministratorEmail.value = data.administrator_email || data.sender_email || "";
  const notificationResponse = await adminApi.fetch("api/admin/notification-options", {
    cache: "no-store",
  });
  const notificationData = await responseJson(
    notificationResponse,
    "Could not load mobile alert destinations",
  );
  if (!notificationResponse.ok) {
    setEmailStatus(notificationData.error || "Could not load mobile alert destinations", "error");
    return;
  }
  availableMobileAlertTargets = notificationData.available_mobile_targets || [];
  savedMobileAlertTargets = new Set(notificationData.mobile_targets || []);
  renderMobileAlertTargets();
  setEmailStatus(data.configured
    ? "Email delivery is configured. A blank password keeps the saved password."
    : "Enter the SMTP submission settings supplied by your email provider.");
}

async function saveEmailSettings(event) {
  event.preventDefault();
  setEmailStatus("Saving email settings…");
  saveEmailButton.disabled = true;
  saveEmailButton.textContent = "Saving…";
  const response = await adminApi.fetch("api/admin/email/config", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({
      host: smtpHost.value,
      port: Number(smtpPort.value),
      security: smtpSecurity.value,
      username: smtpUsername.value,
      password: smtpPassword.value,
      sender_email: smtpSenderEmail.value,
      sender_name: smtpSenderName.value,
      administrator_email: smtpAdministratorEmail.value,
    }),
  });
  const data = await responseJson(response, "Could not save email settings");
  if (!response.ok) {
    setEmailStatus(data.error || "Could not save email settings", "error");
    saveEmailButton.disabled = false;
    saveEmailButton.textContent = "Save settings";
    return;
  }
  const alertsResponse = await adminApi.fetch("api/admin/alerts/config", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({
      mobile_targets: [...document.querySelectorAll(
        'input[name="configured-mobile-alert-target"]:checked',
      )].map((input) => input.value),
    }),
  });
  const alertsData = await responseJson(alertsResponse, "Could not save alert destinations");
  if (!alertsResponse.ok) {
    setEmailStatus(alertsData.error || "Could not save alert destinations", "error");
    saveEmailButton.disabled = false;
    saveEmailButton.textContent = "Save settings";
    return;
  }
  savedMobileAlertTargets = new Set(alertsData.mobile_targets || []);
  renderMobileAlertTargets();
  smtpPassword.value = "";
  gatewayEmail.textContent = "Configured";
  emailConfigured = true;
  configureGuestOptions();
  setEmailStatus("Email settings saved securely.", "success");
  saveEmailButton.textContent = "Saved ✓";
  setTimeout(() => {
    saveEmailButton.disabled = false;
    saveEmailButton.textContent = "Save settings";
  }, 1800);
  await loadNotificationOptions();
}

async function sendTestEmail() {
  setEmailStatus("Sending test email…");
  testEmailButton.disabled = true;
  try {
    const response = await adminApi.fetch("api/admin/email/test", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({recipient: smtpTestRecipient.value}),
    });
    const data = await responseJson(response, "Could not send test email");
    if (!response.ok) throw new Error(data.error || "Could not send test email");
    setEmailStatus("Test email sent.", "success");
  } catch (error) {
    setEmailStatus(error.message, "error");
  } finally {
    testEmailButton.disabled = false;
  }
}

function updateGatewayCounts() {
  const guestCount = pages.reduce(
    (total, page) => total + Number(page.grant_count || 0),
    0,
  );
  gatewayPages.textContent = String(pages.length);
  gatewayGuests.textContent = String(guestCount);
}

function slugify(value) {
  return value
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 64);
}

function humanize(value) {
  return String(value || "")
    .replaceAll("_", " ")
    .replace(/\b\w/g, (character) => character.toUpperCase());
}

function resourceId(entityId) {
  return entityId
    .toLowerCase()
    .replace(".", "_")
    .replace(/[^a-z0-9_-]/g, "_")
    .slice(0, 64);
}

function showDashboard() {
  editor.classList.add("hidden");
  users.classList.add("hidden");
  dashboard.classList.remove("hidden");
  newPageButton.classList.remove("hidden");
  currentPage = null;
  history.replaceState(null, "", "/admin");
}

function showEditor() {
  dashboard.classList.add("hidden");
  users.classList.add("hidden");
  editor.classList.remove("hidden");
  newPageButton.classList.add("hidden");
}

function showUsers() {
  dashboard.classList.add("hidden");
  editor.classList.add("hidden");
  users.classList.remove("hidden");
  newPageButton.classList.add("hidden");
}

function renderPageList() {
  pageList.replaceChildren();

  if (!pages.length) {
    const empty = document.createElement("div");
    empty.className = "empty-state";
    empty.innerHTML = `
      <h2>No access pages yet</h2>
      <p>Create a page, choose its controls, then point a qURL at it.</p>
    `;

    const button = document.createElement("button");
    button.type = "button";
    button.className = "primary";
    button.textContent = "+ Create first page";
    button.disabled = !applicationReady;
    button.addEventListener("click", createNewPage);
    empty.appendChild(button);
    pageList.appendChild(empty);
    return;
  }

  pages.forEach((page) => {
    const card = document.createElement("article");
    card.className = "page-card";

    const copy = document.createElement("div");
    copy.className = "page-copy";

    const name = document.createElement("h2");
    name.textContent = page.title;

    const description = document.createElement("p");
    description.textContent =
      page.description || "No guest description.";

    const metadata = document.createElement("div");
    metadata.className = "page-meta";

    const path = document.createElement("code");
    path.textContent = page.access_path;

    const count = document.createElement("span");
    count.textContent =
      `${page.resource_count} ${page.resource_count === 1 ? "resource" : "resources"}`;

    const userCount = document.createElement("span");
    userCount.textContent =
      page.wall_tablet ? "Wall Tablet · scheduled guests" : `${page.grant_count || 0} ${(page.grant_count || 0) === 1 ? "guest" : "guests"}`;

    metadata.append(path, count, userCount);
    copy.append(name, description, metadata);

    const actions = document.createElement("div");
    actions.className = "page-card-actions";

    const open = document.createElement("button");
    open.type = "button";
    open.className = "primary";
    open.textContent = "Edit";
    open.addEventListener("click", () => editPage(page.id));

    const preview = document.createElement("button");
    preview.type = "button";
    preview.className = "secondary link-button";
    preview.textContent = "Preview";
    preview.addEventListener("click", () => {
      openAdminPreview(page.id).catch((error) => {
        setStatus(`Error: ${error.message}`, "error");
      });
    });

    const manageUsersButton = document.createElement("button");
    manageUsersButton.type = "button";
    manageUsersButton.className = "secondary";
    manageUsersButton.textContent = "Guests";
    manageUsersButton.addEventListener("click", () => manageUsers(page.id));

    actions.append(open, preview, manageUsersButton);
    if (page.wall_tablet) {
      const tablet = scheduleControl("Tablet setup", () => openWallTablet(page.id));
      actions.append(tablet);
    }
    card.append(copy, actions);
    pageList.appendChild(card);
  });
}

function formatType(value) {
  return value
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function loadSelections(page) {
  selections.clear();
  customNames.clear();
  cameraRefreshIntervals.clear();
  remoteProfiles.clear();
  selectionOrder = [];

  page.resources.forEach((resource) => {
    selections.set(
      resource.entity_id,
      new Set(resource.actions.map((action) => action.service)),
    );
    customNames.set(resource.entity_id, resource.name);
    if (resource.domain === "camera") {
      cameraRefreshIntervals.set(
        resource.entity_id,
        resource.camera_refresh_interval ?? 30,
      );
    }
    if (resource.domain === "remote") {
      remoteProfiles.set(resource.entity_id, resource.remote_profile || "android_tv");
    }
    selectionOrder.push(resource.entity_id);
  });
  if (page.wall_tablet) {
    const ids = new Map(page.resources.map(r => [r.id, r.entity_id]));
    const saved = (page.tablet_card_order || []).map(id => ids.get(id) || (["wall-access", "wall-wifi"].includes(id) ? id : null)).filter(Boolean);
    selectionOrder = [...new Set([...saved, ...selectionOrder])];
  }
}

function updateTabletOptions() {
  document.getElementById("wall-tablet-options").classList.toggle("hidden", !wallTabletInput.checked);
}
function syncTabletCards() {
  const wanted = wallTabletInput.checked ? ["wall-access", ...(tabletWifiInput.checked ? ["wall-wifi"] : [])] : [];
  selectionOrder = selectionOrder.filter(id => !["wall-access", "wall-wifi"].includes(id) || wanted.includes(id));
  wanted.forEach(id => { if (!selectionOrder.includes(id)) selectionOrder.push(id); });
}
wallTabletInput.addEventListener("change", () => { updateTabletOptions(); renderCatalog(); });
tabletWifiInput.addEventListener("change", renderCatalog);

function selectedResourceCount() {
  return [...selections.values()]
    .filter((actions) => actions.size > 0)
    .length;
}

function updateSelectionSummary() {
  const count = selectedResourceCount();
  selectedCount.textContent = count;
  areaGroupingWarning.classList.toggle("hidden", !groupByAreaInput.checked || count <= 256);
  renderAreaOrder();
}

function selectedAreas() {
  const entities = new Map(discovery.entities.map((entity) => [entity.entity_id, entity]));
  const areas = new Map();
  selectionOrder.forEach((entityId) => {
    if (!selections.has(entityId)) return;
    const entity = discovery.area_metadata_available === false
      ? selectedAreaMetadata?.get(entityId)
      : entities.get(entityId);
    if (!entity) return;
    const areaId = entity.area_id || "";
    if (!areas.has(areaId)) areas.set(areaId, entity.area_name || "Unassigned");
  });
  return areas;
}

function selectedAreasUnavailable() {
  if (discovery.area_metadata_available !== false) return false;
  return selectionOrder.some((entityId) =>
    selections.has(entityId) && !selectedAreaMetadata?.has(entityId));
}

function moveArea(areaId, offset) {
  if (selectedAreasUnavailable()) return;
  const ordered = [...selectedAreas().keys()];
  const index = ordered.indexOf(areaId);
  const target = index + offset;
  if (index < 0 || target < 0 || target >= ordered.length) return;
  [ordered[index], ordered[target]] = [ordered[target], ordered[index]];
  const entities = new Map(discovery.entities.map((entity) => [entity.entity_id, entity]));
  const grouped = new Map(ordered.map((id) => [id, []]));
  selectionOrder.forEach((entityId) => {
    const entity = discovery.area_metadata_available === false
      ? selectedAreaMetadata.get(entityId)
      : entities.get(entityId);
    const id = entity?.area_id || "";
    if (grouped.has(id)) grouped.get(id).push(entityId);
  });
  selectionOrder = [...ordered.flatMap((id) => grouped.get(id)), ...selectionOrder.filter(id => ["wall-access", "wall-wifi"].includes(id))];
  renderAreaOrder();
  renderCatalog();
}

function renderAreaOrder() {
  const areas = selectedAreas();
  const ordered = [...areas.keys()];
  const unavailable = selectedAreasUnavailable();
  areaOrderPanel.classList.toggle("hidden", !groupByAreaInput.checked || !selectedResourceCount());
  areaOrderUnavailable.classList.toggle("hidden", !unavailable);
  areaOrderList.replaceChildren();
  if (!groupByAreaInput.checked || unavailable) return;
  ordered.forEach((areaId, index) => {
    const row = document.createElement("div");
    row.className = "area-order-row";
    const name = document.createElement("span");
    name.textContent = areas.get(areaId);
    const controls = document.createElement("div");
    controls.className = "area-order-controls";
    for (const [label, symbol, offset, disabled] of [
      ["up", "↑", -1, index === 0],
      ["down", "↓", 1, index === ordered.length - 1],
    ]) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "secondary order-button";
      button.textContent = symbol;
      button.title = `Move ${areas.get(areaId)} ${label}`;
      button.setAttribute("aria-label", button.title);
      button.disabled = disabled;
      button.addEventListener("click", () => moveArea(areaId, offset));
      controls.appendChild(button);
    }
    row.append(name, controls);
    areaOrderList.appendChild(row);
  });
}

function updateSelection(entityId, service, checked, defaultName = "") {
  const wasSelected = selections.has(entityId);
  if (!selections.has(entityId)) {
    selections.set(entityId, new Set());
  }

  const actions = selections.get(entityId);

  if (checked) {
    actions.add(service);
    if (!wasSelected) {
      selectionOrder.push(entityId);
    }
    if (!customNames.has(entityId)) {
      customNames.set(entityId, defaultName || entityId);
    }
  } else {
    actions.delete(service);
  }

  if (!actions.size) {
    selections.delete(entityId);
    customNames.delete(entityId);
    cameraRefreshIntervals.delete(entityId);
    remoteProfiles.delete(entityId);
    selectionOrder = selectionOrder.filter((item) => item !== entityId);
  }

  updateSelectionSummary();
  renderCatalog();
  renderPicker();
}

function moveSelection(entityId, targetIndex) {
  const currentIndex = selectionOrder.indexOf(entityId);
  if (currentIndex < 0) return;

  const boundedIndex = Math.max(
    0,
    Math.min(targetIndex, selectionOrder.length - 1),
  );
  if (currentIndex === boundedIndex) return;

  selectionOrder.splice(currentIndex, 1);
  selectionOrder.splice(boundedIndex, 0, entityId);
  renderAreaOrder();
  renderCatalog();
}

function renderCatalog() {
  syncTabletCards();
  const entityMap = new Map(
    discovery.entities.map((entity) => [entity.entity_id, entity]),
  );
  for (const [id, name] of [["wall-access", "Use controls on your phone"], ["wall-wifi", "Join Wi-Fi"]]) {
    entityMap.set(id, {entity_id:id, name, domain:"wall_qr", state:"Tablet only · active guests", actions:[]});
  }
  const entities = selectionOrder
    .map((entityId) => entityMap.get(entityId) || {
      entity_id: entityId,
      name: customNames.get(entityId) || entityId,
      domain: entityId.split(".")[0],
      state: "Unavailable or excluded",
      actions: [],
    });
  catalog.replaceChildren();

  if (!entities.length) {
    const empty = document.createElement("div");
    empty.className = "empty-state compact";
    empty.innerHTML = `
      <h2>No resources selected</h2>
      <p>Add only the Home Assistant entities this guest page needs.</p>
    `;
    const addButton = document.createElement("button");
    addButton.type = "button";
    addButton.className = "primary";
    addButton.textContent = "+ Add resources";
    addButton.addEventListener("click", openPicker);
    empty.appendChild(addButton);
    catalog.appendChild(empty);
    return;
  }

  const grid = document.createElement("div");
  grid.className = "entity-grid";
  entities.forEach((entity, index) => {
      const card = document.createElement("article");
      card.className = "entity-card selected";
      card.dataset.entityId = entity.entity_id;

      const orderControls = document.createElement("div");
      orderControls.className = "entity-order-controls";

      const dragHandle = document.createElement("button");
      dragHandle.type = "button";
      dragHandle.className = "drag-handle";
      dragHandle.draggable = true;
      dragHandle.textContent = "⋮⋮";
      dragHandle.title = "Drag to reorder";
      dragHandle.setAttribute("aria-label", `Drag ${entity.name} to reorder`);
      dragHandle.addEventListener("dragstart", (event) => {
        event.dataTransfer.effectAllowed = "move";
        event.dataTransfer.setData("text/plain", entity.entity_id);
        card.classList.add("dragging");
      });
      dragHandle.addEventListener("dragend", () => {
        card.classList.remove("dragging");
        document.querySelectorAll(".entity-card.drag-over")
          .forEach((item) => item.classList.remove("drag-over"));
      });

      const up = document.createElement("button");
      up.type = "button";
      up.className = "secondary order-button";
      up.textContent = "Earlier";
      up.title = "Move up";
      up.setAttribute("aria-label", `Move ${entity.name} up`);
      up.disabled = index === 0;
      up.addEventListener("click", () => moveSelection(entity.entity_id, index - 1));

      const down = document.createElement("button");
      down.type = "button";
      down.className = "secondary order-button";
      down.textContent = "Later";
      down.title = "Move down";
      down.setAttribute("aria-label", `Move ${entity.name} down`);
      down.disabled = index === entities.length - 1;
      down.addEventListener("click", () => moveSelection(entity.entity_id, index + 1));

      orderControls.append(dragHandle, up, down);
      card.appendChild(orderControls);
      card.addEventListener("dragover", (event) => {
        event.preventDefault();
        event.dataTransfer.dropEffect = "move";
        card.classList.add("drag-over");
      });
      card.addEventListener("dragleave", () => card.classList.remove("drag-over"));
      card.addEventListener("drop", (event) => {
        event.preventDefault();
        card.classList.remove("drag-over");
        const draggedId = event.dataTransfer.getData("text/plain");
        if (draggedId && draggedId !== entity.entity_id) {
          moveSelection(draggedId, index);
        }
      });

      const header = document.createElement("div");
      header.className = "entity-heading";

      const identity = document.createElement("div");
      const name = document.createElement("h3");
      name.textContent = entity.name;
      const entityId = document.createElement("code");
      entityId.textContent = entity.entity_id;
      identity.append(name, entityId);

      const state = document.createElement("span");
      state.className = "state";
      state.textContent = entity.state;

      header.append(identity, state);
      card.appendChild(header);

      if (entity.domain === "wall_qr") {
        const note = document.createElement("p"); note.textContent = "Sample QR card — tap to expand on the tablet. No credentials are shown in the editor.";
        const area = document.createElement("label"); area.textContent = "Area group";
        const select = document.createElement("select");
        const choices = new Map([["wall-tablet", "Wall Tablet"], ...discovery.entities.filter(e => selections.has(e.entity_id)).map(e => [e.area_id || "", e.area_name || "Unassigned"])]);
        for (const [id, name] of choices) { const option=document.createElement("option");option.value=id;option.textContent=name;select.append(option); }
        select.value = tabletCardAreas[entity.entity_id]?.area_id ?? "wall-tablet";
        select.addEventListener("change", () => { tabletCardAreas[entity.entity_id] = {area_id:select.value, area_name:choices.get(select.value)}; });
        area.append(select);card.append(note,area);grid.append(card);return;
      }
      const type = document.createElement("span");
      type.className = "entity-type";
      type.textContent = formatType(entity.type || entity.domain);
      card.appendChild(type);

      const actionList = document.createElement("div");
      actionList.className = "action-list";

      const availableServices = new Set(entity.actions
        .filter((action) => !(entity.domain === "remote"
          && remoteProfiles.get(entity.entity_id) === "apple_tv"
          && action.service === "command_mute"))
        .map((action) => action.service));
      const unsupported = [...(selections.get(entity.entity_id) || [])]
        .filter((service) => service !== "view" && !availableServices.has(service));
      if (!entityMap.has(entity.entity_id) || unsupported.length) {
        const warning = document.createElement("p");
        warning.className = "status error";
        warning.textContent = !entityMap.has(entity.entity_id)
          ? "This saved entity is missing, unavailable, or excluded. Restore it in Home Assistant, or remove it and deliberately select a replacement."
          : `Saved controls are no longer supported: ${unsupported.join(", ")}. Uncheck them before saving; replacement controls require your selection.`;
        card.appendChild(warning);
      }
      if (!entityMap.has(entity.entity_id)) {
        const remove = document.createElement("button");
        remove.type = "button";
        remove.textContent = "Remove unavailable resource";
        remove.addEventListener("click", () => {
          selections.delete(entity.entity_id);
          customNames.delete(entity.entity_id);
          cameraRefreshIntervals.delete(entity.entity_id);
          remoteProfiles.delete(entity.entity_id);
          selectionOrder = selectionOrder.filter((id) => id !== entity.entity_id);
          updateSelectionSummary();
          renderCatalog();
        });
        card.appendChild(remove);
      }
      const actions = [...entity.actions.filter((action) => availableServices.has(action.service)), ...unsupported.map((service) => ({
        service, name: `${service} (unsupported)`,
      }))];
      if (selections.get(entity.entity_id)?.has("view") && !availableServices.has("view")) {
        actions.push({service: "view", name: "Display"});
      }
      actions.forEach((action) => {
        const label = document.createElement("label");
        label.className = "action-option";

        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.checked =
          selections.get(entity.entity_id)?.has(action.service) || false;

        checkbox.addEventListener("change", () => {
          updateSelection(
            entity.entity_id,
            action.service,
            checkbox.checked,
            entity.name,
          );
        });

        const actionText = document.createElement("span");
        const actionName = document.createElement("strong");
        actionName.textContent = action.name;
        const serviceName = document.createElement("code");
        serviceName.textContent = action.service === "view"
          ? "Read-only display"
          : `${entity.domain}.${action.service}`;
        actionText.append(actionName, serviceName);

        label.append(checkbox, actionText);
        actionList.appendChild(label);
      });

      card.appendChild(actionList);

      const nameEditor = document.createElement("label");
      nameEditor.className = "custom-name-editor";

        const nameLabel = document.createElement("span");
        nameLabel.textContent = "Guest display name";

        const nameInput = document.createElement("input");
        nameInput.type = "text";
        nameInput.maxLength = 100;
        nameInput.value =
          customNames.get(entity.entity_id) || entity.name;
        nameInput.placeholder = entity.name;

        nameInput.addEventListener("input", () => {
          customNames.set(
            entity.entity_id,
            nameInput.value,
          );
        });

      nameEditor.append(nameLabel, nameInput);
      card.appendChild(nameEditor);

      if (entity.domain === "camera") {
        const refreshEditor = document.createElement("label");
        refreshEditor.className = "custom-name-editor";
        const refreshLabel = document.createElement("span");
        refreshLabel.textContent = "Still-image refresh";
        const refreshSelect = document.createElement("select");
        for (const [value, label] of [
          [15, "15 seconds"], [30, "30 seconds"], [60, "1 minute"],
          [120, "2 minutes"], [300, "5 minutes"], [0, "Manual only"],
        ]) {
          const option = document.createElement("option");
          option.value = String(value);
          option.textContent = label;
          refreshSelect.appendChild(option);
        }
        refreshSelect.value = String(cameraRefreshIntervals.get(entity.entity_id) ?? 30);
        cameraRefreshIntervals.set(entity.entity_id, Number(refreshSelect.value));
        refreshSelect.addEventListener("change", () => {
          cameraRefreshIntervals.set(entity.entity_id, Number(refreshSelect.value));
        });
        refreshEditor.append(refreshLabel, refreshSelect);
        card.appendChild(refreshEditor);
      } else {
        cameraRefreshIntervals.delete(entity.entity_id);
      }

      if (entity.domain === "remote") {
        const profileEditor = document.createElement("label");
        profileEditor.className = "custom-name-editor";
        const profileLabel = document.createElement("span");
        profileLabel.textContent = "Remote integration";
        const profileSelect = document.createElement("select");
        const chooseProfile = document.createElement("option");
        chooseProfile.value = "";
        chooseProfile.textContent = "Choose the matching integration";
        profileSelect.appendChild(chooseProfile);
        for (const [value, label] of [
          ["android_tv", "Android TV Remote"],
          ["sony_bravia", "Sony Bravia TV"],
          ["apple_tv", "Apple TV"],
        ]) {
          const option = document.createElement("option");
          option.value = value;
          option.textContent = label;
          profileSelect.appendChild(option);
        }
        profileSelect.value = remoteProfiles.get(entity.entity_id) || "";
        profileSelect.addEventListener("change", () => {
          remoteProfiles.set(entity.entity_id, profileSelect.value);
          if (profileSelect.value === "apple_tv") {
            selections.get(entity.entity_id)?.delete("command_mute");
          }
          renderCatalog();
        });
        profileEditor.append(profileLabel, profileSelect);
        card.appendChild(profileEditor);
      } else {
        remoteProfiles.delete(entity.entity_id);
      }

      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "remove-resource";
      remove.textContent = "Remove resource";
      remove.addEventListener("click", () => {
        selections.delete(entity.entity_id);
        customNames.delete(entity.entity_id);
        cameraRefreshIntervals.delete(entity.entity_id);
        remoteProfiles.delete(entity.entity_id);
        selectionOrder = selectionOrder.filter(
          (item) => item !== entity.entity_id,
        );
        updateSelectionSummary();
        renderCatalog();
        renderPicker();
      });
      card.appendChild(remove);

      grid.appendChild(card);
  });
  catalog.appendChild(grid);
}

function pickerEntityMatches(entity, query) {
  if (
    activePickerCategory !== null
    && activePickerCategory !== ""
  ) {
    const category = pickerBrowseMode === "target"
      ? (entity.area_id || "__unassigned")
      : entity.type;
    if (category !== activePickerCategory) {
      return false;
    }
  }
  const haystack = [
    entity.name,
    entity.entity_id,
    entity.state,
    entity.domain,
    entity.type,
  ].join(" ").toLowerCase();
  return !query || haystack.includes(query);
}

function renderPicker() {
  pickerTypes.setAttribute(
    "aria-label",
    pickerBrowseMode === "target"
      ? "Home Assistant areas"
      : "Entity types",
  );
  const categoryCounts = new Map();
  const categoryLabels = new Map();
  discovery.entities.forEach((entity) => {
    const category = pickerBrowseMode === "target"
      ? (entity.area_id || "__unassigned")
      : entity.type;
    const label = pickerBrowseMode === "target"
      ? (entity.area_name || "Not assigned to an area")
      : formatType(entity.type);
    categoryCounts.set(
      category,
      (categoryCounts.get(category) || 0) + 1,
    );
    categoryLabels.set(category, label);
  });

  pickerTypes.replaceChildren();
  const categoryEntries = [
    ["", "All supported", discovery.entities.length],
    ...[...categoryCounts.entries()]
      .map(([category, count]) => [
        category,
        categoryLabels.get(category),
        count,
      ])
      .sort((a, b) => a[1].localeCompare(b[1])),
  ];

  categoryEntries.forEach(([category, label, count]) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "picker-type";
    button.classList.toggle(
      "active",
      category === activePickerCategory,
    );
    const typeName = document.createElement("span");
    typeName.textContent = label;
    const typeCount = document.createElement("small");
    typeCount.textContent = count;
    button.append(typeName, typeCount);
    button.addEventListener("click", () => {
      activePickerCategory = category;
      renderPicker();
    });
    pickerTypes.appendChild(button);
  });

  const query = pickerSearchInput.value.trim().toLowerCase();
  if (activePickerCategory === null && !query) {
    pickerResults.replaceChildren();
    const prompt = document.createElement("div");
    prompt.className = "picker-prompt";
    const title = document.createElement("h3");
    title.textContent = pickerBrowseMode === "target"
      ? "Select a Home Assistant area"
      : "Select an entity type";
    const description = document.createElement("p");
    description.textContent =
      `Choose ${pickerBrowseMode === "target" ? "an area" : "a type"} ` +
      "on the left or search across all supported entities.";
    prompt.append(title, description);
    pickerResults.appendChild(prompt);
    return;
  }

  const entities = discovery.entities.filter(
    (entity) => pickerEntityMatches(entity, query),
  );
  pickerResults.replaceChildren();

  const heading = document.createElement("div");
  heading.className = "picker-results-heading";
  const title = document.createElement("h3");
  title.textContent = activePickerCategory
    ? (
      pickerBrowseMode === "target"
        ? categoryLabels.get(activePickerCategory)
        : formatType(activePickerCategory)
    )
    : "All supported entities";
  const count = document.createElement("span");
  count.textContent = `${entities.length} available`;
  heading.append(title, count);
  pickerResults.appendChild(heading);

  if (!entities.length) {
    const empty = document.createElement("div");
    empty.className = "empty-state compact";
    empty.textContent = "No matching entities.";
    pickerResults.appendChild(empty);
    return;
  }

  entities.forEach((entity) => {
    const row = document.createElement("label");
    row.className = "picker-entity";
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.checked = selections.has(entity.entity_id);
    checkbox.addEventListener("change", () => {
      if (checkbox.checked) {
        if (!selections.has(entity.entity_id)) {
          selectionOrder.push(entity.entity_id);
        }
        selections.set(
          entity.entity_id,
          new Set(entity.actions.map((action) => action.service)),
        );
        customNames.set(entity.entity_id, entity.name);
      } else {
        selections.delete(entity.entity_id);
        customNames.delete(entity.entity_id);
        cameraRefreshIntervals.delete(entity.entity_id);
        remoteProfiles.delete(entity.entity_id);
        selectionOrder = selectionOrder.filter(
          (item) => item !== entity.entity_id,
        );
      }
      updateSelectionSummary();
      renderCatalog();
    });

    const copy = document.createElement("span");
    const name = document.createElement("strong");
    name.textContent = entity.name;
    const details = document.createElement("small");
    details.textContent = [
      entity.entity_id,
      entity.state,
      entity.area_name,
    ].filter(Boolean).join(" · ");
    copy.append(name, details);
    const type = document.createElement("span");
    type.className = "picker-entity-type";
    type.textContent = formatType(entity.type || entity.domain);
    row.append(checkbox, copy, type);
    pickerResults.appendChild(row);
  });
}

let pickerBaseline = null;
let pickerClosing = false;
let editorBaseline = null;
let editorSaving = false;
let editorClosing = false;

function resourceDraft() {
  return selectionOrder.map(id => [id, [...(selections.get(id) || [])].sort(),
    customNames.get(id) || "", cameraRefreshIntervals.get(id) ?? null,
    remoteProfiles.get(id) ?? null]);
}

function editorSnapshot() {
  return JSON.stringify([titleInput.value, pageIdInput.value, descriptionInput.value,
    proximityEnabledInput.checked, proximityRadiusInput.value,
    groupByAreaInput.checked, compactCardsInput.checked, guestColumnsInput.value,
    showBrandingInput.checked, defaultGuestLanguageInput.value, showLanguageSelectorInput.checked, wallTabletInput.checked, tabletQrExpandedInput.checked, tabletWifiInput.checked, tabletCardAreas, expandableDetailsInput.checked, translationsDraft, resourceDraft()]);
}

function editorHasChanges() {
  return editorBaseline !== null && !editor.classList.contains("hidden") && editorBaseline !== editorSnapshot();
}

async function leaveEditor(action) {
  if (editorSaving || editorClosing) return;
  editorClosing = true;
  try {
    if (editorHasChanges() && !await confirmAction(
      "Your page and entity changes have not been saved. Discard them and leave?",
      {title: "Discard unsaved changes?", acceptLabel: "Discard changes", safeDefault: true},
    )) return;
    await action();
  } finally {
    editorClosing = false;
  }
}

async function requestPickerClose() {
  if (pickerClosing) return;
  pickerClosing = true;
  try {
    if (pickerBaseline && JSON.stringify(pickerBaseline) !== JSON.stringify(resourceDraft())) {
      if (!await confirmAction(
        "Your entity selections have not been applied to the page. Discard these selections and close?",
        {title: "Discard unsaved changes?", acceptLabel: "Discard changes", safeDefault: true},
      )) return;
      selections.clear(); customNames.clear(); cameraRefreshIntervals.clear(); remoteProfiles.clear();
      selectionOrder = pickerBaseline.map(([id, actions, name, interval, profile]) => {
        selections.set(id, new Set(actions)); customNames.set(id, name);
        if (interval !== null) cameraRefreshIntervals.set(id, interval);
        if (profile !== null) remoteProfiles.set(id, profile);
        return id;
      });
      updateSelectionSummary(); renderCatalog();
    }
    pickerDialog.close();
  } finally {
    pickerClosing = false;
  }
}

function openPicker() {
  pickerBaseline = resourceDraft();
  pickerSearchInput.value = "";
  activePickerCategory = null;
  const policy = discovery.policy || {};
  if (policy.restricted) {
    const limits = [
      policy.include_areas?.length
        ? `areas: ${policy.include_areas.join(", ")}`
        : "",
      policy.include_device_classes?.length
        ? `types: ${policy.include_device_classes.join(", ")}`
        : "",
      policy.include_domains?.length
        ? `domains: ${policy.include_domains.join(", ")}`
        : "",
      policy.include_entities?.length
        ? `${policy.include_entities.length} explicit entities`
        : "",
    ].filter(Boolean);
    pickerPolicy.textContent =
      `Choices restricted by configuration (${limits.join("; ")}).`;
  } else {
    pickerPolicy.textContent =
      "Showing every entity supported by the gateway.";
  }
  renderPicker();
  pickerDialog.showModal();
  pickerSearchInput.focus();
}

function blankPage() {
  return {
    id: "",
    title: "",
    description: "",
    group_by_area: false,
    compact_cards: false,
    columns: "auto",
    show_branding: true,
    guest_language: "auto",
    show_language_selector: false,
    expandable_details: false,
    proximity: {enabled: false, radius_meters: 500},
    resources: [],
    access_grants: [],
  };
}


function selectedLifetime() {
  const selected = document.querySelector(
    'input[name="lifetime"]:checked'
  )?.value || "24h";
  if (selected !== "custom") {
    return selected;
  }

  const amount = Number(customLifetimeValue.value);
  if (!Number.isInteger(amount) || amount < 1) {
    throw guestInputError("Enter a whole-number custom lifetime.", ["custom-lifetime-value"]);
  }

  const secondsPerUnit = {
    m: 60,
    h: 60 * 60,
    d: 24 * 60 * 60,
  };
  const seconds = amount * secondsPerUnit[customLifetimeUnit.value];
  if (seconds > qurlMaxLifetimeDays * 24 * 60 * 60) {
    throw guestInputError(
      `Lifetime exceeds the configured ${qurlMaxLifetimeDays}-day maximum.`, ["custom-lifetime-value", "custom-lifetime-unit"],
    );
  }
  return `${amount}${customLifetimeUnit.value}`;
}

function updateCustomLifetimeLimit() {
  const maximums = {
    m: qurlMaxLifetimeDays * 24 * 60,
    h: qurlMaxLifetimeDays * 24,
    d: qurlMaxLifetimeDays,
  };
  customLifetimeValue.max = String(
    maximums[customLifetimeUnit.value],
  );
}

function configureLifetimeOptions() {
  const maximumSeconds = qurlMaxLifetimeDays * 24 * 60 * 60;
  const choices = document.querySelectorAll(
    'input[name="lifetime"][data-seconds]',
  );
  choices.forEach((choice) => {
    const unavailable = Number(choice.dataset.seconds) > maximumSeconds;
    choice.disabled = unavailable;
    choice.closest("label").title = unavailable
      ? `Exceeds the configured ${qurlMaxLifetimeDays}-day maximum`
      : "";
  });

  const selected = document.querySelector(
    'input[name="lifetime"]:checked',
  );
  if (selected?.disabled) {
    [...choices]
      .filter((choice) => !choice.disabled)
      .at(-1)
      ?.click();
  }

  lifetimeLimit.textContent =
    `Maximum configured lifetime: ${qurlMaxLifetimeDays} ` +
    `${qurlMaxLifetimeDays === 1 ? "day" : "days"}. ` +
    "Set this to match your LayerV plan in App configuration.";
  updateCustomLifetimeLimit();
}

document.querySelectorAll('input[name="lifetime"]').forEach((choice) => {
  choice.addEventListener("change", () => {
    customLifetime.classList.toggle(
      "hidden",
      choice.value !== "custom" || !choice.checked,
    );
    if (choice.value === "custom" && choice.checked) {
      customLifetimeValue.focus();
    }
  });
});

customLifetimeUnit.addEventListener("change", updateCustomLifetimeLimit);

function formatExpiry(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleString();
}

function legacyCopyText(value, button) {
  const input = document.createElement("textarea");
  input.value = value;
  input.setAttribute("readonly", "");
  input.style.position = "fixed";
  input.style.left = "-9999px";
  input.style.top = "0";
  const container = button.closest("dialog") || document.body;
  container.appendChild(input);
  input.focus();
  input.select();
  input.setSelectionRange(0, input.value.length);
  try {
    return document.execCommand("copy");
  } finally {
    input.remove();
  }
}

async function copyText(value, button) {
  // Run the synchronous path first while the original click still carries
  // browser user activation. Waiting for a rejected Clipboard API promise can
  // consume that activation before execCommand gets a chance to run.
  let copied = legacyCopyText(value, button);
  if (!copied && navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(value);
    copied = true;
  }
  if (!copied) {
    throw new Error(
      "Browser blocked copying; select the displayed link manually.",
    );
  }
  const original = button.textContent;
  button.textContent = "Copied";
  setTimeout(() => {
    button.textContent = original;
  }, 1400);
}

function shareMessage(guestName, activationUrl) {
  return [
    `Access Pages for ${guestName}`,
    "",
    "Open this private LayerV link:",
    activationUrl,
    "",
    "This link grants access. Do not forward it.",
  ].join("\n");
}

function qrCodeSvg(value, label) {
  if (!window.qrcodegen?.QrCode) {
    throw new Error("Local QR encoder did not load.");
  }
  const qr = window.qrcodegen.QrCode.encodeText(
    value,
    window.qrcodegen.QrCode.Ecc.MEDIUM,
  );
  const border = 4;
  const dimension = qr.size + border * 2;
  const namespace = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(namespace, "svg");
  svg.classList.add("share-qr-code");
  svg.setAttribute("viewBox", `0 0 ${dimension} ${dimension}`);
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", label);
  svg.setAttribute("shape-rendering", "crispEdges");

  const background = document.createElementNS(namespace, "rect");
  background.setAttribute("width", "100%");
  background.setAttribute("height", "100%");
  background.setAttribute("fill", "#fff");

  let modules = "";
  for (let y = 0; y < qr.size; y += 1) {
    for (let x = 0; x < qr.size; x += 1) {
      if (qr.getModule(x, y)) {
        modules += `M${x + border},${y + border}h1v1h-1z`;
      }
    }
  }
  const foreground = document.createElementNS(namespace, "path");
  foreground.setAttribute("d", modules);
  foreground.setAttribute("fill", "#000");
  svg.append(background, foreground);
  return svg;
}

function buildSharePanel(guestName, activationUrl) {
  const panel = document.createElement("section");
  panel.className = "link-sharing";

  const heading = document.createElement("h3");
  heading.textContent = "Share an Access Page";
  const explanation = document.createElement("p");
  explanation.className = "share-note";
  explanation.textContent = navigator.share
    ? "Use Share to choose Messages, Mail, AirDrop, or another app. QR codes " +
      "are created on this device; the Gateway does not send recipient data."
    : "QR codes are created on this device. Email opens with the message " +
      "filled in. Text opens Messages and copies the message for you to paste. " +
      "The Gateway does not send or store recipients.";

  const message = shareMessage(guestName, activationUrl);
  const actions = document.createElement("div");
  actions.className = "share-actions";

  if (navigator.share) {
    const nativeShare = document.createElement("button");
    nativeShare.type = "button";
    nativeShare.className = "primary";
    nativeShare.textContent = "Share…";
    nativeShare.addEventListener("click", async () => {
      try {
        await navigator.share({
          title: `Access Pages for ${guestName}`,
          text: message,
        });
      } catch (error) {
        if (error.name !== "AbortError") {
          setStatus(`Share failed: ${error.message}`, "error");
        }
      }
    });
    actions.appendChild(nativeShare);
  }

  const qrToggle = document.createElement("button");
  qrToggle.type = "button";
  qrToggle.className = "secondary";
  qrToggle.textContent = "Show QR codes";

  const qrGrid = document.createElement("div");
  qrGrid.className = "share-qr-grid hidden";
  [["Access Pages qURL", activationUrl]].forEach(([title, value]) => {
    const card = document.createElement("figure");
    card.className = "share-qr-card";
    const caption = document.createElement("figcaption");
    caption.textContent = title;
    card.append(qrCodeSvg(value, `${title} QR code`), caption);
    qrGrid.appendChild(card);
  });
  qrToggle.addEventListener("click", () => {
    const isHidden = qrGrid.classList.toggle("hidden");
    qrToggle.textContent = isHidden ? "Show QR codes" : "Hide QR codes";
  });
  actions.appendChild(qrToggle);

  panel.append(heading, explanation, actions, qrGrid);

  if (!navigator.share) {
    const recipients = document.createElement("div");
    recipients.className = "share-recipients";

    const emailLabel = document.createElement("label");
    emailLabel.textContent = "Email recipient (optional)";
    const emailInput = document.createElement("input");
    emailInput.type = "email";
    emailInput.autocomplete = "email";
    emailInput.placeholder = "guest@example.com";
    const emailLink = document.createElement("a");
    emailLink.className = "link-button secondary";
    emailLink.target = "_top";
    emailLink.textContent = "Compose email";
    const updateEmailHref = () => {
      const recipient = emailInput.value.trim();
      const subject = `Access Pages for ${guestName}`;
      emailLink.href =
        `mailto:${encodeURIComponent(recipient)}?subject=${encodeURIComponent(subject)}` +
        `&body=${encodeURIComponent(message)}`;
    };
    emailInput.addEventListener("input", updateEmailHref);
    updateEmailHref();
    emailLink.addEventListener("click", (event) => {
      if (emailInput.value && !emailInput.checkValidity()) {
        event.preventDefault();
        emailInput.reportValidity();
      }
    });
    emailLabel.appendChild(emailInput);

    const phoneLabel = document.createElement("label");
    phoneLabel.textContent = "Mobile number (optional)";
    const phoneInput = document.createElement("input");
    phoneInput.type = "tel";
    phoneInput.autocomplete = "tel";
    phoneInput.inputMode = "tel";
    phoneInput.placeholder = "+1 555 555 0123";
    const smsLink = document.createElement("a");
    smsLink.className = "link-button secondary";
    smsLink.target = "_top";
    smsLink.textContent = "Open Messages + copy";
    const updateSmsHref = () => {
      const recipient = phoneInput.value.trim().replace(/[^+0-9]/g, "");
      smsLink.href = `sms:${recipient}`;
    };
    phoneInput.addEventListener("input", updateSmsHref);
    updateSmsHref();
    smsLink.addEventListener("click", () => {
      if (!legacyCopyText(message, smsLink)) {
        setStatus(
          "Messages opened, but copying was blocked. Copy the links manually.",
          "error",
        );
      }
    });
    phoneLabel.appendChild(phoneInput);

    recipients.append(emailLabel, emailLink, phoneLabel, smsLink);
    panel.appendChild(recipients);
  }
  return panel;
}

const sharedInvitationStatus = "Invitation shared — link no longer stored";

function finishedSharingButton(pageId, grant) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "secondary";
  button.textContent = "Finished Sharing";
  button.addEventListener("click", () => finishSharing(pageId, grant, button));
  return button;
}

async function finishSharing(pageId, grant, button) {
  if (button.disabled) return;
  const confirmed = await confirmAction(
    "Access Pages will remove its saved copy of this guest link. " +
    "The guest's invitation will continue to work normally, but you won't be able to copy this same link again. " +
    "If you need another invitation later, create a new guest invitation.",
    {title: "Finished sharing this invitation?", acceptLabel: "Remove Saved Link"},
  );
  if (!confirmed) return;
  button.disabled = true;
  try {
    const response = await adminApi.fetch(
      `api/admin/pages/${encodeURIComponent(pageId)}/grants/${encodeURIComponent(grant.id)}/finish-sharing`,
      {method: "POST", headers: {"Content-Type": "application/json"}, body: "{}"},
    );
    const data = await responseJson(response, "Could not remove the saved guest link");
    if (!response.ok) throw new Error(data.error || "Could not remove the saved guest link");

    grant.qurl_link = "";
    delete grant.access_url;
    if (currentPage?.id === pageId) {
      currentPage.access_grants = data.access_grants;
      renderAccessGrants(currentPage);
    }
    if (qurlResult.dataset.pageId === pageId && qurlResult.dataset.grantId === grant.id) {
      const status = document.createElement("p");
      status.textContent = sharedInvitationStatus;
      qurlResult.replaceChildren(status);
      if (userDialog.open && !qurlResult.classList.contains("hidden")) {
        guestSaved(userDialog);
        userDialog.close();
      }
    }
    if (userDialog.open) setUserDialogStatus(sharedInvitationStatus, "success");
    else setStatus(sharedInvitationStatus, "success");
  } catch (error) {
    if (userDialog.open) setUserDialogStatus(`Error: ${error.message}`, "error");
    else setStatus(`Error: ${error.message}`, "error");
  } finally {
    button.disabled = false;
  }
}

function renderAccessGrants(page) {
  const scheduled = scheduleData.page_id === page?.id ? scheduleData.scheduled_grants || {} : {};
  const grants = (page?.access_grants || []).filter(grant => !scheduled[grant.id]);
  grantCount.textContent = String(grants.length);
  grantList.replaceChildren();
  revokeQurlsButton.disabled = (page?.access_grants || []).length === 0;
  revokeQurlsButton.textContent = page?.wall_tablet ? "Revoke all page access" : "Revoke all guests";
  renderRevokedGuests();

  if (!grants.length) {
    const empty = document.createElement("div");
    empty.className = "empty-state compact";
    empty.textContent =
      "No immediate-access invitations. Scheduled guests appear below.";
    grantList.appendChild(empty);
    return;
  }

  grants.forEach((grant) => {
    const card = document.createElement("article");
    card.className = "grant-card";

    const copy = document.createElement("div");
    copy.className = "grant-copy";

    const heading = document.createElement("strong");
    heading.textContent = grant.label || "Unnamed guest";

    const details = document.createElement("span");
    details.textContent =
      `${grant.lifetime || "Custom"} · expires ${formatExpiry(grant.expires_at)}` +
      (grant.one_time_use ? " · one-time use" : "") +
      (grant.verification_required ? " · Email verification required" : "");

    copy.append(heading, details);

    const actions = document.createElement("div");
    actions.className = "grant-actions";

    const copyButton = document.createElement("button");
    copyButton.type = "button";
    copyButton.className = "secondary";
    copyButton.textContent = "Copy guest link";
    copyButton.addEventListener("click", () => {
      copyText(grant.qurl_link, copyButton).catch((error) => {
        setStatus(`Copy failed: ${error.message}`, "error");
      });
    });

    const revokeButton = document.createElement("button");
    revokeButton.type = "button";
    revokeButton.className = "danger";
    revokeButton.textContent = "Revoke this link";
    revokeButton.addEventListener("click", () => {
      revokeGrant(grant).catch((error) => {
        setStatus(`Error: ${error.message}`, "error");
      });
    });

    const activityButton = document.createElement("button");
    activityButton.type = "button";
    activityButton.className = "secondary";
    activityButton.textContent = "View activity";
    activityButton.addEventListener("click", () => {
      openGuestActivity(grant.id).catch((error) => {
        setStatus(`Error: ${error.message}`, "error");
      });
    });

    actions.appendChild(activityButton);
    if (grant.qurl_link) {
      actions.append(copyButton, finishedSharingButton(page.id, grant));
    } else {
      const shared = document.createElement("span");
      shared.textContent = sharedInvitationStatus;
      copy.appendChild(shared);
    }
    actions.appendChild(revokeButton);
    card.append(copy, actions);
    grantList.appendChild(card);
  });
}

function renderRevokedGuests() {
  const revoked = activityGuests.filter((guest) => guest.revoked_at && !guest.scheduled_guest_id);
  const scheduledEnded = scheduleData.page_id === currentPage?.id ? document.getElementById("ended-scheduled-list").children.length : 0;
  revokedCount.textContent = String(revoked.length + scheduledEnded);
  revokedList.replaceChildren();

  if (!revoked.length && scheduledEnded) return;
  if (!revoked.length) {
    const empty = document.createElement("div");
    empty.className = "empty-state compact";
    empty.textContent = "No retained revoked-guest history.";
    revokedList.appendChild(empty);
    return;
  }

  revoked.forEach((guest) => {
    const expired = pageSecurityEvents.some(
      (entry) => entry.grant_id === guest.grant_id &&
        entry.event_type === "guest_access_expired",
    );
    const card = document.createElement("article");
    card.className = "grant-card revoked-grant";
    const copy = document.createElement("div");
    copy.className = "grant-copy";
    const heading = document.createElement("strong");
    heading.textContent = guest.label || "Unnamed guest";
    const details = document.createElement("span");
    details.textContent =
      `${expired ? "Expired" : "Revoked"} ${formatExpiry(guest.revoked_at)} · ` +
      `${guest.action_count} action${guest.action_count === 1 ? "" : "s"}`;
    copy.append(heading, details);

    const viewButton = document.createElement("button");
    viewButton.type = "button";
    viewButton.className = "secondary";
    viewButton.textContent = "View activity";
    viewButton.addEventListener("click", () => {
      openGuestActivity(guest.grant_id).catch((error) => {
        setStatus(`Error: ${error.message}`, "error");
      });
    });
    card.append(copy, viewButton);
    revokedList.appendChild(card);
  });
}

function securityEventDescription(entry) {
  const details = entry.details || {};
  const guest = entry.guest_label ? ` · ${entry.guest_label}` : "";
  const context = [
    details.resource_id,
    details.action_id && humanize(details.action_id),
  ].filter(Boolean).join(" · ");
  return {
    title: `${entry.event_type === "home_assistant_action_rejected"
      ? "The action could not be confirmed. Check the current state before trying again."
      : humanize(entry.event_type)}${guest}`,
    context: context || humanize(details.reason || "Gateway protection"),
  };
}

function renderSecurityEvents() {
  securityEventCount.textContent = String(pageSecurityEvents.length);
  securityEventList.replaceChildren();
  if (!pageSecurityEvents.length) {
    const empty = document.createElement("div");
    empty.className = "empty-state compact";
    empty.textContent = "No security events recorded for this page.";
    securityEventList.appendChild(empty);
    return;
  }
  pageSecurityEvents.forEach((entry) => {
    const description = securityEventDescription(entry);
    const row = document.createElement("article");
    row.className = "activity-entry security-event-entry";
    const heading = document.createElement("strong");
    heading.textContent = description.title;
    const metadata = document.createElement("span");
    metadata.textContent = formatExpiry(entry.occurred_at);
    const context = document.createElement("small");
    context.textContent = description.context;
    row.append(heading, metadata, context);
    securityEventList.appendChild(row);
  });
}

async function loadGuestActivitySummaries(pageId) {
  const response = await adminApi.fetch(
    `api/admin/pages/${encodeURIComponent(pageId)}/activity`,
    {cache: "no-store"},
  );
  const data = await responseJson(response, "Could not load guest activity");
  if (!response.ok) {
    throw new Error(data.error || "Could not load guest activity");
  }
  activityGuests = data.guests || [];
  pageSecurityEvents = data.security_events || [];
  renderSecurityEvents();
}

function activityParameters(parameters) {
  const entries = Object.entries(parameters || {});
  return entries.length
    ? entries.map(([key, value]) => `${humanize(key)}: ${value}`).join(" · ")
    : "No parameters";
}

async function openGuestActivity(grantId) {
  if (!currentPage) return;
  const response = await adminApi.fetch(
    `api/admin/pages/${encodeURIComponent(currentPage.id)}/activity/` +
      encodeURIComponent(grantId),
    {cache: "no-store"},
  );
  const data = await responseJson(response, "Could not load guest activity");
  if (!response.ok) {
    throw new Error(data.error || "Could not load guest activity");
  }

  selectedActivityGuest = data.guest;
  activityTitle.textContent = data.guest.label || "Unnamed guest";
  const expired = (data.security_events || []).some(
    (entry) => entry.event_type === "guest_access_expired",
  );
  activitySummary.textContent = data.guest.revoked_at
    ? `${expired ? "Expired" : "Revoked"} ${formatExpiry(data.guest.revoked_at)}. History is automatically deleted after 30 days.`
    : `Active access · expires ${formatExpiry(data.guest.expires_at)}.`;
  deleteActivityButton.classList.toggle(
    "hidden",
    !data.guest.revoked_at,
  );
  activityList.replaceChildren();

  if (!data.actions.length) {
    const empty = document.createElement("div");
    empty.className = "empty-state compact";
    empty.textContent = "No actions recorded for this guest.";
    activityList.appendChild(empty);
  } else {
    data.actions.forEach((entry) => {
      const row = document.createElement("article");
      row.className = `activity-entry ${entry.outcome}`;
      const heading = document.createElement("strong");
      heading.textContent = `${entry.entity_name} · ${humanize(entry.action_id)}`;
      const metadata = document.createElement("span");
      metadata.textContent =
        `${formatExpiry(entry.occurred_at)} · ${entry.outcome}`;
      const parameters = document.createElement("small");
      parameters.textContent = activityParameters(entry.parameters);
      row.append(heading, metadata, parameters);
      if (entry.error) {
        const error = document.createElement("small");
        error.className = "activity-error";
        error.textContent = entry.error === "Home Assistant rejected the action"
          ? "The action could not be confirmed. Check the current state before trying again."
          : entry.error;
        row.appendChild(error);
      }
      activityList.appendChild(row);
    });
  }
  (data.security_events || []).forEach((entry) => {
    const description = securityEventDescription(entry);
    const row = document.createElement("article");
    row.className = "activity-entry security-event-entry";
    const heading = document.createElement("strong");
    heading.textContent = description.title;
    const metadata = document.createElement("span");
    metadata.textContent = formatExpiry(entry.occurred_at);
    const context = document.createElement("small");
    context.textContent = description.context;
    row.append(heading, metadata, context);
    activityList.appendChild(row);
  });
  activityDialog.showModal();
}

async function deleteSelectedActivity() {
  if (!currentPage || !selectedActivityGuest?.revoked_at) return;
  if (!await confirmAction(
    "Permanently delete this revoked guest and all of their activity history?",
  )) {
    return;
  }
  const response = await adminApi.fetch(
    `api/admin/pages/${encodeURIComponent(currentPage.id)}/activity/` +
      encodeURIComponent(selectedActivityGuest.grant_id),
    {method: "DELETE"},
  );
  const data = await responseJson(response, "Could not delete guest record");
  if (!response.ok) {
    throw new Error(data.error || "Could not delete guest record");
  }
  activityDialog.close();
  selectedActivityGuest = null;
  await loadGuestActivitySummaries(currentPage.id);
  renderAccessGrants(currentPage);
  setStatus("Revoked guest and activity history deleted.", "success");
}

// Track actual form values, so reverting an edit is clean and previews never save.
const guestDrafts = new WeakMap();
function guestInputs(dialog) {
  return [...document.querySelectorAll(`#${dialog.id} input, #${dialog.id} select`)];
}
function guestSnapshot(dialog) {
  return JSON.stringify(guestInputs(dialog).map(input => [input.id || input.name, input.value, Boolean(input.checked)]));
}
function rememberGuestDraft(dialog) {
  guestDrafts.set(dialog, {baseline: guestSnapshot(dialog), busy: false, closing: false});
}
function setGuestBusy(dialog, busy) {
  const state = guestDrafts.get(dialog);
  if (!state) return;
  state.busy = busy;
  if (busy) {
    state.controls = [...guestInputs(dialog), ...document.querySelectorAll(`#${dialog.id} button`)];
    state.disabled = state.controls.map(input => input.disabled);
    state.controls.forEach(input => { input.disabled = true; });
  } else {
    state.controls?.forEach((input, i) => { input.disabled = state.disabled[i]; });
  }
}
function guestSaved(dialog) {
  const state = guestDrafts.get(dialog);
  if (state) state.baseline = guestSnapshot(dialog);
}
async function requestGuestClose(dialog) {
  const state = guestDrafts.get(dialog);
  if (state?.busy || state?.closing) return false;
  if (state && state.baseline !== guestSnapshot(dialog)) {
    state.closing = true;
    const discard = await confirmAction("Your guest changes have not been saved. Discard them and close?", {
      title: "Discard unsaved changes?", acceptLabel: "Discard changes", safeDefault: true,
    });
    state.closing = false;
    if (!discard) return false;
  }
  dialog.close();
  return true;
}
function clearGuestErrors(dialog) {
  for (const element of document.querySelectorAll(`#${dialog.id} .guest-field-error`)) {
    element.classList.remove("guest-field-error");
    element.removeAttribute("aria-invalid");
    const described = (element.getAttribute("aria-describedby") || "").split(" ").filter(id => id && id !== `${element.id}-error`);
    if (described.length) element.setAttribute("aria-describedby", described.join(" "));
    else element.removeAttribute("aria-describedby");
  }
  for (const note of document.querySelectorAll(`#${dialog.id} .guest-field-message`)) note.remove();
}
function guestInputError(message, fields = []) {
  return Object.assign(new Error(message), {fields});
}
function showGuestError(dialog, status, error) {
  clearGuestErrors(dialog);
  if (!error.fields && dialog === scheduleDialog && error.message.startsWith("Scheduled invitations must expire within")) {
    error.fields = ["schedule-delivery", "schedule-end"];
  }
  status.textContent = error.message;
  status.className = "status error guest-form-error";
  status.setAttribute("role", "alert");
  status.setAttribute("aria-live", "assertive");
  const fields = (error.fields || []).map(id => document.getElementById(id));
  for (const field of fields) {
    field.classList.add("guest-field-error"); field.setAttribute("aria-invalid", "true");
    const note = document.createElement("small"); note.id = `${field.id}-error`;
    note.className = "guest-field-message wide"; note.textContent = error.message;
    field.setAttribute("aria-describedby", [field.getAttribute("aria-describedby"), note.id].filter(Boolean).join(" "));
    field.insertAdjacentElement("afterend", note);
  }
  const first = fields[0];
  const focus = first?.querySelector?.("input, select") || first || status;
  focus.focus(); (first || status).scrollIntoView({block: "center", behavior: "smooth"});
}
function setScheduleStatus(message, kind = "") {
  scheduleFormStatus.textContent = message;
  scheduleFormStatus.className = `status ${kind}`;
  scheduleFormStatus.setAttribute("role", "status");
  scheduleFormStatus.setAttribute("aria-live", "polite");
}
function validateScheduleInputs() {
  if (isRangeCalendar() && (!rangeReady || rangeSelectingEnd)) throw guestInputError("Select an available start and end date in the calendar.", ["schedule-occupied-calendar"]);
  for (const input of guestInputs(scheduleDialog)) {
    if (!input.closest?.(".hidden") && input.willValidate && !input.checkValidity()) {
      throw guestInputError(input.validationMessage, [input.id]);
    }
  }
  const d = scheduleFields();
  if (!d.label.trim()) throw guestInputError(d.channel === "tablet" ? "Enter a guest or group name." : "Enter a guest name.", ["schedule-name"]);
  if (d.kind === "weekly" && !d.weekdays.length) throw guestInputError("Choose at least one day of the week.", ["schedule-weekdays"]);
  if (d.first_date && d.last_date && d.last_date < d.first_date) throw guestInputError("The last date must be on or after the first date.", ["schedule-first", "schedule-last"]);
  const minutes = value => Number(value.slice(0, 2)) * 60 + Number(value.slice(3));
  const maxDays = scheduleData.max_lifetime_days || 30;
  const duration = minutes(d.end_time) - minutes(d.start_time) + d.end_day_offset * 1440;
  if (!Number.isInteger(d.end_day_offset) || d.end_day_offset < 0 || !Number.isFinite(duration) || duration < 2 || duration > maxDays * 1440) {
    throw guestInputError(`Access must last 2 minutes to ${maxDays} days, within the configured qURL lifetime.`, ["schedule-start", "schedule-end", d.kind === "once" ? "schedule-end-date" : "schedule-end-days"]);
  }
  if (Boolean(d.notifications.targets.length) !== Boolean(d.notifications.events.length)) {
    throw guestInputError(d.notifications.targets.length
      ? "Choose at least one activity to be notified about, or turn off the alert destinations."
      : "Choose an alert destination, or turn off the selected activities.", ["schedule-alerts"]);
  }
}

function setUserDialogStatus(message, kind = "", fields = []) {
  if (kind === "error") {
    showGuestError(userDialog, userDialogStatus, guestInputError(message, fields));
    return;
  }
  userDialogStatus.setAttribute("role", "status");
  userDialogStatus.setAttribute("aria-live", "polite");
  userDialogStatus.textContent = message;
  userDialogStatus.className = message ? `status ${kind}` : "status hidden";
}

function openUserDialog() {
  clearGuestErrors(userDialog);
  setUserDialogStatus("");
  qurlLabelInput.value = "";
  verificationRequiredInput.checked = false;
  document.getElementById("invitation-language").value = "en";
  sendInvitationInput.checked = false;
  activityNotificationsInput.checked = false;
  activityNotificationOptions.classList.add("hidden");
  oneTimeUseInput.checked = false;
  configureGuestOptions();
  verificationEmailInput.value = "";
  verificationEmailField.classList.add("hidden");
  qurlResult.classList.add("hidden");
  rememberGuestDraft(userDialog);
  userDialog.showModal();
  qurlLabelInput.focus();
}

async function generateQurl() {
  if (generateQurlButton.disabled) return;
  clearGuestErrors(userDialog);
  if (!currentPage || !editingExisting) {
    setUserDialogStatus("Save the page before generating a qURL.", "error");
    return;
  }

  if (activeGuestMode !== "local" && !layerVApiConfigured) {
    setUserDialogStatus(
      "LayerV API is not configured. Add LAYERV_API_TOKEN to .env.",
      "error",
    );
    return;
  }

  const userName = qurlLabelInput.value.trim();
  if (!userName) {
    setUserDialogStatus("Enter a guest name before creating the link.", "error", ["qurl-label"]);
    qurlLabelInput.focus();
    return;
  }

  const verificationRequested = verificationRequiredInput.checked;
  const invitationRequested = verificationRequested || sendInvitationInput.checked;
  const verificationEmail = verificationEmailInput.value.trim();
  const notificationSettings = activityNotificationsInput.checked ? {
    targets: [...document.querySelectorAll('input[name="notification-target"]:checked')].map((input) => input.value),
    events: [...document.querySelectorAll('input[name="notification-event"]:checked')].map((input) => input.value),
  } : null;
  if (activityNotificationsInput.checked && !notificationSettings.targets.length) {
    setUserDialogStatus("Choose a configured email or mobile notification target.", "error", ["notification-target-field"]);
    activityNotificationOptions.classList.remove("hidden");
    return;
  }
  if (activityNotificationsInput.checked && !notificationSettings.events.length) {
    setUserDialogStatus("Choose at least one guest activity to be notified about.", "error", ["notification-event-field"]);
    return;
  }

  if (invitationRequested && (!verificationEmail || !verificationEmailInput.checkValidity())) {
    setUserDialogStatus("Enter a valid email address for the invitation.", "error", ["verification-email"]);
    verificationEmailInput.focus();
    return;
  }

  let guestCreated = false;
  setGuestBusy(userDialog, true);
  generateQurlButton.disabled = true;
  setUserDialogStatus(`Creating access for ${userName}… Initial setup can take a few minutes.`);
  try {
    const lifetime = selectedLifetime();
    const duration = lifetime.match(/^([1-9][0-9]*)([mhd])$/);
    const lifetimeSeconds = duration
      ? Number(duration[1]) * {m: 60, h: 3600, d: 86400}[duration[2]]
      : 0;
    if (oneTimeUseInput.checked && lifetimeSeconds > 86400) {
      throw guestInputError("Single-use guest access supports at most 24 hours. Choose a shorter lifetime or turn off One-time use.", ["lifetime-fieldset", "one-time-use"]);
    }
    const response = await adminApi.fetch(
      `api/admin/pages/${encodeURIComponent(currentPage.id)}/qurls`,
      {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({
          label: userName,
          lifetime,
          one_time_use: oneTimeUseInput.checked,
          verification_required: verificationRequested,
          verification_email: verificationEmail,
          send_invitation: invitationRequested,
          invitation_email: verificationEmail,
          language: document.getElementById("invitation-language").value,
          notifications: notificationSettings,
        }),
      },
    );
    const data = await responseJson(response, "Could not generate qURL");

    if (!response.ok) {
      throw new Error(data.error || "Could not generate qURL");
    }

    guestCreated = true;
    guestSaved(userDialog);
    currentPage.access_grants = [
      data.grant,
      ...(currentPage.access_grants || []),
    ];
    setGuestCountStatus(currentPage);

    qurlResult.replaceChildren();
    qurlResult.dataset.pageId = currentPage.id;
    qurlResult.dataset.grantId = data.grant.id;

    const activationLabel = document.createElement("strong");
    activationLabel.textContent = "Access Pages link";

    const activationLink = document.createElement("textarea");
    activationLink.className = "copy-value";
    activationLink.readOnly = true;
    activationLink.rows = 2;
    activationLink.value = data.grant.qurl_link;
    activationLink.setAttribute("aria-label", "Activation qURL");
    activationLink.addEventListener("focus", () => activationLink.select());

    const activationButton = document.createElement("button");
    activationButton.type = "button";
    activationButton.className = "secondary";
    activationButton.textContent = "Copy guest link";
    activationButton.addEventListener("click", () => {
      copyText(data.grant.qurl_link, activationButton).catch((error) => {
        setUserDialogStatus(`Copy failed: ${error.message}`, "error");
      });
    });

    const activationRow = document.createElement("div");
    activationRow.className = "qurl-result-row";
    activationRow.append(
      activationLabel,
      activationLink,
      activationButton,
    );

    const sharePanel = buildSharePanel(
      userName,
      data.grant.qurl_link,
    );
    const sharingContent = document.createElement("div");
    sharingContent.className = "qurl-sharing-content";
    sharingContent.append(activationRow, sharePanel);

    if (invitationRequested && data.email_delivery?.sent) {
      const deliveryStatus = document.createElement("div");
      deliveryStatus.className = "qurl-delivery-status";

      const deliveryTitle = document.createElement("strong");
      deliveryTitle.textContent = "Invitation email sent";
      const deliveryText = document.createElement("p");
      deliveryText.textContent =
        `The guest invitation was sent to ${verificationEmail}.` +
        (verificationRequested ? " A separate verification code will be sent when the guest opens the access page." : "");
      deliveryStatus.append(deliveryTitle, deliveryText);

      const fallback = document.createElement("details");
      fallback.className = "qurl-sharing-fallback";
      const fallbackSummary = document.createElement("summary");
      fallbackSummary.textContent = "Show backup sharing options";
      fallback.append(fallbackSummary, sharingContent);
      qurlResult.append(deliveryStatus, fallback);
    } else {
      if (invitationRequested) {
        const deliveryStatus = document.createElement("div");
        deliveryStatus.className = "qurl-delivery-status warning";
        const deliveryTitle = document.createElement("strong");
        deliveryTitle.textContent = "Invitation email was not sent";
        const deliveryText = document.createElement("p");
        deliveryText.textContent =
          "The guest link was created. Use a backup sharing option below, " +
          "then check the email configuration before sending another invitation.";
        deliveryStatus.append(deliveryTitle, deliveryText);
        qurlResult.append(deliveryStatus);
      }
      qurlResult.append(sharingContent);
    }
    qurlResult.appendChild(finishedSharingButton(currentPage.id, data.grant));
    qurlResult.classList.remove("hidden");
    qurlResult.classList.remove("result-reveal");
    void qurlResult.offsetWidth;
    qurlResult.classList.add("result-reveal");
    window.requestAnimationFrame(() => {
      qurlResult.scrollIntoView({behavior: "smooth", block: "nearest"});
      qurlResult.focus({preventScroll: true});
    });

    qurlLabelInput.value = "";
    guestSaved(userDialog);
    await loadPages();
    await loadGuestActivitySummaries(currentPage.id);
    renderAccessGrants(currentPage);
    if (invitationRequested && data.email_delivery?.sent) {
      setUserDialogStatus(
        `Invitation sent for ${userName}. Access expires ${formatExpiry(data.grant.expires_at)}.`,
        "success",
      );
    } else if (invitationRequested) {
      setUserDialogStatus(
        `Guest link created for ${userName}, but the invitation email was not sent.`,
        "error",
      );
    } else {
      setUserDialogStatus(
        `Guest link created for ${userName}. The page connector is waking and should be ready in a few seconds. Access expires ${formatExpiry(data.grant.expires_at)}.`,
        "success",
      );
    }
  } catch (error) {
    setGuestBusy(userDialog, false);
    setUserDialogStatus(guestCreated ? `Guest link created, but the display could not finish updating: ${error.message}` : `Error: ${error.message}`, "error", error.fields || []);
  } finally {
    setGuestBusy(userDialog, false);
    generateQurlButton.disabled = false;
  }
}

async function revokeGrant(grant) {
  if (!currentPage || !editingExisting) return;

  const name = grant.label || "this access link";
  const confirmed = await confirmAction(
    `Revoke ${name}? This guest's gateway access and LayerV qURL will stop working.`,
  );
  if (!confirmed) return;

  const response = await adminApi.fetch(
    `api/admin/pages/${encodeURIComponent(currentPage.id)}/qurls/${encodeURIComponent(grant.id)}`,
    {
      method: "DELETE",
    },
  );
  const data = await responseJson(response, "Could not revoke access link");
  if (!response.ok) {
    if (data.local_access_revoked) {
      currentPage.access_grants = (currentPage.access_grants || []).filter(
        (item) => item.id !== grant.id,
      );
      await loadPages();
      await loadGuestActivitySummaries(currentPage.id);
      renderAccessGrants(currentPage);
      setStatus(
        `Gateway access was revoked, but LayerV revocation failed: ${
          data.remote_error || data.error || "unknown error"
        }`,
        "error",
      );
      return;
    }
    throw new Error(data.error || "Could not revoke access link");
  }

  currentPage.access_grants = (currentPage.access_grants || []).filter(
    (item) => item.id !== grant.id,
  );
  await loadPages();
  await loadGuestActivitySummaries(currentPage.id);
  renderAccessGrants(currentPage);
  setStatus(
    data.remote_revocation_pending
      ? "Gateway access is revoked. LayerV revocation is queued after a 15-second status-update window."
      : "This gateway token and LayerV qURL have been revoked. Other links are unchanged.",
    "success",
  );
}

async function revokeAllQurls() {
  if (!currentPage || !editingExisting) return;

  const confirmed = await confirmAction(
    currentPage.wall_tablet
      ? "End all guest and tablet control access on this page and pause all visits and scheduled invitations? Tablets stay enrolled, but their controls and guest QR stop until a new visit is active."
      : "Revoke every gateway token and pause scheduled invitations for this page? Gateway access stops immediately; LayerV revocation follows after a short status-update window.",
  );
  if (!confirmed) return;

  revokeQurlsButton.disabled = true;
  setStatus("Revoking page access…");

  let locallyRevoked = false;
  try {
    const response = await adminApi.fetch(
      `api/admin/pages/${encodeURIComponent(currentPage.id)}/qurls`,
      {
        method: "DELETE",
      },
    );
    const data = await responseJson(response, "Could not revoke access");

    if (!response.ok && !data.local_access_revoked) {
      throw new Error(data.error || "Could not revoke access");
    }

    locallyRevoked = true;
    currentPage.access_grants = [];
    qurlResult.classList.add("hidden");
    await loadPages();
    await loadGuestActivitySummaries(currentPage.id);
    renderAccessGrants(currentPage);
    const failures = data.remote_failures?.length || 0;
    const pending = data.remote_revocation_pending_count || 0;
    const summary = `Revoked ${data.revoked_count} access link${data.revoked_count === 1 ? "" : "s"} locally.`;
    setStatus(
      summary + (failures
        ? " Remote revocation is not confirmed. Check the connection and cleanup status."
        : pending ? " Remote revocation is queued." : " Remote revocation confirmed."),
      failures || pending ? "warning" : "success",
    );
  } catch (error) {
    setStatus(`${locallyRevoked ? "Access revoked locally. Could not refresh the guest list: " : "Error: "}${error.message}`, "error");
  } finally {
    revokeQurlsButton.disabled = false;
  }
}

function prepareEditor(page, existing) {
  currentPage = page;
  translationsDraft = structuredClone(page.translations || {});
  editingExisting = existing;
  idWasManuallyEdited = existing;

  titleInput.value = page.title;
  pageIdInput.value = page.id;
  pageIdInput.disabled = existing;
  descriptionInput.value = page.description || "";
  groupByAreaInput.checked = Boolean(page.group_by_area);
  compactCardsInput.checked = Boolean(page.compact_cards);
  guestColumnsInput.value = page.columns || "auto";
  showBrandingInput.checked = page.show_branding !== false;
  defaultGuestLanguageInput.value = page.guest_language || "auto";
  showLanguageSelectorInput.checked = page.show_language_selector === true;
  wallTabletInput.checked = page.wall_tablet === true;
  wallTabletInput.disabled = activeGuestMode !== "local" && !page.wall_tablet;
  tabletQrExpandedInput.checked = page.tablet_qr_expanded === true;
  tabletWifiInput.checked = page.tablet_wifi_enabled === true;
  tabletCardAreas = structuredClone(page.tablet_card_areas || {});
  updateTabletOptions();
  document.getElementById("manage-tablets").disabled = !existing || !page.wall_tablet || activeGuestMode !== "local";
  expandableDetailsInput.checked = page.expandable_details === true;
  proximityEnabledInput.checked = Boolean(page.proximity?.enabled);
  proximityRadiusInput.value = page.proximity?.radius_meters || 500;
  proximityRadiusField.classList.toggle(
    "hidden",
    !proximityEnabledInput.checked,
  );

  deleteButton.classList.toggle("hidden", !existing);
  previewLink.classList.toggle("hidden", !existing);
  editorUsersButton.classList.toggle("hidden", !existing);
  editorUsersBottomButton.classList.toggle("hidden", !existing);
  previewLink.removeAttribute("href");

  loadSelections(page);
  renderTranslationFields();
  updateSelectionSummary();
  renderCatalog();
  showEditor();
  editorBaseline = editorSnapshot();

  setStatus(
    existing
      ? `Editing “${page.title}”.`
      : "Create a page and choose the controls it should expose.",
  );
}

function setGuestCountStatus(page) {
  const count = (page.access_grants || []).length;
  setStatus(
    `${count} ${count === 1 ? "guest" : "guests"} configured for “${page.title}”.`,
    "success",
  );
}

async function manageUsers(pageId, legacy = false) {
  expandedScheduledGuests.clear();
  setStatus("Loading guests…");

  try {
    const response = await adminApi.fetch(
      `api/admin/pages/${encodeURIComponent(pageId)}`,
      {
        cache: "no-store",
      },
    );
    const data = await responseJson(response, "Could not load page guests");

    if (!response.ok) {
      throw new Error(data.error || "Could not load page guests");
    }

    currentPage = data;
    editingExisting = true;
    if (data.wall_tablet && !legacy) { await openTabletGuests(); return; }
    usersTitle.textContent = data.title;
    qurlLabelInput.value = "";
    qurlResult.classList.add("hidden");
    await loadGuestActivitySummaries(data.id);
    renderAccessGrants(data);
    showUsers();
    await loadSchedules();
    setGuestCountStatus(data);
  } catch (error) {
    setStatus(`Error: ${error.message}`, "error");
  }
}

function createNewPage() {
  selectedAreaMetadata = null;
  prepareEditor(blankPage(), false);
}

async function editPage(pageId) {
  setStatus("Loading page…");

  try {
    const response = await adminApi.fetch(
      `api/admin/pages/${encodeURIComponent(pageId)}`,
      {
        cache: "no-store",
      },
    );
    const data = await responseJson(response, "Could not load page");

    if (!response.ok) {
      throw new Error(data.error || "Could not load page");
    }

    await loadDiscovery(true);
    await loadSelectedPageAreas(data);
    prepareEditor(data, true);
  } catch (error) {
    setStatus(`Error: ${error.message}`, "error");
  }
}

function buildPagePayload() {
  const entityMap = new Map(
    discovery.entities.map((entity) => [entity.entity_id, entity])
  );

  const resources = [];

  selectionOrder.forEach((entityId) => {
    const services = selections.get(entityId);
    if (!services) return;
    const entity = entityMap.get(entityId);
    if (!entity) {
      throw new Error(`Saved entity ${entityId} is unavailable or excluded. Restore it or remove it before saving.`);
    }
    const availableServices = new Set(entity.actions
      .filter((action) => !(entity.domain === "remote"
        && remoteProfiles.get(entityId) === "apple_tv"
        && action.service === "command_mute"))
      .map((action) => action.service));
    const unsupported = [...services].filter((service) => service !== "view" && !availableServices.has(service));
    if (unsupported.length) {
      throw new Error(`Remove unsupported controls for ${entityId}: ${unsupported.join(", ")}.`);
    }
    const availableActions = [...entity.actions];
    if (services.has("view") && !availableServices.has("view")) {
      availableActions.push({service: "view", name: "Display"});
    }

    const actions = availableActions
      .filter((action) => services.has(action.service))
      .map((action) => ({
        id: action.service,
        name: action.name,
        service: action.service,
      }));

    if (!actions.length) return;

    const resource = {
      id: currentPage?.resources?.find((item) => item.entity_id === entity.entity_id)?.id
        || resourceId(entity.entity_id),
      name: (
        customNames.get(entity.entity_id) ||
        entity.name ||
        entity.entity_id
      ).trim(),
      entity_id: entity.entity_id,
      domain: entity.domain,
      actions,
    };
    if (entity.domain === "camera") {
      resource.camera_refresh_interval = cameraRefreshIntervals.get(entityId) ?? 30;
    }
    if (entity.domain === "remote") {
      const profile = remoteProfiles.get(entityId);
      if (!profile) {
        throw new Error(`Choose the Remote integration for ${entityId} before saving.`);
      }
      resource.remote_profile = profile;
    }
    resources.push(resource);
  });

  return {
    id: pageIdInput.value.trim(),
    title: titleInput.value.trim(),
    description: descriptionInput.value.trim(),
    group_by_area: groupByAreaInput.checked,
    compact_cards: compactCardsInput.checked,
    columns: guestColumnsInput.value,
    show_branding: showBrandingInput.checked,
    guest_language: defaultGuestLanguageInput.value,
    show_language_selector: showLanguageSelectorInput.checked,
    wall_tablet: wallTabletInput.checked,
    tablet_wifi_enabled: tabletWifiInput.checked,
    tablet_qr_expanded: tabletQrExpandedInput.checked,
    tablet_wifi_between_visits: false,
    tablet_card_areas: tabletCardAreas,
    tablet_card_order: selectionOrder.map(id => ["wall-access", "wall-wifi"].includes(id) ? id : currentPage?.resources?.find(r => r.entity_id === id)?.id || resourceId(id)),
    expandable_details: expandableDetailsInput.checked,
    translations: structuredClone(translationsDraft),
    proximity: {
      enabled: proximityEnabledInput.checked,
      radius_meters: Number(proximityRadiusInput.value),
    },
    resources,
  };
}

proximityEnabledInput.addEventListener("change", () => {
  proximityRadiusField.classList.toggle(
    "hidden",
    !proximityEnabledInput.checked,
  );
});

groupByAreaInput.addEventListener("change", updateSelectionSummary);

async function savePage() {
  if (editorSaving || editorClosing) return;
  let payload;
  try {
    payload = buildPagePayload();
  } catch (error) {
    setStatus(error.message, "error");
    return;
  }

  if (!payload.title) {
    setStatus("Enter a page name.", "error");
    titleInput.focus();
    return;
  }

  if (!payload.id) {
    setStatus("Enter a page ID.", "error");
    pageIdInput.focus();
    return;
  }

  if (editingExisting && Boolean(currentPage.wall_tablet) !== payload.wall_tablet) {
    const target = payload.wall_tablet ? "Wall Tablet" : "Regular guest";
    if (!await confirmAction(`Switch to ${target} mode? All existing guest links and phone sessions on this page will stop working, all its schedules will be stopped, and its tablet authorization will be removed. Old access will not return if you switch back. Controls and layout are kept.`, {title: "Change page mode?", acceptLabel: "Switch mode and end existing access", safeDefault: true})) return;
    payload.access_mode_confirmation = "SWITCH";
  }
  saveButton.disabled = true;
  saveBottomButton.disabled = true;
  editorSaving = true;
  editor.inert = true;
  setStatus("Saving page…");

  try {
    const endpoint = editingExisting
      ? `api/admin/pages/${encodeURIComponent(currentPage.id)}`
      : "api/admin/pages";

    const response = await adminApi.fetch(endpoint, {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(payload),
    });

    const data = await responseJson(response, "Could not save page");

    if (!response.ok) {
      throw new Error(data.error || "Could not save page");
    }

    editingExisting = true;
    currentPage = data;
    pageIdInput.disabled = true;
    deleteButton.classList.remove("hidden");
    previewLink.classList.remove("hidden");
    previewLink.removeAttribute("href");

    prepareEditor(data, true);
    await loadPages();
    showDashboard();
    window.scrollTo(0, 0);
    setStatus("Page saved.", "success");
  } catch (error) {
    setStatus(`Error: ${error.message}`, "error");
  } finally {
    editorSaving = false;
    editor.inert = false;
    saveButton.disabled = false;
    saveBottomButton.disabled = false;
  }
}

async function deletePage() {
  if (!currentPage || !editingExisting) return;

  const userCount = currentPage.access_grants?.length || 0;
  const confirmed = await confirmAction(
    `Delete the access page “${currentPage.title}”? ` +
    `${userCount} ${userCount === 1 ? "guest link" : "guest links"} will be revoked.`,
  );

  if (!confirmed) return;

  deleteButton.disabled = true;
  setStatus("Deleting page…");

  try {
    const response = await adminApi.fetch(
      `api/admin/pages/${encodeURIComponent(currentPage.id)}`,
      {
        method: "DELETE",
      },
    );
    const data = await responseJson(response, "Could not delete page");

    if (!response.ok && !data.page_deleted) {
      throw new Error(data.error || "Could not delete page");
    }

    await loadPages();
    showDashboard();
    renderPageList();
    if (data.policy_cleanup_pending) {
      setStatus("Page deleted and local access revoked. Policy cleanup is pending; remote revocation may still need attention.", "warning");
    } else if (data.remote_failures?.length) {
      setStatus(
        `Page deleted and local access revoked, but ${data.remote_failures.length} LayerV qURL ` +
        `${data.remote_failures.length === 1 ? "revocation" : "revocations"} failed.`,
        "error",
      );
    } else {
      setStatus(
        `Page deleted and ${userCount} ${userCount === 1 ? "guest link" : "guest links"} revoked.`,
        "success",
      );
    }
  } catch (error) {
    setStatus(`Error: ${error.message}`, "error");
  } finally {
    deleteButton.disabled = false;
  }
}

async function loadPages() {
  const response = await adminApi.fetch("api/admin/pages", {
    cache: "no-store",
  });
  const data = await responseJson(response, "Could not load pages");

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error(
        "Valid admin token required. Open /admin?token=YOUR_ADMIN_TOKEN.",
      );
    }
    throw new Error(data.error || "Could not load pages");
  }

  pages = data.pages;
  updateGatewayCounts();
  layerVApiConfigured = Boolean(data.layerv_api_configured);
  qurlMaxLifetimeDays = Number(data.qurl_max_lifetime_days) || 30;
  configureLifetimeOptions();
  renderPageList();
}

async function loadDiscovery(force = false) {
  const response = await adminApi.fetch(
    force ? "api/admin/discovery?refresh=1" : "api/admin/discovery",
    {
    cache: "no-store",
    },
  );
  const data = await responseJson(response, "Discovery failed");

  if (!response.ok) {
    throw new Error(data.error || "Discovery failed");
  }

  discovery = data;
  selectedAreaMetadata = null;
  renderPicker();
}

async function loadSelectedPageAreas(page) {
  if (discovery.area_metadata_available !== false || !page.group_by_area) return;

  try {
    const response = await adminApi.fetch(
      `api/admin/pages/${encodeURIComponent(page.id)}/preview`,
      {method: "POST", headers: {"Content-Type": "application/json"}, body: "{}"},
    );
    const data = await responseJson(response, "Could not load page Areas");
    if (!response.ok) throw new Error(data.error || "Could not load page Areas");
    const token = new URL(data.preview_url, window.location.href)
      .searchParams.get("preview_token");
    if (!token) throw new Error("Page preview token is unavailable");

    const previewResponse = await adminApi.fetch(
      `api/admin/preview/${encodeURIComponent(page.id)}?preview_token=${encodeURIComponent(token)}`,
      {cache: "no-store"},
    );
    const preview = await responseJson(previewResponse, "Could not load page Areas");
    if (!previewResponse.ok || preview.group_by_area !== true
        || !Array.isArray(preview.resources)) {
      throw new Error("Page Area assignments are unavailable");
    }

    const entitiesByResource = new Map(
      page.resources.map((resource) => [resource.id, resource.entity_id]),
    );
    const areas = new Map();
    for (const resource of preview.resources) {
      const entityId = entitiesByResource.get(resource.id);
      if (!entityId || typeof resource.area_id !== "string"
          || typeof resource.area_name !== "string") {
        throw new Error("Page Area assignments are incomplete");
      }
      areas.set(entityId, {area_id: resource.area_id, area_name: resource.area_name});
    }
    if (areas.size !== page.resources.length) {
      throw new Error("Page Area assignments are incomplete");
    }
    selectedAreaMetadata = areas;
  } catch (error) {
    selectedAreaMetadata = null;
  }
}

async function loadApplication() {
  setStatus("Loading pages and Home Assistant entities…");
  newPageButton.disabled = true;

  try {
    await Promise.all([loadPages(), loadDiscovery()]);
    await loadGatewayStatus();
    await loadGuestAccessStatus();
    applicationReady = true;
    newPageButton.disabled = false;
    renderPageList();
    showDashboard();
    setStatus(
      `${pages.length} ${pages.length === 1 ? "page" : "pages"} configured. ` +
      `${discovery.entity_count} controllable Home Assistant entities available.`,
      "success",
    );
  } catch (error) {
    setStatus(`Error: ${error.message}`, "error");
  }
}

titleInput.addEventListener("input", () => {
  if (!editingExisting && !idWasManuallyEdited) {
    pageIdInput.value = slugify(titleInput.value);
  }
});

pageIdInput.addEventListener("input", () => {
  idWasManuallyEdited = true;
  pageIdInput.value = slugify(pageIdInput.value);
});

newPageButton.addEventListener("click", createNewPage);
backButton.addEventListener("click", () => leaveEditor(showDashboard));
usersBackButton.addEventListener("click", showDashboard);
usersEditButton.addEventListener("click", () => {
  if (currentPage) editPage(currentPage.id);
});
usersPreviewButton.addEventListener("click", () => {
  if (!currentPage) return;
  openAdminPreview(currentPage.id).catch((error) => {
    setStatus(`Error: ${error.message}`, "error");
  });
});
editorUsersButton.addEventListener("click", () => {
  if (currentPage) return leaveEditor(() => manageUsers(currentPage.id));
});
editorUsersBottomButton.addEventListener("click", () => {
  if (currentPage) return leaveEditor(() => manageUsers(currentPage.id));
});
addUserButton.addEventListener("click", openGuestChoice);
closeUserDialogButton.addEventListener("click", () => requestGuestClose(userDialog));
closeActivityDialogButton.addEventListener(
  "click",
  () => activityDialog.close(),
);
deleteActivityButton.addEventListener("click", () => {
  deleteSelectedActivity().catch((error) => {
    setStatus(`Error: ${error.message}`, "error");
  });
});
activityDialog.addEventListener("click", (event) => {
  if (event.target === activityDialog) {
    activityDialog.close();
  }
});
saveButton.addEventListener("click", savePage);
saveBottomButton.addEventListener("click", savePage);
deleteButton.addEventListener("click", deletePage);
generateQurlButton.addEventListener("click", generateQurl);
revokeQurlsButton.addEventListener("click", revokeAllQurls);
openPickerButton.addEventListener("click", openPicker);
closePickerButton.addEventListener("click", requestPickerClose);
pickerDoneButton.addEventListener("click", () => {
  if (pickerClosing) return;
  pickerDialog.close();
  if (editorHasChanges()) setStatus("Selections applied. Choose Save page to save your changes.");
});
pickerDialog.addEventListener("cancel", event => {
  event.preventDefault();
  requestPickerClose();
});
window.addEventListener("beforeunload", event => {
  if (!editorHasChanges()) return;
  event.preventDefault();
  event.returnValue = "";
});
pickerSearchInput.addEventListener("input", renderPicker);
pickerTargetTab.addEventListener("click", () => {
  pickerBrowseMode = "target";
  activePickerCategory = null;
  pickerTargetTab.classList.add("active");
  pickerTargetTab.setAttribute("aria-selected", "true");
  pickerTypeTab.classList.remove("active");
  pickerTypeTab.setAttribute("aria-selected", "false");
  renderPicker();
});
pickerTypeTab.addEventListener("click", () => {
  pickerBrowseMode = "type";
  activePickerCategory = null;
  pickerTypeTab.classList.add("active");
  pickerTypeTab.setAttribute("aria-selected", "true");
  pickerTargetTab.classList.remove("active");
  pickerTargetTab.setAttribute("aria-selected", "false");
  renderPicker();
});
pickerDialog.addEventListener("click", (event) => {
  if (event.target === pickerDialog) {
    requestPickerClose();
  }
});
userDialog.addEventListener("click", (event) => {
  if (event.target === userDialog) {
    requestGuestClose(userDialog);
  }
});
openResetDialogButton.addEventListener("click", () => {
  resetConfirmationInput.value = "";
  resetStatus.className = "status";
  resetStatus.textContent = "";
  confirmResetButton.disabled = true;
  resetDialog.showModal();
  resetConfirmationInput.focus();
});
closeResetDialogButton.addEventListener("click", () => resetDialog.close());
cancelResetButton.addEventListener("click", () => resetDialog.close());
resetConfirmationInput.addEventListener("input", () => {
  confirmResetButton.disabled = resetConfirmationInput.value !== "RESET";
});
confirmResetButton.addEventListener("click", resetLayerVConnection);
resetDialog.addEventListener("click", (event) => {
  if (event.target === resetDialog) {
    resetDialog.close();
  }
});

refreshButton.addEventListener("click", async () => {
  refreshButton.disabled = true;
  setStatus("Refreshing from Home Assistant…");

  try {
    await loadDiscovery(true);
    if (editingExisting && currentPage) await loadSelectedPageAreas(currentPage);
    renderAreaOrder();
    renderCatalog();
    setStatus(
      `Loaded ${discovery.entity_count} controllable entities.`,
      "success",
    );
  } catch (error) {
    setStatus(`Error: ${error.message}`, "error");
  } finally {
    refreshButton.disabled = false;
  }
});

loadApplication();

previewLink.addEventListener("click", (event) => {
  event.preventDefault();
  if (!currentPage?.id || !editingExisting) return;
  if (editorHasChanges()) {
    setStatus("Save page, then preview your changes.", "warning");
    return;
  }
  openAdminPreview(currentPage.id).catch((error) => {
    setStatus(`Error: ${error.message}`, "error");
  });
});

// Scheduled invitations have durable server-owned timing and delivery state.
let scheduleData = {schedules: [], guests: [], timezone: "UTC"};
const expandedScheduledGuests = new Set();
let editingSchedule = null;
const scheduleDialog = document.getElementById("schedule-dialog");
const guestChoiceDialog = document.getElementById("guest-choice-dialog");
const scheduleFormStatus = document.getElementById("schedule-form-status");
const scheduleValueFields = {
  channel: "schedule-channel", label: "schedule-name", email: "schedule-email", language: "schedule-language", kind: "schedule-kind",
  delivery: "schedule-delivery", timezone: "schedule-timezone", date: "schedule-date", first_date: "schedule-first",
  last_date: "schedule-last", start_time: "schedule-start", end_time: "schedule-end",
  end_date: "schedule-end-date", end_day_offset: "schedule-end-days",
};
const scheduleChecks = {
  verification_required: "schedule-verification",
  one_time_use: "schedule-single-use",
};

async function openGuestChoice() {
  document.getElementById("add-schedule").disabled = true;
  document.getElementById("guest-schedule-help").textContent = "Checking scheduled access availability…";
  guestChoiceDialog.showModal();
  try { await loadSchedules(); }
  catch { document.getElementById("guest-schedule-help").textContent = "Could not check scheduling availability. Close and reopen Add guest to retry."; }
}

function scheduleFields() {
  const definition = {};
  if (document.getElementById("schedule-now").checked) definition.start_now = true;
  for (const [key, id] of Object.entries(scheduleValueFields)) definition[key] = document.getElementById(id).value;
  for (const [key, id] of Object.entries(scheduleChecks)) definition[key] = document.getElementById(id).checked;
  definition.weekdays = [...document.querySelectorAll('input[name="schedule-weekday"]:checked')].map(x => Number(x.value));
  definition.notifications = {
    targets: [...document.querySelectorAll('input[name="schedule-target"]:checked')].map(x => x.value),
    events: [...document.querySelectorAll('input[name="schedule-event"]:checked')].map(x => x.value),
  };
  // Switching schedule kinds must not submit or validate hidden, inapplicable dates.
  if (definition.kind === "once") {
    definition.first_date = ""; definition.last_date = ""; definition.weekdays = [];
    definition.end_day_offset = definition.date && definition.end_date
      ? Math.round((Date.parse(definition.end_date) - Date.parse(definition.date)) / 86400000) : 0;
  } else {
    definition.date = ""; definition.end_date = "";
    definition.end_day_offset = Number(definition.end_day_offset);
  }
  return definition;
}

function updateScheduleChannel() {
  const select = document.getElementById("schedule-channel");
  select.querySelector('option[value="tablet"]').disabled = !currentPage?.wall_tablet || activeGuestMode !== "local";
  const tablet = select.value === "tablet";
  document.getElementById("schedule-delivery-help").textContent = tablet
    ? "One guest entry can represent a person, family, or group. One shared QR appears on the paired tablet during this stay. Phones receive separate browser sessions without approval. Access ends at the scheduled end; scanning does not extend it."
    : "A fresh invitation is emailed at your chosen delivery time. Access opens only at the scheduled start. Permissions and proximity follow this Access Page. Delivery may arrive late; access always ends at the original time.";
  for (const id of ["schedule-email", "schedule-language", "schedule-delivery", "schedule-verification", "schedule-single-use"]) {
    const input = document.getElementById(id); input.disabled = tablet;
    input.closest("label").classList.toggle("hidden", tablet);
  }
  document.getElementById("schedule-email").required = !tablet;
  if (tablet) {
    document.getElementById("schedule-delivery").value = "at_start";
    document.getElementById("schedule-verification").checked = false;
    document.getElementById("schedule-single-use").checked = false;
  }
}
document.getElementById("schedule-channel").addEventListener("change", updateScheduleChannel);
function updateScheduleKind() {
  const weekly = document.getElementById("schedule-kind").value === "weekly";
  const calendar = document.getElementById("schedule-channel").value === "tablet" && !weekly;
  const delivery = document.getElementById("schedule-delivery");
  document.getElementById("schedule-immediate").disabled = weekly;
  if (weekly && delivery.value === "immediate") delivery.value = "day_before";
  document.getElementById("schedule-date-field").classList.toggle("hidden", weekly || calendar);
  document.getElementById("schedule-date").required = !weekly;
  document.getElementById("schedule-end-date-field").classList.toggle("hidden", weekly || calendar);
  document.getElementById("schedule-end-days-field").classList.toggle("hidden", !weekly);
  document.getElementById("schedule-now-field").classList.toggle("hidden", !calendar || Boolean(editingSchedule));
  if (!calendar) document.getElementById("schedule-now").checked = false;
  const maxDays = scheduleData.max_lifetime_days || 30;
  document.getElementById("schedule-end-days").max = maxDays;
  document.getElementById("schedule-limit-help").textContent = `Guest stays can last 2 minutes to ${maxDays} days. The qURL lifetime runs from invitation creation to expiry, including any advance delivery. Daylight-saving changes are checked by the server.`;
  for (const id of ["schedule-weekdays", "schedule-first-field", "schedule-last-field"]) {
    document.getElementById(id).classList.toggle("hidden", !weekly);
  }
}

function scheduleTime(value, zone) {
  if (value == null) return "Daylight-saving boundary";
  return new Intl.DateTimeFormat(undefined, {timeZone: zone, dateStyle: "medium", timeStyle: "short"}).format(new Date(value * 1000));
}

function scheduleWindowText(window, zone) {
  if (window.start == null) return window.reason || "Daylight-saving boundary";
  const date = new Intl.DateTimeFormat(undefined, {timeZone: zone, dateStyle: "medium"});
  const time = new Intl.DateTimeFormat(undefined, {timeZone: zone, timeStyle: "short"});
  const start = new Date(window.start * 1000), end = new Date(window.end * 1000);
  const endDate = date.format(start) === date.format(end) ? "" : `${date.format(end)} · `;
  return `${date.format(start)} · ${time.format(start)}–${endDate}${time.format(end)} · ${zone}`;
}

function localScheduleTimezone() {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || scheduleData.timezone || "UTC";
  } catch {
    return scheduleData.timezone || "UTC";
  }
}

function populateScheduleTimezones(selected) {
  const local = localScheduleTimezone();
  const select = document.getElementById("schedule-timezone");
  const zones = [...new Set([local, selected, scheduleData.timezone, "UTC", ...(scheduleData.timezones || [])].filter(Boolean))];
  select.replaceChildren();
  for (const zone of zones) {
    const option = document.createElement("option");
    option.value = zone;
    option.textContent = `${zone.replaceAll("_", " ")}${zone === local ? " (local)" : ""}`;
    select.append(option);
  }
  document.getElementById("schedule-timezone-help").textContent = `Local timezone: ${local}. Choose another zone if needed; saved schedules keep their timezone.`;
}

async function scheduleRequest(payload, id = editingSchedule) {
  const suffix = id ? `/${encodeURIComponent(id)}` : "";
  const response = await adminApi.fetch(`api/admin/pages/${encodeURIComponent(currentPage.id)}/schedules${suffix}`, {
    method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload),
  });
  const data = await responseJson(response, "Could not update schedule");
  if (!response.ok) throw new Error(data.error || "Could not update schedule");
  return data;
}

function selectScheduleGuest() {
  const id = document.getElementById("schedule-guest").value;
  const guest = (scheduleData.guests || []).find(row => row.id === id);
  const fixed = Boolean(guest && !editingSchedule);
  for (const field of ["schedule-name", "schedule-email"]) document.getElementById(field).readOnly = fixed;
  if (guest) {
    document.getElementById("schedule-name").value = guest.label;
    document.getElementById("schedule-email").value = guest.email;
  }
  document.getElementById("schedule-guest-help").textContent = editingSchedule
    ? "Name or email changes apply to this guest’s future schedules. Invitations that have not started will be canceled and replaced; active invitations keep their original recipient."
    : "Choose an existing guest to add another schedule to their timeline. Names and email addresses are never matched automatically.";
}

function openSchedule(row = null, duplicate = false, channel = "email") {
  editingSchedule = duplicate ? null : row?.id || null;
  rangeSelectingEnd = false;rangeReady=false;++rangeRequest;
  document.getElementById("schedule-now").checked = false;
  document.getElementById("schedule-selection").textContent = "";
  for (const id of ["schedule-start", "schedule-end"]) { const input = document.getElementById(id); input.disabled=false;input.removeAttribute("min");input.removeAttribute("max"); }
  const d = row?.definition || {
    channel, label: "", email: "", delivery: "day_before", kind: "once", timezone: localScheduleTimezone(),
    date: "", start_time: "09:00", end_time: "12:00", first_date: "", last_date: "",
    language: "en", weekdays: [], next_day: false, verification_required: false, one_time_use: false,
    notifications: {targets: [], events: []},
  };
  populateScheduleTimezones(d.timezone);
  const guests = document.getElementById("schedule-guest");
  guests.replaceChildren();
  const fresh = document.createElement("option"); fresh.value = ""; fresh.textContent = "New guest"; guests.append(fresh);
  for (const guest of scheduleData.guests || []) {
    if (!(scheduleData.schedules || []).some(item => item.guest_id === guest.id && item.definition.channel !== "tablet")) continue;
    const option = document.createElement("option"); option.value = guest.id; option.textContent = `${guest.label} · ${guest.email}`; guests.append(option);
  }
  if (d.channel === "tablet" && row?.guest_id) {
    const option = document.createElement("option"); option.value = row.guest_id; option.textContent = d.label; guests.append(option);
  }
  guests.value = row?.guest_id || "";
  guests.disabled = Boolean(editingSchedule);
  for (const [key, id] of Object.entries(scheduleValueFields)) document.getElementById(id).value = d[key] || (key === "channel" ? "email" : key === "delivery" ? "at_start" : key === "language" ? "en" : "");
  const offset = d.end_day_offset ?? (d.next_day ? 1 : 0);
  document.getElementById("schedule-end-days").value = String(offset);
  document.getElementById("schedule-end-date").value = d.end_date || (d.date ? new Date(Date.parse(d.date) + offset * 86400000).toISOString().slice(0, 10) : "");
  selectScheduleGuest();
  for (const [key, id] of Object.entries(scheduleChecks)) document.getElementById(id).checked = Boolean(d[key]);
  for (const input of document.querySelectorAll('input[name="schedule-weekday"]')) input.checked = d.weekdays.includes(Number(input.value));
  for (const input of document.querySelectorAll('input[name="schedule-event"]')) input.checked = d.notifications.events.includes(input.value);
  const targets = document.getElementById("schedule-alert-targets");
  targets.replaceChildren();
  for (const option of registeredNotificationOptions) {
    const label = document.createElement("label");
    const input = document.createElement("input");
    input.type = "checkbox"; input.name = "schedule-target"; input.value = option.value;
    input.checked = d.notifications.targets.includes(option.value);
    label.append(input, document.createTextNode(option.label)); targets.append(label);
  }
  const tablet = d.channel === "tablet";
  document.getElementById("schedule-title").textContent = tablet ? editingSchedule ? "Edit guest" : "Add guest" : editingSchedule ? "Edit future invitations" : "Schedule guest";
  document.getElementById("schedule-name-label").textContent = tablet ? "Guest or group name" : "Guest name";
  document.getElementById("schedule-guest").closest("label").classList.toggle("hidden", tablet);
  if (tablet) document.getElementById("schedule-name").readOnly = false;
  document.getElementById("save-schedule").textContent = tablet ? "Save guest" : "Save schedule";
  clearGuestErrors(scheduleDialog);
  setScheduleStatus(duplicate ? "Choose another date or time for this guest." : "");
  document.getElementById("schedule-preview").replaceChildren();
  updateScheduleKind();
  updateScheduleChannel();
  rememberGuestDraft(scheduleDialog);
  scheduleDialog.showModal();
  document.getElementById("schedule-occupied-calendar").classList.toggle("hidden", !tablet);
  document.getElementById("schedule-conflict").textContent = "";
  if (tablet) { showOccupiedCalendar("schedule-occupied-calendar", d.date?.slice(0,7) || null).catch(showCalendarError);constrainGuestTimes(); }
}

async function previewSchedule() {
  clearGuestErrors(scheduleDialog);
  if (isRangeCalendar() && (rangeSelectingEnd || !scheduleInput('end-date').value || !rangeReady)) {
    throw guestInputError("Select an available start and end date in the calendar.", ["schedule-occupied-calendar"]);
  }
  validateScheduleInputs();
  const definition = scheduleFields();
  const data = await scheduleRequest({action: "preview", definition});
  const preview = document.getElementById("schedule-preview");
  preview.replaceChildren();
  const overdue = data.upcoming.some(window => window.delivery_overdue);
  if (overdue && definition.channel !== "tablet") {
    const notice = document.createElement("p"); notice.className = "schedule-delivery-notice";
    notice.setAttribute("role", "status");
    notice.textContent = "The chosen email time has already passed. This invitation will be queued for immediate delivery after saving. Access still begins and ends at the times below.";
    preview.append(notice);
  }
  for (const window of data.upcoming) {
    const item = document.createElement("p"); item.textContent = `${definition.channel === "tablet" ? "QR available" : "Email"}: ${scheduleTime(window.send_at, definition.timezone)} · ${definition.timezone}. Access: ${scheduleWindowText(window, definition.timezone)}`; preview.append(item);
  }
  if (!data.upcoming.length) throw guestInputError("The start time has passed or this occurrence has already been processed. Choose a future start, or Start now for a new Wall Tablet guest.", [document.getElementById("schedule-kind").value === "once" ? "schedule-start" : "schedule-last-field"]);
  setScheduleStatus(data.warning || "Review these times, then choose Save schedule. This preview has not saved your changes.");
  return data;
}

function scheduleRuleText(row) {
  const d = row.definition;
  const days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  const recurrence = d.kind === "weekly"
    ? (d.weekdays.length === 7 ? "Every day" : d.weekdays.map(day => days[day]).join(", "))
    : d.date;
  const offset = d.end_day_offset ?? (d.next_day ? 1 : 0);
  const endDay = d.kind === "once" && offset ? `${d.end_date || new Date(Date.parse(d.date) + offset * 86400000).toISOString().slice(0, 10)} ` : "";
  const suffix = d.kind === "weekly" && offset ? ` (${offset} ${offset === 1 ? "day" : "days"} later)` : "";
  return `${recurrence} · ${d.start_time}–${endDay}${d.end_time}${suffix} · ${d.timezone}`;
}

function scheduleControl(label, callback) {
  const control = document.createElement("button");
  control.type = "button"; control.className = "secondary"; control.textContent = label;
  control.addEventListener("click", () => Promise.resolve().then(callback).catch(error => {
    if (tabletGuestsDialog.open) document.getElementById("tablet-guests-status").textContent = error.message;
    else if (tabletDialog.open) tabletStatus.textContent = error.message;
    else setStatus(error.message, "error");
  }));
  return control;
}

function deliveryDescription(row) {
  if (["cancelled", "cancelling"].includes(row.state)) return row.state === "cancelling" ? "Canceling invitation; cleanup pending" : "Invitation canceled";
  if (row.state === "replacing") return "Replacing invitation; old link revoked";
  if (row.accepted_at) {
    const now = Date.now() / 1000;
    const access = now >= row.end ? "Access ended" : now < row.start ? `Access starts ${scheduleTime(row.start, row.timezone)}` : "Access window open";
    return `${row.channel === "tablet" ? "Tablet QR ready" : "Accepted by email server"} · ${access}`;
  }
  return {pending: row.due > Date.now() / 1000 ? "Scheduled to send" : "Preparing invitation", creating: "Preparing invitation", created: "Invitation created",
    committing: "Preparing invitation", ready: row.channel === "tablet" ? "Preparing tablet QR" : "Email pending", sending: "Sending email", skipped: "Invitation skipped",
    failed: "Delivery failed; needs attention", ended: "Access ended"}[row.state] || row.state;
}

function scheduleImpactText(impact = {}, ending = false) {
  if (ending && currentPage?.wall_tablet) return `${impact.future || 0} outstanding future invitation(s) will be canceled. ${impact.active || 0} currently active invitation(s) will be revoked, including tablet controls and phone access. History is retained.`;
  return `${impact.future || 0} outstanding future invitation(s) will be canceled. ${impact.active || 0} currently active invitation(s) continue to their original end. History is retained.`;
}

async function loadScheduledTimeline(state, more = false) {
  const request = ++state.request;
  const pageId = currentPage?.id;
  state.more.disabled = true;
  state.status.textContent = "Loading history…";
  if (!more) { state.cursor = null; state.entries.replaceChildren(); }
  try {
    const data = await scheduleRequest({action: "timeline", guest_id: state.guest.id,
      kind: state.filter.value, occurrence_id: state.occurrence, cursor: state.cursor}, null);
    if (request !== state.request || currentPage?.id !== pageId) return;
    for (const event of data.events) {
      const item = document.createElement("article"); item.className = "activity-entry";
      const title = document.createElement("strong");
      title.textContent = event.type === "delivery" ? `Invitation · ${deliveryDescription(event)}`
        : event.type === "action" ? `${event.title} · ${humanize(event.action_id)} · ${event.outcome}`
          : humanize(event.title);
      const when = document.createElement("span"); when.textContent = `${scheduleTime(event.at, event.timezone)} · ${event.timezone}`;
      const window = document.createElement("small"); window.textContent = `Access window: ${scheduleWindowText(event, event.timezone)}`;
      const detail = document.createElement("p");
      detail.textContent = event.type === "delivery"
        ? `${event.reason || ""} · Creation attempts: ${event.attempts || 0}${event.channel === "tablet" ? "" : `; email attempts: ${event.email_attempts || 0}`}` +
          (event.due > Date.now() / 1000 ? ` · Retry: ${scheduleTime(event.due, event.timezone)}` : "")
        : [event.type === "action" ? activityParameters(event.details) : humanize(event.details?.reason || ""), event.error || ""].filter(Boolean).join(" · ");
      item.append(title, when, window, detail);
      if (event.type === "delivery" && event.channel !== "tablet" && event.can_replace) {
        const replace = scheduleControl("Send replacement email", async () => {
          if (!await confirmAction(`Replace this scheduled invitation? The old link and any sessions using it will stop working. A new link will be emailed to the original recipient for this access window, who may differ from the guest's current contact. Access still ends ${scheduleTime(event.end, event.timezone)}.`, {
            title: "Replace scheduled invitation?", acceptLabel: "Replace and email", safeDefault: true,
          })) return;
          replace.disabled = true;
          try {
            await scheduleRequest({action: "replace_invitation", occurrence_id: event.occurrence_id}, null);
            await loadSchedules();
            setStatus("Old access revoked. A replacement invitation is queued for email with the original end time.", "success");
          } finally { replace.disabled = false; }
        });
        item.append(replace);
      }
      if (!state.occurrence) item.append(scheduleControl("Show this access window", () => {
        state.occurrence = event.occurrence_id; state.clear.classList.remove("hidden");
        state.windowLabel.textContent = `Showing ${scheduleWindowText(event, event.timezone)}`;
        return loadScheduledTimeline(state);
      }));
      state.entries.append(item);
    }
    state.cursor = data.next_cursor;
    state.more.textContent = "Load older entries";
    state.more.classList.toggle("hidden", !state.cursor);
    state.status.textContent = state.entries.children.length ? "Newest first · Email acceptance does not confirm inbox delivery or a guest visit." : "No retained entries for this filter.";
  } catch (error) {
    if (request !== state.request || currentPage?.id !== pageId) return;
    state.status.textContent = error.message;
    state.more.textContent = "Retry loading history"; state.more.classList.remove("hidden");
  } finally { if (request === state.request) state.more.disabled = false; }
}

function renderScheduledGuests(data) {
  const list = document.getElementById("schedule-list"); list.replaceChildren();
  const endedList = document.getElementById("ended-scheduled-list"); endedList.replaceChildren();
  for (const guest of data.guests || []) {
    const allRows = data.schedules.filter(row => row.guest_id === guest.id);
    const rows = allRows.filter(row => row.definition.channel !== "tablet");
    if (allRows.length && !rows.length) continue;
    const active = (data.active_invitations || []).filter(grant => data.scheduled_grants?.[grant.id] === guest.id && Date.parse(grant.expires_at) > Date.now());
    const ended = !active.length && rows.every(row => row.status === "revoked");
    const card = document.createElement("article"); card.className = "scheduled-guest";
    const key = `${currentPage.id}/${guest.id}`;
    const header = document.createElement("div"); header.className = "grant-card scheduled-guest-header";
    const copy = document.createElement("div"); copy.className = "grant-copy";
    const title = document.createElement("strong"); title.textContent = guest.label;
    const statuses = [...new Set(rows.map(row => row.status))];
    const contact = document.createElement("span");
    contact.textContent = `Scheduled · ${statuses.length ? statuses.map(humanize).join(" / ") : "Schedules removed"} · ${guest.email}`;
    const windows = rows.flatMap(row => (row.upcoming || []).filter(window => window.start != null).map(window => ({...window, timezone: row.definition.timezone}))).sort((a,b) => a.start-b.start);
    const next = document.createElement("span"); next.textContent = ended ? "Access ended · History retained" : windows.length ? `Next: ${scheduleWindowText(windows[0], windows[0].timezone)}` : "No upcoming access windows";
    copy.append(title, contact, next);
    if (!ended && (guest.needs_attention || statuses.includes("blocked"))) {
      const alert = document.createElement("span"); alert.className = "schedule-warning";
      alert.textContent = "Needs attention · View details"; copy.append(alert);
    }
    const body = document.createElement("div"); body.className = "scheduled-guest-body hidden";
    body.id = `scheduled-guest-details-${guest.id}`;
    const controls = document.createElement("div"); controls.className = "grant-actions";
    let loaded = false;
    const expand = scheduleControl("View details", () => {
      const open = expand.getAttribute("aria-expanded") !== "true";
      setExpanded(open);
      if (open && !loaded) { loaded = true; return loadScheduledTimeline(state); }
    });
    expand.setAttribute("aria-controls", body.id);
    expand.setAttribute("aria-label", `View details for ${guest.label}`);
    function setExpanded(open) {
      body.classList.toggle("hidden", !open);
      expand.setAttribute("aria-expanded", String(open));
      expand.textContent = open ? "Hide details" : "View details";
      expand.setAttribute("aria-label", `${open ? "Hide" : "View"} details for ${guest.label}`);
      if (open) expandedScheduledGuests.add(key); else expandedScheduledGuests.delete(key);
    }
    const revoke = scheduleControl("Revoke guest", async () => {
      if (!await confirmAction(`Revoke ${guest.label}? This revokes ${guest.impact?.active || 0} active and ${guest.impact?.future || 0} outstanding future invitation(s), stops all future schedules, and moves this guest to Recently ended guests. History is retained. You can explicitly resume schedules later.`)) return;
      revoke.disabled = true;
      try {
        await scheduleRequest({action: "revoke_guest", guest_id: guest.id}, null);
        await loadSchedules();
        setStatus("Guest revoked and moved to Recently ended guests. Current access and future invitations have stopped.", "success");
      } finally { revoke.disabled = false; }
    });
    revoke.className = "danger"; revoke.setAttribute("aria-label", `Revoke guest ${guest.label}`);
    controls.append(expand);
    if (!ended) controls.append(revoke);
    header.append(copy, controls); card.append(header);
    if (guest.latest_delivery) {
      const last = document.createElement("p"); last.textContent = `Last invitation: ${deliveryDescription(guest.latest_delivery)}`; body.append(last);
    }
    if (active.length) {
      title.textContent += ` · ${active.length} outstanding invitation${active.length === 1 ? "" : "s"}`;
      const heading = document.createElement("h4"); heading.textContent = "Outstanding invitations"; body.append(heading);
      for (const grant of active) {
        const line = document.createElement("p"); line.textContent = grant.not_before && Date.parse(grant.not_before) > Date.now() ? `Access starts ${formatExpiry(grant.not_before)} · ends ${formatExpiry(grant.expires_at)}` : `Access window open · ends ${formatExpiry(grant.expires_at)}`;
        body.append(line, scheduleControl("Revoke this invitation", async () => { await revokeGrant(grant); await loadSchedules(); }));
      }
    }
    for (const row of rows) {
      const section = document.createElement("section"); section.className = "guest-schedule";
      const heading = document.createElement("h4"); heading.textContent = `${scheduleRuleText(row)} · ${humanize(row.status)}`;
      section.append(heading);
      if (row.upcoming?.length) {
        const upcoming = document.createElement("details"), caption = document.createElement("summary");
        caption.textContent = "Upcoming access windows"; upcoming.append(caption);
        for (const window of row.upcoming) {
          const line = document.createElement("p"); line.textContent = scheduleWindowText(window, row.definition.timezone); upcoming.append(line);
        }
        section.append(upcoming);
      }
      const actions = document.createElement("div"); actions.className = "editor-actions";
      actions.append(scheduleControl("Edit", () => openSchedule(row)), scheduleControl(row.status === "enabled" ? "Pause" : "Resume", async () => {
        if (row.status === "enabled" && !await confirmAction(`Pause this schedule? ${scheduleImpactText(row.impact, true)}`)) return;
        await scheduleRequest({action: row.status === "enabled" ? "pause" : "resume"}, row.id); await loadSchedules();
      }));
      const menu = document.createElement("details"); menu.className = "schedule-more";
      const caption = document.createElement("summary"); caption.textContent = "More"; menu.append(caption);
      const options = document.createElement("div"); options.className = "editor-actions";
      if (data.smtp_configured || row.definition.channel === "tablet") options.append(scheduleControl("Duplicate schedule", () => openSchedule(row, true)));
      options.append(scheduleControl("Pause and end current access", async () => {
        if (!await confirmAction(`Pause this schedule for ${guest.label} and revoke its ${row.impact?.active || 0} active and ${row.impact?.future || 0} outstanding future invitation(s)? Other schedules for this guest are unaffected.`)) return;
        await scheduleRequest({action: "pause", revoke_active: true}, row.id); await loadSchedules();
      }));
      const remove = scheduleControl("Delete schedule", async () => {
        if (!await confirmAction(`Delete this schedule for ${guest.label} (${scheduleRuleText(row)})? This stops future delivery for this schedule. Other schedules for this guest are unaffected. ${scheduleImpactText(row.impact, true)}`, {
          title: "Delete schedule?", acceptLabel: "Delete schedule", safeDefault: true,
        })) return;
        await scheduleRequest({action: "delete"}, row.id); await loadSchedules();
      });
      remove.className = "danger";
      actions.append(remove);
      menu.append(options); actions.append(menu); section.append(actions); body.append(section);
    }
    if (!rows.length) {
      const note = document.createElement("p"); note.textContent = "Schedules removed. Retained history and guest details are removed automatically after the retention period and cleanup finish."; body.append(note);
    }
    const heading = document.createElement("h4"); heading.textContent = "Activity and invitation history";
    const filter = document.createElement("select"); filter.setAttribute("aria-label", `History filter for ${guest.label}`);
    for (const [value, label] of [["all", "All activity and invitations"], ["activity", "Guest activity"], ["delivery", "Invitations and delivery"]]) {
      const option = document.createElement("option"); option.value = value; option.textContent = label; filter.append(option);
    }
    filter.value = "all";
    const entries = document.createElement("div"); entries.className = "activity-list";
    const status = document.createElement("p"); status.setAttribute("role", "status");
    const windowLabel = document.createElement("p");
    const state = {guest, filter, entries, status, windowLabel, occurrence: null, cursor: null, request: 0};
    const clear = scheduleControl("Show all access windows", () => {
      state.occurrence = null; windowLabel.textContent = ""; clear.classList.add("hidden"); return loadScheduledTimeline(state);
    }); clear.classList.add("hidden"); state.clear = clear;
    const more = scheduleControl("Load older entries", () => loadScheduledTimeline(state, Boolean(state.cursor))); state.more = more; more.classList.add("hidden");
    filter.addEventListener("change", () => loadScheduledTimeline(state));
    body.append(heading, filter, windowLabel, clear, entries, status, more); card.append(body); (ended ? endedList : list).append(card);
    setExpanded(expandedScheduledGuests.has(key));
    if (expandedScheduledGuests.has(key)) { loaded = true; loadScheduledTimeline(state); }
  }
  if (!list.children.length) list.textContent = "No scheduled guests. Use Add guest → Scheduled access.";
  renderRevokedGuests();
}

async function loadSchedules() {
  if (!currentPage) return;
  const pageId = currentPage.id;
  const response = await adminApi.fetch(`api/admin/pages/${encodeURIComponent(pageId)}/schedules`, {cache: "no-store"});
  const data = await responseJson(response, "Could not load schedules");
  if (!response.ok) throw new Error(data.error || "Could not load schedules");
  if (currentPage?.id !== pageId) return;
  scheduleData = {...data, page_id: pageId};
  document.getElementById("add-schedule").disabled = !data.smtp_configured || !data.supported;
  document.getElementById("guest-schedule-help").textContent = !data.supported
    ? activeGuestMode === "local" ? "Complete local-only HTTPS setup to enable scheduled invitations." : "Scheduled access requires the Home Assistant App Connector."
    : !data.smtp_configured ? "Configure SMTP in Email settings to enable scheduled access."
      : activeGuestMode === "local" ? "Invitations are emailed at the chosen time and work only on your allowed local network."
        : "Scheduled invitations are emailed at the chosen delivery time.";
  document.getElementById("schedule-availability").textContent = !data.supported
    ? activeGuestMode === "local" ? "Complete local-only HTTPS setup to schedule guests. Existing schedules remain visible." : "Scheduling requires the Home Assistant App Connector."
    : !data.smtp_configured ? "Configure SMTP to enable scheduled invitations. Existing schedules remain visible."
      : "Expand a guest for schedules, delivery, and activity.";
  const emailSchedules = data.schedules.filter(row => row.definition.channel !== "tablet" && row.status === "enabled");
  document.getElementById("pause-schedules").disabled = !emailSchedules.length;
  document.getElementById("pause-schedules").textContent = "Pause scheduled guests";
  renderScheduledGuests(data);
  renderTabletVisits(data);
  const legacy = currentPage.wall_tablet && ((data.schedules || []).some(row => row.definition.channel !== "tablet" && row.status === "enabled") || (currentPage.access_grants || []).some(grant => !grant.wall_tablet));
  document.getElementById("tablet-legacy-warning").classList.toggle("hidden", !legacy);
  document.getElementById("tablet-legacy-warning").textContent = "This older Preview page still has regular guest access. Review and revoke it before using only scheduled Wall Tablet guests.";
  document.getElementById("tablet-legacy-access").classList.toggle("hidden", !legacy);
  if (tabletGuestsDialog.open) await showOccupiedCalendar("tablet-guest-calendar", calendarMonths.get("tablet-guest-calendar"));
  renderAccessGrants(currentPage);
}

document.getElementById("add-schedule").addEventListener("click", () => {
  guestChoiceDialog.close();
  openSchedule();
});
document.getElementById("add-guest-now").addEventListener("click", () => {
  guestChoiceDialog.close();
  openUserDialog();
});
document.getElementById("close-guest-choice").addEventListener("click", () => guestChoiceDialog.close());
guestChoiceDialog.addEventListener("click", event => {
  if (event.target === guestChoiceDialog) guestChoiceDialog.close();
});
document.getElementById("close-schedule").addEventListener("click", () => requestGuestClose(scheduleDialog));
document.getElementById("schedule-guest").addEventListener("change", selectScheduleGuest);
document.getElementById("schedule-kind").addEventListener("change", updateScheduleKind);
for (const id of ["schedule-date", "schedule-first", "schedule-last"]) {
  const input = document.getElementById(id);
  input.addEventListener("click", () => {
    try { input.showPicker?.(); }
    catch { /* Keep native activation and keyboard editing in restricted frames. */ }
  });
}
document.getElementById("preview-schedule").addEventListener("click", async () => {
  if (guestDrafts.get(scheduleDialog)?.busy) return;
  try {
    validateScheduleInputs();
    setGuestBusy(scheduleDialog, true);
    await previewSchedule();
  } catch (error) {
    setGuestBusy(scheduleDialog, false);
    showGuestError(scheduleDialog, scheduleFormStatus, error);
  }
  finally { setGuestBusy(scheduleDialog, false); }
});
document.getElementById("refresh-schedules").addEventListener("click", () => loadSchedules().catch(error => setStatus(error.message, "error")));
document.getElementById("pause-schedules").addEventListener("click", async () => {
  const rows = scheduleData.schedules.filter(row => row.definition.channel !== "tablet" && row.status === "enabled");
  const impact = rows.reduce((total, row) => ({future: total.future + (row.impact?.future || 0), active: total.active + (row.impact?.active || 0)}), {future: 0, active: 0});
  if (!rows.length || !await confirmAction(`Pause scheduled email invitations? Wall Tablet visits are unchanged. ${scheduleImpactText(impact, true)}`)) return;
  try {
    for (const row of rows) await scheduleRequest({action: "pause"}, row.id);
  } catch (error) { setStatus(error.message, "error"); }
  finally {
    try { await loadSchedules(); } catch (error) { setStatus(error.message, "error"); }
  }
});
document.getElementById("schedule-form").addEventListener("submit", async event => {
  event.preventDefault();
  if (guestDrafts.get(scheduleDialog)?.busy) return;
  try {
    validateScheduleInputs();
    setGuestBusy(scheduleDialog, true);
    const data = await previewSchedule();
    const definition = scheduleFields();
    const tablet = definition.channel === "tablet";
    const previewText = data.upcoming.map(window => tablet
      ? `Tablet QR access: ${scheduleWindowText(window, definition.timezone)}`
      : `${window.delivery_overdue ? "The chosen email time has already passed. " : ""}Email: ${window.send_immediately ? "Immediately after saving (queued)" : scheduleTime(window.send_at, definition.timezone)}. Access: ${scheduleWindowText(window, definition.timezone)}`).join("\n");
    if (!await confirmAction(`${previewText}\n${data.warning || ""}\n${editingSchedule ? scheduleImpactText(data.impact) : tablet ? "The phone-access QR will be available on the tablet during the guest stay. No email will be sent." : "Invitations are sent in the background after saving when due."}`, {title: tablet ? "Save guest stay?" : "Save scheduled invitations?", acceptLabel: tablet ? "Save guest" : "Save schedule"})) return;
    const guestId = document.getElementById("schedule-guest").value || null;
    const guest = scheduleData.guests?.find(item => item.id === guestId);
    if (editingSchedule && guest && (guest.label !== definition.label || guest.email !== definition.email) &&
        scheduleData.schedules.filter(row => row.guest_id === guestId).length > 1 &&
        !await confirmAction("Update this guest's contact details for all their future schedules on this Access Page? Invitations that have not started will be canceled and replaced; active invitations keep their original recipient.")) return;
    await scheduleRequest({action: "save", definition, guest_id: guestId});
    guestSaved(scheduleDialog);
    scheduleDialog.close();
    if (tablet) document.getElementById("tablet-guests-status").textContent = "Guest saved. Controls and the phone QR follow this stay’s dates.";
    setStatus(tablet ? "Guest saved. The phone-access QR follows this stay’s dates." : data.upcoming.some(window => window.send_immediately)
      ? "Schedule saved. The invitation is queued for immediate delivery; access times are unchanged."
      : "Schedule saved. Invitations will be emailed at the chosen delivery time.", "success");
  } catch (error) {
    setGuestBusy(scheduleDialog, false);
    showGuestError(scheduleDialog, scheduleFormStatus, error);
    return;
  }
  finally { setGuestBusy(scheduleDialog, false); }
  // Restore controls before refreshing: the owner may open another dialog meanwhile.
  try { await loadSchedules(); }
  catch { setStatus("Schedule saved, but the list could not refresh. Refresh schedules to see it.", "error"); }
});

for (const dialog of [userDialog, scheduleDialog]) {
  dialog.addEventListener("cancel", event => { event.preventDefault(); requestGuestClose(dialog); });
  if (dialog === scheduleDialog) dialog.addEventListener("click", event => {
    if (event.target === dialog) requestGuestClose(dialog);
  });
  dialog.addEventListener("input", () => {
    clearGuestErrors(dialog);
    const status = dialog === scheduleDialog ? scheduleFormStatus : userDialogStatus;
    if (status.classList.contains("error")) {
      status.textContent = ""; status.className = "status"; status.setAttribute("role", "status"); status.setAttribute("aria-live", "polite");
    }
    if (dialog === scheduleDialog) {
      document.getElementById("schedule-preview").replaceChildren();
      setScheduleStatus("");
    }
  });
}

let translationsDraft = {};
function renderTranslationFields() {
  const language = document.getElementById("translation-language").value;
  const copy = translationsDraft[language] || {};
  const fields = document.getElementById("translation-fields");
  fields.replaceChildren();
  const addField = (key, labelText, original, maximum, resource = null) => {
    const label = document.createElement("label");
    label.textContent = labelText;
    const input = document.createElement(key === "description" ? "textarea" : "input");
    input.maxLength = maximum;
    input.placeholder = original || "Use original wording";
    input.value = (resource ? copy.resource_names?.[resource] : copy[key]) || "";
    input.setAttribute("aria-label", `Translated ${labelText}`);
    input.addEventListener("input", () => {
      translationsDraft[language] ||= {};
      if (resource) {
        translationsDraft[language].resource_names ||= {};
        if (input.value.trim()) translationsDraft[language].resource_names[resource] = input.value;
        else delete translationsDraft[language].resource_names[resource];
      } else if (input.value.trim()) translationsDraft[language][key] = input.value;
      else delete translationsDraft[language][key];
    });
    label.appendChild(input);
    fields.appendChild(label);
  };
  addField("title", "Room title", titleInput.value, 80);
  addField("description", "Welcome message", descriptionInput.value, 240);
  for (const entityId of selectionOrder) {
    if (!selections.has(entityId)) continue;
    const entity = discovery.entities.find(item => item.entity_id === entityId);
    const id = currentPage?.resources?.find(item => item.entity_id === entityId)?.id || resourceId(entityId);
    const name = customNames.get(entityId) || entity?.name || entityId;
    addField("resource_names", name, name, 120, id);
  }
}
document.getElementById("translation-language").addEventListener("change", renderTranslationFields);
document.getElementById("guest-translations-editor").addEventListener("toggle", renderTranslationFields);

// Owner-only tablet enrollment. Pairing links are short-lived; Wi-Fi passwords
// are submitted only to this dedicated owner route and are never read back.
const tabletDialog = document.getElementById("tablet-dialog");
const tabletStatus = document.getElementById("tablet-status");
const tabletGuestsDialog = document.getElementById("tablet-guests-dialog");
let enrolledTablets = [];
async function openTabletGuests() {
  selectedTabletSchedule = null;
  document.getElementById("tablet-guests-title").textContent = `Guests · ${currentPage.title}`;
  document.getElementById("tablet-guests-status").textContent = "";
  tabletGuestsDialog.showModal();
  await loadSchedules();
  await showOccupiedCalendar("tablet-guest-calendar");
}
document.getElementById("close-tablet-guests").addEventListener("click", () => tabletGuestsDialog.close());
document.getElementById("tablet-legacy-access").addEventListener("click", () => {
  tabletGuestsDialog.close(); manageUsers(currentPage.id, true);
});
async function tabletRequest(payload) {
  const response = await adminApi.fetch(`api/admin/pages/${encodeURIComponent(currentPage.id)}/tablets`, payload
    ? {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)} : {cache: "no-store"});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Tablet request failed");
  return data;
}
async function refreshTablets(includeWifi = true) {
  const data = await tabletRequest();
  const list = document.getElementById("tablet-list"); list.replaceChildren();
  enrolledTablets = data.tablets;
  document.getElementById("pair-new-tablet").textContent = data.tablets.length ? "Replace tablet" : "Set up tablet";
  for (const tablet of data.tablets) {
    const row = document.createElement("p"), name = document.createElement("span"), revoke = document.createElement("button");
    name.textContent = tablet.label + " "; revoke.type = "button"; revoke.className = "secondary"; revoke.textContent = "Remove tablet";
    revoke.addEventListener("click", () => tabletOperation(async () => {
      if (!await confirmAction(`Revoke ${tablet.label}? This tablet will need to be paired again. Guest phones keep access until their stay ends.`)) return;
      await tabletRequest({action: "revoke", tablet_id: tablet.id}); clearTabletPairing(); await refreshTablets(false);
    })); row.append(name, revoke); list.append(row);
  }
  if (!data.tablets.length) list.textContent = "No tablet enrolled. Select Set up tablet to get started.";
  if (data.tablets.length > 1) tabletStatus.textContent = "This older setup has multiple tablet authorizations. Tablet access is paused: replace them with one tablet, or remove extras until only one remains.";
  if (!includeWifi) return;
  document.getElementById("tablet-ssid").value = data.wifi?.ssid || "";
  document.getElementById("tablet-security").value = data.wifi?.security || "WPA";
  document.getElementById("tablet-hidden").checked = Boolean(data.wifi?.hidden);
  document.getElementById("tablet-password").value = "";
}
async function tabletOperation(action) {
  const status = tabletGuestsDialog.open ? document.getElementById("tablet-guests-status") : tabletStatus;
  status.textContent = "Working…";
  try { await action(); if (status.textContent === "Working…") status.textContent = ""; }
  catch (error) { status.textContent = error.message; }
}
let pairingTimer;
let pairingGeneration = 0;
function clearTabletPairing() {
  pairingGeneration += 1;
  clearInterval(pairingTimer);
  document.getElementById("tablet-pair-form").classList.remove("hidden");
  document.getElementById("tablet-pair-result").replaceChildren();
}
function selectTabletTab(name) {
  for (const button of document.querySelectorAll("[data-tablet-tab]")) {
    const active = button.dataset.tabletTab === name;
    button.setAttribute("aria-pressed", String(active));
    document.getElementById(`tablet-panel-${button.dataset.tabletTab}`).classList.toggle("hidden", !active);
  }
  tabletStatus.textContent = "";
}
for (const button of document.querySelectorAll("[data-tablet-tab]")) button.addEventListener("click", () => selectTabletTab(button.dataset.tabletTab));
async function openWallTablet(pageId = currentPage?.id) {
  if (pageId !== currentPage?.id || !tabletDialog.open) {
    const response = await adminApi.fetch(`api/admin/pages/${encodeURIComponent(pageId)}`, {cache: "no-store"});
    const page = await responseJson(response, "Could not load Wall Tablet setup");
    if (!response.ok) throw new Error(page.error || "Could not load Wall Tablet setup");
    currentPage = page; editingExisting = true;
  }
  clearTabletPairing(); selectTabletTab("pair");
  document.getElementById("tablet-page-name").textContent = currentPage.title;
  document.getElementById("tablet-name").value = "";
  document.getElementById("add-tablet-visit").disabled = true;
  tabletDialog.showModal();
  await tabletOperation(async () => { await refreshTablets(); });
}
document.getElementById("manage-tablets").addEventListener("click", () => {
  if (editorHasChanges()) { setStatus("Save the page before managing tablets.", "warning"); return; }
  openWallTablet().catch(error => setStatus(error.message, "error"));
});
document.getElementById("close-tablets").addEventListener("click", () => tabletDialog.close());
tabletDialog.addEventListener("close", () => {
  clearTabletPairing(); document.getElementById("tablet-password").value = "";
});
document.getElementById("pair-new-tablet").addEventListener("click", async () => {
  const button = document.getElementById("pair-new-tablet");
  if (button.disabled) return;
  const label = document.getElementById("tablet-name").value.trim();
  if (!label) { tabletStatus.textContent = "Enter a name for this tablet first."; document.getElementById("tablet-name").focus(); return; }
  button.disabled = true;
  try { await tabletOperation(async () => {
    clearTabletPairing();
    const started = Date.now(), generation = pairingGeneration;
    const replacing = enrolledTablets.length > 0;
    if (replacing && !await confirmAction("Replace the tablet authorization? The existing tablet and any unused pairing QR will stop working immediately. Guest phones are unaffected.", {title: "Replace tablet?", acceptLabel: "Replace tablet", safeDefault: true})) return;
    const data = await tabletRequest({action: replacing ? "replace" : "enroll", label, ...(replacing ? {confirmation: "REPLACE"} : {})});
    if (!tabletDialog.open || generation !== pairingGeneration) return;
    const result = document.getElementById("tablet-pair-result");
    const heading = document.createElement("h3"); heading.textContent = `Set up ${label}`;
    const help = document.createElement("p"); help.textContent = "Open on the tablet within 10 minutes. Only a browser is required, and the tablet must be able to reach your local Access Pages address. Setup works before a guest stay starts.";
    const note = document.createElement("p"); note.textContent = "Owner setup only. This pairs a tablet; guests use a different QR displayed on the tablet during visits.";
    const qr = qrCodeSvg(data.pairing_url, "One-time tablet pairing QR");
    const expiry = document.createElement("p");
    const actions = document.createElement("div"); actions.className = "editor-actions";
    const link = document.createElement("a"); link.href = data.pairing_url; link.textContent = "Open on this device";
    link.target = "_blank"; link.rel = "noopener noreferrer"; link.className = "secondary link-button";
    const copy = scheduleControl("Copy setup link", () => copyText(data.pairing_url, copy));
    const send = scheduleControl("Send setup link…", async () => {
      if (!navigator.share) { tabletStatus.textContent = "Sharing is unavailable in this browser. Use Copy setup link or Show QR code."; return; }
      try { await navigator.share({title: "Set up Access Pages tablet", url: data.pairing_url}); }
      catch (error) { if (error.name !== "AbortError") tabletStatus.textContent = "Could not open sharing. Use Copy setup link or Show QR code."; }
    });
    send.className = "primary";
    const qrDetails = document.createElement("details"), qrTitle = document.createElement("summary");
    qrTitle.textContent = "Show QR code"; qrDetails.append(qrTitle, qr);
    actions.append(send, copy, link); result.append(heading, help, expiry, actions, qrDetails, note);
    document.getElementById("tablet-pair-form").classList.add("hidden");
    const end = started + data.expires_in * 1000;
    const update = () => {
      const remaining = Math.max(0, Math.ceil((end - Date.now()) / 1000));
      if (!remaining) { clearTabletPairing(); result.textContent = "Setup link expired. Select Replace tablet to create a new setup link."; return; }
      expiry.textContent = `One use · expires in ${Math.floor(remaining / 60)}:${String(remaining % 60).padStart(2, "0")}`;
    };
    update(); pairingTimer = setInterval(update, 1000);
    await refreshTablets(false);
    result.scrollIntoView({block: "start", behavior: "instant"});
  }); } finally { button.disabled = false; }
});
let selectedTabletSchedule = null;
function renderTabletVisits(data) {
  if (!data.schedules.some(row => row.id === selectedTabletSchedule)) selectedTabletSchedule = null;
  const list = document.getElementById("tablet-visit-list"); list.replaceChildren();
  document.getElementById("add-tablet-visit").disabled = !data.supported || !currentPage?.wall_tablet || activeGuestMode !== "local";
  document.getElementById("tablet-visit-help").textContent = data.supported ? "Add a guest, family, or group and their stay dates. Everyone scanning the tablet QR shares access for that stay. Occupied dates below include exact arrival and departure times." : "Complete local-only HTTPS setup before adding a guest stay.";
  for (const row of data.schedules.filter(item => item.definition.channel === "tablet")) {
    const card = document.createElement("details"); card.className = "tablet-visit";
    card.dataset.scheduleId = row.id;
    card.style.setProperty("--guest-color", calendarGuestColor(row.guest_id || row.id));
    card.classList.toggle("selected-guest", row.id === selectedTabletSchedule);
    const title = document.createElement("summary"); title.textContent = `${row.definition.label} · ${scheduleRuleText(row)} · ${humanize(row.status)}`;
    const times = document.createElement("p"); times.textContent = `${scheduleRuleText(row)} · ${humanize(row.status)}`;
    const actions = document.createElement("div"); actions.className = "editor-actions";
    actions.append(scheduleControl("Edit guest", () => openSchedule(row)), scheduleControl(row.status === "enabled" ? "Pause guest" : "Resume guest", async () => {
      if (row.status === "enabled" && !await confirmAction(`Pause this guest stay? ${scheduleImpactText(row.impact, true)}`)) return;
      await scheduleRequest({action: row.status === "enabled" ? "pause" : "resume"}, row.id); await loadSchedules();
    }), scheduleControl("Delete guest", async () => {
      if (!await confirmAction(`Delete ${row.definition.label}? ${scheduleImpactText(row.impact, true)}`, {title: "Delete guest?", acceptLabel: "Delete guest", safeDefault: true})) return;
      await scheduleRequest({action: "delete"}, row.id); await loadSchedules();
    }));
    const share = scheduleControl("Share guest access", () => openTabletGuestShare(row));
    share.disabled = !(row.share_available_until > Date.now()/1000);
    actions.prepend(share);
    if (share.disabled) {
      const help = document.createElement("p");
      const next = (row.upcoming || []).find(w => w.start > Date.now()/1000 && !w.reason);
      help.textContent = row.status === "enabled" && next
        ? `Guest access will be available to share on ${scheduleTime(next.start, row.definition.timezone)}.`
        : "Sharing is available only during an active guest stay. Refresh guests after the stay starts.";
      card.append(help);
    }
    title.addEventListener("click", () => selectTabletStay(row).catch(showCalendarError));
    card.prepend(title, times, actions); list.append(card);
  }
  if (!list.children.length) list.textContent = "No guests yet. Add a guest stay to set when controls and the phone QR are available.";
}
const tabletShareDialog = document.getElementById("tablet-share-dialog");
let tabletShareTimer;
tabletShareDialog.addEventListener("close", () => {
  clearInterval(tabletShareTimer);
  document.getElementById("tablet-share-content").replaceChildren();
});
document.getElementById("close-tablet-share").addEventListener("click", () => tabletShareDialog.close());
async function openTabletGuestShare(row) {
  const pageId = currentPage.id;
  const data = await scheduleRequest({action: "share_guest"}, row.id);
  if (!tabletGuestsDialog.open || currentPage.id !== pageId) return;
  const content = document.getElementById("tablet-share-content"); content.replaceChildren();
  const heading = document.createElement("h3"); heading.textContent = row.definition.label;
  const note = document.createElement("p"); note.textContent = "Works only when connected to the local network that serves Access Pages.";
  const expiry = document.createElement("p"); expiry.textContent = `Access ends ${scheduleTime(data.end, data.timezone)} (${data.timezone}). Sharing keeps the same invitation and does not extend access.`;
  const status = document.createElement("p"); status.setAttribute("role", "status");
  const qr = qrCodeSvg(data.url, "Guest access QR");
  const details = document.createElement("details"), summary = document.createElement("summary");
  summary.textContent = "Show QR code"; details.append(summary, qr);
  const actions = document.createElement("div"); actions.className = "editor-actions";
  const copy = scheduleControl("Copy guest link", () => copyText(data.url, copy));
  const download = scheduleControl("Download QR", () => {
    const exported = qr.cloneNode(true); exported.setAttribute("width", "512"); exported.setAttribute("height", "512");
    const blob = new Blob([new XMLSerializer().serializeToString(exported)], {type:"image/svg+xml"});
    const url = URL.createObjectURL(blob), link = document.createElement("a");
    link.href = url; link.download = "access-pages-guest-qr.svg"; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  actions.append(copy, download); content.append(heading, note, expiry, actions, details, status);
  if (scheduleData.smtp_configured) {
    const form = document.createElement("form"), label = document.createElement("label"), email = document.createElement("input"), send = document.createElement("button");
    label.textContent = "Guest email"; email.type = "email"; email.required = true; email.autocomplete = "email"; label.append(email);
    send.type = "submit"; send.textContent = "Email invitation"; send.className = "primary";
    form.append(label, send); content.append(form);
    form.addEventListener("submit", async event => {
      event.preventDefault(); if (send.disabled) return;
      send.disabled = true; status.textContent = "Sending…";
      try {
        if (currentPage.id !== pageId) throw new Error("Page changed. Reopen guest sharing.");
        await scheduleRequest({action:"email_guest", email:email.value}, row.id);
        status.textContent = "Invitation emailed. Guest access dates are unchanged.";
      } catch (error) { status.textContent = error.message; }
      finally { send.disabled = Date.now()/1000 >= data.end; }
    });
  }
  clearInterval(tabletShareTimer);
  const expire = () => {
    if (Date.now()/1000 >= data.end) {
      clearInterval(tabletShareTimer); content.replaceChildren();
      const message = document.createElement("p"); message.textContent = "This guest stay has ended. Access is no longer available to share."; content.append(message);
    }
  };
  tabletShareTimer = setInterval(expire, 1000); expire(); tabletShareDialog.showModal();
}
document.getElementById("add-tablet-visit").addEventListener("click", () => openSchedule(null, false, "tablet"));
document.getElementById("refresh-tablet-visits").addEventListener("click", () => tabletOperation(loadSchedules));
document.getElementById("save-tablet-wifi").addEventListener("click", () => tabletOperation(async () => {
  await tabletRequest({action: "wifi", wifi: {
    ssid: document.getElementById("tablet-ssid").value, security: document.getElementById("tablet-security").value,
    password: document.getElementById("tablet-password").value || null, hidden: document.getElementById("tablet-hidden").checked,
  }}); await refreshTablets(); tabletStatus.textContent = "Wi-Fi details saved.";
}));
document.getElementById("remove-tablet-wifi").addEventListener("click", () => tabletOperation(async () => {
  await tabletRequest({action: "wifi", wifi: null}); await refreshTablets(); tabletStatus.textContent = "Wi-Fi details removed.";
}));

// Stable identity-based colors shared by the calendar, legend and guest list.
// Resolve palette collisions within this page instead of coloring by display name.
const guestCalendarPalette = ['#27769b','#784eb0','#9a4d67','#367957','#966022','#575ea5','#1d7d7d','#8b5339','#596c24','#97518d','#4b6f89','#6d6460'];
function calendarGuestColor(identity) {
  const ids = [...new Set((scheduleData.schedules || []).map(row => row.guest_id || row.id))].sort();
  if (!ids.includes(identity)) ids.push(identity);
  const used = new Set(), colors = new Map();
  for (const id of ids) {
    const hash = [...String(id)].reduce((n,c) => ((n * 31) + c.charCodeAt(0)) >>> 0, 0);
    let slot = hash % guestCalendarPalette.length;
    if (used.size < guestCalendarPalette.length) while (used.has(slot)) slot = (slot + 1) % guestCalendarPalette.length;
    used.add(slot);
    colors.set(id, colors.size < guestCalendarPalette.length ? guestCalendarPalette[slot] : `hsl(${hash % 360} 35% 32%)`);
  }
  return colors.get(identity);
}
async function selectTabletStay(row) {
  selectedTabletSchedule = row.id;
  document.querySelectorAll('#tablet-visit-list [data-schedule-id]').forEach(card => {
    card.classList.toggle('selected-guest', card.dataset.scheduleId === row.id);
  });
  const zone = scheduleData.timezone || 'UTC', today = calendarDate(Date.now()/1000, zone);
  const next = (row.upcoming || []).find(w => w.start && !w.reason);
  let date = next ? calendarDate(next.start, zone) : row.definition.date || row.definition.first_date || today;
  if (row.definition.kind === 'once' && row.definition.date <= today && (row.definition.end_date || row.definition.date) >= today) date = today;
  await showOccupiedCalendar('tablet-guest-calendar', date.slice(0,7));
}
function paintCalendarBookings(button, windows, date, zone) {
  if (!windows.length) return;
  const color = w => calendarGuestColor(w.guest_id || w.schedule_id);
  const first = windows[0], last = windows[windows.length-1];
  const startsHere = calendarDate(first.start, zone) === date && calendarClock(first.start, zone) !== '00:00';
  const endsHere = calendarDate(last.end, zone) === date;
  let pattern = 'full', background = color(first);
  // First (upper-left) triangle is departure; second is arrival. Halves denote
  // partial occupancy, not a claim that the booking takes precisely 12 hours.
  if (windows.length > 1) {
    pattern = 'changeover';
    background = `linear-gradient(135deg, ${color(first)} 49%, #d5e4f2 49%, #d5e4f2 51%, ${color(last)} 51%)`;
  } else if (startsHere || endsHere) {
    pattern = startsHere && endsHere ? 'same-day' : startsHere ? 'arrival' : 'departure';
    const before = startsHere ? '#152841' : color(first), after = startsHere ? color(first) : '#152841';
    background = `linear-gradient(135deg, ${before} 49%, #d5e4f2 49%, #d5e4f2 51%, ${after} 51%)`;
  }
  button.dataset.occupancy = pattern;
  button.style.setProperty('--booking-background', background);
  if (pattern === 'same-day' || windows.length > 2) {
    const count = document.createElement('small'); count.className = 'calendar-day-note';
    count.textContent = windows.length > 2 ? `${windows.length} stays` : 'part day';button.append(count);
  }
  button.title = windows.map(w => `${w.label}: ${scheduleWindowText(w,zone)}`).join('\n');
}

// Month occupancy comes from the server's scheduling engine, including issued stays.
const calendarMonths = new Map(), calendarRequests = new Map();
function calendarDate(seconds, zone) {
  const parts = new Intl.DateTimeFormat('en-CA', {timeZone: zone, year:'numeric', month:'2-digit', day:'2-digit'}).formatToParts(new Date(seconds * 1000));
  return ['year','month','day'].map(type => parts.find(p => p.type === type).value).join('-');
}
function showCalendarError(error) {
  const target = scheduleDialog.open ? document.getElementById('schedule-conflict') : document.getElementById('tablet-guests-status');
  target.textContent = error.message;
}
async function showOccupiedCalendar(id, month = null) {
  if (!currentPage?.wall_tablet) return;
  const container = document.getElementById(id), inForm = id === 'schedule-occupied-calendar';
  const zone = inForm ? document.getElementById('schedule-timezone').value : scheduleData.timezone || 'UTC';
  month ||= calendarDate(Date.now()/1000, zone).slice(0,7);
  calendarMonths.set(id, month);
  const request = (calendarRequests.get(id) || 0) + 1, pageId = currentPage.id;
  calendarRequests.set(id, request);
  const response = await scheduleRequest({action:'availability', month, timezone:zone, exclude:inForm ? editingSchedule : null}, null);
  if (calendarRequests.get(id) !== request || currentPage?.id !== pageId) return;
  container.replaceChildren();
  const header = document.createElement('div'); header.className = 'calendar-heading';
  const [year, number] = month.split('-').map(Number);
  const title = document.createElement('strong'); title.textContent = new Intl.DateTimeFormat(undefined,{month:'long',year:'numeric',timeZone:'UTC'}).format(new Date(Date.UTC(year,number-1,1)));
  const move = delta => {
    const d = new Date(Date.UTC(year,number-1+delta,1));
    return showOccupiedCalendar(id,d.toISOString().slice(0,7));
  };
  header.append(scheduleControl('Previous month',()=>move(-1)),title,scheduleControl('Next month',()=>move(1)));
  const legend = document.createElement('small'); legend.textContent = `Marked dates have occupied time · ${zone}. Diagonal halves mark arrival/departure days, not exact durations. Select a date for times.`;
  const grid = document.createElement('div'); grid.className = 'calendar-grid';
  for (const name of ['Mon','Tue','Wed','Thu','Fri','Sat','Sun']) { const cell=document.createElement('span');cell.textContent=name;grid.append(cell); }
  const offset = (new Date(Date.UTC(year,number-1,1)).getUTCDay()+6)%7;
  for (let i=0;i<offset;i++) grid.append(document.createElement('span'));
  const detail = document.createElement('p'); detail.className='calendar-detail'; detail.setAttribute('aria-live','polite');
  detail.textContent='Select a date to see occupied times.';
  for (let day=1;day<=new Date(Date.UTC(year,number,0)).getUTCDate();day++) {
    const key=`${month}-${String(day).padStart(2,'0')}`;
    const windows=response.windows.filter(w=>calendarDate(w.start,zone)<=key && calendarDate(w.end-0.001,zone)>=key);
    const button=document.createElement('button');button.type='button';button.className='secondary calendar-day';
    button.textContent=String(day);button.classList.toggle('occupied',windows.length>0);button.dataset.date=key;
    if(inForm && isRangeCalendar()) {
      const today=calendarDate(Date.now()/1000,zone);
      button.disabled=key<today || windows.some(w=>calendarDate(w.start,zone)<key && calendarDate(w.end,zone)>key);
    }
    paintCalendarBookings(button,windows,key,zone);
    button.classList.toggle('selected-guest-day', !inForm && windows.some(w=>w.schedule_id === selectedTabletSchedule));
    button.setAttribute('aria-label',`${key}: ${windows.length ? 'occupied time' : 'no occupied time'}`);
    if(windows.length) button.setAttribute('aria-description',windows.map(w=>`${w.label}: ${scheduleWindowText(w,zone)}`).join('; '));
    button.addEventListener('click',()=>{
      if(inForm && isRangeCalendar()) selectGuestDate(key).catch(showCalendarError);
      grid.querySelectorAll('[aria-pressed]').forEach(b=>b.removeAttribute('aria-pressed'));
      button.setAttribute('aria-pressed','true');
      detail.textContent=windows.length ? windows.map(w=>`${w.label}: ${scheduleWindowText(w,zone)}${w.issued ? ' (issued access)' : ''}`).join('\n') : `${key}: no occupied time.`;
      if(inForm) paintSelectedRange();
    });grid.append(button);
  }
  if (inForm) {
    const jump=document.createElement('input');jump.type='month';jump.value=month;jump.setAttribute('aria-label','Calendar month');
    jump.addEventListener('change',()=>{if(jump.value)showOccupiedCalendar(id,jump.value).catch(showCalendarError);});header.append(jump);
    if(isRangeCalendar()) legend.textContent=`Select a start date, then an end date · ${zone}. Colors identify guests; diagonal halves mark partial days. Outlined dates are your selection.`;
  }
  const guests = document.createElement('div'); guests.className = 'calendar-guest-key';
  const seen = new Set();
  for (const window of response.windows) {
    const identity = window.guest_id || window.schedule_id;
    if (seen.has(identity)) continue;seen.add(identity);
    const entry = document.createElement('span');entry.textContent = window.label;
    entry.style.setProperty('--guest-color', calendarGuestColor(identity));guests.append(entry);
  }
  container.append(header,legend,guests,grid,detail);
  if (!inForm && selectedTabletSchedule) {
    const selected = response.windows.filter(w=>w.schedule_id === selectedTabletSchedule);
    detail.textContent = selected.length ? `Selected guest: ${selected[0].label}\n${selected.map(w=>scheduleWindowText(w,zone)).join('\n')}` : 'This guest has no booked time in the displayed month (the stay may be paused or ended).';
  }
  if(inForm) paintSelectedRange();
  if (!inForm) {
    const now=Date.now()/1000, active=response.windows.find(w=>w.start<=now && now<w.end), next=response.windows.find(w=>w.start>now);
    document.getElementById('tablet-guest-summary').textContent=(active ? `Current: ${active.label} · ${scheduleWindowText(active,zone)}` : 'No active guest in the displayed month.')+(next ? ` Next in this month: ${next.label} · ${scheduleWindowText(next,zone)}` : '');
  }
}
let conflictTimer, conflictRequest = 0;
for (const id of ['schedule-date','schedule-end-date','schedule-start','schedule-end','schedule-timezone','schedule-kind','schedule-first','schedule-last','schedule-end-days','schedule-name']) {
  document.getElementById(id).addEventListener('change', () => {
    if (document.getElementById('schedule-channel').value !== 'tablet') return;
    const request=++conflictRequest;
    clearTimeout(conflictTimer);
    if (id === 'schedule-timezone') { scheduleInput('now').checked=false;constrainGuestTimes(); }
    if (id === 'schedule-date' || id === 'schedule-timezone') showOccupiedCalendar('schedule-occupied-calendar',document.getElementById('schedule-date').value.slice(0,7)||null).catch(showCalendarError);
    conflictTimer=setTimeout(async()=>{
      const target=document.getElementById('schedule-conflict');target.textContent='';
      try { validateScheduleInputs(); } catch { return; }
      try {
        await scheduleRequest({action:'preview',definition:scheduleFields()});
        if(request===conflictRequest && scheduleDialog.open) target.textContent='These dates do not overlap another guest stay.';
      } catch(error) { if(request===conflictRequest && scheduleDialog.open) target.textContent=error.message; }
    },350);
  });
}

let rangeSelectingEnd = false, rangeRequest = 0, rangeReady = false;
const scheduleInput = id => document.getElementById(`schedule-${id}`);
function isRangeCalendar() { return scheduleInput('channel').value === 'tablet' && scheduleInput('kind').value === 'once'; }
function calendarClock(seconds, zone) {
  return new Intl.DateTimeFormat('en-GB', {timeZone:zone,hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).format(new Date(seconds*1000));
}
function localMinute(seconds, zone) { return `${calendarDate(seconds,zone)}T${calendarClock(seconds,zone)}`; }
function paintSelectedRange() {
  const start=scheduleInput('date').value, end=scheduleInput('end-date').value || start;
  document.querySelectorAll('#schedule-occupied-calendar [data-date]').forEach(button=>{
    const selected=isRangeCalendar() && button.dataset.date>=start && button.dataset.date<=end;
    button.classList.toggle('selected-range',selected);
    button.classList.toggle('range-edge',selected && [start,end].includes(button.dataset.date));
    button.setAttribute('aria-pressed',String(selected));
  });
}
async function selectGuestDate(key) {
  if (!isRangeCalendar()) return;
  scheduleInput('now').checked=false;
  if (!rangeSelectingEnd || key < scheduleInput('date').value) {
    scheduleInput('date').value=key;scheduleInput('end-date').value='';rangeSelectingEnd=true;
    ++rangeRequest;rangeReady=false;
    scheduleInput('selection').textContent=`Start: ${key}. Select an end date (choose the same day for a same-day stay).`;
    scheduleInput('start').disabled=true;scheduleInput('end').disabled=true;
  } else {
    const days=(Date.parse(key)-Date.parse(scheduleInput('date').value))/86400000;
    if(days > (scheduleData.max_lifetime_days || 30)) { scheduleInput('selection').textContent='This range exceeds the configured invitation lifetime. Choose an earlier end date.';return; }
    scheduleInput('end-date').value=key;rangeSelectingEnd=false;
    await constrainGuestTimes();
  }
  paintSelectedRange();
}
async function constrainGuestTimes() {
  if (!isRangeCalendar()) return;
  const start=scheduleInput('date').value, end=scheduleInput('end-date').value;
  if (!start || !end || rangeSelectingEnd) return;
  const zone=scheduleInput('timezone').value, request=++rangeRequest;
  const months=[];
  let cursor=new Date(`${start.slice(0,7)}-01T00:00:00Z`);
  while(cursor.toISOString().slice(0,7)<=end.slice(0,7) && months.length<3) {
    months.push(cursor.toISOString().slice(0,7));cursor.setUTCMonth(cursor.getUTCMonth()+1);
  }
  rangeReady=false;
  scheduleInput('selection').textContent='Checking available times…';
  scheduleInput('start').disabled=true;scheduleInput('end').disabled=true;
  try {
    const responses=await Promise.all(months.map(month=>scheduleRequest({action:'availability',month,timezone:zone,exclude:editingSchedule},null)));
    if(request!==rangeRequest || !scheduleDialog.open) return;
    const a=`${start}T00:00`, b=`${end}T23:59`;
    const occupied=responses.flatMap(r=>r.windows).map(w=>[localMinute(w.start,zone),localMinute(w.end,zone)]).filter(w=>w[0]<b && w[1]>a).sort((x,y)=>x[0].localeCompare(y[0]));
    let edge=a;const gaps=[];
    for(const [from,to] of occupied) { if(from>edge) gaps.push([edge,from<b?from:b]);if(to>edge) edge=to; }
    if(edge<b) gaps.push([edge,b]);
    const today=calendarDate(Date.now()/1000,zone), now=localMinute(Date.now()/1000,zone);
    const usable=gaps.filter(([from,to])=>from.slice(0,10)===start && to.slice(0,10)===end && to>now && Date.parse(to)-Date.parse(from)>=120000);
    const summary=scheduleInput('selection');summary.replaceChildren();
    if(!usable.length) { summary.textContent='These dates cross an existing guest stay or have no available time. Select another range.';return; }
    rangeReady=true;
    const selectedNow=scheduleInput('now').checked;
    const initial=usable.findIndex(([from,to])=> selectedNow ? from<=now && to>now : `${start}T${scheduleInput('start').value}`>=from && `${end}T${scheduleInput('end').value}`<=to);
    const apply=gap=>{
      const [from,to]=gap, startField=scheduleInput('start'),endField=scheduleInput('end');
      const minimum=from.slice(11), maximum=to.slice(11);
      startField.min=minimum;startField.max=start===end?maximum:'23:59';
      endField.min=start===end?minimum:'00:00';endField.max=maximum;
      if(!startField.value || startField.value<startField.min || startField.value>startField.max) startField.value=startField.min;
      if(!endField.value || endField.value<endField.min || endField.value>endField.max) endField.value=endField.max;
      startField.disabled=selectedNow;endField.disabled=false;
      if(selectedNow) startField.value=calendarClock(Date.now()/1000,zone);
      const label=document.createElement('span');label.textContent=`${start} → ${end} · ${zone}. Available: ${minimum} on ${start} to ${maximum} on ${end}.`;
      const existing=summary.querySelector('span');if(existing)existing.replaceWith(label);else summary.prepend(label);
      scheduleInput('end').dispatchEvent(new Event('change'));
    };
    if(usable.length>1) {
      const select=document.createElement('select');select.setAttribute('aria-label','Available time slot');
      usable.forEach(([from,to],i)=>{const option=document.createElement('option');option.value=String(i);option.textContent=`${from.slice(11)}–${to.slice(11)}`;select.append(option);});
      select.value=String(Math.max(0,initial));select.addEventListener('change',()=>apply(usable[Number(select.value)]));summary.append(select);
    }
    scheduleInput('now-field').classList.toggle('hidden',start!==today || Boolean(editingSchedule));
    apply(usable[Math.max(0,initial)]);
  } catch(error) { if(request===rangeRequest) scheduleInput('selection').textContent=`Could not check availability: ${error.message}`; }
}
scheduleInput('now').addEventListener('change',async()=>{
  if(scheduleInput('now').checked) {
    const today=calendarDate(Date.now()/1000,scheduleInput('timezone').value);
    scheduleInput('date').value=today;
    if(!scheduleInput('end-date').value || scheduleInput('end-date').value<today) scheduleInput('end-date').value=today;
    rangeSelectingEnd=false;
  }
  await constrainGuestTimes();paintSelectedRange();
});
