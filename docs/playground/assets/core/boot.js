import panes from "@core/panes.js";
import { initLayout } from "@core/layout.js";

// Without the store, no pane works and the page stays empty. Show the reason on the page.
function showBootError(err) {
  const el = document.createElement("p");
  el.className = "boot-error";
  el.setAttribute("role", "alert");
  el.textContent =
    `The page did not start: ${err?.message || String(err)}\nThe browser console has the details.`;

  const shell = document.getElementById("shell");
  if (shell) shell.before(el);
  else document.body.prepend(el);
}

async function boot() {
  // The layout needs no store. The divider and the full size also work when the store fails.
  initLayout();

  try {
    // The store module loads Oxigraph from the network. With a dynamic import,
    // a failed download reaches the catch block below.
    const { default: queries } = await import("@core/queries.js");
    await queries.init();

    panes.setContext({ queries });

    panes.registerPane("left", "checklist-root",  () => import("@panes/checklist/checklist.js"));
    panes.registerPane("left", "settings-root",   () => import("@panes/settings/settings.js"));
    panes.registerPane("left", "editor-root",     () => import("@panes/editor/editor.js"));
    panes.registerPane("left", "results",         () => import("@panes/table/table.js"));
    panes.registerPane("left", "doc-root",        () => import("@panes/document/document.js"));
    panes.registerPane("left", "converter-root",  () => import("@panes/converter/converter.js"));
    panes.registerPane("left", "code-root",       () => import("@panes/code/code.js"));
    panes.registerPane("left", "chat-root",       () => import("@panes/chat/chat.js"));

    panes.registerPane("right", "graph-root",     () => import("@panes/graph/graph.js"), { cache: false });
    panes.registerPane("right", "layers-root",    () => import("@panes/layers/layers.js"));
    panes.registerPane("right", "model-root",     () => import("@panes/model/model.js"));

    const { initBridgeGraphDocument } = await import("@bridges/graph_document/bridge_graph_document.js");
    await initBridgeGraphDocument();

    panes.initLeftTabs();
    panes.initRightTabs();
  } catch (e) {
    console.error("[boot] failed:", e);
    showBootError(e);
  }
}

if (document.readyState === "loading") {
  window.addEventListener("DOMContentLoaded", boot, { once: true });
} else {
  boot();
}