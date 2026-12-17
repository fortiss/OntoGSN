import { fetchText, ensureCss } from "@core/fetch.js";

// The functions that work on the page: a template, an element, HTML text, a file of the user.

// --- Templates ------------------------------------------------------------

// Load an HTML file and return a new DocumentFragment for each call.
async function loadTemplate(url) {
  const html = await fetchText(url);
  const tpl = document.createElement("template");
  tpl.innerHTML = html.trim();
  return tpl.content.cloneNode(true);
}

// Link the style sheets of a pane, and put its template into the root element.
// With no templateUrl, the call links the style sheets only.
export async function mountTemplate(rootEl, {
  templateUrl = null,
  cssUrl = null,
  replace = true
} = {}) {
  if (!rootEl) return null;

  if (cssUrl) {
    const arr = Array.isArray(cssUrl) ? cssUrl : [cssUrl];
    for (const u of arr) ensureCss(u);
  }

  if (!templateUrl) return rootEl;

  const frag = await loadTemplate(templateUrl);
  if (replace) rootEl.replaceChildren(frag);
  else rootEl.appendChild(frag);

  return rootEl;
}

// --- Elements -------------------------------------------------------------

// An element, or the element that a selector names. A missing element is an error,
// unless `required` is false.
export function resolveEl(mount, { root = document, required = true, name = "mount" } = {}) {
  const rootEl = (typeof root === "string") ? document.querySelector(root) : root;
  const el = (typeof mount === "string") ? rootEl?.querySelector(mount) : mount;

  if (!el && required) {
    const where = rootEl ? "" : " (root not found)";
    throw new Error(`${name}: ${typeof mount === "string" ? `"${mount}"` : "(element)"} not found${where}`);
  }
  return el;
}

// The first element that one of the selectors names, or null.
export function firstEl(selectors, { root = document } = {}) {
  const rootEl = (typeof root === "string") ? document.querySelector(root) : root;
  for (const sel of selectors) {
    const el = (typeof sel === "string") ? rootEl?.querySelector(sel) : sel;
    if (el) return el;
  }
  return null;
}

// --- HTML text ------------------------------------------------------------

export function escapeHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[c]));
}

// --- Files of the user ----------------------------------------------------

// Save a text as a file through the download of the browser.
export function downloadText(filename, text, { mime = "text/plain" } = {}) {
  const blob = new Blob([text], { type: mime });
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement("a");
  a.href = url;
  a.download = filename;

  (document.body ?? document.documentElement).appendChild(a);
  a.click();
  a.remove();

  setTimeout(() => URL.revokeObjectURL(url), 0);
}

// Read a file that the user selected.
export function readFileText(file, { encoding = "utf-8" } = {}) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(reader.error ?? new Error("FileReader error"));
    reader.onload  = () => resolve(String(reader.result ?? ""));
    reader.readAsText(file, encoding);
  });
}
