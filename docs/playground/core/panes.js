import { bus } from "@core/events.js";
import { firstEl, resolveEl } from "@core/dom.js";
import { safeInvoke } from "@core/utils.js";

class PaneManager {
  constructor() {
    this.leftPane = null;
    this.rightPane = null;

    this.bus = null;

    this._leftTabsInit = false;
    this._rightTabsInit = false;

    this._leftTabs = [];
    this._rightTabs = [];
    this._leftPanes = [];
    this._rightPanes = [];

    this._activateLeftTab = null;
    this._activateRightTab = null;

    this._loadingUI = {
      left: { wrap: null, text: null, seq: 0 },
      right: { wrap: null, text: null, seq: 0 },
    };

    this.ctx = {};
    this._paneDefs = { left: new Map(), right: new Map() };
    this._paneState = { left: new Map(), right: new Map() };
    this._tabSlot = new Map();   // tab id of PANES -> slot
    this._activePaneId = { left: null, right: null };
    this._activateSeq = { left: 0, right: 0 };
    this._slotSuspend = { left: null, right: null };
  }

  setContext(ctx) {
    this.ctx = { ...(this.ctx || {}), ...(ctx || {}) };
  }

  registerPane(slot, paneId, loader, { cache = true } = {}) {
    this._paneDefs[slot]?.set(paneId, { loader, cache });
  }

  // --- Tabs and roots from the configuration ------------------------------
  // Builds one tab button for each entry of PANES in core/app.config.js and one root
  // element for each pane, and registers each pane. index.html holds the two empty
  // tab strips and the two pane hosts.
  build(entries = []) {
    for (const slot of ["left", "right"]) {
      const strip = document.querySelector(`[data-tab-group="${slot}-main"]`);
      const host = (slot === "left") ? this.getLeftPane() : this.getRightPane();
      if (!strip || !host) continue;

      for (const entry of entries) {
        if (entry.slot !== slot) continue;

        strip.appendChild(this._buildTab(entry));
        this._tabSlot.set(entry.id, slot);

        // Two tabs can open the same pane. The first entry makes the root.
        if (this._paneDefs[slot].has(entry.pane)) continue;

        host.appendChild(this._buildRoot(entry));
        this.registerPane(slot, entry.pane, () => import(entry.module), { cache: entry.cache !== false });
      }
    }
  }

  _buildTab(entry) {
    const btn = document.createElement("button");
    btn.id = `tab-${entry.id}`;
    btn.dataset.tab = entry.id;
    btn.className = "tab";
    btn.type = "button";
    btn.setAttribute("role", "tab");
    btn.classList.toggle("active", !!entry.active);

    // The parameters go into data attributes, as for a tab button in HTML.
    btn.dataset.pane = entry.pane;
    for (const [key, value] of Object.entries(entry.params ?? {})) {
      btn.dataset[key] = value;
    }

    if (entry.icon) {
      btn.classList.add("tab-icon");
      btn.dataset.label = entry.label;
      btn.title = entry.label;
      btn.setAttribute("aria-label", entry.label);
      btn.innerHTML = `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">${entry.icon}</svg>`;
    } else {
      btn.textContent = entry.label;
    }

    return btn;
  }

  _buildRoot(entry) {
    const root = document.createElement("div");
    root.id = entry.pane;
    root.className = `${entry.slot}-view`;
    if (entry.rootClass) root.classList.add(entry.rootClass);
    root.hidden = !entry.active;
    return root;
  }

  async _deactivatePane(slot, paneId) {
    if (!paneId) return;

    const state = this._paneState[slot].get(paneId);
    if (!state) return;

    const def = this._paneDefs[slot].get(paneId);

    const shouldUnmount = (def && def.cache === false);

    try {
      if (state.mod?.suspend) {
        await state.mod.suspend({ ...this.ctx, bus: this.bus, panes: this, slot, paneId });
      }

      if (shouldUnmount) {
        if (typeof state.cleanup === "function") {
          state.cleanup();
        } else if (state.mod?.unmount) {
          await state.mod.unmount({ ...this.ctx, bus: this.bus, panes: this, slot, paneId });
        }
      }
    } catch (e) {
      console.warn(`[PaneManager] deactivate failed for ${slot}:${paneId}`, e);
    }

    if (shouldUnmount) {
      state.cleanup = null;
      state.mounted = false;

      this._paneState[slot].delete(paneId);
    } else {

      this._paneState[slot].set(paneId, state);
    }
  }

