// assets/panes/model/model.controller.js
import app from "@core/queries.js";
import panes from "@core/panes.js";
import { mountTemplate, resolveEl } from "@core/utils.js";
import { bus } from "@core/events.js";

import { ensureCarConfig } from "./model.carConfig.js";
import { createCarScene } from "./model.scene.js";
import { EX } from "./model.constants.js";
import {
  ensureModelQueriesCached,
  setLoadActive,
  getOverloadedQueryTextPromise,
  getCarLoadWeightQueryTextPromise,
  getOverloadStateQueryTextPromise
} from "./model.queries.js";

const HTML = new URL("./model.html", import.meta.url);
const CSS  = new URL("./model.css",  import.meta.url);

let offOverload = null;
let overloadEventListener = null;
let currentSceneCtl = null;
let syncFromStore = null;

// ---------------------------------------------------------------------------
// Main render
// ---------------------------------------------------------------------------

export async function renderModelView({ mount = null } = {}) {
  const host =
    mount ??
    panes.getRightPane?.("model") ??
    "#model-root";

  const rootEl = resolveEl(host, { name: "renderModelView: mount", required: true });
  if (!rootEl) throw new Error(`Model view: mount host not found`);

  if (app?.graphCtl && typeof app.graphCtl.destroy === "function") {
    app.graphCtl.destroy();
    app.graphCtl = null;
  }

  await mountTemplate(rootEl, { templateUrl: HTML, cssUrl: CSS });
  ensureModelQueriesCached();

  const overloadWarningEl = rootEl.querySelector("#overload-warning");
  const loadCurrentEl     = rootEl.querySelector("#load-current");
  const loadMaxEl         = rootEl.querySelector("#load-max");

  if (currentSceneCtl?.destroy) {
    currentSceneCtl.destroy();
    currentSceneCtl = null;
  }

  const cfg = await ensureCarConfig({ root: rootEl });
  const sceneCtl = createCarScene(cfg, { root: rootEl });
  currentSceneCtl = sceneCtl;

  // Register controller
  app.graphCtl = sceneCtl;
  const _destroy = sceneCtl.destroy?.bind(sceneCtl);
  sceneCtl.destroy = () => {
    offOverload?.();
    offOverload = null;
    _destroy?.();
  };

  panes.setRightController("model", sceneCtl);

  // Wire up toggles + overloaded rule checkbox
  const boxToggle     = rootEl.querySelector("#toggle-roof-box");
  const luggageToggle = rootEl.querySelector("#toggle-roof-luggage");

  // The store holds which loads are active.
  function readActiveLoads() {
    const active = new Set();
    if (!app?.store) return active;
    try {
      const res = app.store.query(
        `PREFIX ex: <${EX}> SELECT ?key WHERE { ?load ex:uiToggleKey ?key ; ex:isActive true . }`
      );
      for (const b of res) {
        const key = b.get("key");
        if (key) active.add(key.value);
      }
    } catch (err) {
      console.error("Failed to read the active loads:", err);
    }
    return active;
  }

  // The overload rule is on when its state query returns a row, as in the graph pane.
  async function overloadRuleIsOn() {
    if (!app?.store) return false;
    try {
      const queryText = await getOverloadStateQueryTextPromise();
      return Array.from(app.store.query(queryText)).length > 0;
    } catch (err) {
      console.error("Failed to read the state of the overload rule:", err);
      return false;
    }
  }

  function updateLoadInfo(current, max) {
    if (!loadCurrentEl || !loadMaxEl) return;
    loadCurrentEl.textContent = current != null ? current.toFixed(1) : "–";
    loadMaxEl.textContent     = max != null ? max.toFixed(1) : "–";
  }

  async function refreshLoadInfo() {
    if (!app?.store) return;

    try {
      const queryText = await getCarLoadWeightQueryTextPromise();
      const res = app.store.query(queryText);

      let current = 0;
      let max = null;

      for (const bindings of res) {
        const cl = bindings.get("currentLoadWeight") || bindings.get("?currentLoadWeight");
        const ml = bindings.get("maxLoadWeight") || bindings.get("?maxLoadWeight");

        if (cl?.termType === "Literal") current = parseFloat(cl.value);
        if (ml?.termType === "Literal") max = parseFloat(ml.value);
        break;
      }

      updateLoadInfo(current, max);
    } catch (err) {
      console.error("Failed to read car load weights:", err);
      updateLoadInfo(null, null);
    }
  }

  if (sceneCtl && boxToggle && typeof sceneCtl.setBoxVisible === "function") {
    boxToggle.addEventListener("change", async () => {
      sceneCtl.setBoxVisible(boxToggle.checked);
      await setLoadActive("Box", boxToggle.checked);
      await refreshLoadInfo();
    });
  }

  if (sceneCtl && luggageToggle && typeof sceneCtl.setLuggageVisible === "function") {
    luggageToggle.addEventListener("change", async () => {
      sceneCtl.setLuggageVisible(luggageToggle.checked);
      await setLoadActive("Luggage", luggageToggle.checked);
      await refreshLoadInfo();
    });
  }

  // --- Overload propagation → color car parts ----------------------------
  // The roof toggles follow the store, not the rule. syncFromStore() sets them.

  overloadEventListener = async (ev) => {
    const active = !!ev.detail?.active;
    if (!sceneCtl?.setOverloadedPartsByIri) return;

    if (overloadWarningEl) {
      overloadWarningEl.style.display = active ? "block" : "none";
    }

    if (!active) {
      sceneCtl.setOverloadedPartsByIri([]);
      await refreshLoadInfo();
      return;
    }

    if (!app?.store) return;

    const queryText = await getOverloadedQueryTextPromise();
    const res = app.store.query(queryText);

    const iris = [];
    for (const b of res) {
      for (const [, term] of b) {
        if (term?.termType === "NamedNode") iris.push(term.value);
      }
    }

    console.log("[car overload] IRIs from SPARQL:", iris);
    sceneCtl.setOverloadedPartsByIri(iris);
    await refreshLoadInfo();
  };

  offOverload?.();
  offOverload = bus?.on?.("car:overloadChanged", overloadEventListener) ?? null;

  // --- State from the store ----------------------------------------------

  // The scene stays between visits. The store holds which loads are active and
  // if the overload rule is on, so the pane reads both in mount() and in resume().
  syncFromStore = async () => {
    const activeLoads = readActiveLoads();
    if (boxToggle) boxToggle.checked = activeLoads.has("roofBox");
    if (luggageToggle) luggageToggle.checked = activeLoads.has("roofLuggage");
    sceneCtl.setBoxVisible?.(!!boxToggle?.checked);
    sceneCtl.setLuggageVisible?.(!!luggageToggle?.checked);

    if (await overloadRuleIsOn()) {
      await overloadEventListener({ detail: { active: true } });
      return;
    }

    if (overloadWarningEl) overloadWarningEl.style.display = "none";
    sceneCtl.setOverloadedPartsByIri?.([]);
    await refreshLoadInfo();
  };

  await syncFromStore();
}

// ---------------------------------------------------------------------------
// PaneManager lifecycle (lazy-load safe)
// ---------------------------------------------------------------------------

let _mountedRoot = null;

// The scene is built one time, in mount(). resume() reads the state from the
// store again, because an update can arrive while the pane is hidden.
export async function mount({ root } = {}) {
  _mountedRoot = root ?? resolveEl("#model-root", { required: true, name: "Model pane root" });

  await renderModelView({ mount: _mountedRoot });
  return () => unmount();
}

export async function resume() {
  try {
    await syncFromStore?.();
  } catch (err) {
    console.warn("[model] state read failed:", err);
  }
  try { currentSceneCtl?.fit?.(); } catch {}
}

export async function suspend() {
  // nothing to stop
}

export async function unmount() {
  try { currentSceneCtl?.destroy?.(); } catch {}
  currentSceneCtl = null;

  try { offOverload?.(); } catch {}
  offOverload = null;

  overloadEventListener = null;
  syncFromStore = null;
  _mountedRoot = null;
}