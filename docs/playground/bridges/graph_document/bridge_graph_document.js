import queries from "@core/queries.js";
import panes from "@core/panes.js";
import { bus } from "@core/events.js";
import { PATHS } from "@rdf/config.js";
import { fillTemplate, asLiteral } from "@rdf/sparql.js";
import { fetchText } from "@core/fetch.js";
import { mountTemplate } from "@core/dom.js";

const BRIDGE_CSS = new URL("./bridge_graph_document.css", import.meta.url);

const CFG = {
  qNodeToDoc: PATHS.q.bridge_nodeToDoc,
  qDocToGraph: PATHS.q.bridge_docToGraph,
  qDocLinkIndex: PATHS.q.read_docLinkIndex,

  // The tabs that the bridge opens, by their id in PANES of core/app.config.js
  docTab: "document",
  graphTab: "tree",

  // UX
  autoShowDoc: true,
  autoShowGraph: true,

  // Graph overlay class to apply when doc drives graph highlighting
  graphCls: "doc-hit",

  graphLinkCls: "has-doclink",
};

let _docLinkIndex = {
  rows: [],
  byNode: new Map(), // iri -> [link,...]
  byDoc: new Map(),  // docPath -> [link,...]
  nodeIds: [],
};

let _bridgeInit = false;

// --- helpers ---------------------------------------------------------------

async function mountBridgeCss() {
  // rootEl can be any existing element; mountTemplate won't modify it if templateUrl is null.
  const root = document.documentElement || document.body;
  await mountTemplate(root, {
    templateUrl: null,
    cssUrl: BRIDGE_CSS.href,
  });
}

function cellValue(x) {
  if (x == null) return null;
  if (typeof x === "object" && "value" in x) return x.value;
  return x;
}

function firstNonNull(obj, keys) {
  for (const k of keys) {
    const v = obj?.[k];
    const vv = cellValue(v);
    if (vv != null && String(vv).trim() !== "") return vv;
  }
  return null;
}

async function loadQueryText(path) {
  return fetchText(path);
}

// Each parameter of the two link templates is a string literal.
function substTemplate(tmpl, vars) {
  const params = {};
  for (const [k, v] of Object.entries(vars)) params[k] = asLiteral(String(v ?? ""));
  return fillTemplate(tmpl, params);
}

async function runSelectQueryText(qText, source = "bridge:inline") {
  const res = await queries.runText(qText, { source });
  return res?.rows ?? [];
}

async function showDocTab() {
  if (!CFG.autoShowDoc) return null;
  return panes.activate(CFG.docTab);
}