  // Resolves to false when another activation took over, and to true otherwise.
  async _activatePane(slot, paneId, payload) {
    if (!paneId) return true;

    const seq = ++this._activateSeq[slot];

    if (this._activePaneId[slot] === paneId) {
      const state = this._paneState[slot].get(paneId);
      if (state?.mod?.resume) {
        try {
          await state.mod.resume({ ...this.ctx, bus: this.bus, panes: this, slot, paneId, payload });
        } catch (e) {
          console.warn(`[PaneManager] resume failed for ${slot}:${paneId}`, e);
        }
      }
      return true;
    }

    const prev = this._activePaneId[slot];
    this._activePaneId[slot] = paneId;
    await this._deactivatePane(slot, prev);

    if (seq !== this._activateSeq[slot]) return false;

    const def = this._paneDefs[slot].get(paneId);
    if (!def?.loader) return true;

    let state = this._paneState[slot].get(paneId) || { mod: null, cleanup: null, mounted: false };

    const label = payload?.label || payload?.view || paneId;
    this._showLoading(slot, label, seq);

    try {
      if (!state.mod) {
        state.mod = await def.loader();
      }

      const root = document.getElementById(paneId);
      if (!root) {
        console.warn(`[PaneManager] pane root #${paneId} not found`);
        return true;
      }

      if (!state.mounted && state.mod?.mount) {
        const cleanup = await state.mod.mount({
          ...this.ctx, bus: this.bus, panes: this, slot, paneId, root, payload
        });
        state.cleanup = (typeof cleanup === "function") ? cleanup : null;
        state.mounted = true;
      } else if (state.mod?.resume) {
        await state.mod.resume({
          ...this.ctx, bus: this.bus, panes: this, slot, paneId, root, payload
        });
      }

      this._paneState[slot].set(paneId, state);

    } catch (e) {
      console.error(`[PaneManager] mount failed for ${slot}:${paneId}`, e);

    } finally {
      if (seq === this._activateSeq[slot] && this._activePaneId[slot] === paneId) {
        this._hideLoading(slot, seq);
      }
    }
    this._paneState[slot].set(paneId, state);

    // The user can leave a pane while it mounts. Its state was not stored at that time,
    // so the next activation did not suspend it. Suspend it now.
    if (this._activePaneId[slot] !== paneId) {
      await this._deactivatePane(slot, paneId);
      return false;
    }

    return true;
  }

  _ensureLoadingUI(slot) {
    const ui = this._loadingUI?.[slot];
    if (!ui) return null;

    const host = (slot === "left") ? this.getLeftPane() : this.getRightPane();
    if (!host) return null;

    if (!ui.wrap || !host.contains(ui.wrap)) {
      const wrap = document.createElement("div");
      wrap.className = "pane-loading";
      wrap.hidden = true;

      const inner = document.createElement("div");
      inner.className = "pane-loading-inner";

      const spinner = document.createElement("div");
      spinner.className = "pane-spinner";
      spinner.setAttribute("aria-hidden", "true");

      const text = document.createElement("div");
      text.className = "pane-loading-text";
      text.textContent = "Loading pane ...";

      inner.appendChild(spinner);
      inner.appendChild(text);
      wrap.appendChild(inner);

      host.appendChild(wrap);

      ui.wrap = wrap;
      ui.text = text;
    }

    return ui;
  }

  _showLoading(slot, label, seq) {
    const ui = this._ensureLoadingUI(slot);
    if (!ui) return;

    ui.seq = seq;
    if (ui.text) ui.text.textContent = `Loading ${label || "pane"} pane ...`;
    ui.wrap.hidden = false;
  }

  _hideLoading(slot, seq) {
    const ui = this._loadingUI?.[slot];
    if (!ui?.wrap) return;

    if (seq && ui.seq !== seq) return;

    ui.wrap.hidden = true;
  }

  // --- DOM helpers -------------------------------------------------------
  getLeftPane() {
    if (this.leftPane && document.body.contains(this.leftPane)) return this.leftPane;
    this.leftPane = resolveEl("#leftPane", { required: false, name: "PaneManager leftPane" });
    if (!this.leftPane) console.warn("[PaneManager] #leftPane not found");
    return this.leftPane;
  }

  getRightPane(viewOrPaneId = null) {
    const root =
      (this.rightPane && document.body.contains(this.rightPane))
        ? this.rightPane
        : (this.rightPane = firstEl(["#rightPane", "#graph", ".gsn-host"]));

    if (!root) {
      console.warn("[PaneManager] #rightPane / .gsn-host not found");
      return null;
    }

    if (!viewOrPaneId) return root;

    const tryIds = [
      `#${viewOrPaneId}`,
      `#${viewOrPaneId}-root`,
    ];

    return firstEl(tryIds, { root }) ?? root;

  }

  setBus(bus) { this.bus = bus || null; }

