// The Audit pane: one assurance case as a map, with a glance and a detail panel.
// The map needs the width of the page, so the pane takes the full size of its slot.

import { APP } from "@core/app.config.js";
import { fetchText } from "@core/fetch.js";
import { mountTemplate } from "@core/dom.js";
import { maximize, restore } from "@core/layout.js";

import { createAuditView } from "./audit.app.js";

const HTML = new URL("./audit.html", import.meta.url);
const CSS  = new URL("./audit.css", import.meta.url);

// The case that the pane draws: the public example, as its builder wrote it.
const CASE_FILE = "@data/examples/rsc_assurance_case.json";

let _view = null;

// True when this pane set the full size, so that it can end it.
let _tookFullSize = false;

// True when the pane left the page because the other slot took the full size.
let _hiddenByOtherSlot = false;

async function loadCase() {
  return JSON.parse(await fetchText(CASE_FILE));
}

// --- full size ---

function fullSizeSlot() {
  return document.getElementById("shell")?.dataset.max ?? null;
}

// The pane takes the full size each time that it comes on the page.
// The user can go back to the two slots with the button of the slot, or with the Escape key.
function takeFullSize(slot) {
  if (fullSizeSlot() === slot) return;

  maximize(slot);
  _tookFullSize = fullSizeSlot() === slot;
}

// The next tab of the slot gets the two slots back, if the full size is still from this pane.
function endFullSize(slot) {
  if (!_tookFullSize) return;
  _tookFullSize = false;

  if (fullSizeSlot() === slot) restore();
}

// --- PaneManager life cycle ---

export async function mount({ root, slot } = {}) {
  await mountTemplate(root, { templateUrl: HTML, cssUrl: CSS });

  // The view shows its refresh button only with this service. Without the development
  // flag, the cache of the browser answers, and a second read gives the same data.
  const services = APP.dev === true ? { reload: loadCase } : {};

  try {
    _view = createAuditView({ root, data: await loadCase(), services });
  } catch (err) {
    console.error("[audit] the case did not load:", err);
    root.innerHTML = '<p class="empty">The assurance case did not load. The console has the details.</p>';
  }

  takeFullSize(slot);

  return () => {
    _view?.destroy();
    _view = null;
    _tookFullSize = false;
    _hiddenByOtherSlot = false;
  };
}

export function resume({ slot } = {}) {
  // The pane comes back because the user asked for the two slots. It stays in its half.
  if (_hiddenByOtherSlot) {
    _hiddenByOtherSlot = false;
    return;
  }

  takeFullSize(slot);
}

export function suspend({ slot } = {}) {
  const max = fullSizeSlot();
  _hiddenByOtherSlot = max !== null && max !== slot;

  endFullSize(slot);
}

export function unmount() {
  _view?.destroy();
  _view = null;
  _tookFullSize = false;
  _hiddenByOtherSlot = false;
}
