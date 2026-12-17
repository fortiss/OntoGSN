import panes from "@core/panes.js";
import { initLayout } from "@core/layout.js";
import { APP, PANES } from "@core/app.config.js";

// The name of this instance in the page title and in the application bar, and an optional link.
function applyAppConfig({ name, link } = {}) {
  if (name) {
    document.title = `OntoGSN ${name}`;
    const part = document.querySelector(".app-bar .app-name-part");
    if (part) part.textContent = name;
  }

  if (link?.href) {
    const a = document.createElement("a");
    a.className = "app-link";
    a.href = link.href;
    a.textContent = link.label || link.href;
    document.querySelector(".app-bar h1")?.after(a);
  }
}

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
  // The shell needs no store. The tabs, the divider and the full size also show when the store fails.
  applyAppConfig(APP);
  panes.build(PANES);
  initLayout();

  try {
    // The store module loads Oxigraph and its WebAssembly file. With a dynamic import,
    // a failed load reaches the catch block below.
    const { default: queries } = await import("@core/queries.js");
    await queries.init();

    panes.setContext({ queries });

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