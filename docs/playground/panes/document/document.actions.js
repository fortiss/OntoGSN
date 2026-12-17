import { bus } from "@core/events.js";
import { fillTemplate, asLiteral } from "@rdf/sparql.js";
import { fetchText, resolvePath } from "@core/fetch.js";
import { escapeHtml } from "@core/dom.js";

import { renderMarkdown, decorateDocRanges } from "./document.render.js";
import {
  queries,
  currentDocPath,
  nextDocReq,
  isLatestDocReq,
  setCurrentDocPath
} from "./document.state.js";
import { flushPendingHighlight } from "./document.highlight.js";

let currentTooltip = null;

export function closeDocTooltip() {
  if (currentTooltip) {
    currentTooltip.remove();
    currentTooltip = null;
  }
}

// The properties of one entity, from the rows that have the entity as their subject.
function describeEntity(entityIri, rows) {
  const d = { iri: entityIri, labels: [], comments: [], types: [], identifiers: [], statements: [] };

  for (const r of rows) {
    if (r.s?.value !== entityIri) continue;

    const pIri = r.p?.value;
    const val = r.o?.value;
    if (!pIri || !val) continue;

    if (/[#/](label|name)$/i.test(pIri)) d.labels.push(val);
    else if (/[#/](comment|description)$/i.test(pIri)) d.comments.push(val);
    else if (/[#/]type$/i.test(pIri)) d.types.push(val);
    else if (/[#/]identifier$/i.test(pIri)) d.identifiers.push(val);
    else if (/[#/]statement$/i.test(pIri)) d.statements.push(val);
  }

  return d;
}

// A GSN element has schema:identifier and gsn:statement. Another entity has a label,
// a name, a comment or a description.
function entityHtml(tag, d) {
  const uniq = (arr) => [...new Set(arr)];

  const identifier = uniq(d.identifiers)[0];
  const statement = uniq(d.statements)[0];
  const comment = uniq(d.comments)[0];
  const typeStr = uniq(d.types).slice(0, 3).join(", ");
  const mainLabel = uniq(d.labels)[0] || identifier || tag;

  let html = `
    <div class="doc-entity-tooltip-header">${escapeHtml(mainLabel)}</div>
    <div class="doc-entity-tooltip-body">
  `;

  if (statement) html += `<p class="doc-entity-tooltip-comment">${escapeHtml(statement)}</p>`;
  if (comment) html += `<p class="doc-entity-tooltip-comment">${escapeHtml(comment)}</p>`;
  if (identifier && identifier !== mainLabel) {
    html += `<p class="doc-entity-tooltip-types"><strong>Identifier:</strong> ${escapeHtml(identifier)}</p>`;
  }
  if (typeStr) html += `<p class="doc-entity-tooltip-types"><strong>Type:</strong> ${escapeHtml(typeStr)}</p>`;
  if (d.iri) html += `<p class="doc-entity-tooltip-iri">${escapeHtml(d.iri)}</p>`;

  html += `</div>`;
  return html;
}

function buildTooltipHtml(tag, rows) {
  const safeTag = escapeHtml(tag);

  if (!rows || !rows.length) {
    return `
      <div class="doc-entity-tooltip-header">${safeTag}</div>
      <div class="doc-entity-tooltip-body">
        <p>No ontology details found.</p>
      </div>
    `;
  }

  // The query gives an exact match of the tag, or a loose match if no exact match exists.
  // Two elements can have the same identifier, and each one then has its own block.
  const entityIris = [...new Set(rows.map((r) => r.entity?.value).filter(Boolean))];

  return entityIris
    .map((iri) => entityHtml(tag, describeEntity(iri, rows)))
    .join("");
}

function showDocEntityTooltip(targetEl, tag, rows) {
  closeDocTooltip();

  const tooltip = document.createElement("div");
  tooltip.className = "doc-entity-tooltip";
  tooltip.innerHTML = buildTooltipHtml(tag, rows);
  document.body.appendChild(tooltip);

  const rect = targetEl.getBoundingClientRect();
  const scrollX = window.pageXOffset || document.documentElement.scrollLeft;
  const scrollY = window.pageYOffset || document.documentElement.scrollTop;

  tooltip.style.top = `${rect.bottom + scrollY + 4}px`;
  tooltip.style.left = `${rect.left + scrollX}px`;

  currentTooltip = tooltip;
}

export async function handleDocEntityClick(tag, targetEl) {
  const qPath = "@data/queries/read_documentEntity.sparql";
  let queryText = await fetchText(qPath);

  queryText = fillTemplate(queryText, { TAG: asLiteral(String(tag)) });
  const rows = await queries.selectBindings(queryText);

  showDocEntityTooltip(targetEl, tag, rows);
}

function resolveDocUrl(relOrAbs) {
  if (!relOrAbs) return null;
  const s = String(relOrAbs).trim();
  if (!s) return null;

  if (s.startsWith("//")) return `${location.protocol}${s}`;

  // A document path from the store is relative to the data folder.
  const u = new URL(resolvePath(s));

  if (!["http:", "https:"].includes(u.protocol)) {
    throw new Error(`Blocked document URL protocol: ${u.protocol}`);
  }

  return u.toString();
}

async function fetchDoc(pathLiteral) {
  const url = resolveDocUrl(pathLiteral);
  if (!url) throw new Error("Empty document path from query.");
  return fetchText(url);
}

// A document names its images relative to itself, as a Markdown viewer expects.
// The browser resolves a relative path against the page, so make each one absolute.
function resolveImageUrls(container, docPath) {
  const docUrl = resolveDocUrl(docPath);
  if (!docUrl) return;

  for (const img of container.querySelectorAll("img[src]")) {
    const src = img.getAttribute("src");
    if (!src || /^([a-z][a-z0-9+.-]*:|\/|#)/i.test(src)) continue;
    img.setAttribute("src", new URL(src, docUrl).href);
  }
}

function renderDocInto(rootEl, mdText, docPath) {
  // A template does not load its images, so no request goes to the unresolved path.
  const tpl = document.createElement("template");
  tpl.innerHTML = `<article class="doc-view">${renderMarkdown(mdText)}</article>`;
  resolveImageUrls(tpl.content, docPath);
  rootEl.replaceChildren(tpl.content);
  decorateDocRanges(rootEl);
  flushPendingHighlight();
}

// True when the pane already shows this document. A second load is then not necessary,
// and it would remove the highlights and the scroll position.
function isDocShown(rootEl, pathLiteral) {
  if (!currentDocPath || !rootEl.querySelector(".doc-view")) return false;
  return resolveDocUrl(pathLiteral) === resolveDocUrl(currentDocPath);
}

export async function runDocQueryInto(rootEl, queryPath, varHint) {
  const reqId = nextDocReq();

  const queryText = await fetchText(queryPath);

  const rows = await queries.selectBindings(queryText);
  if (!isLatestDocReq(reqId)) return;

  if (!rows.length) throw new Error("Doc query returned no rows.");
  const row0 = rows[0];

  const key = (varHint || "").trim().replace(/^\?/, "");
  const chosenKey = (key && row0[key]) ? key : Object.keys(row0)[0];
  const cell = row0[chosenKey];

  const val = (cell && typeof cell === "object" && "value" in cell) ? cell.value : cell;
  if (!val) throw new Error(`Doc query returned no usable value for ${chosenKey}`);

  if (!isDocShown(rootEl, val)) {
    rootEl.innerHTML = "<p>Loading…</p>";

    const md = await fetchDoc(val);
    if (!isLatestDocReq(reqId)) return;

    renderDocInto(rootEl, md, val);
    setCurrentDocPath(val);
  }

  bus.emit("doc:loaded", {
    path: val,
    queryPath,
    varHint,
    mode: "query"
  });
}

export async function openDocPathInto(rootEl, pathLiteral) {
  const reqId = nextDocReq();

  if (!isDocShown(rootEl, pathLiteral)) {
    rootEl.innerHTML = "<p>Loading…</p>";

    const md = await fetchDoc(pathLiteral);
    if (!isLatestDocReq(reqId)) return;

    renderDocInto(rootEl, md, pathLiteral);
    setCurrentDocPath(pathLiteral);
  }

  bus.emit("doc:loaded", {
    path: pathLiteral,
    mode: "path"
  });
}