import panes from "@core/panes.js";
import { PATHS } from "@rdf/config.js";
import { shortenIri } from "@rdf/sparql.js";
import { bus } from "@core/events.js";

import { createGraphApp } from "./graph.app.js";

let _app = null;
let _offRightTab = null;

async function ensureApp(rootEl = null, queries = null) {
  if (_app) return _app;

  _app = createGraphApp({
    panes,
    bus,
    queries,
    paths: PATHS,
    labelFn: shortenIri,
  });

  await _app.init({ rootEl });
  return _app;
}

function onRightTab(ev) {
  const d = ev?.detail || {};
  if (d.view !== "graph") return;

  const q = d.query || PATHS.q.visualize;

  // A tab with a module opens the graph of that module. With no module, it opens the whole graph.
  ensureApp()
    .then((app) => (d.module ? app.showModule(d.module) : app.run(q)))
    .catch((err) => console.warn("[graph] right:tab render failed:", err));
}

export async function mount({ root, queries }) {
  await ensureApp(root, queries);

  if (!_offRightTab) {
    _offRightTab = bus.on("right:tab", onRightTab);
  }

  return () => {
    try {
      _offRightTab?.();
    } catch {}
    _offRightTab = null;

    try {
      _app?.destroy?.();
    } catch {}
    _app = null;
  };
}

export async function resume() {
  try {
    _app?.graphCtl?.fit?.();
  } catch {}
}

export async function suspend() {
  // Intentionally left idle. Safe to keep graph dormant while hidden.
}

export async function unmount() {
  try {
    _offRightTab?.();
  } catch {}
  _offRightTab = null;

  try {
    _app?.destroy?.();
  } catch {}
  _app = null;
}