import { APP } from "@core/app.config.js";

// --- Catalog ----------------------------------------------------------------

// Each event of the bus, with its payload, its emitter and its listeners.
//
// The namespace of a name is the owner of the event. The owner is the pane or the
// core module that emits a notification ("graph:nodeDblClick"), or that receives
// a command ("graph:highlight", "doc:open").
// An element of the store is in the key `iri`, and a list of elements in `iris`.
//
// To add an event, add its entry here. With APP.dev, the bus writes a warning for
// a name that is not in the catalog.
//
// One event is not on the bus: core/dark_mode.js sends "ontogsn:theme" with
// { theme } on window, and panes/model listens.
export const EVENTS = {
  // --- core ---
  "left:tab": {
    payload: "{ slot, tabId, paneId, view, label, query, module, docQuery, docVar }",
    emitter: "core/panes.js",
    listeners: ["panes/document", "panes/chat", "panes/terminal"],
  },
  "right:tab": {
    payload: "the payload of left:tab",
    emitter: "core/panes.js",
    listeners: ["panes/graph", "bridges/graph_document"],
  },
  "pane:tab": {
    payload: "the payload of left:tab",
    emitter: "core/panes.js",
    listeners: ["core/layout.js"],
  },
  "store:changed": {
    payload: "{ source }, the path of the query file or a name such as \"inline\"",
    emitter: "core/queries.js",
    listeners: ["panes/graph", "panes/table", "panes/layers", "panes/checklist"],
  },

  // --- graph pane ---
  "graph:nodeDblClick": {
    payload: "{ iri, label, kind, typeIri }",
    emitter: "panes/graph",
    listeners: ["bridges/graph_document"],
  },
  "graph:contextClick": {
    payload: "{ iri, label }",
    emitter: "panes/graph",
    listeners: ["panes/graph"],
  },
  "graph:defeaterClick": {
    payload: "{ iri, label }",
    emitter: "panes/graph",
    listeners: ["panes/graph"],
  },
  "graph:highlight": {
    payload: "{ iris, cls, replace, show }",
    emitter: "bridges/graph_document",
    listeners: ["panes/graph"],
  },

  // The graph template names this event in data-event of the rule "Overloaded car".
  "car:overloadChanged": {
    payload: "{ active }",
    emitter: "panes/graph",
    listeners: ["panes/model"],
  },

  // --- document pane ---
  "doc:open": {
    payload: "{ path } or { queryPath, varHint }",
    emitter: "bridges/graph_document, panes/terminal",
    listeners: ["panes/document"],
  },
  "doc:highlight": {
    payload: "{ docKey | selector | headingId | tag | text, key, add, scroll }",
    emitter: "bridges/graph_document",
    listeners: ["panes/document"],
  },
  "doc:loaded": {
    payload: "{ path, mode, queryPath, varHint }",
    emitter: "panes/document",
    listeners: ["bridges/graph_document"],
  },
  "doc:hitDblClick": {
    payload: "{ key, tag, text, docPath }",
    emitter: "panes/document",
    listeners: ["bridges/graph_document"],
  },

  // --- checklist pane ---
  "checklist:select": {
    payload: "{ iri }",
    emitter: "panes/checklist",
    listeners: ["panes/code"],
  },
};

// --- Bus --------------------------------------------------------------------

const DEV = APP.dev === true;
const _warned = new Set();

function checkName(type) {
  if (!DEV || type in EVENTS || _warned.has(type)) return;
  _warned.add(type);
  console.warn(`[bus] The event "${type}" is not in the catalog of core/events.js.`);
}

function createEventBus() {
  const target = new EventTarget();

  function on(type, handler, options) {
    checkName(type);
    target.addEventListener(type, handler, options);
    return () => target.removeEventListener(type, handler, options);
  }

  function off(type, handler, options) {
    target.removeEventListener(type, handler, options);
  }

  function emit(type, detail) {
    checkName(type);
    target.dispatchEvent(new CustomEvent(type, { detail }));
  }

  function once(type, handler) {
    const offFn = on(type, (e) => {
      offFn();
      handler(e);
    });
    return offFn;
  }

  return { on, off, once, emit, _target: target };
}

export const bus = createEventBus();