function normalizeDocPathish(x) {
  return String(x ?? "")
    .trim()
    .replace(/\\/g, "/")
    .replace(/^https?:\/\/[^/]+/i, "")
    .replace(/^\/+/, "")
    .replace(/^\.\//, "");
}

async function emitDocHighlightAfterOpen(path, highlightPayload) {
  await showDocTab();

  if (!path) {
    if (highlightPayload) {
      bus.emit("doc:highlight", {
        ...highlightPayload,
        add: false,
        scroll: true,
      });
    }
    return;
  }

  if (!highlightPayload) {
    bus.emit("doc:open", { path });
    return;
  }

  const wanted = normalizeDocPathish(path);
  let off = null;

  const onLoaded = (ev) => {
    const loadedPath = normalizeDocPathish(ev?.detail?.path || "");
    if (wanted && loadedPath && loadedPath !== wanted) return;

    try { if (typeof off === "function") off(); } catch {}

    const run = () => {
      bus.emit("doc:highlight", {
        ...highlightPayload,
        add: false,
        scroll: true,
      });
    };

    if (typeof queueMicrotask === "function") queueMicrotask(run);
    else setTimeout(run, 0);
  };

  off = bus.on("doc:loaded", onLoaded);
  bus.emit("doc:open", { path });
}

// Resolves after the graph pane is mounted, so that the pane hears the next event.
async function showGraphTab() {
  if (!CFG.autoShowGraph) return null;
  return panes.activate(CFG.graphTab);
}

function pushMap(map, k, v) {
  const key = String(k);
  let arr = map.get(key);
  if (!arr) map.set(key, (arr = []));
  arr.push(v);
}

function normalizeDocLinkRow(r) {
  // Be tolerant about column names coming back from SPARQL
  const iri =
    firstNonNull(r, ["iri", "node", "s", "id", "nodeIRI", "hitIRI"]);
  const docPath =
    firstNonNull(r, ["docPath", "path", "doc", "file", "md"]);

  if (!iri || !docPath) return null;

  const selector = firstNonNull(r, ["selector", "css", "querySelector"]);
  const headingId = firstNonNull(r, ["headingId", "heading", "hid"]);
  const tag = firstNonNull(r, ["tag", "docTag"]);
  const text = firstNonNull(r, ["text", "needle"]);
  const key = firstNonNull(r, ["key", "hitKey", "linkKey"]);

  return {
    iri: String(iri),
    docPath: String(docPath),
    selector: selector != null ? String(selector) : null,
    headingId: headingId != null ? String(headingId) : null,
    tag: tag != null ? String(tag) : null,
    text: text != null ? String(text) : null,
    key: key != null ? String(key) : null,
  };
}

async function refreshDocLinkIndex({ applyToGraph = true } = {}) {
  await queries.init();

  let rows = [];
  try {
    const q = await loadQueryText(CFG.qDocLinkIndex);
    rows = await runSelectQueryText(q, CFG.qDocLinkIndex);
  } catch (e) {
    console.warn("[bridge] docLinkIndex query not available or failed:", e);
    rows = [];
  }

  const norm = rows.map(normalizeDocLinkRow).filter(Boolean);

  const byNode = new Map();
  const byDoc = new Map();

  for (const link of norm) {
    pushMap(byNode, link.iri, link);
    pushMap(byDoc, link.docPath, link);
  }

  const nodeIds = Array.from(byNode.keys());

  _docLinkIndex = { rows: norm, byNode, byDoc, nodeIds };

  // (A) decorate graph nodes that have at least one link
  if (applyToGraph) {
    applyDocLinkMarkersToGraph();
  }

  return _docLinkIndex;
}

function applyDocLinkMarkersToGraph() {
  const ids = _docLinkIndex?.nodeIds || [];
  if (!ids.length) return;

  bus.emit("graph:highlight", {
    iris: ids,
    cls: CFG.graphLinkCls,
    replace: true,
  });
}

// --- mapping: graph -> doc -------------------------------------------------

async function onGraphNodeDblClick(ev) {
  const d = ev?.detail || {};
  const iri = d.iri || null;
  if (!iri) return;

  // Ensure query infra
  await queries.init();

  let rows = [];
  try {
    const tmpl = await loadQueryText(CFG.qNodeToDoc);
    const q = substTemplate(tmpl, {
      IRI: String(iri),
      LABEL: String(d.label ?? ""),
      KIND: String(d.kind ?? ""),
      TYPE_IRI: String(d.typeIri ?? ""),
    });
    rows = await runSelectQueryText(q, CFG.qNodeToDoc);
  } catch (e) {
    console.warn("[bridge] node->doc query not available or failed; falling back to heuristic.", e);
  }

  // Interpret first row (flexible schema)
  const r0 =
    rows[0] ||
    (_docLinkIndex?.byNode?.get?.(String(iri))?.[0] ?? {}) ||
    {};
  const path =
    firstNonNull(r0, ["path", "docPath", "doc", "md", "file"]) || null;

  const selector = firstNonNull(r0, ["selector", "css", "querySelector"]);
  const headingId = firstNonNull(r0, ["headingId", "heading", "hid"]);
  const tag = firstNonNull(r0, ["tag", "docTag"]);
  const text = firstNonNull(r0, ["text", "needle"]);
  const docKey = firstNonNull(r0, ["key", "hitKey", "linkKey"]);
  const key = docKey;

  // Then highlight something (prefer explicit targets; fallback to tag from IRI fragment)

  const fallbackTag = (() => {
    const s = String(iri);
    const frag = s.includes("#") ? s.split("#").pop() : s.split("/").pop();
    return frag && frag.length < 80 ? frag : null;
  })();

  const highlightPayload =
    docKey ? { docKey, key: docKey } :
      selector ? { selector, key: key ?? selector } :
        headingId ? { headingId, key: key ?? headingId } :
          tag ? { tag, key: key ?? tag } :
            text ? { text, key: key ?? text } :
              fallbackTag ? { docKey: fallbackTag, key: fallbackTag } :
                null;

  await emitDocHighlightAfterOpen(path, highlightPayload);

}

// --- mapping: doc -> graph -------------------------------------------------

async function onDocHitDblClick(ev) {
  const d = ev?.detail || {};
  const key = d.key || null;
  const tag = d.tag || null;
  const text = d.text || "";
  const docPath = d.docPath || null;

  await queries.init();

  let rows = [];
  try {
    const tmpl = await loadQueryText(CFG.qDocToGraph);
    const q = substTemplate(tmpl, {
      KEY: String(key ?? ""),
      TAG: String(tag ?? ""),
      TEXT: String(text ?? ""),
      DOC_PATH: String(docPath ?? ""),
    });
    rows = await runSelectQueryText(q, CFG.qDocToGraph);
  } catch (e) {
    console.warn("[bridge] doc->graph query not available or failed; falling back to heuristic.", e);
  }

  // Accept flexible result shapes:
  // - { s: <iri> } OR { iri: <iri> } OR { node: <iri> } OR { id: <iri> }
  const ids = rows
    .map(r => firstNonNull(r, ["s", "iri", "node", "id", "nodeIRI", "hitIRI"]))
    .filter(Boolean)
    .map(String);

  // Fallback heuristic: if tag looks like a full IRI, try highlighting it directly.
  if (!ids.length && tag && /^https?:\/\//i.test(tag)) ids.push(String(tag));

  if (!ids.length) return;

  await showGraphTab();
  bus.emit("graph:highlight", { iris: ids, cls: CFG.graphCls, replace: true, show: true });
}

// --- init ------------------------------------------------------------------

export async function initBridgeGraphDocument() {
  if (_bridgeInit) return;
  _bridgeInit = true;

  await mountBridgeCss();

  // Make sure query infra is ready (safe even if boot already did it)
  await queries.init();

  bus.on("graph:nodeDblClick", onGraphNodeDblClick);
  bus.on("doc:hitDblClick", onDocHitDblClick);
  bus.on("right:tab", (ev) => {
    // Each tab that opens the graph pane names the view "graph" in its parameters.
    if (ev?.detail?.view !== "graph") return;

    applyDocLinkMarkersToGraph();
  });

  await refreshDocLinkIndex({ applyToGraph: true });
}
