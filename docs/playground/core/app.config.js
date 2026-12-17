// The configuration of the Playground: its name, its link back to the website and its panes.
// boot.js reads it, and PaneManager builds the tab buttons and the pane root elements
// from PANES. This is the Playground version of core/app.config.js of the Workbench, and
// playground_sync.py of OntoGSN does not overwrite it.

export const APP = {
  // The second word of the name. The page title is "OntoGSN <name>".
  name: "Playground",

  // An optional link in the application bar: { href, label }.
  link: { href: "../", label: "OntoGSN website" },

  // The development flag. true: fetchText() reads each file from the network, so an
  // edited query, template or data file shows with no hard reload. false, or no value:
  // the HTTP cache of the browser answers.
  dev: false,
};

// One entry for each tab, in the order of the tab strip.
//
//   id         the identifier of the tab. The button has the element id "tab-<id>".
//   slot       "left" or "right"
//   label      the text of the tab button
//   icon       the content of an SVG icon with the view box 0 0 24 24. The tab then
//              shows the icon, and the label is its name.
//   pane       the element id of the pane root. Two tabs can open the same pane.
//   module     the pane module, through an alias of the import map
//   cache      false: PaneManager unmounts the pane when the user leaves it
//   active     true: the tab that is open at the start, one for each slot
//   rootClass  a class for the pane root
//   params     the parameters of the tab. The pane receives them in the payload:
//              view, query, module (the IRI of a gsn:Module), docQuery, docVar.
export const PANES = [
  // --- left slot: tools and text ---
  {
    id: "welcome", slot: "left", label: "Welcome", active: true,
    pane: "doc-root", module: "@panes/document/document.js",
    params: { docQuery: "@data/queries/read_welcomeDoc.sparql", docVar: "doc" },
  },
  {
    id: "table", slot: "left", label: "Table",
    pane: "table-root", module: "@panes/table/table.js",
  },
  {
    id: "checklist", slot: "left", label: "Checklist",
    pane: "checklist-root", module: "@panes/checklist/checklist.js",
  },
  {
    id: "editor", slot: "left", label: "Editor",
    pane: "editor-root", module: "@panes/editor/editor.js",
  },
  {
    id: "document", slot: "left", label: "Document",
    pane: "doc-root", module: "@panes/document/document.js",
    params: { docQuery: "@data/queries/read_document.sparql", docVar: "doc" },
  },
  {
    id: "code", slot: "left", label: "Code",
    pane: "code-root", module: "@panes/code/code.js",
  },
  {
    id: "converter", slot: "left", label: "Converter",
    pane: "converter-root", module: "@panes/converter/converter.js",
  },
  {
    id: "chat", slot: "left", label: "Chat",
    pane: "chat-root", module: "@panes/chat/chat.js",
  },
  {
    id: "settings", slot: "left", label: "Settings",
    icon: '<path d="M4 7h10M18 7h2M4 17h2M10 17h10"></path>' +
          '<circle cx="16" cy="7" r="2"></circle><circle cx="8" cy="17" r="2"></circle>',
    pane: "settings-root", module: "@panes/settings/settings.js",
  },

  // --- right slot: visual views ---
  {
    id: "tree", slot: "right", label: "Tree", active: true,
    pane: "graph-root", module: "@panes/graph/graph.js", cache: false, rootClass: "gsn-host",
    params: {
      view: "graph",
      query: "@data/queries/visualize_graph.sparql",
      module: "https://w3id.org/OntoGSN/cases/ACT-FAST-robust-llm#M1",
    },
  },
  {
    id: "layers", slot: "right", label: "Layer",
    pane: "layers-root", module: "@panes/layers/layers.js",
    params: { view: "layers" },
  },
  {
    id: "model", slot: "right", label: "Model",
    pane: "model-root", module: "@panes/model/model.js",
    params: { view: "model", query: "@data/queries/read_carLoadWeight.sparql" },
  },
  {
    id: "audit", slot: "right", label: "Audit",
    pane: "audit-root", module: "@panes/audit/audit.js",
  },
];
