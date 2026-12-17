import { bus as coreBus } from "@core/events.js";
import { fillTemplate, asIris, asLiteral } from "@rdf/sparql.js";

import { fetchTextCached } from "@core/fetch.js";
import { mountTemplate, resolveEl, escapeHtml } from "@core/dom.js";
import { safeInvoke } from "@core/utils.js";

import {
  loadOpenRouterPrefs,
  saveOpenRouterPrefs,
  askOpenRouter,
  OPENROUTER_DEFAULT_MODEL
} from "@core/openrouter.js";

// module-relative URLs (works on localhost + GH Pages)
const HTML = new URL("./chat.html", import.meta.url);
const CSS  = new URL("./chat.css",  import.meta.url);

const Q_CONTEXT = "@data/queries/read_chatContext.sparql";
const Q_NEIGH   = "@data/queries/read_chatNeighborhood.sparql";

// ---- module state ------------------------------------------------------

let _root = null;
let _queries = null;
let _cleanup = null;

let _onSubmit = null;
let _offLeftTab = null;

// ---- helpers -------------------------------------------------------------

function normCmd(s) {
  return String(s ?? "").trim();
}

// The keywords of the question, 5 at most. A word of 2 characters stays if it holds
// a digit, such as the identifier G1. A dot stays between two characters, as in G1.2.
// The words with a digit come first, so the limit does not remove an identifier.
function keywords(q) {
  const hasDigit = (w) => /\d/.test(w);
  const words = String(q ?? "").toLowerCase()
    .match(/[a-z0-9_:\-]+(?:\.[a-z0-9_:\-]+)*/g) ?? [];

  const kept = Array.from(new Set(words)).filter(w =>
    (w.length > 2 || (w.length === 2 && hasDigit(w))) && w !== "the" && w !== "and"
  );

  return [...kept.filter(hasDigit), ...kept.filter(w => !hasDigit(w))].slice(0, 5);
}