  // --- Shared tab wiring --------------------------------------------------
  _initTabGroup({
    groupName,
    slot,
    paneDefaultSelector = null
  }) {
    const groupEl = document.querySelector(`[data-tab-group="${groupName}"]`);

    const allButtons = groupEl ? Array.from(groupEl.querySelectorAll("button.tab")) : [];
    const tabs = allButtons.filter((btn) => {
      if (btn.dataset.tabIgnore) return false;
      // only treat "real tabs" as tabs (must map to a pane/view)
      return !!(btn.dataset.pane || btn.dataset.view || (paneDefaultSelector ? paneDefaultSelector(btn) : null));
    });


    if (!tabs.length) {
      console.warn(`[PaneManager] No ${slot} tab buttons found.`);
      return { tabs: [], panes: [], activate: () => { } };
    }

    const paneIdOf = (btn) => {
      const raw =
        btn.dataset.pane ||
        btn.dataset.view ||
        (paneDefaultSelector ? paneDefaultSelector(btn) : null);

      if (!raw) return null;

      if (document.getElementById(raw)) return raw;
      const rootId = `${raw}-root`;
      if (document.getElementById(rootId)) return rootId;

      return raw;
    };

    const paneIds = tabs.map(paneIdOf).filter(Boolean);
    const panes = paneIds
      .map(id => document.getElementById(id))
      .filter(Boolean);

    const showOnlyPaneId = (targetId) => {
      if (!targetId || !panes.length) return;
      panes.forEach(p => { p.hidden = (p.id !== targetId); });
    };

    const emitPayload = (btn, paneId) => ({
      slot,
      tabId: btn.dataset.tab || btn.id || null,
      view: btn.dataset.view || null,
      paneId: paneId || null,
      label: (btn.dataset.label || btn.textContent || "").trim() || paneId || null,
      query: btn.dataset.query || null,
      module: btn.dataset.module || null,
      docQuery: btn.dataset.docQuery || null,
      docVar: btn.dataset.docVar || null,
    });

    const activate = (btnOrId) => {
      const btn = (typeof btnOrId === "string")
        ? tabs.find(b => b.id === btnOrId)
        : btnOrId;

      const b = btn || tabs[0];
      if (!b) return Promise.resolve(null);

      tabs.forEach(x => {
        x.classList.toggle("active", x === b);
        x.setAttribute("aria-selected", String(x === b));
      });

      const paneId = paneIdOf(b);
      showOnlyPaneId(paneId);

      const payload = emitPayload(b, paneId);

      return Promise.resolve(this._activatePane(slot, paneId, payload))
        .then((active) => {
          // Another tab took over in the meantime. That tab sends its own event.
          if (active === false) return null;

          safeInvoke(this.bus, "emit", `${slot}:tab`, payload);
          safeInvoke(this.bus, "emit", "pane:tab", payload);
          return payload;
        })
        .catch((e) => {
          console.error(`[PaneManager] activatePane failed ${slot}:${paneId}`, e);
          return null;
        });
    };

    tabs.forEach(btn => {
      btn.addEventListener("click", (ev) => {
        ev.preventDefault();
        void activate(btn);
      });
    });

    const initiallyActive = tabs.find(b => b.classList.contains("active")) || tabs[0];
    void activate(initiallyActive);

    return { tabs, panes, activate };
  }

  // --- Left pane ----------------------------------------------------------
  initLeftTabs() {
    if (this._leftTabsInit) return;
    this._leftTabsInit = true;

    const { tabs, panes, activate } = this._initTabGroup({
      groupName: "left-main",
      slot: "left",
    });

    this._leftTabs = tabs;
    this._leftPanes = panes;
    this._activateLeftTab = activate;
  }

  // --- Right pane ---------------------------------------------------------
  initRightTabs() {
    if (this._rightTabsInit) return;
    this._rightTabsInit = true;

    const { tabs, panes, activate } = this._initTabGroup({
      groupName: "right-main",
      slot: "right",
    });

    this._rightTabs = tabs;
    this._rightPanes = panes;
    this._activateRightTab = activate;
  }

  // Opens the tab with this id of PANES. The promise resolves after the pane is
  // mounted, so that the pane hears an event that the caller emits next.
  // It resolves to null if no such tab exists, as in an instance with fewer panes.
  activate(id) {
    const slot = this._tabSlot.get(id);
    const activate = (slot === "left") ? this._activateLeftTab : this._activateRightTab;
    if (!slot || !activate) return Promise.resolve(null);

    return activate(`tab-${id}`);
  }

  // --- Slot that is not on the page ---------------------------------------
  // The layout takes a slot off the page when the other slot has the full size.
  // The pane of that slot is suspended, as a tab change does it.
  suspendSlot(slot) {
    const paneId = this._activePaneId[slot];
    if (!paneId) return Promise.resolve();

    // An activation that is in progress sees the new number and stops.
    this._activateSeq[slot]++;
    this._activePaneId[slot] = null;

    this._slotSuspend[slot] = this._deactivatePane(slot, paneId);
    return this._slotSuspend[slot];
  }

  // Opens the tab of the slot again. It does nothing when the slot has an active pane.
  async resumeSlot(slot) {
    await this._slotSuspend[slot];
    if (this._activePaneId[slot]) return null;

    const tabs = (slot === "left") ? this._leftTabs : this._rightTabs;
    const activate = (slot === "left") ? this._activateLeftTab : this._activateRightTab;

    const tab = tabs.find(b => b.classList.contains("active"));
    return tab ? activate?.(tab) : null;
  }
}

export const panes = new PaneManager();
panes.setBus(bus);
export default panes;
