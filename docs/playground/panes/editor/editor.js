import { fetchText } from "@core/fetch.js";
import { mountTemplate, resolveEl } from "@core/dom.js";
import { turtleEscapeLiteral } from "@rdf/sparql.js";

// module-relative URLs (works on localhost + GH Pages)
const HTML = new URL("./editor.html", import.meta.url);
const CSS  = new URL("./editor.css",  import.meta.url);

// --- module state ------------------------------------------------------
let _queries = null;
let _cleanup = null;

// The query texts and their parameters, by path (persists while the module is loaded).
const _actionCache = new Map();

// --- parameters of a query ---------------------------------------------
// A write query of OntoGSN holds its parameters in its first VALUES block, with one
// row of example values:
//
//   VALUES (?parentId ?newId ?newStatement) { ("St1" "G1.4" "Sensor occlusion ...") }
//   VALUES ?elementId { "G1.2" }
//
// A value is a string literal, a literal with a datatype, or a name such as gsn:Goal.
// The editor makes one field for each variable, and writes the row again from the fields.
const VALUES_HEAD = /\bVALUES\s*(?:\(([^)]*)\)|(\?\w+))\s*\{/;
const VALUE_TERM  = /"(?:[^"\\]|\\.)*"(?:\^\^[^\s()}]+|@[A-Za-z-]+)?|<[^>\s]*>|[A-Za-z][\w-]*:[\w.-]*\w/y;
const LITERAL     = /^"((?:[^"\\]|\\.)*)"(\^\^.+|@.+)?$/;
const NAME        = /^(?:[A-Za-z][\w-]*:[A-Za-z_](?:[\w.-]*\w)?|<[^<>"{}|^`\\\s]+>)$/;

function readParameters(text) {
  const head = VALUES_HEAD.exec(text);
  if (!head) return { fields: [], rowStart: 0, rowEnd: 0, tuple: false };

  const names = (head[1] ?? head[2]).match(/\?\w+/g).map((v) => v.slice(1));
  const rowStart = head.index + head[0].length;

  const terms = [];
  let pos = rowStart;

  while (pos < text.length && text[pos] !== "}") {
    if (/[\s()]/.test(text[pos])) {
      pos += 1;
      continue;
    }

    VALUE_TERM.lastIndex = pos;
    const term = VALUE_TERM.exec(text);
    if (!term) throw new Error("The editor cannot read the VALUES block of the query.");

    terms.push(term[0]);
    pos = VALUE_TERM.lastIndex;
  }

  if (terms.length !== names.length) {
    throw new Error("The VALUES block of the query must have one row of example values.");
  }

  const fields = names.map((name, i) => {
    const literal = LITERAL.exec(terms[i]);
    return literal
      ? { name, label: labelOf(name), kind: "literal", example: literal[1], suffix: literal[2] ?? "" }
      : { name, label: labelOf(name), kind: "name", example: terms[i], suffix: "" };
  });

  return { fields, rowStart, rowEnd: pos, tuple: head[1] != null };
}

// "parentId" gives "Parent identifier", and "newStatement" gives "New statement".
function labelOf(name) {
  const words = name
    .replace(/([a-z0-9])([A-Z])/g, "$1 $2")
    .toLowerCase()
    .split(" ")
    .map((w) => (w === "id" ? "identifier" : w));

  const text = words.join(" ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

// A value that the user must correct. It is not a defect, so the console does not show it.
class InputError extends Error {}

// Make the input of one field safe for its place in the VALUES block.
function termOf(field, raw) {
  if (!raw) throw new InputError(`${field.label}: enter a value.`);

  if (field.kind === "name") {
    if (!NAME.test(raw)) {
      throw new InputError(`${field.label}: enter a name with a prefix of the query, for example ${field.example}.`);
    }
    return raw;
  }

  return `"${turtleEscapeLiteral(raw)}"${field.suffix}`;
}

function fillQuery(action, values) {
  const terms = action.fields.map((f) => termOf(f, values[f.name] ?? ""));
  const row = action.tuple ? `(${terms.join(" ")})` : terms.join(" ");

  return `${action.text.slice(0, action.rowStart)} ${row} ${action.text.slice(action.rowEnd)}`;
}

async function loadAction(path) {
  if (_actionCache.has(path)) return _actionCache.get(path);

  const text = await fetchText(path);
  const action = { path, text, ...readParameters(text) };

  _actionCache.set(path, action);
  return action;
}

function renderFields(fieldsContainer, action) {
  fieldsContainer.innerHTML = "";

  for (const f of action.fields) {
    const input = document.createElement("input");
    input.type = "text";
    input.name = f.name;

    // A name such as gsn:Goal is a good first value. A literal is an example only,
    // because it names an element of another assurance case.
    if (f.kind === "name") input.value = f.example;
    else input.placeholder = `For example: ${f.example}`;

    const label = document.createElement("label");
    label.append(f.label, document.createElement("br"), input);

    const wrapper = document.createElement("div");
    wrapper.className = "editor-field";
    wrapper.appendChild(label);

    fieldsContainer.appendChild(wrapper);
  }
}

// The triples of the store, one text for each. An update gives no result, so the editor
// compares the store before and after the update to tell the user what changed.
async function readTriples() {
  const rows = await _queries.selectBindings("SELECT ?s ?p ?o WHERE { ?s ?p ?o }");
  const text = (cell) => cell?.term?.toString?.() ?? cell?.value ?? "";

  return new Set((rows ?? []).map((r) => `${text(r.s)} ${text(r.p)} ${text(r.o)}`));
}

function statusText(before, after) {
  let added = 0;
  let removed = 0;
  for (const t of after) if (!before.has(t)) added += 1;
  for (const t of before) if (!after.has(t)) removed += 1;

  if (!added && !removed) {
    return "The update ran, and the store did not change. Make sure that each identifier is in the store.";
  }

  const count = (n) => `${n} ${n === 1 ? "triple" : "triples"}`;
  return `The update added ${count(added)} and removed ${count(removed)}.`;
}

// --- PaneManager lifecycle exports -------------------------------------
export async function mount({ root, queries }) {
  _queries = queries;

  await mountTemplate(root, {
    templateUrl: HTML,
    cssUrl: CSS,
    replace: true
  });

  const actionSelect    = resolveEl("#editor-action",  { root, required: false, name: "Editor: #editor-action" });
  const fieldsContainer = resolveEl("#editor-fields",  { root, required: false, name: "Editor: #editor-fields" });
  const runBtn          = resolveEl("#editor-run",     { root, required: false, name: "Editor: #editor-run" });
  const statusEl        = resolveEl("#editor-status",  { root, required: false, name: "Editor: #editor-status" });
  const previewEl       = resolveEl("#editor-preview", { root, required: false, name: "Editor: #editor-preview" });

  if (!actionSelect || !fieldsContainer || !runBtn || !statusEl || !previewEl) {
    console.warn("[editor] Missing expected DOM elements in template");
    return () => {};
  }

  const currentPath = () => actionSelect.selectedOptions[0]?.dataset?.query ?? "";

  const showError = (e) => {
    if (!(e instanceof InputError)) console.error("[editor]", e);
    statusEl.textContent = `Error: ${e?.message || String(e)}`;
    statusEl.classList.add("editor-status-error");
  };

  const showAction = async () => {
    statusEl.textContent = "";
    statusEl.classList.remove("editor-status-error");
    previewEl.textContent = "";
    fieldsContainer.innerHTML = "";

    try {
      const path = currentPath();
      const action = await loadAction(path);

      // The user can select another action while the query file loads.
      if (path !== currentPath()) return;

      renderFields(fieldsContainer, action);
    } catch (e) {
      showError(e);
    }
  };

  const onRun = async () => {
    statusEl.textContent = "";
    statusEl.classList.remove("editor-status-error");

    try {
      runBtn.disabled = true;

      const action = await loadAction(currentPath());

      const values = {};
      for (const f of action.fields) {
        const input = fieldsContainer.querySelector(`input[name="${f.name}"]`);
        values[f.name] = (input?.value ?? "").trim();
      }

      const finalQuery = fillQuery(action, values);
      previewEl.textContent = finalQuery;

      // Run the update. The query facade emits store:changed, and the other panes refresh.
      const before = await readTriples();
      await _queries.update(finalQuery, { source: action.path });
      statusEl.textContent = statusText(before, await readTriples());
    } catch (e) {
      showError(e);
    } finally {
      runBtn.disabled = false;
    }
  };

  actionSelect.addEventListener("change", showAction);
  runBtn.addEventListener("click", onRun);

  await showAction();

  _cleanup = () => {
    actionSelect.removeEventListener("change", showAction);
    runBtn.removeEventListener("click", onRun);
  };

  return _cleanup;
}

export async function resume() {
  // no-op (state is already in DOM + module cache)
}

export async function suspend() {
  // no-op
}

export async function unmount() {
  try { _cleanup?.(); } catch {}
  _cleanup = null;
  _queries = null;
}