function escapeRegexLiteral(s) {
  return String(s ?? "").replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

async function loadQueryText(path) {
  return fetchTextCached(path);
}

async function makeContextQuery(words) {
  const tpl = await loadQueryText(Q_CONTEXT);

  // One regular expression that matches each word. The query tests it against the
  // IRI, the label, the identifier and the statement of an element.
  const pattern = words.map(escapeRegexLiteral).join("|");

  return fillTemplate(tpl, { PATTERN: asLiteral(pattern) });
}

async function makeNeighborhoodQuery(ids) {
  const tpl = await loadQueryText(Q_NEIGH);

  // With no subject, the VALUES block is empty and the query gives no row.
  const subjects = ids
    .map(s => String(s ?? "").trim())
    .filter(Boolean);

  return fillTemplate(tpl, { SUBJECTS: asIris(subjects) });
}

async function gatherContext(question) {
  const kws = keywords(question);
  if (!kws.length) return { synopsis: "", triples: [] };

  const q1 = await makeContextQuery(kws);
  const rows1 = (await _queries.runText(q1, { source: Q_CONTEXT })).rows ?? [];

  const ids = rows1
    .map(r => r.s)
    .filter(Boolean)
    .slice(0, 12);

  let triples = [];
  if (ids.length) {
    const q2 = await makeNeighborhoodQuery(ids);
    const rows2 = (await _queries.runText(q2, { source: Q_NEIGH })).rows ?? [];
    triples = rows2.map(({ s, p, o }) => ({ s, p, o }));
  }

  const topLines = rows1.slice(0, 12).map(r =>
    `• ${r.id ?? r.label ?? r.s}  [${r.s}]`
  ).join("\n");

  return { synopsis: topLines, triples };
}

// ---- pane UI -------------------------------------------------------------

function appendMsg(root, role, html) {
  const log = resolveEl("#chat-log", { root, required: false, name: "chat: #chat-log" });
  if (!log) return;

  const el = document.createElement("div");
  el.className = role === "user" ? "msg user" : "msg bot";

  el.innerHTML = html;
  log.appendChild(el);
  log.scrollTop = log.scrollHeight;
}

function setBusy(root, on) {
  const sendBtn = resolveEl("#chat-send", { root, required: false });
  const inputEl = resolveEl("#chat-input", { root, required: false });
  if (sendBtn) sendBtn.disabled = !!on;
  if (inputEl) inputEl.disabled = !!on;
}

function focusInput(root) {
  resolveEl("#chat-input", { root, required: false })?.focus();
}

// ---- submit handler ----------------------------------------------------

async function handleSubmit(ev) {
  ev.preventDefault();
  if (!_root) return;

  const apiKeyEl = resolveEl("#chat-key",   { root: _root, required: false });
  const modelEl  = resolveEl("#chat-model", { root: _root, required: false });
  const inputEl  = resolveEl("#chat-input", { root: _root, required: false });

  if (!apiKeyEl || !modelEl || !inputEl) return;

  const apiKey = normCmd(apiKeyEl.value);
  const model  = normCmd(modelEl.value) || OPENROUTER_DEFAULT_MODEL;
  const q      = normCmd(inputEl.value);

  if (!apiKey) {
    alert("Paste your OpenRouter API key first.");
    return;
  }
  if (!q) return;

  saveOpenRouterPrefs({ apiKey, model });

  appendMsg(_root, "user", escapeHtml(q));
  inputEl.value = "";
  setBusy(_root, true);

  try {
    const { synopsis, triples } = await gatherContext(q);

    const contextBlock =
`You are the OntoGSN assistant. Use the provided *Knowledge Graph context* to answer briefly and accurately.
- Prefer concrete node identifiers (like G1, C1, Sn1) when relevant.
- If the answer is not supported by the context, say you don't know and why.
- Key relations: gsn:supportedBy, gsn:inContextOf, gsn:challenges, prov:Collection links.

[Knowledge Graph context — nodes]
${synopsis || "(no close matches)"}

[Knowledge Graph context — triples]
${triples.slice(0, 120).map(t => `${t.s}  ${t.p}  ${t.o}`).join("\n")}`;

    const messages = [
      {
        role: "system",
        content: "You answer questions about an assurance case represented in a GSN-like ontology."
      },
      {
        role: "user",
        content: `${q}\n\n${contextBlock}`
      }
    ];

    const answer = await askOpenRouter({
      apiKey,
      model,
      messages,
      title: "OntoGSN Chat"
    });

    appendMsg(_root, "bot", escapeHtml(answer));
  } catch (e) {
    appendMsg(_root, "bot", `<em>${escapeHtml(e?.message || String(e))}</em>`);
  } finally {
    setBusy(_root, false);
  }
}

// ---- bus helper (safe unsubscribe) ------------------------------------

function onBus(theBus, eventName, fn) {
  // If your bus.on returns an "off" function, we keep it.
  const off = safeInvoke(theBus, "on", eventName, fn);
  if (typeof off === "function") return off;

  // Otherwise try bus.off(fn) on cleanup.
  return () => safeInvoke(theBus, "off", eventName, fn);
}

// ---- PaneManager lifecycle exports -------------------------------------

export async function mount({ root, bus, queries }) {
  _root = root;
  _queries = queries;

  await mountTemplate(root, {
    templateUrl: HTML,
    cssUrl: CSS,
    replace: true
  });

  // restore key/model
  const keyEl   = resolveEl("#chat-key",   { root, required: false });
  const modelEl = resolveEl("#chat-model", { root, required: false });

  const prefs = loadOpenRouterPrefs();
  if (keyEl)   keyEl.value   = prefs.apiKey || "";
  if (modelEl) {
    modelEl.placeholder = OPENROUTER_DEFAULT_MODEL;
    modelEl.value = prefs.model || OPENROUTER_DEFAULT_MODEL;
  }


  const formEl = resolveEl("#chat-form", { root, required: false });

  _onSubmit = (ev) => handleSubmit(ev);
  formEl?.addEventListener("submit", _onSubmit);

  // The key stays in the session storage of the browser tab.
  const onKeyChange = () => saveOpenRouterPrefs({ apiKey: normCmd(keyEl.value) });
  keyEl?.addEventListener("change", onKeyChange);

  const theBus = bus || coreBus;

  // focus input when tab becomes active
  _offLeftTab = onBus(theBus, "left:tab", (ev) => {
    if (ev?.detail?.paneId !== root.id) return;

    setTimeout(() => focusInput(root), 0);
  });

  _cleanup = () => {
    try { formEl?.removeEventListener("submit", _onSubmit); } catch {}
    _onSubmit = null;
    try { keyEl?.removeEventListener("change", onKeyChange); } catch {}

    try { _offLeftTab?.(); } catch {}
    _offLeftTab = null;

    _root = null;
  };

  return _cleanup;
}

export async function resume({ root }) {
  // a gentle UX win: focus the input when returning
  setTimeout(() => focusInput(root || _root), 0);
}

export async function suspend() {
  // nothing heavy to stop, but we *could* disable busy state if desired
  // setBusy(_root, false);
}

export async function unmount() {
  try { _cleanup?.(); } catch {}
  _cleanup = null;
}
