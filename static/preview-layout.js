import {createAdminApi} from "./admin-api.js";

// Preview tokens allow previewing only. Saving always uses the existing owner
// session and a separate admin route; no guest or preview token can edit pages.
export function createPreviewLayout({rootUrl, pageId, redraw, refresh}) {
  const params = new URLSearchParams(location.search);
  const isPreview = params.has("preview_token");
  const framed = isPreview && params.get("layout_frame") === "1" && parent !== window;
  let draft = null;
  let latest = null;
  let drag = null;
  let dialog = null;
  let dirty = false;
  let saving = false;
  const root = document.getElementById("resources");
  const send = (message) => parent.postMessage(message, location.origin);
  const button = (text, label, callback) => {
    const node = document.createElement("button");
    node.type = "button";
    node.textContent = text;
    if (label) node.setAttribute("aria-label", label);
    node.addEventListener("click", callback);
    return node;
  };

  function apply(page) {
    latest = page;
    if (!framed || !draft) return page;
    const byId = new Map(page.resources.map(resource => [resource.id, resource]));
    const ordered = draft.order.map(id => byId.get(id)).filter(Boolean);
    const included = new Set(draft.order);
    ordered.push(...page.resources.filter(resource => !included.has(resource.id)));
    return {...page, columns: draft.columns, compact_cards: draft.compact_cards, resources: ordered};
  }

  function move(source, target, after) {
    if (!source || !target || source === target || source.parentElement !== target.parentElement) return;
    target.insertAdjacentElement(after ? "afterend" : "beforebegin", source);
    draft.order = [...root.querySelectorAll(".resource-card")].map(card => card.dataset.resourceId);
    send({type: "access-layout-order", order: draft.order});
    const focusId = source.dataset.resourceId ?? source.dataset.areaId;
    const area = source.classList.contains("resource-area");
    redraw();
    const replacement = [...root.querySelectorAll(area ? ".resource-area" : ".resource-card")]
      .find(node => (area ? node.dataset.areaId : node.dataset.resourceId) === focusId);
    replacement?.querySelector(".layout-drag-handle")?.focus({preventScroll: true});
  }

  function tools(node, siblings, name) {
    const bar = document.createElement("div");
    bar.className = "layout-move-controls";
    const handle = button("⠿ Drag", `Drag ${name}`, () => {});
    handle.className = "layout-drag-handle";
    handle.title = "Drag to reorder, or use Earlier and Later";
    const index = siblings.indexOf(node);
    const up = button("Earlier", `Move ${name} earlier`, () => move(node, siblings[index - 1], false));
    const down = button("Later", `Move ${name} later`, () => move(node, siblings[index + 1], true));
    up.disabled = index === 0;
    down.disabled = index === siblings.length - 1;
    handle.addEventListener("pointerdown", event => {
      if (event.button !== 0) return;
      event.preventDefault();
      handle.setPointerCapture(event.pointerId);
      drag = {node, siblings, handle, pointerId: event.pointerId, target: null, after: false,
        x: event.clientX, y: event.clientY};
      node.classList.add("layout-dragging");
    });
    handle.addEventListener("pointermove", event => {
      if (!drag || event.pointerId !== drag.pointerId) return;
      drag.x = event.clientX;
      drag.y = event.clientY;
      trackDrop();
    });
    const finish = (event, commit) => {
      if (!drag || event.pointerId !== drag.pointerId) return;
      if (commit) {
        drag.x = event.clientX;
        drag.y = event.clientY;
        trackDrop();
      }
      const finished = drag;
      drag = null;
      finished.node.classList.remove("layout-dragging");
      finished.target?.classList.remove("layout-drop-target");
      if (handle.hasPointerCapture(event.pointerId)) handle.releasePointerCapture(event.pointerId);
      if (commit && finished.target) move(node, finished.target, finished.after);
      else redraw();
    };
    handle.addEventListener("pointerup", event => finish(event, true));
    handle.addEventListener("pointercancel", event => finish(event, false));
    handle.addEventListener("lostpointercapture", event => finish(event, false));
    bar.append(handle, up, down);
    node.prepend(bar);
  }

  function trackDrop() {
    if (!drag) return;
    const element = document.elementFromPoint(drag.x, drag.y);
    const target = drag.siblings.find(node => node !== drag.node && node.contains(element));
    if (drag.target !== target) drag.target?.classList.remove("layout-drop-target");
    drag.target = target;
    if (!target) return;
    target.classList.add("layout-drop-target");
    // Insert at the target's original index, regardless of where it is touched.
    drag.after = drag.siblings.indexOf(drag.node) < drag.siblings.indexOf(target);
  }
  function scrollDrag() {
    if (drag) {
      const delta = drag.y < 70 ? -12 : drag.y > innerHeight - 70 ? 12 : 0;
      if (delta) { window.scrollBy(0, delta); trackDrop(); }
    }
    if (framed) requestAnimationFrame(scrollDrag);
  }

  function decorate(container) {
    if (!framed || !draft) return;
    container.classList.add("layout-arranging");
    const areas = [...container.querySelectorAll(".resource-area")];
    areas.forEach(area => tools(area, areas, `${area.querySelector("h2").textContent} area`));
    const grids = areas.length ? areas.map(area => area.querySelector(".resource-area-grid")) : [container];
    grids.forEach(grid => {
      const cards = [...grid.querySelectorAll(":scope > .resource-card")];
      cards.forEach(card => {
        // Inert prevents both real device actions and local input drafts while
        // arranging. The command dispatcher also checks arrangement mode.
        [...card.children].forEach(child => { child.inert = true; });
        const resource = latest.resources.find(item => item.id === card.dataset.resourceId);
        tools(card, cards, resource?.name || card.dataset.resourceId);
      });
    });
  }

  if (framed) {
    document.body.classList.add("layout-frame-mode");
    window.addEventListener("message", event => {
      if (event.origin !== location.origin || event.source !== parent ||
          event.data?.type !== "access-layout-draft") return;
      const value = event.data.draft;
      if (!value || !Array.isArray(value.order) || !value.order.every(id => typeof id === "string") ||
          !["auto", "1", "2", "3", "4"].includes(value.columns) || typeof value.compact_cards !== "boolean") return;
      draft = value;
      document.body.classList.toggle("layout-hide-handles", event.data.hideHandles === true);
      redraw();
    });
    send({type: "access-layout-ready"});
    requestAnimationFrame(scrollDrag);
  }

  async function open() {
    if (dialog) return;
    const trigger = document.getElementById("arrange-layout");
    trigger.disabled = true;
    const api = createAdminApi(sessionStorage.getItem("adminToken") || "");
    const endpoint = new URL(`api/admin/pages/${encodeURIComponent(pageId)}`, rootUrl);
    async function request(url, options = {}) {
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 15000);
      try {
        const response = await api.fetch(url, {...options, cache: "no-store", signal: controller.signal});
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Could not load layout. Reopen Access Pages and try again.");
        return data;
      } catch (error) {
        if (controller.signal.aborted) throw new Error("The layout request timed out. Reopen Preview to check the saved layout before retrying.");
        throw error;
      } finally {
        clearTimeout(timeout);
      }
    }
    try {
      const page = await request(endpoint);
      const expected = Object.fromEntries(["resources", "group_by_area", "columns", "compact_cards"]
        .map(key => [key, page[key]]));
      if (page.wall_tablet) Object.assign(expected, {wall_tablet: true, tablet_wifi_enabled: page.tablet_wifi_enabled, tablet_card_order: page.tablet_card_order, tablet_card_areas: page.tablet_card_areas || {}});
      const initial = {order: (page.layout_resources || page.resources).map(resource => resource.id),
        columns: page.columns, compact_cards: page.compact_cards};
      let edited = structuredClone(initial);
      dialog = document.createElement("dialog");
      dialog.className = "layout-dialog";
      dialog.setAttribute("aria-label", "Arrange layout");
      const toolbar = document.createElement("div");
      toolbar.className = "layout-toolbar";
      const heading = document.createElement("h2");
      heading.textContent = "Arrange layout";
      const select = (label, options) => {
        const wrapper = document.createElement("label");
        wrapper.append(label);
        const control = document.createElement("select");
        control.setAttribute("aria-label", label);
        options.forEach(([value, text]) => control.add(new Option(text, value)));
        wrapper.append(control);
        toolbar.append(wrapper);
        return control;
      };
      toolbar.append(heading);
      const viewport = select("Preview size", [["fit", "Fit window"], ["phone", "Phone"],
        ["portrait", "Tablet portrait"], ["landscape", "Tablet landscape"]]);
      const columns = select("Columns", [["auto", "Automatic"], ...[1, 2, 3, 4].map(n => [String(n), String(n)])]);
      columns.value = edited.columns;
      const compactLabel = document.createElement("label");
      const compact = document.createElement("input");
      compact.type = "checkbox";
      compact.checked = edited.compact_cards;
      compactLabel.append(compact, "Compact cards");
      toolbar.append(compactLabel);
      const handlesLabel = document.createElement("label");
      const handles = document.createElement("input");
      handles.type = "checkbox";
      handles.checked = true;
      handlesLabel.append(handles, "Show arrange handles");
      toolbar.append(handlesLabel);
      const help = document.createElement("p");
      help.className = "layout-help";
      help.textContent = "Drop onto a card to take its position within the area, or drag an entire area. Earlier and Later move one place in the order; the columns determine where cards appear. Device controls are paused while arranging. Hide the arrange handles to see the final spacing. Changes apply to all screen sizes.";
      const message = document.createElement("p");
      message.className = "layout-message";
      message.setAttribute("role", "status");
      const stage = document.createElement("div");
      stage.className = "layout-stage";
      const frame = document.createElement("iframe");
      frame.className = "layout-frame";
      frame.title = "Editable guest layout";
      const url = new URL(location.href);
      url.searchParams.set("layout_frame", "1");
      frame.src = url;
      stage.append(frame);
      const post = () => frame.contentWindow?.postMessage({type: "access-layout-draft", draft: edited, hideHandles: !handles.checked}, location.origin);
      const changed = () => {
        dirty = JSON.stringify(edited) !== JSON.stringify(initial);
        save.disabled = !dirty;
        message.className = "layout-message";
        message.textContent = dirty ? "Unsaved layout changes" : "Layout matches the saved page";
        post();
      };
      const receive = event => {
        if (event.origin !== location.origin || event.source !== frame.contentWindow || saving) return;
        if (event.data?.type === "access-layout-ready") post();
        if (event.data?.type === "access-layout-order") {
          const order = event.data.order;
          if (!Array.isArray(order) || order.length !== initial.order.length ||
              new Set(order).size !== order.length || !order.every(id => initial.order.includes(id))) return;
          edited.order = order;
          changed();
        }
      };
      const resize = () => {
        const available = Math.max(240, dialog.clientWidth - 32);
        const sizes = {phone: [390, 844], portrait: [768, 1024], landscape: [1024, 768],
          fit: [available, Math.max(480, innerHeight - 240)]};
        const [width, height] = sizes[viewport.value];
        const scale = Math.min(1, available / width);
        frame.style.width = `${width}px`;
        frame.style.height = `${height}px`;
        frame.style.transform = `scale(${scale})`;
        stage.style.width = `${width * scale}px`;
        stage.style.height = `${height * scale}px`;
      };
      const observer = new ResizeObserver(resize);
      const close = () => {
        if (saving) return;
        observer.disconnect();
        window.removeEventListener("message", receive);
        dirty = false;
        dialog.close();
        dialog.remove();
        dialog = null;
        trigger.disabled = false;
        trigger.focus();
        refresh().catch(() => {}); // Normal polling reports connection errors.
      };
      const save = button("Save layout", null, async () => {
        if (saving || !dirty) return;
        saving = true;
        toolbar.inert = true;
        frame.inert = true;
        message.textContent = "Saving layout…";
        try {
          await request(new URL(`${endpoint.pathname}/layout`, endpoint), {
            method: "POST", headers: {"Content-Type": "application/json"},
            body: JSON.stringify({expected, ...edited}),
          });
          saving = false;
          close();
        } catch (error) {
          message.className = "layout-message error";
          message.textContent = error.message;
        } finally {
          saving = false;
          toolbar.inert = false;
          frame.inert = false;
        }
      });
      const cancel = button("Cancel", null, close);
      const saveActions = document.createElement("div");
      saveActions.className = "layout-save-actions";
      saveActions.append(save, cancel);
      toolbar.append(saveActions);
      columns.addEventListener("change", () => { edited.columns = columns.value; changed(); });
      compact.addEventListener("change", () => { edited.compact_cards = compact.checked; changed(); });
      viewport.addEventListener("change", resize);
      handles.addEventListener("change", post);
      dialog.addEventListener("cancel", event => { event.preventDefault(); close(); });
      dialog.append(toolbar, help, message, stage);
      window.addEventListener("message", receive);
      frame.addEventListener("load", post);
      document.body.append(dialog);
      dialog.showModal();
      observer.observe(dialog);
      resize();
      changed();
    } catch (error) {
      trigger.disabled = false;
      const status = document.getElementById("status");
      status.className = "status error";
      status.textContent = error.message;
    }
  }
  if (isPreview && !framed) {
    document.getElementById("arrange-layout")?.addEventListener("click", open);
    window.addEventListener("beforeunload", event => {
      if (!dirty) return;
      event.preventDefault();
      event.returnValue = "";
    });
  }
  return {apply, decorate, get active() { return framed || dialog !== null; },
    get dragging() { return drag !== null; }};
}
