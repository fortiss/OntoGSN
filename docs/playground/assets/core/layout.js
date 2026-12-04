// assets/core/layout.js
// The layout of the shell: the share of the two slots, and the full size of one slot.
// The style sheet reads the variable --split and the attribute data-max of the shell.

import { bus } from "@core/events.js";
import panes from "@core/panes.js";

const K_SPLIT = "ontogsn.layout.split";

const SPLIT_DEFAULT = 0.5;
const SPLIT_STEP = 0.02;

let _shell = null;
let _divider = null;
let _maxButtons = [];

let _max = null;   // the slot at full size: "left", "right" or null
let _drag = null;  // the geometry of the shell during a drag

// --- share of the two slots ---

// The slots stand side by side on a wide window, and one above the other on a narrow window.
function isStacked() {
  return getComputedStyle(_shell).flexDirection === "column";
}

// The space that the two slots share: the shell without its padding and without the divider.
function measure() {
  const stacked = isStacked();
  const cs = getComputedStyle(_shell);
  const rect = _shell.getBoundingClientRect();

  const start = stacked
    ? rect.top + parseFloat(cs.paddingTop)
    : rect.left + parseFloat(cs.paddingLeft);
  const end = stacked
    ? rect.bottom - parseFloat(cs.paddingBottom)
    : rect.right - parseFloat(cs.paddingRight);

  const dividerSize = stacked ? _divider.offsetHeight : _divider.offsetWidth;
  const size = Math.max(1, end - start - dividerSize);

  // Each slot keeps the minimum size that the style sheet names.
  const slotMin = parseFloat(cs.getPropertyValue("--slot-min")) || 0;
  const min = Math.min(SPLIT_DEFAULT, slotMin / size);

  return { stacked, start, size, min, max: 1 - min };
}

// The share that the page shows. It can differ from --split when a slot is at its minimum size.
function currentSplit(m) {
  const rect = _shell.querySelector('[data-slot="left"]').getBoundingClientRect();
  return (m.stacked ? rect.height : rect.width) / m.size;
}

function applySplit(split) {
  _shell.style.setProperty("--split", split.toFixed(4));
  _divider.setAttribute("aria-valuenow", String(Math.round(split * 100)));
}

function loadSplit() {
  try {
    const split = parseFloat(localStorage.getItem(K_SPLIT));
    if (Number.isFinite(split) && split > 0 && split < 1) return split;
  } catch {}
  return SPLIT_DEFAULT;
}

function saveSplit() {
  try {
    localStorage.setItem(K_SPLIT, _shell.style.getPropertyValue("--split"));
  } catch {}
}

function setSplit(split, m, { save = true } = {}) {
  applySplit(Math.min(m.max, Math.max(m.min, split)));
  if (save) saveSplit();
}

function syncOrientation() {
  _divider.setAttribute("aria-orientation", isStacked() ? "horizontal" : "vertical");
}

// --- divider: pointer and keys ---

function onPointerDown(ev) {
  if (ev.button !== 0) return;

  const m = measure();
  const rect = _divider.getBoundingClientRect();

  // Keep the point of the divider that the user took under the pointer.
  const grab = m.stacked ? ev.clientY - rect.top : ev.clientX - rect.left;

  _drag = { ...m, grab };
  _divider.setPointerCapture(ev.pointerId);
  _shell.classList.add("is-resizing");
}

function onPointerMove(ev) {
  if (!_drag) return;

  const pos = _drag.stacked ? ev.clientY : ev.clientX;
  setSplit((pos - _drag.grab - _drag.start) / _drag.size, _drag, { save: false });
}

function onPointerEnd() {
  if (!_drag) return;

  _drag = null;
  _shell.classList.remove("is-resizing");
  saveSplit();
}

function onDividerKey(ev) {
  const m = measure();
  const back = m.stacked ? "ArrowUp" : "ArrowLeft";
  const forward = m.stacked ? "ArrowDown" : "ArrowRight";

  let split = null;
  if (ev.key === back) split = currentSplit(m) - SPLIT_STEP;
  else if (ev.key === forward) split = currentSplit(m) + SPLIT_STEP;
  else if (ev.key === "Home") split = m.min;
  else if (ev.key === "End") split = m.max;
  else if (ev.key === "Enter") split = SPLIT_DEFAULT;
  else return;

  ev.preventDefault();
  setSplit(split, m);
}

function resetSplit() {
  setSplit(SPLIT_DEFAULT, measure());
}

// --- full size of one slot ---

function otherSlot(slot) {
  return slot === "left" ? "right" : "left";
}

function syncMaxButtons() {
  for (const btn of _maxButtons) {
    const slot = btn.dataset.layoutMax;
    const on = _max === slot;
    const label = on ? "Show the two panes" : `Show the ${slot} pane at full size`;

    btn.setAttribute("aria-pressed", String(on));
    btn.setAttribute("aria-label", label);
    btn.title = label;
  }
}

// The slot that leaves the page suspends its pane, as a tab change does.
export function maximize(slot) {
  if (!_shell || (slot !== "left" && slot !== "right")) return;
  if (_max === slot) return;
  if (_max) restore();

  _max = slot;
  _shell.dataset.max = slot;
  syncMaxButtons();

  void panes.suspendSlot(otherSlot(slot));
}

export function restore() {
  if (!_shell || !_max) return;

  const hidden = otherSlot(_max);
  _max = null;
  delete _shell.dataset.max;
  syncMaxButtons();

  void panes.resumeSlot(hidden);
}

function onMaxClick(ev) {
  const slot = ev.currentTarget.dataset.layoutMax;
  if (_max === slot) restore();
  else maximize(slot);
}

function onKeyDown(ev) {
  if (ev.key !== "Escape" || !_max || ev.defaultPrevented) return;

  // A field uses the Escape key for its own purpose, for example the terminal.
  const target = ev.target instanceof Element ? ev.target : null;
  if (target?.closest("input, textarea, select, [contenteditable]")) return;

  restore();
}

// A tab that opens in the slot that is not on the page ends the full size.
// The bridge opens such a tab when a double-click asks for the other pane.
function onPaneTab(ev) {
  const slot = ev?.detail?.slot;
  if (_max && slot && slot !== _max) restore();
}

// --- init ---

export function initLayout() {
  if (_shell) return;

  const shell = document.getElementById("shell");
  const divider = document.getElementById("shellDivider");
  if (!shell || !divider) {
    console.warn("[layout] #shell or #shellDivider not found");
    return;
  }

  _shell = shell;
  _divider = divider;
  _maxButtons = Array.from(shell.querySelectorAll("[data-layout-max]"));

  // The style sheet keeps the minimum size of each slot, so the stored share needs no check here.
  applySplit(loadSplit());
  syncOrientation();
  syncMaxButtons();

  _divider.addEventListener("pointerdown", onPointerDown);
  _divider.addEventListener("pointermove", onPointerMove);
  _divider.addEventListener("pointerup", onPointerEnd);
  _divider.addEventListener("pointercancel", onPointerEnd);
  _divider.addEventListener("lostpointercapture", onPointerEnd);
  _divider.addEventListener("keydown", onDividerKey);
  _divider.addEventListener("dblclick", resetSplit);

  for (const btn of _maxButtons) btn.addEventListener("click", onMaxClick);

  document.addEventListener("keydown", onKeyDown);
  window.addEventListener("resize", syncOrientation);

  bus.on("pane:tab", onPaneTab);
}
