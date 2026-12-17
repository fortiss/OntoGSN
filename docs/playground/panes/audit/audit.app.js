/* =========================================================================
   audit.app.js: the map of the Audit pane. It is a GSN view of one assurance
   case: the public example, and the audit pattern that the example is an
   instance of. The pane module (audit.js) loads the data and calls
   createAuditView().

   This file comes from the page script of the Assurance Case Hub. It keeps
   the code format of that script, so that a later change there is easy to
   compare. It imports nothing: the first half has no DOM and runs under
   node (tests/audit_check.mjs).

   The case opens as a DOT MAP: every element is one dot, kind and status
   carried by colour. (At five pixels, GSN shapes only make the map ragged.)
   The map runs
   LEFT TO RIGHT: depth is the x axis, the fan-out is the y axis: because
   depth is bounded while the fan-out is not. That puts the growth on the axis
   a browser scrolls naturally and keeps the map one screen wide until a text
   box is opened.

   Double-clicking a dot turns that one element into a text box; the column
   widens to hold it, which is when a horizontal scrollbar appears. The − badge
   beside a branch minimises it.

   Three things the layout has to get right:

     * Shared elements: anything more than one element points at: are drawn
       ONCE, hoisted to a column of their own to the right of the tree, with a
       line per user. Context is the exception: a
       context many claims cite is one element, but it is drawn beside each
       claim, because a line from every claim to one dot says nothing a
       reader can follow.
     * Context, assumptions and justifications are dots too, with their own
       line style.
     * A challenge is a BADGE in the map: a small mark on the upper right
       corner of what it challenges, or on the dot of the link it challenges.
       A defeater is a filled badge and stays closed: its own argument is not
       drawn here. A challenger that is itself part of the argument ("issue n
       has been addressed" rebutting an objection) is a hollow copy, stacked
       on the badge it answers. No challenge line is drawn at rest: the line
       from an element to its copies shows while one of them is selected.
       GSN's cross lies over a defeated element and over a cleared defeater.
     * The Defeaters view draws the challenges alone: every challenged
       element, its defeaters aside from it with their own argument, and a
       hollow copy of each answer beside what it answers. There a challenge
       arrow points FROM the challenger TO what it challenges, which is the
       direction the doubt travels.
     * A parent sits beside the children it is supported by. Its context,
       assumptions and justifications stack vertically under it in
       its OWN column, which is where GSN puts them. What a context carries:
       the artefact it refers to, the mechanism behind that: stacks on under
       the context in the same column, so everything context-related is one
       vertical strip beside the claim. Evidence under a SOLUTION reads like
       support instead: the artefact one column right, its mechanisms one more.

   Everything above the DOM boundary is pure and exported as ACView.
   ========================================================================= */


const SVGNS = 'http://www.w3.org/2000/svg';

/* ---------- geometry: depth on x, fan-out on y ---------- */
const DOT_R    = 2.75;  // dense on purpose: the fan-out goes down the page
const PITCH    = 7.5;   // leaf slot down the fan-out axis
const COL_GAP  = 62;    // between depth columns
const SOL_COL_GAP = 0.5; // …but half that before a column of pure evidence
const MARGIN   = 24;
const NODE_W   = 236;   // a box, once an element is double-clicked open
const SOL_D    = 100;   // an opened solution circle: fixed, never sized to text
const SOL_PLATE_W = 150; // the text plate laid over it
const SOL_PLATE_ROOM = 18; // over and under a plate taller than the circle: the id, the module
const BOX_GAP  = 10;
// An opened data reference: an equilateral triangle.
const IDR_PAD  = 12;     // its words stand this far in from the base, flush right
const IDR_GAP  = 3;      // and keep this clear of the slanted sides
const IDR_ID_H = 13;     // the id row over the words
const IDR_TAG_H = 12;    // the module row under them
const HIT_W    = 38;    // click target: as wide as the column is empty
const HEAD_H   = 19;
const LINE_H   = 14;
const CHAR_W   = 5.85;
const ID_CHAR_W = 6.3;  // the id's monospace face at 10.5px
const STRAT_SKEW = 16;  // a strategy's slant: its top-left and bottom-right corners stand this far in
const SAT_GAP  = 4;     // between an element and the context stacked under it
const CHAIN_SPLIT_MIN = 3;  // artefacts or parts under one element that run down two wings
const CHAIN_SPLIT_GAP = 6;  // from the spine between the wings to a mark's edge
const BADGE_MIN_SPAN = 15;   // don't draw a − handle into a 7px gap
const BADGE_ROOM = 44;       // what the rail needs to the right of a dot
const RAIL_GAP = 4;          // whitespace between the mark, its number, its handle
const TOGGLE_W = 6;          // the +/− glyph's own width
const EDGE_GAP = 3.5;        // an arrow points at a mark, it does not touch it
// A badge: a challenge drawn on the upper right corner of its target.
const BADGE_HW = 3.6, BADGE_HH = 2.6;  // its half width and height, ring included
const BADGE_DX = 2.3, BADGE_DY = 2.2;  // from the target's edge to the badge's middle
const BADGE_STEP = 5.9;      // between a badge and the answer stacked on it
const BADGE_SIDE = 8.2;      // between two badges on one target
const BADGE_LINK = { dx: 4.2, dy: -4.6 };  // from a link's dot to the badge on it
// A copy in the Defeaters view: beside what it answers, a step down the diagonal.
const COPY_DX = 14, COPY_DY = 9.7;
const GROUP_GAP = PITCH * 3; // between two challenged elements of the Defeaters view
const DBLCLICK_MS = 420;
// An opened artefact's query result, at most a third
// wider than a goal's box. A table is set in the page's face at 9px
// (SNIP_CHAR_W an average letter), anything else in 9px monospace.
// The paddings and the scroll bar match .ac-snipbox and .ac-stable.
const SNIP_MAX_W = 320, SNIP_MAX_H = 170, SNIP_LINE_H = 11, SNIP_ROW_PAD = 3;
const SNIP_PAD_X = 12, SNIP_PAD_Y = 8, SNIP_SCROLL = 6;
const SNIP_MONO_W = 5.45, SNIP_CELL_PAD = 9, SNIP_WRAP_MIN = 24;
const SNIP_BAR_H = 15;  // the row under a box's words that shows a hidden snippet
const SNIP_ARROW_W = 11; // beside a shown snippet, at its top: the arrow that hides it
const SNIP_HANG = 2;     // the characters that the rest of a wrapped line of code hangs

const KIND_LABEL = {
  goal: 'Goal', strategy: 'Strategy', solution: 'Solution',
  context: 'Context', assumption: 'Assumption', justification: 'Justification',
  module: 'Module', defeater: 'Defeater',
  artefact: 'Artefact', part: 'Artefact part', mechanism: 'Mechanism', idr: 'Data reference',
};
//: The evidence behind the argument, drawn as nodes of the map: an artefact
//: hangs off every element that refers to it, a mechanism off every artefact
//: it fetches, checks or produces. Neither carries a verdict.
//: An artefact part (gsnaug:partOf: a pull request of an export, an
//: account of a list) is evidence too, drawn in the column before its
//: artefact.
const EVIDENCE_KINDS = ['artefact', 'part', 'mechanism'];
// The Snippets checkbox (on unless the reader turned it off): an opened
// artefact, part or mechanism shows its snippet under its id and its
// statement (snippetBox, drawBox), and the detail panel puts the Snippet
// heading over a table (artefactHtml). Off, the snippets are folded away.
// The row under a box's statement shows or hides the snippet of that box
// alone (snippetChoice: id -> shown); the checkbox sets every box again.
let showSnippets = true;
const snippetChoice = new Map();
function snippetShown(id) {
  return snippetChoice.has(id) ? snippetChoice.get(id) : showSnippets;
}
const EVIDENCE_RELS = ['artefact', 'part', 'mechanism'];
//: A gsn:InstantiationDataReference that refers to an artefact (the
//: selection a template is instantiated from) is a node of the map too:
//: the element it is attached to hangs it, and it hangs the artefact. Only
//: a data reference refers to an artefact; the element does not.
const IDR_KIND = 'idr';
const IDR_REL = 'dataref';
//: `none` is a goal that is stated and that nothing has yet said satisfied
//: or not satisfied about: the ordinary state of a template.
const STATUS_LABEL = {
  sat: 'satisfied', notsat: 'not satisfied', na: 'undeveloped',
  none: 'no verdict yet',
};
//: The bar's buckets, in the order the segments are drawn.
const STATUS_ORDER = ['sat', 'doubt', 'notsat', 'none', 'na'];

/* ================= pure helpers (exported, DOM-free) ================= */

function esc(s) {
  return String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

/** Greedy wrap to `maxChars`, truncated to `maxLines` with an ellipsis. */
function wrapText(text, maxChars, maxLines) {
  const words = String(text || '').split(/\s+/).filter(Boolean);
  const lines = [];
  let cur = '';
  for (const w of words) {
    const next = cur ? cur + ' ' + w : w;
    if (next.length <= maxChars) { cur = next; continue; }
    if (cur) lines.push(cur);
    cur = w.length > maxChars ? w.slice(0, maxChars - 1) + '…' : w;
    if (lines.length === maxLines) break;
  }
  if (cur && lines.length < maxLines) lines.push(cur);
  if (lines.length === maxLines && words.length) {
    const joined = lines.join(' ');
    if (joined.length < String(text).length - 1) {
      lines[maxLines - 1] = lines[maxLines - 1].replace(/[\s…]+$/, '') + '…';
    }
  }
  return lines;
}

/** Greedy wrap to `maxChars` with every word kept: what an opened box
 *  shows. A word longer than a line goes on over the next lines, broken
 *  after a hyphen, an underscore, a slash or a dot where it has one. */
function wrapAll(text, maxChars) {
  const max = Math.max(1, maxChars);
  const lines = [];
  let cur = '';
  String(text || '').split(/\s+/).filter(Boolean).forEach(word => {
    if (cur && (cur + ' ' + word).length <= max) { cur += ' ' + word; return; }
    if (cur) lines.push(cur);
    let w = word;
    while (w.length > max) {
      const head = w.slice(0, max);
      const at = Math.max(head.lastIndexOf('-'), head.lastIndexOf('_'),
                          head.lastIndexOf('/'), head.lastIndexOf('.')) + 1;
      const cut = at > max / 2 ? at : max;
      lines.push(w.slice(0, cut));
      w = w.slice(cut);
    }
    cur = w;
  });
  if (cur) lines.push(cur);
  return lines;
}

function isRound(n) {
  return n.kind === 'solution' || (n.kind === 'defeater' && n.shape === 'solution');
}

/** The tag in a box's header: the module, 'away', or how many users share it. */
function headerTag(n, sharedBy) {
  return [n.module, n.away ? 'away' : ''].filter(Boolean).join(' · ') ||
         (sharedBy ? sharedBy + ' users' : '');
}

/** How far a box's text stands in from its left edge beyond the usual
 *  margin: a strategy's text keeps clear of its slanted sides, in one
 *  straight column. */
function textIndent(n) {
  return n.kind === 'strategy' ? STRAT_SKEW - 4 : 0;
}

/** Whether the id and the header tag fit on one header row. */
function tagFitsHeader(n, tag, w) {
  if (!tag) return true;
  const idW = n.id.length * ID_CHAR_W;
  const tagW = textWidth(tag.toUpperCase(), 9.5) + tag.length * 0.3;
  return idW + 10 + tagW <= (w || NODE_W) - 18 - textIndent(n);
}

/** Which columns of a tabular result wrap: those with a value of several
 *  words that is longer than SNIP_WRAP_MIN characters. A column of ids,
 *  file names, numbers or dates never has one, so it stays on one line. */
function wrapColumns(t) {
  return t.columns.map((c, i) => t.rows.some(r =>
    /\s/.test(r[i] || '') && String(r[i] || '').length > SNIP_WRAP_MIN));
}

/** A tabular result laid out in `avail` pixels: each column's width and
 *  the lines each row takes. A column that does not wrap takes its
 *  longest value. The columns that wrap share what is left, by their
 *  longest values, each at least as wide as its longest word; when even
 *  that does not fit, the table is wider than `avail` and scrolls. */
function tableLayout(t, avail) {
  const wrap = wrapColumns(t);
  const len = s => snipTextWidth(String(s || ''), false);
  const head = s => snipTextWidth(String(s || ''), true);
  const natural = t.columns.map((c, i) =>
    Math.ceil(Math.max(head(c), ...t.rows.map(r => len(r[i])))) + SNIP_CELL_PAD);
  const least = t.columns.map((c, i) => !wrap[i] ? natural[i] :
    Math.ceil(Math.max(head(c), ...t.rows.map(r =>
      Math.max(0, ...String(r[i] || '').split(/\s+/).map(len))))) + SNIP_CELL_PAD);
  let widths = natural.slice();
  const total = natural.reduce((a, b) => a + b, 0);
  if (total > avail) {
    const fixed = natural.reduce((a, w, i) => a + (wrap[i] ? 0 : w), 0);
    const wrapNat = natural.reduce((a, w, i) => a + (wrap[i] ? w : 0), 0);
    const room = Math.max(0, avail - fixed);
    widths = natural.map((w, i) => !wrap[i] ? w
      : Math.max(least[i], Math.floor(room * w / wrapNat)));
  }
  // Lines a value takes: its words set one after another, a new line
  // where the next word does not fit (as the browser breaks them).
  const lines = (s, i, m) => {
    if (!wrap[i]) return 1;
    const room = Math.max(1, widths[i] - SNIP_CELL_PAD), space = m(' ');
    let n = 1, x = 0;
    String(s || '').split(/\s+/).filter(Boolean).forEach(word => {
      const w = m(word);
      if (x && x + space + w > room) { n += 1; x = w; } else x += (x ? space : 0) + w;
    });
    return n;
  };
  const headLines = Math.max(...t.columns.map((c, i) => lines(c, i, head)));
  const rows = t.rows.map(r => Math.max(1, ...t.columns.map((c, i) => lines(r[i], i, len))));
  return { wrap, widths, width: widths.reduce((a, b) => a + b, 0), head: headLines, rows };
}

/** A tabular result laid out by the browser, off screen, in a box as wide
 *  as the widest an opened box gets: the table's width and the height
 *  with the box's padding. The table takes its natural width when that
 *  fits, else the box's, its prose columns wrapping; wider still only
 *  when its unbreakable columns need it, and then the box scrolls. The
 *  box lays it out the same way, so the measure holds. Null without a
 *  browser. */
let snipMeasure = null;
const snipMeasured = new WeakMap();
function measureTable(t) {
  if (snipMeasured.has(t)) return snipMeasured.get(t);
  let m = null;
  try {
    if (typeof document === 'undefined' || !document.body) return null;
    if (!snipMeasure) {
      snipMeasure = document.createElement('div');
      snipMeasure.className = 'ac-snipbox ac-snipbox-table';
      snipMeasure.setAttribute('aria-hidden', 'true');
      snipMeasure.style.cssText = 'position:absolute;left:-10000px;top:0;visibility:hidden;' +
        'height:auto;overflow:visible;width:' + SNIP_MAX_W + 'px';
      document.body.appendChild(snipMeasure);
    }
    snipMeasure.innerHTML = snippetTableHtml(t);
    const table = snipMeasure.querySelector('table');
    const w = Math.ceil(table.getBoundingClientRect().width);
    const h = Math.ceil(snipMeasure.getBoundingClientRect().height);
    if (w > 0 && h > 0) m = { w, h };
  } catch (e) { m = null; }
  // Kept only once the page's fonts are in: a measure in the fallback
  // face would not hold.
  if (!document.fonts || document.fonts.status === 'loaded') snipMeasured.set(t, m);
  return m;
}

/** The width of a table cell's text at 9px in the page's face: measured
 *  by the browser when there is one, else the map's estimate. */
let snipCtx = null;
function snipTextWidth(s, bold) {
  if (snipCtx === null) {
    snipCtx = false;
    try {
      const c = document.createElement('canvas').getContext('2d');
      const face = getComputedStyle(document.body).fontFamily || 'sans-serif';
      if (c) snipCtx = { c, face };
    } catch (e) { /* no browser: the estimate */ }
  }
  if (!snipCtx) return textWidth(s, 9);
  snipCtx.c.font = (bold ? '700 ' : '') + '9px ' + snipCtx.face;
  return snipCtx.c.measureText(s).width;
}

/** A tabular result as an HTML table: `lay` (tableLayout) fixes the
 *  column widths, as on the map; without it the browser sizes them, and
 *  only the wrapping is decided here. */
function snippetTableHtml(t, lay) {
  const wrap = lay ? lay.wrap : wrapColumns(t);
  const cls = i => wrap[i] ? 'ac-sw' : 'ac-sn';
  const cols = lay ? '<colgroup>' + lay.widths.map(w => '<col style="width:' + w + 'px">').join('') +
    '</colgroup>' : '';
  return '<table class="ac-stable"' + (lay ? ' style="width:' + lay.width + 'px"' : '') + '>' + cols +
    '<thead><tr>' + t.columns.map((c, i) => '<th class="' + cls(i) + '">' + esc(c) + '</th>').join('') +
    '</tr></thead><tbody>' + t.rows.map(r => '<tr>' + t.columns.map((c, i) =>
      '<td class="' + cls(i) + '">' + esc(r[i] || '') + '</td>').join('') + '</tr>').join('') +
    '</tbody></table>' +
    (t.more ? '<div class="ac-smore">… ' + t.more + ' more row(s)</div>' : '');
}

/** The snippet an opened artefact, part or mechanism holds, shown or
 *  not, and the room it takes under the box's words: as wide as the
 *  result, up to SNIP_MAX_W, as high as its rows, up to SNIP_MAX_H; it
 *  scrolls past. A tabular result is laid out as a table whose long prose
 *  columns wrap; any other (a list, code) keeps its lines. A part without
 *  a snippet shows its description: the text it holds. */
function snippetBox(n) {
  // A mechanism shows what it runs, as it is: its SPARQL query, or its
  // program's code; long lines wrap. A manual one has nothing to show.
  if (n.kind === 'mechanism') {
    const m = n.mechanism || {};
    const code = String(m.query || m.program || '').replace(/\s+$/, '');
    return code ? textBox(code, true, true) : null;
  }
  if (!(n.kind === 'artefact' || n.kind === 'part') || !n.artefact) return null;
  const words = n.artefact.snippet || (n.kind === 'part' && n.artefact.desc) || '';
  if (!(words || n.artefact.table)) return null;
  // The box is as small as its content: no least width. Its height is the
  // rows as styles.css sets them (.ac-stable: a line is SNIP_LINE_H, a
  // row adds SNIP_ROW_PAD), with the scroll bar's room when it scrolls.
  const t = n.artefact.table;
  if (t && t.columns && t.columns.length) {
    // In a browser the table is laid out once off screen, as the box will
    // lay it out, and the box takes its measure.
    const m = measureTable(t);
    if (m) {
      const w = Math.min(SNIP_MAX_W, m.w + SNIP_PAD_X);
      const scrollX = m.w + SNIP_PAD_X > SNIP_MAX_W ? SNIP_SCROLL : 0;
      return { table: t, lay: null, w, h: Math.min(SNIP_MAX_H, m.h + scrollX) };
    }
    const lay = tableLayout(t, SNIP_MAX_W - SNIP_PAD_X);
    const w = Math.min(SNIP_MAX_W, Math.ceil(lay.width) + SNIP_PAD_X);
    const scrollX = lay.width + SNIP_PAD_X > w ? SNIP_SCROLL : 0;
    const rowsH = [lay.head].concat(lay.rows)
      .reduce((a, l) => a + l * SNIP_LINE_H + SNIP_ROW_PAD, 0);
    const h = Math.min(SNIP_MAX_H, rowsH + (t.more ? SNIP_LINE_H + 4 : 0) + SNIP_PAD_Y + scrollX);
    return { table: t, lay, w, h };
  }
  return words ? textBox(words, true) : null;
}

/** A snippet shown as its text, in monospace: as wide as its longest
 *  line, up to SNIP_MAX_W, as high as its lines, up to SNIP_MAX_H. With
 *  `wrap` (code) a longer line wraps; without (a text table, a list) it
 *  keeps its line and the box scrolls. With `hang` (the code of a
 *  mechanism) the rest of a wrapped line stands SNIP_HANG characters to
 *  the right of where the line starts. Measured off screen in a browser,
 *  else estimated. */
function textBox(text, wrap, hang) {
  const m = measureText(text, wrap, hang);
  if (m) return { text, wrap, hang, w: m.w, h: Math.min(SNIP_MAX_H, m.h) };
  const rows = text.split('\n');
  const perLine = Math.max(1, Math.floor((SNIP_MAX_W - SNIP_PAD_X) / SNIP_MONO_W));
  const longest = Math.max(...rows.map(r => r.length));
  const w = Math.min(SNIP_MAX_W, Math.ceil(longest * SNIP_MONO_W) + SNIP_PAD_X);
  const scrollX = !wrap && longest * SNIP_MONO_W + SNIP_PAD_X > w ? SNIP_SCROLL : 0;
  // A hanging line holds fewer characters after its first row.
  const rowsOf = r => {
    if (r.length <= perLine) return 1;
    const rest = hang ? Math.max(1, perLine - hangOf(r)) : perLine;
    return 1 + Math.ceil((r.length - perLine) / rest);
  };
  const lines = wrap ? rows.reduce((a, r) => a + rowsOf(r), 0) : rows.length;
  return { text, wrap, hang, w, h: Math.min(SNIP_MAX_H, lines * SNIP_LINE_H + SNIP_PAD_Y + scrollX) };
}

/** How far the rest of a wrapped line of code hangs, in characters: the
 *  spaces that the line starts with, and SNIP_HANG more. */
function hangOf(line) {
  return /^ */.exec(line)[0].length + SNIP_HANG;
}

/** Put code into a box with each line as a block of its own, so that the
 *  rest of a wrapped line hangs (.ac-snipw in styles.css). The page and
 *  the measure off screen fill a box through this one function, so both
 *  lay out the same markup. */
function fillHanging(box, text) {
  box.textContent = '';
  text.split('\n').forEach(line => {
    const row = document.createElementNS('http://www.w3.org/1999/xhtml', 'span');
    const ch = hangOf(line);
    row.className = 'ac-snipw';
    row.style.paddingLeft = ch + 'ch';
    row.style.textIndent = '-' + ch + 'ch';
    row.textContent = line;
    box.appendChild(row);
  });
}

/** The box a text snippet takes, laid out by the browser off screen:
 *  {w, h} with the padding, or null without a browser. */
let textMeasure = null;
const textMeasured = new Map();
function measureText(text, wrap, hang) {
  const key = (hang ? 'h:' : wrap ? 'w:' : 'p:') + text;
  if (textMeasured.has(key)) return textMeasured.get(key);
  let m = null;
  try {
    if (typeof document === 'undefined' || !document.body) return null;
    if (!textMeasure) {
      textMeasure = document.createElement('pre');
      textMeasure.setAttribute('aria-hidden', 'true');
      document.body.appendChild(textMeasure);
    }
    textMeasure.className = 'ac-snipbox' + (wrap ? ' ac-snipbox-wrap' : '');
    textMeasure.style.cssText = 'position:absolute;left:-10000px;top:0;visibility:hidden;' +
      'height:auto;overflow:visible;width:max-content;max-width:' + SNIP_MAX_W + 'px';
    if (hang) fillHanging(textMeasure, text);
    else textMeasure.textContent = text;
    const r = textMeasure.getBoundingClientRect();
    // A line that keeps its length past the widest box scrolls: the
    // scroll bar takes its room under the lines.
    const over = !wrap && textMeasure.scrollWidth > textMeasure.clientWidth + 1;
    if (r.width > 0 && r.height > 0) {
      m = { w: Math.ceil(r.width), h: Math.ceil(r.height) + (over ? SNIP_SCROLL : 0) };
    }
  } catch (e) { m = null; }
  if (!document.fonts || document.fonts.status === 'loaded') textMeasured.set(key, m);
  return m;
}

/** The rows of an opened data reference, as baselines measured from the
 *  middle of the triangle: the id, the lines of words, the module. */
function idrBlock(lines, tag) {
  const top = -(IDR_ID_H + lines.length * LINE_H + (tag ? IDR_TAG_H : 0)) / 2;
  return {
    top,
    id: top + 10,
    line: i => top + IDR_ID_H + (i + 1) * LINE_H - 3,
    tag: top + IDR_ID_H + lines.length * LINE_H + 9,
  };
}

function boxSize(n, sharedBy) {
  // An opened box shows its words whole: no line is cut, the box grows.
  // A GSN solution is a circle, and it stays a FIXED small one: growing the
  // circle until the statement fits inside it made the biggest mark on the map
  // the least important element. The statement is laid over it on a plate
  // instead: the plate wraps, the circle never moves.
  if (isRound(n)) {
    const lines = wrapAll(n.statement, Math.floor((SOL_PLATE_W - 14) / CHAR_W));
    // A plate taller than the circle takes its room, with the id over it
    // and the module under it; the circle stays in the middle.
    const h = Math.max(SOL_D, lines.length * LINE_H + 8 + 2 * SOL_PLATE_ROOM);
    return { w: SOL_PLATE_W, h, lines, round: true, edgeW: SOL_D };
  }
  // A data reference is an equilateral triangle, its apex on the left,
  // with its words set flush right against the base: the id, the
  // variables it lists, the module. Each row's left end must stay inside
  // the slanted sides, so the widest row farthest from the middle decides
  // the size: at a distance t from the apex the triangle is 2t/√3 tall.
  if (n.kind === IDR_KIND) {
    const lines = wrapAll(n.statement, Math.floor((NODE_W / 2) / CHAR_W));
    const tag = headerTag(n, sharedBy);
    const block = idrBlock(lines, tag);
    const rows = [[n.id.length * ID_CHAR_W, block.top]]
      .concat(lines.map((l, i) => [l.length * CHAR_W,
        Math.max(Math.abs(block.line(i) - LINE_H + 3), Math.abs(block.line(i) + 3))]))
      .concat(tag ? [[textWidth(tag.toUpperCase(), 9.5) + tag.length * 0.3, -block.top]] : []);
    const w = Math.ceil(Math.max.apply(null, rows.map(([rw, dy]) =>
      IDR_PAD + rw + Math.sqrt(3) * (Math.abs(dy) + IDR_GAP))));
    return { w, h: Math.ceil(w * 2 / Math.sqrt(3)), lines };
  }
  // A box with a snippet: the id and the statement, the row that shows or
  // hides the snippet, and the snippet under it. A shown snippet wider
  // than a box widens it.
  const snip = snippetBox(n);
  const open = !!snip && snippetShown(n.id);
  const w = open ? Math.max(NODE_W, snip.w + SNIP_ARROW_W) : NODE_W;
  const lines = wrapAll(n.statement, Math.floor((w - 20 - 2 * textIndent(n)) / CHAR_W));
  // A long id pushes the module tag out of the header and onto a row of
  // its own under the statement, so the two never run into each other.
  const tagRow = !tagFitsHeader(n, headerTag(n, sharedBy), w);
  return {
    w, h: HEAD_H + 8 + (lines.length + (tagRow ? 1 : 0)) * LINE_H + 8 +
          (open ? snip.h : snip ? SNIP_BAR_H : 0),
    lines, tagRow,
  };
}

/**
 * How much of a goal's support stands: the share of the goals directly under
 * it that came out satisfied. Only where something under it has been decided
 * at all: a template reading 0% on every branch would say nothing.
 */
function satShare(model, id) {
  const n = model.nodes[id] || {};
  if (n.kind !== 'goal') return null;
  const kids = (n.children || [])
    .map(c => model.nodes[c])
    .filter(c => c && c.kind === 'goal');
  if (kids.length < 2) return null;
  const tally = { sat: 0, notsat: 0, doubt: 0, na: 0, none: 0 };
  kids.forEach(c => { tally[statusOf(c)] = (tally[statusOf(c)] || 0) + 1; });
  if (!(tally.sat + tally.notsat + tally.doubt)) return null;
  return {
    sat: tally.sat, total: kids.length, tally,
    pct: Math.round((tally.sat / kids.length) * 100),
  };
}

function nodeSize(n, boxed, sharedBy) {
  return boxed ? boxSize(n, sharedBy) : { w: DOT_R * 2, h: DOT_R * 2, lines: [] };
}

/**
 * Every element another element points at, in the order it should be drawn.
 *
 * `modules` is deliberately NOT among them. A GSN module is a boundary around
 * a piece of the argument: a box drawn around what it holds: not a node with
 * a line into it. The modules stay in the case and in the Turtle, where they
 * are declared; the detail panel names the module every element belongs to.
 */
function outEdges(model, id) {
  const n = model.nodes[id] || {};
  return [].concat(
    (n.ctx || []).map(t => ({ to: t, rel: 'context' })),
    (n.drefs || []).map(t => ({ to: t, rel: IDR_REL })),
    // A defeater hangs, with what supports it, off one of its targets, its
    // home; crossChallenges() links it to the others.
    (n.defeaters || []).filter(t => defeaterHome(model, t) === id)
      .map(t => ({ to: t, rel: 'challenge' })),
    // A defeater whose home is one of the element's links, and nothing it
    // already hangs off, is placed under the element; layout() draws its
    // arrow onto the link instead of the element.
    (n.link_defeaters || [])
      .map(x => x.by)
      .filter((t, i, all) => (n.defeaters || []).indexOf(t) < 0 && all.indexOf(t) === i &&
                             defeaterHome(model, t) === id)
      .map(t => ({ to: t, rel: 'challenge' })),
    (n.children || []).map(t => ({ to: t, rel: 'support' })),
    (n.arts || []).map(t => ({ to: t, rel: 'artefact' })),
    (n.mechs || []).map(t => ({ to: t, rel: 'mechanism' })),
    (n.partIds || []).map(t => ({ to: t, rel: 'part' })));
}

/**
 * Artefacts, mechanisms and data references as nodes of the map. The build
 * carries an artefact on the element that refers to it, a mechanism on the
 * artefact, and a data reference on each element it is attached to, with
 * the artefacts it refers to in full when the map draws them
 * (`artefact_refs`). Here each becomes a node of its own: kind `artefact`,
 * hung off every element or data reference that refers to it (`arts`);
 * kind `mechanism`, hung off every artefact that names it (`mechs`); kind
 * `idr`, hung off every element it is attached to (`drefs`). They are then
 * drawn, selected, searched and switched off like context and defeaters.
 * One pass per model.
 */
function withEvidenceNodes(model) {
  if (!model || !model.nodes || model._evidenceNodes) return model;
  const nodes = model.nodes;
  Object.keys(nodes).forEach(id => {
    const n = nodes[id];
    // A data reference that refers to an artefact: a node between the
    // element it is attached to and the artefact.
    (n.idrs || []).forEach(i => {
      const refs = (i.artefact_refs || []).filter(a => a && a.id);
      if (!i.id || !refs.length) return;
      let dn = nodes[i.id];
      if (!dn) {
        // On the map it says which variables its selection lists
        // ("<cycle>"); its words are in the detail panel.
        const vars = (i.selects || []).map(v => '<' + v + '>').join(' ');
        dn = nodes[i.id] = {
          id: i.id, kind: IDR_KIND, status: '',
          label: i.label || i.id, statement: vars || i.label || i.id, desc: '',
          module: n.module, argument: n.argument,
          uninstantiated: !!n.uninstantiated, idr: i, artefacts: refs, attachedTo: [],
        };
      }
      if (dn.attachedTo.indexOf(id) < 0) dn.attachedTo.push(id);
      if ((n.drefs || []).indexOf(i.id) < 0) (n.drefs = n.drefs || []).push(i.id);
    });
  });
  Object.keys(nodes).forEach(id => {
    const n = nodes[id];
    (n.artefacts || []).forEach(a => {
      if (!a || !a.id) return;
      // A part a solution refers to comes in as an artefact that says what
      // it is part of: it is drawn as a part.
      const isPart = !!(a.part_of && a.part_of.length);
      let an = nodes[a.id];
      if (!an) {
        an = nodes[a.id] = {
          id: a.id, kind: isPart ? 'part' : 'artefact', status: '',
          label: a.label || a.id, statement: a.label || a.path || a.id,
          desc: a.desc || '', module: n.module, argument: n.argument,
          uninstantiated: !!n.uninstantiated, artefact: a, referredBy: [],
        };
        if (isPart) {
          an.part = { id: a.id, iri: a.iri || '', label: a.label || a.id };
          an.partOf = a.part_of.slice();
        }
      }
      if (an.referredBy.indexOf(id) < 0) an.referredBy.push(id);
      if ((n.arts || []).indexOf(a.id) < 0) (n.arts = n.arts || []).push(a.id);
      // A part is checked against the graph by the mechanisms of its
      // artefact (rule RL-AUG-part_inherits_checkable_with), each leaving a report over the part. The map
      // draws those mechanisms once, off the first part, from the entry of
      // the artefact it carries (`wholes`), with every part's report, and
      // links every part to the checks (checkMechs). The artefact itself is
      // not drawn: no solution refers to it, and no partOf line. When the
      // solution refers to the artefact too, the mechanisms are drawn off it
      // and the parts are linked to them there.
      if (isPart) {
        (a.mechanisms || []).forEach(m => {
          if (m && m.id && (an.checkMechs || []).indexOf(m.id) < 0) (an.checkMechs = an.checkMechs || []).push(m.id);
        });
      }
      const drawn = isPart ? [].concat(...(a.wholes || []).map(w => w.mechanisms || [])) : (a.mechanisms || []);
      drawn.forEach(m => {
        if (!m || !m.id) return;
        let mn = nodes[m.id];
        if (!mn) {
          mn = nodes[m.id] = {
            id: m.id, kind: 'mechanism', status: '',
            // A mechanism that is a SPARQL query says so before its words.
            label: m.label || m.id,
            statement: (m.query ? 'Query: ' : '') + (m.label || m.id), desc: m.desc || '',
            module: n.module, mechanism: m, usedBy: [],
          };
        }
        if (mn.usedBy.indexOf(a.id) < 0) mn.usedBy.push(a.id);
        if ((an.mechs || []).indexOf(m.id) < 0) (an.mechs = an.mechs || []).push(m.id);
      });
    });
  });
  model._evidenceNodes = true;
  return model;
}

/** Context, assumptions and justifications: drawn beside each element they
 *  are in context of, even when they are one shared element. */
const CONTEXT_KINDS = ['context', 'assumption', 'justification'];
/** The kinds drawn beside each owner rather than hoisted when shared: the
 *  context kinds, the evidence (an artefact many solutions cite, a
 *  mechanism two artefacts run) and the data references (one selection
 *  hangs on every strategy of a level). One element in many places; the
 *  map marks every copy when one is selected or under the pointer. */
const BESIDE_KINDS = CONTEXT_KINDS.concat(EVIDENCE_KINDS, [IDR_KIND]);
/** The kinds that stack under the element they qualify, in its column,
 *  with the evidence they refer to stacked under them: the context kinds
 *  and the data references. */
const STACK_KINDS = CONTEXT_KINDS.concat([IDR_KIND]);

/** Ids more than one element points at: drawn once, with a line per user.
 *  Context and evidence are left out: they are drawn beside each owner. */
function sharedIds(model) {
  const count = Object.create(null);
  Object.keys(model.nodes).forEach(id => {
    outEdges(model, id).forEach(e => { count[e.to] = (count[e.to] || 0) + 1; });
  });
  return new Set(Object.keys(count).filter(k =>
    count[k] > 1 && !BESIDE_KINDS.includes((model.nodes[k] || {}).kind)));
}

/**
 * The challenges whose challenger stands elsewhere: a challenger that is
 * itself supported somewhere in the argument, or a defeater whose home is
 * another target. The Defeaters view draws each as a hollow copy beside
 * its target. `[{from: target, to: challenger}]`, oriented the way the
 * tree's own challenge edges are, so drawEdge flips both alike and the
 * arrowhead lands on the target.
 */
function crossChallenges(model) {
  const out = [];
  Object.keys(model.nodes).forEach(id => {
    const n = model.nodes[id];
    const hung = new Set(n.defeaters || []);
    (n.challenged_by || []).forEach(c => {
      if (model.nodes[c] && (!hung.has(c) || defeaterHome(model, c) !== id)) {
        out.push({ from: id, to: c });
      }
    });
  });
  return out;
}

/**
 * The home of a defeater: the first target it is hung off, or, when it
 * challenges only links, the subject of its first link. In the Defeaters
 * view a defeater with several targets (an issue against a control, its
 * evidence or the link between them) is drawn once, aside from its home,
 * with what supports it, and as a hollow copy beside each other target.
 * In the map it is a badge on every target.
 */
function defeaterHome(model, did) {
  const d = model.nodes[did] || {};
  const t = (d.challenges || []).find(x => ((model.nodes[x] || {}).defeaters || []).indexOf(did) >= 0);
  return t || ((d.challenges_links || [])[0] || {}).from || null;
}

/**
 * What challenges an element, in the order the map draws it: its
 * defeaters, the claims of the argument that challenge it or cleared it,
 * and the challengers of its links (`link`: rel_meta's entry of that
 * link). One entry per challenger and target.
 */
function challengersOf(model, id) {
  const n = model.nodes[id] || {}, out = [], seen = new Set();
  const add = (by, link) => {
    const k = by + '|' + (link ? link.pred + ':' + link.to : '');
    if (!model.nodes[by] || by === id || seen.has(k)) return;
    seen.add(k);
    out.push({ by, link: link || null });
  };
  (n.defeaters || []).forEach(d => add(d));
  (n.challenged_by || []).forEach(c => add(c));
  // A claim can clear a defeater through the evidence it stands on.
  if (n.kind === 'defeater') (n.cleared_by || []).forEach(c => add(c));
  (n.link_challenged_by || []).forEach(x => add(x.by, x));
  return out;
}

/** Whether GSN's cross lies over an element: it is defeated, or it is a
 *  defeater that a claim of the argument cleared. */
function isDefeated(n) {
  return !!n && (!!n.defeated || (n.kind === 'defeater' && !!n.cleared));
}

/**
 * Where the Defeaters view starts: every challenged element that is no
 * defeater and stands under none (`roots`, in the model's order), and the
 * links of each that are challenged (`links`: id -> the keys `pred:to`).
 * A defeater is drawn aside from its home, and what stands under a
 * defeater is drawn with it.
 */
function challengeRoots(model) {
  if (model._challengeRoots) return model._challengeRoots;
  const under = new Set();
  const down = id => outEdges(model, id).forEach(e => {
    if (!under.has(e.to) && model.nodes[e.to]) { under.add(e.to); down(e.to); }
  });
  Object.keys(model.nodes).forEach(id => { if (model.nodes[id].kind === 'defeater') down(id); });
  const roots = [], links = Object.create(null);
  Object.keys(model.nodes).forEach(id => {
    const n = model.nodes[id];
    if (n.kind === 'defeater' || n.kind === 'module' || under.has(id)) return;
    if (!challengersOf(model, id).length) return;
    roots.push(id);
    (n.link_challenged_by || []).forEach(x => {
      (links[id] = links[id] || new Set()).add(x.pred + ':' + x.to);
    });
  });
  model._challengeRoots = { roots, links };
  return model._challengeRoots;
}

/**
 * The keys of the path that draws `id` in a view: from the root in the
 * map, from the challenged element in the Defeaters view. `view` is the
 * view that is open, or the one the caller asks for; what stands under a
 * defeater is drawn in the Defeaters view alone, and an element that no
 * challenge reaches in the map alone, so the answer names the view too.
 */
function pathInView(model, id, view) {
  const path = ancestors(model, id).concat([id]);
  const d = path.findIndex(p => (model.nodes[p] || {}).kind === 'defeater');
  const under = d >= 0 && d < path.length - 1;
  const both = d === path.length - 1 || (d < 0 && challengeRoots(model).roots.indexOf(id) >= 0);
  const want = under ? 'defeaters' : both ? (view === 'defeaters' ? 'defeaters' : 'map') : 'map';
  const from = want !== 'defeaters' ? 0 : d >= 0 ? Math.max(0, d - 1) : path.length - 1;
  const keys = [];
  path.slice(from).forEach((p, i) => { keys.push(i ? keys[i - 1] + '/' + p : p); });
  return { view: want, keys };
}

/**
 * The lines the selection shows: from an element to each hollow copy of
 * it. Selecting the element shows them all; selecting a copy shows its
 * own; selecting a badge shows those of the answers stacked on it, and
 * selecting any element shows those of the copies that stand on it.
 * `[{from, to}]`, by key, the arrow towards the copy.
 */
function selectionLinks(view, key) {
  const sel = view && view.byKey[key];
  if (!sel) return [];
  const home = id => view.instances.find(i => i.id === id && !i.badge && !i.copy);
  const out = [];
  const add = copy => {
    const h = home(copy.id);
    if (h && !out.some(l => l.to === copy.key)) out.push({ from: h.key, to: copy.key });
  };
  if (sel.copy) add(sel);
  else view.instances.forEach(i => { if (i.copy && i.id === sel.id) add(i); });
  view.instances.forEach(i => { if (i.copy && i.parentKey === sel.key) add(i); });
  return out;
}

/** The artefact entries an element refers to, each preceded by the entry
 *  of the artefact it is part of, when the element refers to parts: that
 *  entry holds the retrieval that returned the parts and the checks with
 *  every part's report. */
function withWholes(list) {
  return [].concat(...(list || []).map(a => (a.wholes || []).concat([a])));
}

/** Text a search query is matched against. */
function haystack(n) {
  const bits = [n.id, n.statement, n.desc, n.module,
                n.argument, n.comment, n.instantiates];
  withWholes(n.artefacts).forEach(a => {
    bits.push(a.id, a.label, a.path, a.item);
    (a.mechanisms || []).forEach(m => bits.push(m.id, m.label));
  });
  (n.idrs || []).forEach(i => bits.push(i.id, i.label, i.item, i.placeholder));
  (n.owners || []).forEach(o => bits.push(o.label, o.iri));
  (n.tags || []).forEach(t => bits.push(t));
  if (n.issue) bits.push(n.issue.type, n.issue.desc, n.issue.raised_by_label);
  (n.refs || []).forEach(r => bits.push(r));
  return bits.filter(Boolean).join(' ').toLowerCase();
}

/** An IRI as its local name, which is what a reader recognises; the full
 *  IRI stays in the title of whatever shows it. */
function shortIri(iri) {
  const s = String(iri || '');
  const cut = Math.max(s.lastIndexOf('#'), s.lastIndexOf('/'));
  return cut >= 0 && cut < s.length - 1 ? s.slice(cut + 1) : s;
}

/** The bucket an element falls in for the status filter. */
function statusOf(n) {
  // Evidence and data references carry no verdict.
  if (EVIDENCE_KINDS.includes(n.kind) || n.kind === IDR_KIND) return '';
  if (n.kind === 'defeater') return 'doubt';   // the reason a claim is doubted
  if (n.in_doubt && n.status === 'sat') return 'doubt';
  return n.status || 'none';
}

/**
 * The fields a search term can name, beyond the free text.
 *
 * The dropdown narrows by status and the checkboxes narrow by element class,
 * which between them cannot say "the goals of one module that are still
 * placeholders". These make it sayable in the box that is already there.
 *
 * A getter may return a list; the term matches if any value contains it. A
 * flag is exposed as the word "yes", so `uninstantiated:yes` reads as it
 * means and a bare `uninstantiated:` asks for the elements that carry it.
 */
const QUERY_FIELDS = {
  id: n => n.id,
  kind: n => n.kind,
  status: n => statusOf(n),
  module: n => n.module,
  argument: n => n.argument,
  arg: n => n.argument,
  uninstantiated: n => (n.uninstantiated ? 'yes' : ''),
  uninst: n => (n.uninstantiated ? 'yes' : ''),
  away: n => (n.away ? 'yes' : ''),
  artefact: n => (n.artefacts || []).map(a => a.id + ' ' + (a.label || '')),
  // `instantiates:<a>.<cy>.G1.1.<s>.<ct>`: every instance of one template element;
  // a bare `instance:`: every element an instantiation made.
  instantiates: n => n.instantiates || '',
  instance: n => (n.instantiates ? 'yes' : ''),
  // `data:CHG-01`: the elements bound to one knowledge-graph item.
  data: n => (n.idrs || []).map(i => (i.placeholder ? i.placeholder + ' ' : '') +
                                      (i.item || '') + ' ' + (i.label || '')),
  // `owner:Lindqvist`: the claims a person stands behind; a bare `issue:`
  //: the review issues; `mechanism:required-vote`: the evidence a mechanism touches.
  owner: n => (n.owners || []).map(o => (o.label || '') + ' ' + (o.iri || '')),
  // `tag:"Change management"`: the elements that carry a tag (gsnaug:tag).
  tag: n => n.tags || [],
  issue: n => (n.issue ? (n.issue.type || 'yes') : ''),
  mechanism: n => withWholes(n.artefacts).reduce((acc, a) =>
    acc.concat((a.mechanisms || []).map(m => m.id + ' ' + (m.label || ''))), []),
};

const EMPTY_QUERY = { text: '', fields: [] };

/**
 * Split a query into free text and `field:value` terms.
 *
 * Only a *known* field name makes a term: `RSC:G1 the thing` stays free text
 * rather than silently becoming a filter on a field nobody has. Values may be
 * quoted for spaces. A leading `-` negates.
 *
 * The free text is one contiguous substring of the haystack, not a set of
 * ANDed words.
 */
function parseQuery(text) {
  const raw = String(text == null ? '' : text).trim();
  if (!raw) return EMPTY_QUERY;
  const fields = [];
  const free = [];
  const tokens = raw.match(/(?:[^\s"]+|"[^"]*")+/g) || [];
  tokens.forEach(tok => {
    const m = /^(-?)([A-Za-z_]+):(.*)$/.exec(tok);
    const key = m && m[2].toLowerCase();
    if (m && Object.prototype.hasOwnProperty.call(QUERY_FIELDS, key)) {
      fields.push({ key: key, neg: m[1] === '-',
                    value: m[3].replace(/^"|"$/g, '').toLowerCase() });
      return;
    }
    free.push(tok.replace(/^"|"$/g, ''));
  });
  return { text: free.join(' ').toLowerCase(), fields: fields };
}

function fieldMatches(n, term) {
  const got = QUERY_FIELDS[term.key](n);
  const vals = Array.isArray(got) ? got : [got];
  // An empty value (`module:`) asks for elements that HAVE one at all.
  const hit = term.value
    ? vals.some(v => v && String(v).toLowerCase().indexOf(term.value) !== -1)
    : vals.some(Boolean);
  return hit !== term.neg;
}

function nodeMatches(n, filter, query) {
  if (filter && filter !== 'all' && statusOf(n) !== filter &&
      !(filter === 'doubt' && n.in_doubt)) {
    return false;
  }
  const q = typeof query === 'string' ? parseQuery(query) : (query || EMPTY_QUERY);
  for (let i = 0; i < q.fields.length; i++) {
    if (!fieldMatches(n, q.fields[i])) return false;
  }
  if (q.text && haystack(n).indexOf(q.text) === -1) return false;
  return true;
}

/**
 * The facets of the toolbar: the software and the control an element is
 * instantiated for (its data references), and the test a solution is
 * evidence for (its tag). Each maps an element to its values.
 */
const FACETS = {
  software: n => dataValues(n, 'software'),
  control: n => dataValues(n, 'control'),
  test: n => (n.kind === 'solution' ? (n.tags || []) : []),
};

/** The values of one placeholder among an element's data references. */
function dataValues(n, placeholder) {
  return (n.idrs || []).filter(i => i.placeholder === placeholder)
    .map(i => String(i.label || '').replace(/^[^=]*=\s*/, '')).filter(Boolean);
}

/** The values each facet can take in a model, in natural order. */
function facetValues(model) {
  const out = {};
  Object.keys(FACETS).forEach(f => {
    const seen = new Set();
    Object.keys(model.nodes).forEach(id => FACETS[f](model.nodes[id]).forEach(v => seen.add(v)));
    out[f] = Array.from(seen).sort((a, b) => a.localeCompare(b, undefined, { numeric: true }));
  });
  return out;
}

/**
 * The elements inside the chosen facets, or null when none is chosen: for
 * each facet, the elements that carry the value and everything under them
 * (their evidence, their context, their defeaters); the facets combine.
 */
function facetSet(model, facets) {
  let within = null;
  Object.keys(FACETS).forEach(f => {
    const want = facets && facets[f];
    if (!want) return;
    const set = new Set();
    const down = id => {
      if (set.has(id) || !model.nodes[id]) return;
      set.add(id);
      outEdges(model, id).forEach(e => down(e.to));
    };
    Object.keys(model.nodes).forEach(id => {
      if (FACETS[f](model.nodes[id]).indexOf(want) >= 0) down(id);
    });
    within = within ? new Set(Array.from(within).filter(id => set.has(id))) : set;
  });
  return within;
}

/**
 * Which nodes survive the filter: a node is kept when it matches, or when
 * anything it points at does. Memoised, so the recursion stays linear even
 * though the shared elements are reached from many places.
 */
function keepSet(model, filter, query, facets) {
  const q = parseQuery(query);
  const narrowing = !!(q.text || q.fields.length);
  const keep = new Set(), hit = new Set();
  const within = facetSet(model, facets);
  if ((filter || 'all') === 'all' && !narrowing && !within) return { keep: null, hit };
  const marks = (filter || 'all') !== 'all' || narrowing;
  const memo = Object.create(null);
  (function walk(id) {
    if (memo[id] !== undefined) return memo[id];
    memo[id] = false;                       // cycle guard
    const n = model.nodes[id];
    if (!n) return false;
    let any = false;
    // An element outside the chosen facets stays only as the trunk of what
    // is inside them: evidence or context that it shares with an element
    // inside (one mechanism behind many artefacts) does not keep it.
    const outside = !!within && !within.has(id);
    outEdges(model, id).forEach(e => {
      const beside = BESIDE_KINDS.includes((model.nodes[e.to] || {}).kind);
      if (walk(e.to) && !(outside && beside)) any = true;
    });
    const self = (!within || within.has(id)) && nodeMatches(n, filter || 'all', q);
    // A facet alone narrows the map and marks nothing as found.
    if (self && marks) hit.add(id);
    memo[id] = self || any;
    if (memo[id]) keep.add(id);
    return memo[id];
  })(model.root);
  return { keep, hit };
}

//: The GSN relationships an edge of the map can stand for, by the edge's rel.
const REL_PRED = { support: 'supportedBy', context: 'inContextOf', challenge: 'challenges' };

/** The relationship an edge draws: the element that holds it (its subject)
 *  and its key there, rel_meta's (`supportedBy:Sn1`). A challenge edge runs
 *  from the target to the challenger, so its subject is the far end. */
function relOf(e) {
  if (!REL_PRED[e.rel] || !e.a || !e.b) return null;
  if (e.link) return { holder: e.b.node, key: 'challenges:' + e.linkId };
  if (e.rel === 'challenge') return { holder: e.b.node, key: 'challenges:' + e.a.id };
  return { holder: e.a.node, key: REL_PRED[e.rel] + ':' + e.b.id };
}

/** Element classes that can be switched off wholesale, independent of status. */
const HIDEABLE = {
  context: n => CONTEXT_KINDS.includes(n.kind),
  challenge: n => n.kind === 'defeater',
  artefact: n => n.kind === 'artefact' || n.kind === 'part',
  mechanism: n => n.kind === 'mechanism',
  // A data reference, and with it the selection artefact only it refers to.
  idr: n => n.kind === IDR_KIND,
  // A placeholder that holds instantiated elements is the trunk they hang
  // from: it stays when the templates are hidden, so the instances do too.
  template: n => !!n.uninstantiated && !n.instance_ancestor,
  // An element made from a template by the rows, and everything under it.
  instance: n => !!n.instantiates,
  // An element of a module that holds no instances: a template the data
  // never reached. The root's module stays, since it is the trunk.
  foreign: (n, model) => !!n.module && !!model && !instantiatedModules(model).has(n.module),
};

/**
 * The modules the instantiated view keeps: the root's, and every module an
 * instance belongs to. Computed once per model.
 */
function instantiatedModules(model) {
  if (!model._instModules) {
    const keep = new Set();
    const root = model.nodes[model.root];
    if (root && root.module) keep.add(root.module);
    Object.keys(model.nodes).forEach(id => {
      const n = model.nodes[id];
      if (n.instantiates && n.module) keep.add(n.module);
    });
    model._instModules = keep;
  }
  return model._instModules;
}

/**
 * The two views. `template` draws the audit pattern (`model.pattern`), the
 * template that an audit argument is an instance of: every element of it
 * stands. `example` draws the public example as built: the instances stand,
 * the placeholders are hidden, and the modules without instances leave the
 * map. Each is a setting of hide switches over the model the view draws.
 */
const MODES = {
  template: { template: false, instance: false, foreign: false },
  example: { template: true, instance: false, foreign: true },
};
const DEFAULT_MODE = 'example';

/** The audit pattern the Template view draws, or null when the build has none. */
function patternOf(model) {
  return model && model.pattern && model.pattern.nodes ? withEvidenceNodes(model.pattern) : null;
}

/** The public example the Example view draws, marked as such, or null. */
function exampleOf(model) {
  if (!model || !model.nodes) return null;
  model.meta = model.meta || {};
  model.meta.example = true;
  return withEvidenceNodes(model);
}

/** Whether a model is the audit pattern. */
function isPattern(model) {
  return !!(model && model.meta && model.meta.pattern);
}

/** Whether a model is the public example: a second case. */
function isExample(model) {
  return !!(model && model.meta && model.meta.example);
}

function hidden(model, id, hide) {
  const n = model.nodes[id];
  if (!n || !hide) return false;
  return Object.keys(HIDEABLE).some(k => hide[k] && HIDEABLE[k](n, model));
}

function visibleEdges(model, id, keep, hide) {
  return outEdges(model, id)
    .filter(e => !keep || keep.has(e.to))
    .filter(e => !hidden(model, e.to, hide));
}

/** Everything opens by default: the dot map is the whole case. */
function defaultCollapsed() { return new Set(); }

/**
 * Every branch closed: each element with something under it is minimised,
 * at every level, so a branch opens one step at a time from the root. The
 * root itself stays open, else the map would be one dot. A shared element
 * is drawn once, apart, and holds nothing on the map, so the walk stops
 * at it.
 */
function allCollapsed(model, roots) {
  const shared = sharedIds(model);
  const out = new Set();
  // `roots`: where the Defeaters view starts (challengeRoots), which
  // stay open as the root of the map does.
  (roots || [model.root]).forEach(root => {
    (function walk(id, key, stack) {
      const kids = outEdges(model, id).filter(e => !stack.has(e.to));
      if (key !== root && kids.length) out.add(key);
      kids.filter(e => !shared.has(e.to)).forEach(e =>
        walk(e.to, key + '/' + e.to, new Set(stack).add(id)));
    })(root, root, new Set());
  });
  return out;
}

/**
 * Tidy left-to-right layout over the visible tree.
 *
 * Instances are keyed by path so a subtree can be minimised where it hangs,
 * and shared elements are pulled out of the recursion entirely and given one
 * instance in a column past everything else.
 */
/**
 * The columns of the evidence, left to right: every solution in one column,
 * every artefact part in the next (when there is one), every artefact in
 * the next, every mechanism in the last, each on the row it was given.
 * Solutions sit at different depths of the argument (a response is
 * shallower than a control's evidence, an issue's deeper); they line up
 * all the same. What stacks under a context or a data reference (`beside`)
 * stays in its strip. A defeater takes no column: it keeps its owner's,
 * marked `aside`, and placeAside() moves it once the columns have their
 * x. Columns left empty are closed up.
 */
function alignEvidence(instances, byKey) {
  const col = kind => instances.filter(i => i.node.kind === kind && !i.beside && !i.aside);
  const sols = col('solution');
  if (sols.length) {
    const solCol = sols.reduce((m, i) => Math.max(m, i.depth), 0);
    sols.forEach(i => { i.depth = solCol; });
    // A part stands where an artefact would: the solution refers to it.
    const arts = col('artefact').concat(col('part'));
    const artKeys = new Set(arts.map(i => i.key));
    const artCol = Math.max(solCol + 1, arts.reduce((m, i) => Math.max(m, i.depth), 0));
    arts.forEach(i => { i.depth = artCol; });
    instances.forEach(i => {
      if (i.node.kind === 'mechanism' && artKeys.has(i.parentKey)) i.depth = artCol + 1;
    });
  }
  // Defeaters keep their owner's column, after the moves above.
  const owner = i => byKey[i.parentKey];
  instances.filter(i => i.node.kind === 'defeater').forEach(i => { i.aside = true; });
  const depthOf = i => {
    let o = i;
    while (o && o.aside) o = owner(o);
    return o ? o.depth : i.depth;
  };
  instances.filter(i => i.aside).forEach(i => { i.depth = depthOf(i); });
  // Close up the columns nothing stands in any more.
  const used = Array.from(new Set(instances.filter(i => !i.aside).map(i => i.depth)))
    .sort((a, b) => a - b);
  const to = new Map(used.map((d, k) => [d, k]));
  instances.forEach(i => { i.depth = to.has(i.depth) ? to.get(i.depth) : i.depth; });
}

/**
 * A defeater stands aside from what it challenges: half a column right of
 * its owner and half a row down, on a diagonal, in line with no other
 * element; a second one on the same owner a step further along the
 * diagonal. Its depth becomes fractional, so an edge to it is a curve.
 */
function placeAside(instances, byKey, colX) {
  const count = Object.create(null);
  instances.filter(i => i.aside).forEach(i => {
    const o = byKey[i.parentKey];
    if (!o) return;
    const was = { cx: i.cx, cy: i.cy };
    const k = count[o.key] = (count[o.key] || 0) + 1;
    const next = colX[Math.floor(o.depth) + 1];
    const dx = Math.max(DOT_R * 4, ((next !== undefined ? next : o.cx + COL_GAP) - o.cx) / 2);
    i.cx = o.cx + dx + (k - 1) * DOT_R * 3;
    i.cy = o.cy + Math.max(PITCH / 2, o.h / 2 + SAT_GAP) + (k - 1) * PITCH;
    i.x = i.cx - i.w / 2;
    i.y = i.cy - i.h / 2;
    // What stacks under the defeater (its context, and the evidence under
    // that) moves with it, and stays under it.
    const my = i.cy - was.cy;
    const strip = instances.filter(n => n.beside && n.parentKey === i.key);
    strip.concat(...strip.map(n => n.stacked || [])).forEach(n => {
      n.cx = i.cx + (n.dx || 0); n.cy += my; n.x = n.cx - n.w / 2; n.y = n.cy - n.h / 2;
      n.depth = o.depth + 0.5;
    });
    i.depth = o.depth + 0.5;
  });
  // Then, with everything in place, off the rows and columns of what stands
  // near each defeater: it moves, with what stacks under it, a pixel at a
  // time, until nothing near it is within a pixel of its row or column.
  instances.filter(i => i.aside && i.node.kind === 'defeater').forEach(i => {
    const own = instances.filter(n => n.parentKey === i.key && n.beside);
    const group = [i].concat(own, ...own.map(n => n.stacked || []));
    const others = instances.filter(n => group.indexOf(n) < 0 && !(n.aside && n.node.kind === 'defeater'));
    const near = () => others.filter(n => Math.abs(n.cx - i.cx) < COL_GAP * 2 && Math.abs(n.cy - i.cy) < PITCH * 6);
    const shift = (dx, dy) => group.forEach(n => {
      n.cx += dx; n.cy += dy; n.x = n.cx - n.w / 2; n.y = n.cy - n.h / 2;
    });
    for (let t = 0; t < 24 && near().some(n => Math.abs(n.cy - i.cy) < 1); t++) shift(0, 1);
    for (let t = 0; t < 24 && near().some(n => Math.abs(n.cx - i.cx) < 1); t++) shift(1, 0);
  });
}

function layout(model, state) {
  const { keep, hit } = keepSet(model, state.filter || 'all', state.query || '', state.facets);
  const collapsed = state.collapsed || new Set();
  const boxed = state.boxed || new Set();
  const shared = sharedIds(model);
  const instances = [], edges = [], sharedLinks = [], byKey = Object.create(null);
  const colW = [];
  let cursor = MARGIN, maxDepth = 0;
  // Top to bottom: the layout runs as it does left to right, on boxes
  // whose width and height are swapped, and its result is turned at the
  // end. A box stays upright; only its place turns.
  const vertical = !!state.vertical;
  const sizeOf = (n, isBox, sharedBy) => {
    const sz = nodeSize(n, isBox, sharedBy);
    return vertical
      ? Object.assign({}, sz, { w: sz.h, h: sz.w, edgeW: sz.round ? SOL_D : sz.h })
      : sz;
  };
  // The two views. The map draws the argument from its root, and every
  // challenge as a badge on its target. The Defeaters view (`focus`)
  // draws the challenged elements alone, each with its defeaters aside.
  const focus = state.view === 'defeaters' ? challengeRoots(model) : null;
  const shows = id => !!model.nodes[id] && (!keep || keep.has(id)) && !hidden(model, id, state.hide);

  /**
   * The badges of an element: one per challenger that is shown, a claim
   * of the argument as a hollow copy, and on a defeater the badges of what
   * challenges it in turn (`stack`). `path` holds the ids under way, so a
   * circle of challenges ends.
   */
  function badgesOf(id, path) {
    if (focus || (state.hide && state.hide.challenge)) return [];
    return challengersOf(model, id).filter(c => shows(c.by) && !path.has(c.by)).map(c => {
      const copy = model.nodes[c.by].kind !== 'defeater';
      return { by: c.by, link: c.link, copy,
               stack: copy ? [] : badgesOf(c.by, new Set(path).add(id)).filter(s => !s.link) };
    });
  }
  // A badge and everything stacked on it, bottom to top.
  const column = b => [b].concat(...b.stack.map(column));
  /** How far the badges on a mark's corner reach above its middle, or 0. */
  function badgeReach(id, h) {
    const tall = badgesOf(id, new Set()).filter(b => !b.link)
      .reduce((m, b) => Math.max(m, column(b).length), 0);
    return tall ? h / 2 + BADGE_DY + BADGE_HH + 0.5 + (tall - 1) * BADGE_STEP : 0;
  }

  function place(id, key, depth, stack, parentKey, leaf) {
    const n = model.nodes[id];
    const isBox = boxed.has(key);
    const size = sizeOf(n, isBox);
    const inst = {
      key, id, node: n, depth, w: size.w, h: size.h, lines: size.lines,
      tagRow: !!size.tagRow,
      // An opened solution is a small circle under a wider text plate, so the
      // arrows have to land on the circle, not on the plate's edge.
      edgeW: size.edgeW || size.w,
      boxed: isBox, hit: hit.has(id), parentKey,
    };
    maxDepth = Math.max(maxDepth, depth);

    // In the map a challenge is a badge on the element, placed at the end
    // (addBadges), so it is no edge here. In the Defeaters view a
    // challenged element shows its challenges and the far end of each
    // challenged link, and that far end (`leaf`) shows nothing more.
    let out = visibleEdges(model, id, keep, state.hide);
    if (!focus) out = out.filter(e => e.rel !== 'challenge');
    else if (leaf) out = [];
    else if (depth === 0) {
      const links = focus.links[id];
      out = out.filter(e => e.rel === 'challenge' || (links && (
        (e.rel === 'support' && links.has('supportedBy:' + e.to)) ||
        (e.rel === 'context' && links.has('inContextOf:' + e.to)))));
    }
    const farEnd = e => !!focus && depth === 0 && e.rel !== 'challenge';
    inst.kidCount = out.length;
    inst.collapsed = collapsed.has(key) && out.length > 0;

    const own = inst.collapsed ? [] : out.filter(e => !shared.has(e.to));
    if (!inst.collapsed) {
      out.filter(e => shared.has(e.to))
         .forEach(e => sharedLinks.push({ from: key, to: e.to, rel: e.rel }));
    }

    // Context and challenges go in the MIDDLE of the support, not at one end.
    // Evidence reads like support: an artefact stands in the column right
    // of the solution that refers to it, level with it when it is the only
    // thing there, and a mechanism one column further, level with its
    // artefact.
    // …except under a context: the artefact a context refers to, and the
    // mechanism behind it, stack vertically under the context, in its
    // column, so everything context-related reads as one vertical strip
    // beside the claim. `stackEvidence` places them once the context has
    // its own row. A data reference stacks the same way, with the artefact
    // it refers to under it.
    const isCtx = STACK_KINDS.includes(n.kind);
    const onward = e => e.rel === 'support' || (EVIDENCE_RELS.includes(e.rel) && !isCtx);
    const support = own.filter(e => onward(e) && !stack.has(e.to));
    const aside = own.filter(e => !onward(e) && !stack.has(e.to) &&
                                  !(isCtx && EVIDENCE_RELS.includes(e.rel)));
    const top = cursor, first = instances.length;
    const placed = support.map(e => Object.assign(
      place(e.to, key + '/' + e.to, depth + 1, new Set(stack).add(id), key, farEnd(e)),
      { rel: e.rel }));
    placed.forEach(p => edges.push({ from: key, to: p.key, rel: p.rel }));
    alignParts(placed, first, top);

    if (placed.length) {
      inst.cy = (placed[0].cy + placed[placed.length - 1].cy) / 2;
      const half = size.h / 2;
      if (inst.cy - half < top) {              // a box taller than its support
        const delta = top - (inst.cy - half);
        for (let i = first; i < instances.length; i++) instances[i].cy += delta;
        inst.cy += delta;
        cursor += delta;
      }
      cursor = Math.max(cursor, inst.cy + half + (isBox ? BOX_GAP : 0));
    } else {
      inst.cy = cursor + size.h / 2;
      cursor += size.h + (isBox ? BOX_GAP : PITCH - DOT_R * 2);
    }
    // A mark with badges keeps the room they take above it, so a badge
    // never stands on the row before: the mark and what it placed move
    // down by what is missing.
    const reach = isBox ? 0 : badgeReach(id, size.h);
    const lift = reach ? (top - 1) - (inst.cy - reach) : 0;
    if (lift > 0) {
      for (let i = first; i < instances.length; i++) instances[i].cy += lift;
      inst.cy += lift;
      cursor += lift;
    }
    inst.spanH = placed.length
      ? placed[placed.length - 1].cy - placed[0].cy + PITCH
      : size.h;

    if (isCtx && !leaf) {
      const low = stackEvidence(inst, depth, new Set(stack).add(id), inst);
      if (inst.stacked.length) {
        cursor = Math.max(cursor, low + (isBox ? BOX_GAP : PITCH - DOT_R * 2));
        inst.spanH = Math.max(inst.spanH, (low - inst.cy) * 2);
      }
    }

    // Context, assumptions, justifications and challenges stack vertically
    // UNDER the element they qualify, in its own column: the GSN placement.
    // They go through the same recursion (so filtering and shared links keep
    // working) and are then moved into place.
    //
    // Only a satellite that brings no subtree can be lifted: one with
    // descendants is laid out in the column to the right, and moving the mark
    // out from over its children would leave them hanging off nothing.
    if (aside.length) {
      const kidStack = new Set(stack).add(id);
      const isLeaf = e => {
        const k = key + '/' + e.to;
        const kids = visibleEdges(model, e.to, keep, state.hide);
        if (collapsed.has(k) && kids.length) return true;   // places nothing
        // The evidence a context carries is stacked under it, so it brings
        // no subtree to the right and the context can still be lifted.
        const ctx = STACK_KINDS.includes((model.nodes[e.to] || {}).kind);
        return kids.every(c => shared.has(c.to) || kidStack.has(c.to) ||
                               (ctx && EVIDENCE_RELS.includes(c.rel)));
      };
      const put = e => Object.assign(
        place(e.to, key + '/' + e.to, depth + 1, new Set(stack).add(id), key, farEnd(e)),
        { rel: e.rel });
      const sats = aside.filter(e => !isLeaf(e)).map(put);
      const satStart = cursor, satFirst = instances.length;
      const lifted = aside.filter(isLeaf).map(put);
      sats.push(...lifted);
      sats.forEach(s => edges.push({ from: key, to: s.key, rel: s.rel }));
      // The prediction is checked rather than trusted: if one of them brought
      // something after all, nothing is reclaimed and it stays where it was.
      // What a context stacked under itself is counted as its own.
      const brought = lifted.reduce((a, s) => a + 1 + (s.stacked || []).length, 0);
      if (lifted.length && instances.length - satFirst === brought) {
        cursor = satStart;
        let bottom = inst.cy + size.h / 2;
        lifted.forEach(s => {
          const delta = (bottom + SAT_GAP + s.h / 2) - s.cy;
          s.depth = depth;
          s.cy += delta;
          s.beside = true;
          bottom = s.cy + s.h / 2;
          // The stack under a context moves with it, into the same column.
          (s.stacked || []).forEach(k => {
            k.depth = depth;
            k.cy += delta;
            bottom = Math.max(bottom, k.cy + k.h / 2);
          });
        });
        cursor = Math.max(cursor, bottom + (isBox ? BOX_GAP : PITCH - DOT_R * 2));
        inst.spanH = Math.max(inst.spanH, (bottom - inst.cy) * 2);
      }
    }

    colW[depth] = Math.max(colW[depth] || 0, size.w);
    instances.push(inst);
    byKey[key] = inst;
    return inst;
  }

  /**
   * The parts a solution refers to and the mechanisms that check them, in
   * line: the parts down one column from the solution's first row, the
   * mechanisms (drawn once, off the first part) down the next from the same
   * row, so the first part and its first check stand level and each row
   * reads across. Only when the solution placed nothing else: every
   * instance it placed is one of its parts or a leaf mechanism of the first.
   */
  function alignParts(placed, from, top) {
    const parts = placed.filter(p => p.node.kind === 'part');
    if (!parts.length || parts.length !== placed.length) return;
    const lead = parts[0];
    const mechs = instances.slice(from).filter(i => i.parentKey === lead.key);
    if (instances.length - from !== parts.length + mechs.length) return;
    if (mechs.some(m => m.node.kind !== 'mechanism' || (m.kidCount && !m.collapsed))) return;
    const down = list => list.reduce((y, i) => {
      i.cy = y + i.h / 2;
      i.spanH = i.h;
      return i.cy + i.h / 2 + (i.boxed ? BOX_GAP : PITCH - DOT_R * 2);
    }, top);
    cursor = Math.max(down(parts), down(mechs));
    lead.spanH = Math.max(lead.spanH, mechs.length ? mechs[mechs.length - 1].cy - lead.cy + PITCH : 0);
  }

  /**
   * The evidence a context carries -- the artefact it refers to, the
   * mechanisms behind that -- stacked vertically under it in its own
   * column, each level under the one before. Every instance placed goes
   * into `root.stacked`, so the lift that moves the context into its
   * claim's column moves the whole strip. Returns the bottom edge.
   */
  function stackEvidence(inst, depth, stack, root) {
    root.stacked = root.stacked || [];
    let bottom = inst.cy + inst.h / 2;
    if (inst.collapsed) return bottom;
    const kids = visibleEdges(model, inst.id, keep, state.hide)
      .filter(e => EVIDENCE_RELS.includes(e.rel) && !stack.has(e.to));
    // A long chain of artefacts or parts that stack nothing under
    // themselves (the regulation items a context quotes) runs down two
    // columns side by side: the first half down the left, the rest down
    // the right, both from the same row.
    const own = kids.filter(e => !shared.has(e.to));
    const leaf = e => ['artefact', 'part'].includes((model.nodes[e.to] || {}).kind) &&
      !visibleEdges(model, e.to, keep, state.hide).some(c =>
        EVIDENCE_RELS.includes(c.rel) && c.to !== inst.id && !stack.has(c.to));
    const split = own.length >= CHAIN_SPLIT_MIN && own.every(leaf)
      ? Math.ceil(own.length / 2) : 0;
    const top = bottom, sizes = [];
    kids.forEach(e => {
      if (shared.has(e.to)) {
        if (inst !== root) sharedLinks.push({ from: inst.key, to: e.to, rel: e.rel });
        return;
      }
      if (split && sizes.length === split) bottom = top;   // the right column starts
      sizes.push(e.to);
      const k = inst.key + '/' + e.to;
      const isB = boxed.has(k);
      const sz = sizeOf(model.nodes[e.to], isB);
      const si = {
        key: k, id: e.to, node: model.nodes[e.to], depth,
        w: sz.w, h: sz.h, lines: sz.lines, edgeW: sz.edgeW || sz.w, boxed: isB,
        tagRow: !!sz.tagRow,
        hit: hit.has(e.to), parentKey: inst.key, kidCount: 0, collapsed: false,
        beside: true, spanH: sz.h,
      };
      const more = visibleEdges(model, e.to, keep, state.hide);
      si.kidCount = more.length;
      si.collapsed = collapsed.has(k) && more.length > 0;
      si.cy = bottom + SAT_GAP + sz.h / 2;
      bottom = si.cy + sz.h / 2;
      instances.push(si);
      byKey[k] = si;
      edges.push({ from: inst.key, to: k, rel: e.rel });
      root.stacked.push(si);
      if (split && sizes.length > split) si.right = true;
      bottom = Math.max(bottom, stackEvidence(si, depth, new Set(stack).add(inst.id), root));
    });
    if (split) {
      // Two wings around a spine under the element: the line runs down
      // the middle, and each mark stands clear of it on its side.
      const placed = root.stacked.slice(-own.length);
      const half = list => list.reduce((m, i) => Math.max(m, i.w / 2), 0);
      const dl = half(placed.filter(i => !i.right)) + CHAIN_SPLIT_GAP;
      const dr = half(placed.filter(i => i.right)) + CHAIN_SPLIT_GAP;
      placed.forEach(i => { i.wing = true; i.dx = i.right ? dr : -dl; });
      bottom = placed.reduce((m, i) => Math.max(m, i.cy + i.h / 2), bottom);
    }
    return bottom;
  }

  const roots = focus ? focus.roots.filter(shows)
    : model.nodes[model.root] && (!keep || keep.has(model.root)) ? [model.root] : [];
  roots.forEach((r, k) => {
    if (k) cursor += GROUP_GAP;
    place(r, r, 0, new Set(), null);
  });

  // Satellites were laid out one column right and then moved back into their
  // owner's, so the depth reached during placement is not the depth in use.
  maxDepth = instances.reduce((m, i) => Math.max(m, i.depth), 0);

  /* The shared elements, once each, in a column past the tree. */
  const usedShared = [];
  sharedLinks.forEach(l => {
    if (usedShared.indexOf(l.to) === -1) usedShared.push(l.to);
  });

  /* …except when they are evidence joining evidence: when everything hoisted
     is a solution AND the tree's last column is nothing but solutions, they
     join it instead of standing beside it, and the evidence reads as one
     column again. */
  const treeTail = instances.filter(i => i.depth === maxDepth);
  const mergeShared = usedShared.length > 0 && treeTail.length > 0 &&
    treeTail.every(i => isRound(i.node)) &&
    usedShared.every(id => isRound(model.nodes[id]));
  const sharedCol = mergeShared ? maxDepth : maxDepth + 1;

  const taken = mergeShared
    ? instances.filter(i => i.depth === sharedCol)
               .map(i => ({ cy: i.cy, h: i.h })).sort((a, b) => a.cy - b.cy)
    : [];
  const clearRow = (cy, h) => {
    let y = cy;
    taken.forEach(t => {
      const need = (h + t.h) / 2 + (PITCH - DOT_R * 2);
      if (Math.abs(t.cy - y) < need) y = t.cy + need;
    });
    return y;
  };
  const sharedStep = mergeShared ? PITCH - DOT_R * 2 : PITCH * 3;

  const sharedInst = Object.create(null);
  let lastShared = null;
  let evidenceBottom = -Infinity;   // the column right of the hoisted one
  const placeShared = ids => ids
    .map(id => {
      const users = sharedLinks.filter(l => l.to === id)
        .map(l => byKey[l.from]).filter(Boolean);
      const mean = users.reduce((a, u) => a + u.cy, 0) / (users.length || 1);
      return { id, mean };
    })
    .sort((a, b) => a.mean - b.mean)
    .forEach(s => {
      const key = '@' + s.id;
      const isBox = boxed.has(key);
      const sharedBy = sharedLinks.filter(l => l.to === s.id).length;
      const size = sizeOf(model.nodes[s.id], isBox, sharedBy);
      const inst = {
        key, id: s.id, node: model.nodes[s.id], depth: sharedCol,
        w: size.w, h: size.h, lines: size.lines, edgeW: size.edgeW || size.w,
        boxed: isBox, tagRow: !!size.tagRow,
        hit: hit.has(s.id), kidCount: 0, collapsed: false, spanH: size.h,
        sharedBy,
      };
      const min = lastShared
        ? lastShared.cy + lastShared.h / 2 + size.h / 2 + sharedStep
        : MARGIN + size.h / 2;
      inst.cy = clearRow(Math.max(s.mean, min), size.h);
      colW[sharedCol] = Math.max(colW[sharedCol] || 0, size.w);
      instances.push(inst);
      byKey[key] = inst;
      sharedInst[s.id] = inst;
      // A hoisted element is drawn without its tree, but the evidence it
      // carries (an artefact, the mechanisms behind it) stands under it in
      // the same column, as it would anywhere else on the map.
      // An artefact goes one column to the right, level with its owner (or
      // below the last one placed there); its mechanisms one column further,
      // level with it, stacking down.
      let bottom = inst.cy + size.h / 2;
      const evidenceOf = nid => visibleEdges(model, nid, keep, state.hide)
        .filter(e => EVIDENCE_KINDS.includes((model.nodes[e.to] || {}).kind) ||
                     (model.nodes[e.to] || {}).kind === IDR_KIND);
      const putSat = (parent, e, col, top) => {
        const k = parent.key + '/' + e.to;
        const isB = boxed.has(k);
        const sz = sizeOf(model.nodes[e.to], isB);
        const si = {
          key: k, id: e.to, node: model.nodes[e.to], depth: col,
          w: sz.w, h: sz.h, lines: sz.lines, edgeW: sz.edgeW || sz.w, boxed: isB,
        tagRow: !!sz.tagRow,
          hit: hit.has(e.to), parentKey: parent.key, kidCount: 0, collapsed: false,
          beside: col === parent.depth, spanH: sz.h,
        };
        si.cy = top + sz.h / 2;
        let low = si.cy + sz.h / 2;
        colW[col] = Math.max(colW[col] || 0, sz.w);
        instances.push(si);
        byKey[k] = si;
        edges.push({ from: parent.key, to: k, rel: e.rel });
        const more = evidenceOf(e.to);
        si.kidCount = more.length;
        si.collapsed = collapsed.has(k) && more.length > 0;
        if (!si.collapsed) {
          let kidTop = top;                    // level with this node, next column
          more.forEach(x => {
            const l = putSat(si, x, col + 1, kidTop);
            kidTop = l + SAT_GAP;
            low = Math.max(low, l);
          });
        }
        return low;
      };
      const kids = evidenceOf(s.id);
      inst.kidCount = kids.length;
      inst.collapsed = collapsed.has(key) && kids.length > 0;
      if (!inst.collapsed) {
        let right = Math.max(inst.cy - size.h / 2, evidenceBottom + SAT_GAP);
        kids.forEach(e => {
          const low = putSat(inst, e, sharedCol + 1, right);
          right = low + SAT_GAP;
          evidenceBottom = low;
          bottom = Math.max(bottom, low);
        });
      }
      inst.spanH = Math.max(inst.spanH, (bottom - inst.cy) * 2);
      lastShared = { cy: bottom, h: 0 };
      cursor = Math.max(cursor, bottom + MARGIN);
    });
  placeShared(usedShared);
  sharedLinks.forEach(l => {
    if (sharedInst[l.to] && byKey[l.from]) {
      edges.push({ from: l.from, to: '@' + l.to, rel: l.rel, shared: true });
    }
  });

  /* A challenge from inside the argument draws no line across the map: it
     is a hollow copy on its target (addBadges in the map, addCopies in the
     Defeaters view), and the selection shows the line (selectionLinks). */
  const byId = Object.create(null);
  instances.forEach(i => { (byId[i.id] = byId[i.id] || []).push(i); });
  /* A part is checked against the graph by the mechanisms of its artefact
     (rule RL-AUG-part_inherits_checkable_with), drawn once under the same solution: off the first part, or
     off the artefact itself when the solution refers to it beside its parts
     (the policy file and its excerpts). A line from every part to each of
     them that it does not stand under: many parts, one mechanism. */
  instances.filter(i => i.node.kind === 'part').forEach(pi => {
    const kin = instances.filter(x => x.node.kind === 'mechanism' && byKey[x.parentKey] &&
                                      ['part', 'artefact'].includes(byKey[x.parentKey].node.kind) &&
                                      byKey[x.parentKey].parentKey === pi.parentKey);
    (pi.node.checkMechs || []).forEach(mid => {
      const m = kin.find(x => x.id === mid);
      if (m && m.parentKey !== pi.key) edges.push({ from: pi.key, to: m.key, rel: 'mechanism', partLink: true });
    });
  });
  /* A challenge to a link, in the Defeaters view: from every drawn copy of
     the challenger to the link's dot. `link` is the link's key on its
     subject (`supportedBy:Sn1`, rel_meta's key); the renderer finds the dot
     by the subject's copy. In the map it is a badge on that dot. */
  if (focus) instances.forEach(s => {
    (s.node.link_challenged_by || []).forEach(x => {
      (byId[x.by] || []).forEach(c => {
        edges.push({ from: s.key, to: c.key, rel: 'challenge', link: x.pred + ':' + x.to, linkId: x.id });
      });
    });
  });

  alignEvidence(instances, byKey);

  const lastCol = instances.reduce((m, i) => Math.max(m, i.depth), 0);
  for (let d = 0; d <= lastCol; d++) colW[d] = 0;
  // A defeater stands aside, between the columns (placeAside below), so
  // it widens none.
  // A mark on a wing of a split chain (dx) widens its column on both
  // sides, so the column stays centred on the spine.
  instances.forEach(i => {
    if (!i.aside) colW[i.depth] = Math.max(colW[i.depth] || 0, i.w + 2 * Math.abs(i.dx || 0));
  });

  // A column of nothing but solutions is pulled in close to the goals it
  // evidences: that last hop is a claim and the evidence for it.
  const allSolutions = [];
  instances.forEach(i => {
    if (i.aside) return;
    if (allSolutions[i.depth] === undefined) allSolutions[i.depth] = true;
    if (!isRound(i.node)) allSolutions[i.depth] = false;
  });
  const gapBefore = d => COL_GAP * (allSolutions[d] ? SOL_COL_GAP : 1);

  const colX = [];
  let x = MARGIN;
  for (let d = 0; d <= lastCol; d++) {
    if (d) x += gapBefore(d);
    colX[d] = x;
    x += colW[d] || DOT_R * 2;
  }
  instances.forEach(i => {
    i.cx = colX[i.depth] + (colW[i.depth] || DOT_R * 2) / 2 + (i.dx || 0);
    i.x = i.cx - i.w / 2;
    i.y = i.cy - i.h / 2;
  });
  placeAside(instances, byKey, colX);

  /**
   * The Defeaters view: a challenger that the argument holds elsewhere (a
   * claim that answers a defeater, a defeater whose home is another
   * element) is a hollow copy beside what it challenges, a step down the
   * diagonal, with a short arrow. A second one stands a step further.
   */
  function addCopies() {
    const cross = Object.create(null);
    crossChallenges(model).forEach(c => { (cross[c.from] = cross[c.from] || []).push(c.to); });
    instances.slice().forEach(o => {
      (cross[o.id] || []).filter(shows).forEach((c, k) => {
        const key = o.key + '/' + c;
        if (byKey[key]) return;
        const sz = sizeOf(model.nodes[c], false);
        const inst = {
          key, id: c, node: model.nodes[c], copy: true, parentKey: o.key, depth: o.depth + 0.25,
          w: sz.w, h: sz.h, lines: [], edgeW: sz.w, boxed: false, hit: hit.has(c),
          kidCount: 0, collapsed: false, spanH: sz.h,
          cx: o.cx + o.w / 2 + COPY_DX + k * DOT_R * 3,
          cy: o.cy + o.h / 2 + COPY_DY + k * PITCH,
        };
        inst.x = inst.cx - inst.w / 2;
        inst.y = inst.cy - inst.h / 2;
        instances.push(inst);
        byKey[key] = inst;
        edges.push({ from: o.key, to: key, rel: 'challenge', copy: true });
      });
    });
  }
  if (focus) {
    addCopies();
    // Each challenged element and what stands with it is one group: a
    // group that reaches into the one before moves down, with all of it.
    let floor = -Infinity;
    roots.forEach(r => {
      const group = instances.filter(i => i.key === r || i.key.indexOf(r + '/') === 0);
      if (!group.length) return;
      const top = Math.min.apply(null, group.map(i => i.cy - i.h / 2));
      const down = Math.max(0, floor - top);
      if (down) group.forEach(i => { i.cy += down; i.y += down; });
      floor = Math.max.apply(null, group.map(i => i.cy + i.h / 2)) + GROUP_GAP;
    });
    if (isFinite(floor)) cursor = Math.max(cursor, floor - GROUP_GAP + PITCH);
  }

  const width = Math.max(x + MARGIN + BADGE_ROOM, 320);
  const height = Math.max(cursor + MARGIN, 200);
  edges.forEach(e => { e.a = byKey[e.from]; e.b = byKey[e.to]; });
  // A defeater placed under an element only for a link of it hangs there
  // without an arrow into the element: its arrow is the link edge above.
  const drawn = edges.filter(e => !(e.rel === 'challenge' && !e.copy && !e.link && e.a && e.b &&
                                    (e.a.node.defeaters || []).indexOf(e.b.id) < 0));
  if (vertical) {
    // Each mark keeps what the layout gave it (`lay`: the edges are worked
    // out there and turned with it) and takes its turned place.
    instances.forEach(i => {
      i.lay = { cx: i.cx, cy: i.cy, x: i.x, y: i.y, w: i.w, h: i.h, edgeW: i.edgeW, dx: i.dx };
      const w = i.h, h = i.w;
      i.cx = i.lay.cy; i.cy = i.lay.cx;
      i.w = w; i.h = h;
      i.x = i.cx - w / 2; i.y = i.cy - h / 2;
      i.edgeW = i.boxed && isRound(i.node) ? SOL_D : w;
    });
  }

  /**
   * The map's badges, placed last, where every mark already stands. A
   * badge touches the upper right corner of its target; a second
   * challenger of the same target stands to its right. What challenges a
   * defeater is stacked on its badge, upwards. A challenger of a link
   * stands on the dot of that link (`onLink`: the renderer knows where
   * the dot is and moves the badge there), or on the element when the
   * far end of the link is not drawn.
   */
  function addBadges() {
    const mk = (b, key, host, cx, cy, onLink) => {
      const w = BADGE_HW * 2, h = BADGE_HH * 2;
      const inst = {
        key, id: b.by, node: model.nodes[b.by], badge: true, copy: b.copy, parentKey: host.key,
        depth: Math.floor(host.depth) + 0.25, cx, cy, x: cx - w / 2, y: cy - h / 2, w, h,
        lines: [], edgeW: w, boxed: false, hit: hit.has(b.by), kidCount: 0, collapsed: false,
        spanH: h, onLink: onLink || null,
      };
      if (vertical) inst.lay = { cx: cy, cy: cx, x: inst.y, y: inst.x, w: h, h: w, edgeW: h };
      instances.push(inst);
      byKey[key] = inst;
      return inst;
    };
    instances.slice().forEach(host => {
      let side = 0;
      badgesOf(host.id, new Set()).forEach(b => {
        const far = b.link && !host.collapsed
          ? byKey[host.key + '/' + b.link.to] || byKey['@' + b.link.to] : null;
        let key = host.key + '/' + b.by;
        if (byKey[key]) key = host.key + '/@' + (b.link ? b.link.pred + ':' + b.link.to : 'on') + '/' + b.by;
        if (byKey[key]) return;
        let cx, cy;
        if (far) {
          cx = (host.cx + far.cx) / 2 + BADGE_LINK.dx;
          cy = (host.cy + far.cy) / 2 + BADGE_LINK.dy;
        } else {
          cx = (host.boxed ? host.x + host.w : host.cx + host.w / 2 + BADGE_DX) + side * BADGE_SIDE;
          cy = host.boxed ? host.y : host.cy - host.h / 2 - BADGE_DY;
          side += 1;
        }
        const base = mk(b, key, host, cx, cy,
                        far ? { from: host.key, link: b.link.pred + ':' + b.link.to } : null);
        let up = 0;
        const stackOn = (list, under) => list.forEach(s => {
          const k = under.key + '/' + s.by;
          if (byKey[k]) return;
          up += 1;
          const inst = mk(s, k, under, cx, cy - up * BADGE_STEP, null);
          inst.onBadge = base.key;
          stackOn(s.stack, inst);
        });
        stackOn(b.stack, base);
      });
    });
  }
  addBadges();

  return {
    instances, edges: drawn, byKey, vertical, focus: !!focus,
    width: vertical ? Math.max(height, 320) : width,
    height: vertical ? Math.max(width, 200) : height,
    matched: hit.size, filtered: !!keep, sharedCol,
  };
}

//: Rough advance widths, enough to size a pill.
function textWidth(txt, size) {
  let w = 0;
  for (const ch of txt) {
    const cp = ch.codePointAt(0);
    w += (cp >= 0x1F000 ? 1.25 : cp >= 0x2000 ? 0.85 : 0.6) * size;
  }
  return w;
}

/**
 * The tinted pill a number rides on, measured from its text. On the map it
 * must fit inside ONE slot; an opened box has the room.
 */
function pillBox(text, size, boxed) {
  const pad = size * 0.45;
  return {
    w: textWidth(text, size) + pad * 2,
    h: boxed ? size * 1.6 : Math.min(size * 1.6, PITCH - 0.6),
    pad,
  };
}

/**
 * Arrow-key movement over the drawn map.
 *
 * Up/down walk the column the element is in: same level, in drawn order:
 * and wrap at the ends. Left/right step to the neighbouring level and land on
 * whatever sits nearest vertically; they wrap too.
 */
function navigate(view, key, dir) {
  const all = view.instances;
  if (!all.length) return null;
  const cur = view.byKey[key];
  if (!cur) return all[0].key;
  // Turned top to bottom, the arrows turn with the map.
  if (view.vertical) dir = { up: 'left', down: 'right', left: 'up', right: 'down' }[dir] || dir;
  const fan = i => (i.lay || i).cy;

  if (dir === 'up' || dir === 'down') {
    const col = all.filter(i => i.depth === cur.depth).sort((a, b) => fan(a) - fan(b));
    const at = col.findIndex(i => i.key === cur.key);
    const step = dir === 'down' ? 1 : -1;
    return col[(at + step + col.length) % col.length].key;
  }
  if (dir !== 'left' && dir !== 'right') return cur.key;

  const depths = Array.from(new Set(all.map(i => i.depth))).sort((a, b) => a - b);
  const at = depths.indexOf(cur.depth);
  const step = dir === 'right' ? 1 : -1;
  const want = depths[(at + step + depths.length) % depths.length];
  let best = null;
  all.forEach(i => {
    if (i.depth !== want) return;
    if (!best || Math.abs(fan(i) - fan(cur)) < Math.abs(fan(best) - fan(cur))) best = i;
  });
  return best ? best.key : cur.key;
}

/* ---------- detail / summary markup ---------- */

/** The marks beside an element's name. */
function chip(n) {
  const bits = [];
  if (n.status && n.kind !== 'defeater' &&
      (n.kind === 'goal' || n.status !== 'none')) {
    bits.push('<span class="ac-chip ac-' + n.status + '">' +
              esc(STATUS_LABEL[n.status] || n.status) + '</span>');
  }
  if (n.in_doubt) bits.push('<span class="ac-chip ac-doubt">in doubt</span>');
  if (n.defeated) bits.push('<span class="ac-chip ac-defeated">defeated</span>');
  if (n.kind === 'defeater' && n.cleared) {
    bits.push('<span class="ac-chip ac-cleared" title="A claim the argument ' +
              'establishes rebuts this objection, so it casts no doubt.">cleared</span>');
  }
  // The status chip already says "undeveloped" when the status is na.
  if (n.undeveloped && n.status !== 'na') {
    bits.push('<span class="ac-chip ac-undev">undeveloped</span>');
  }
  if (n.uninstantiated) {
    bits.push('<span class="ac-chip ac-uninst" title="A placeholder the template ' +
              'leaves to be filled in. It casts no doubt and carries no ' +
              'verdict until it is instantiated.">uninstantiated</span>');
  }
  if (n.instantiates) {
    bits.push('<span class="ac-chip ac-inst" title="Made from the template element ' +
              esc(n.instantiates) + ' by the rows of its instantiation. Its data ' +
              'references name the knowledge-graph items it is bound to.">instance</span>');
  }
  if (n.away) {
    bits.push('<span class="ac-chip ac-away" title="An away goal: it belongs to ' +
              'another module and is referenced here.">away goal</span>');
  }
  return bits.join(' ');
}

function parentsOf(model) {
  const parents = {};
  Object.keys(model.nodes).forEach(id => {
    outEdges(model, id).forEach(e => {
      (parents[e.to] = parents[e.to] || []).push(id);
    });
  });
  return parents;
}

function ancestors(model, id) {
  const parents = parentsOf(model);
  const path = [], seen = new Set();
  let p = (parents[id] || [])[0];
  while (p && !seen.has(p)) { seen.add(p); path.unshift(p); p = (parents[p] || [])[0]; }
  return path;
}

/** The multiplicity a relationship declares, as text: `1..N`, `optional`. */
function multText(n, rel, target) {
  const meta = ((n && n.rel_meta) || {})[rel + ':' + target];
  if (!meta) return '';
  const bits = [];
  if (meta.multiple || meta.min != null || meta.max != null) {
    bits.push((meta.min == null ? '0' : meta.min) + '..' + (meta.max == null ? 'N' : meta.max));
  } else if (meta.optional) {
    bits.push('optional');
  }
  if (meta.choice) bits.push('choice');
  return bits.join(' · ');
}

/** "link in doubt" when a standing challenge to that link of `n` puts it in doubt. */
function linkDoubtText(n, rel, target) {
  return ((n && n.links_in_doubt) || []).indexOf(rel + ':' + target) >= 0 ? 'link in doubt' : '';
}

/**
 * A collapsible subsection of a sidebar card. `html` starts with an <h4>:
 * the heading becomes the fold's summary, what follows is its body. The
 * fold's key (scope and heading, without any count in it) names it for the
 * remembered open state; the renderer applies that after drawing. Open
 * unless `closed`.
 */
function fold(scope, html, closed, extraClass) {
  const m = /^\s*<h4>([\s\S]*?)<\/h4>/.exec(html || '');
  if (!m) return html || '';
  const name = m[1].replace(/<[^>]*>/g, '').replace(/\s*\(.*$/, '').trim()
    .toLowerCase().replace(/[^a-z0-9]+/g, '-');
  return '<details class="ac-fold' + (extraClass ? ' ' + extraClass : '') +
    '" data-fold="' + esc(scope + ':' + name) + '"' + (closed ? '' : ' open') +
    '><summary>' + m[1] + '</summary>' + html.slice(m[0].length) + '</details>';
}

/**
 * A sidebar card: a head that always shows, and a body the chevron beside
 * it folds away. The renderer keeps the folded state per card.
 */
function cardHtml(key, head, body) {
  return '<div class="ac-cardhead">' + head +
    '<button type="button" class="ac-cardfold" data-card="' + esc(key) + '" ' +
    'aria-expanded="true" aria-label="Fold or open this card" ' +
    'title="Fold this card to its title, or open it again"></button></div>' +
    '<div class="ac-cardbody">' + body + '</div>';
}

function artefactsHtml(n) {
  if (!n.artefacts || !n.artefacts.length) return '';
  return '<h4>Artefacts</h4>' + n.artefacts.map(a => artefactHtml(a, true)).join('');
}

/** A two-column table of properties: [[name, html], ...]. */
function propTable(rows) {
  // A 'wide' row puts its name over its value, across both columns.
  return '<table class="ac-props"><tbody>' + rows.map(r => r[2] === 'wide'
    ? '<tr class="ac-wide-name"><th colspan="2">' + esc(r[0]) + '</th></tr>' +
      '<tr><td colspan="2">' + r[1] + '</td></tr>'
    : '<tr><th>' + esc(r[0]) + '</th><td>' + r[1] + '</td></tr>').join('') + '</tbody></table>';
}

/** One artefact as a property table: its name (linked when it has a URL),
 *  path, description, snippet, storage and parts. Its mechanisms are
 *  relations: the Relations chart links them, and each mechanism's own
 *  card shows the details. `named` puts the name first even without a
 *  link: a claim lists several artefacts, each table must say which. */
function artefactHtml(a, named) {
  const href = a.url || (a.path && /^https?:/.test(a.path) ? a.path : '');
  // The artefact's id is a handle, not a fact about the file: only the
  // label (the file's name) is shown, with the link when there is one.
  const rows = [];
  // On the artefact's own card the label is the statement; it is repeated
  // only as the link.
  if (named || href) {
    rows.push(['artefact',
      href ? '<a href="' + esc(href) + '" target="_blank" rel="noopener">' +
             esc(a.label || a.path || href) + '</a>'
           : esc(a.label || a.path || '')]);
  }
  if (a.path && a.label && a.path !== a.label) rows.push(['path', esc(a.path)]);
  (a.locations || []).forEach(l => rows.push(['location', '<code>' + esc(l) + '</code>']));
  if (a.desc) rows.push(['description', esc(a.desc)]);
  // The heading over the table, which then has the
  // card's full width. The artefact's name stands over its snippet.
  const snipTitle = a.label || a.path ? '<div class="ac-sniptitle">' + esc(a.label || a.path) + '</div>' : '';
  if (a.snippet && showSnippets && a.table && a.table.columns) {
    rows.push(['snippet', snipTitle + '<div class="ac-snippet ac-snippet-table">' + snippetTableHtml(a.table) + '</div>', 'wide']);
  } else if (a.snippet) {
    rows.push(['snippet', snipTitle + '<pre class="ac-snippet">' + esc(a.snippet) + '</pre>', showSnippets ? 'wide' : '']);
  }
  if (a.storage) {
    rows.push(['stored in', esc(a.storage.label || '') +
      (a.storage.url ? ' <code>' + esc(a.storage.url) + '</code>' : '')]);
  }
  if (a.parts) rows.push(['items retrieved', String(a.parts)]);
  if (a.generated_by) rows.push(['generated by', esc(a.generated_by)]);
  if (a.created) rows.push(['created', esc(a.created)]);
  // The checksum of the file's content: a later change of the file is
  // found by it. The first twelve digits are enough to tell files apart.
  if (a.sha256) rows.push(['SHA-256', '<code title="' + esc(a.sha256) + '">' + esc(a.sha256.slice(0, 12)) + '…</code>']);
  return propTable(rows);
}

// In the order every list of mechanisms is given: generated, retrieved, checked.
const MECH_ROLE = { generation: 'generated with', retrieval: 'retrieved with',
                    check: 'checked with' };

/** What is known about a mechanism, as [name, plain text] rows: whether
 *  it is automated, what its checks decide (gsnaug:decides: truth sets
 *  gsn:true by the rules of the group truth_from_report, validity gsn:valid by the rules of the group validity_from_report), when it ran, what
 *  it answered, what it requires. */
function mechanismRows(m) {
  const rows = [];
  if (!m) return rows;
  if (m.automated === true) rows.push(['automated', 'true']);
  else if (m.automated === false) rows.push(['automated', 'false']);
  if (m.decides && m.decides.length) rows.push(['decides', m.decides.join(' and ')]);
  if (m.path && !m.query) rows.push(['script', m.path]);
  if (m.ran) rows.push(['ran', m.ran.replace('T', ' ').slice(0, 16)]);
  if (m.reviewed_by) rows.push(['reviewed by', m.reviewed_by]);
  if (typeof m.rows === 'number' && (m.ran || m.rows)) rows.push(['rows', String(m.rows)]);
  if (typeof m.true === 'number') {
    rows.push(['answers', m.true + ' true, ' + m.false + ' false' +
               (m.false ? ' → ' + m.false + ' issue(s) raised' : '')]);
  }
  if (m.requires && m.requires.length) {
    rows.push(['requires', m.requires.map(r => r.label || shortIri(r.iri)).join(', ')]);
  }
  return rows;
}

/** The same, as short facts for a tooltip. */
function mechanismFacts(m) {
  return mechanismRows(m).map(r =>
    r[0] === 'automated' ? (r[1] === 'true' ? 'automated' : 'manual')
    : r[0] === 'answers' ? r[1]
    : r[0] + ' ' + r[1]);
}

/** The newest unstruck report a mechanism left, in a few words: the one
 *  that decides the solution (the rules of the group truth_from_report): or '' when it left none. */
function newestReportText(m) {
  const now = newestReports(m);
  if (!now.length) return '';
  if (now.length > 1) {
    const bad = now.filter(r => !r.conforms).length;
    return now.length + ' parts: ' + (bad ? bad + ' do not conform' : 'all conform');
  }
  const r = now[0];
  return 'report ' + (r.time ? r.time.replace('T', ' ').slice(0, 16) : 'undated') + ': ' +
    (r.conforms ? 'conforms' : 'does not conform') +
    (r.n_findings ? ', ' + r.n_findings + ' finding(s)' : '');
}

/** The newest unstruck report a mechanism left over each thing it checked:
 *  the artefact, or each part (an artefact in its own right). The reports
 *  come newest first. */
function newestReports(m) {
  const seen = new Set();
  return ((m && m.reports) || []).filter(r => {
    if (r.struck || seen.has(r.target || '')) return false;
    seen.add(r.target || '');
    return true;
  });
}

/**
 * The evidence mechanisms (OntoGSN Augmentation), one property table each:
 * how it is used (retrieved with, checked with, generated with), whether
 * it is automated, when it last ran, what it answered, the reports it
 * left, and the SPARQL query under a fold so the reader can run it by hand.
 */
function mechanismsHtml(list) {
  if (!list || !list.length) return '';
  return list.map(m => {
    // The id and the label are the card's head and statement; the table
    // starts with what the head does not say.
    const rows = [];
    if (m.role) rows.push(['role', esc(MECH_ROLE[m.role] || m.role)]);
    mechanismRows(m).forEach(r => rows.push([r[0], esc(r[1])]));
    // What the mechanism found, as the reports it left (the OntoGSN
    // Augmentation rules of the group truth_from_report): the newest unstruck one decides the solution
    // that refers to the artefact, one per part when the solution refers to
    // parts. Earlier reports are history.
    const deciding = new Set(newestReports(m));
    (m.reports || []).forEach(r => {
      const when = r.time ? r.time.replace('T', ' ').slice(0, 16) : 'undated';
      let head = when + ': ' +
        (r.struck ? 'struck' : (r.conforms ? 'conforms' : 'does not conform')) +
        (r.over_part ? ' (over ' + (r.target_label || 'a part') + ')' : '') +
        (r.n_findings ? ', ' + r.n_findings + ' finding(s)' : '') +
        (r.by ? ', by ' + r.by : '');
      if (deciding.has(r)) {
        head +=r.conforms ? ' → counts for the solution (rule group truth_from_report)'
                           : ' → the solution is not true (rule group truth_from_report)';
      }
      const findings = (r.findings || []).length
        ? '<details class="ac-query"><summary>findings</summary><ul class="ac-attn">' +
          r.findings.map(f => '<li>' +
            (f.focus_label ? '<code>' + esc(f.focus_label) + '</code> ' : '') +
            esc(f.message || '') + '</li>').join('') + '</ul></details>'
        : '';
      rows.push(['report', esc(head) + findings]);
    });
    if (m.desc) rows.push(['description', esc(m.desc)]);
    if (m.program) {
      rows.push(['Python', '<details class="ac-query"><summary>' +
        (m.program_file ? '<code>' + esc(m.program_file) + '</code>' : 'program') +
        (m.endpoint ? ' <span class="ac-muted">over ' + esc(m.endpoint) + '</span>' : '') +
        '</summary><pre>' + esc(m.program) + '</pre></details>']);
    }
    if (m.query) {
      rows.push(['SPARQL', '<details class="ac-query"><summary>' +
        (m.query_file ? '<code>' + esc(m.query_file) + '</code>' : 'query') +
        (m.endpoint ? ' <span class="ac-muted">against ' + esc(m.endpoint) + '</span>' : '') +
        '</summary><pre>' + esc(m.query) + '</pre></details>']);
    }
    return propTable(rows);
  }).join('');
}

/**
 * One block of the Relations chart: the related element, coloured by its
 * verdict where it has one (a claim satisfied, not satisfied or in doubt;
 * an objection that stands), neutral otherwise. The tip names the element,
 * its kind, its state, what the caller adds (a multiplicity, a role) and
 * its words; a click opens it.
 */
function relationBlock(model, id, extra) {
  const t = model.nodes[id] || {};
  const facts = [id];
  if (t.kind) facts.push((KIND_LABEL[t.kind] || t.kind).toLowerCase());
  const s = statusOf(t);
  let cls = '';
  if (t.kind === 'defeater') {
    if (t.uninstantiated) facts.push('uninstantiated');
    else if (t.cleared) facts.push('cleared');
    else { facts.push('stands'); cls = 'false'; }
  } else if (s === 'sat') { facts.push('satisfied'); cls = 'ok'; }
  else if (s === 'notsat') { facts.push('not satisfied'); cls = 'error'; }
  else if (s === 'doubt') { facts.push('in doubt'); cls = 'false'; }
  else if (s === 'na') facts.push('undeveloped');
  if (t.uninstantiated && t.kind !== 'defeater') facts.push('uninstantiated');
  (extra || []).forEach(x => { if (x) facts.push(x); });
  const words = wrapText(t.statement || '', 160, 1)[0] || '';
  return { cls, goto: id, tip: facts.join(' · ') + (words ? ' · ' + words : '') };
}

/**
 * The element's relations, as one block chart: one row per relation, one
 * block per related element. A claim with forty children or a template
 * with forty instances is one row, not forty lines. The mechanisms behind
 * the element's artefacts get a row per role (retrieved with, checked
 * with, generated with), so the reader reaches a mechanism and its reports
 * from the claim in one click, and sees its latest answer on hover.
 */
function relationsHtml(model, n) {
  const rows = [];
  const row = (label, ids, extraFor) => {
    const list = (ids || []).filter(id => model.nodes[id]);
    if (!list.length) return;
    rows.push({ label: label + ' (' + list.length + ')',
                blocks: list.map(id => relationBlock(model, id, extraFor ? extraFor(id) : null)) });
  };
  row('supported by', n.children, id => [multText(n, 'supportedBy', id), linkDoubtText(n, 'supportedBy', id)]);
  row('also supported from', n.also_under);
  row('in context of', n.ctx, id => [multText(n, 'inContextOf', id), linkDoubtText(n, 'inContextOf', id)]);
  row('data references', n.drefs);
  row('attached to', n.attachedTo);
  row('refers to', n.arts);
  // The mechanisms behind the artefacts here: the element's own (an
  // artefact node) or those it refers to (a claim), one row per role. A
  // context's artefact is a summary a query generated; that is the
  // artefact's business, read on its own card.
  const byRole = {};
  const mechs = {};
  const ownArts = STACK_KINDS.includes(n.kind) ? [] : (n.artefacts || []);
  ((n.artefact ? [n.artefact] : []).concat(withWholes(ownArts))).forEach(a => {
    (a.mechanisms || []).forEach(m => {
      if (!m || !m.id || mechs[m.id]) return;
      mechs[m.id] = m;
      (byRole[m.role] = byRole[m.role] || []).push(m.id);
    });
  });
  Object.keys(MECH_ROLE).concat(Object.keys(byRole).filter(r => !MECH_ROLE[r]).sort())
    .filter(r => byRole[r])
    .forEach(r => row(MECH_ROLE[r] || r, byRole[r],
                      id => mechanismFacts(mechs[id]).concat([newestReportText(mechs[id])])));
  row('referred to by', n.referredBy);
  row('used by', n.usedBy);
  row('parts', n.partIds);
  row('part of', n.partOf);
  row('instances', n.instances);
  // A defeater challenges; a claim that challenges an objection rebuts it.
  row(n.kind === 'defeater' ? 'challenges' : 'rebuts', n.challenges,
      id => [multText(n, 'challenges', id)]);
  row('cleared by', n.cleared_by);
  const hung = new Set(n.defeaters || []);
  const challengers = (n.challenged_by || []).slice();
  (n.defeaters || []).forEach(d => { if (challengers.indexOf(d) === -1) challengers.push(d); });
  row('challenged by', challengers, id => [hung.has(id) ? '' : 'rebuttal from the argument']);
  // A challenge to a link: the block is the element at the link's far end,
  // and the words name the link.
  const linksOut = n.challenges_links || [];
  row('challenges the link to', linksOut.map(x => x.to), id => {
    const x = linksOut.find(y => y.to === id);
    return ['link ' + x.id + ' from ' + x.from, multText(n, 'challenges', x.id)];
  });
  const linksIn = n.link_challenged_by || [];
  row('link challenged by', linksIn.map(x => x.by).filter((t, i, all) => all.indexOf(t) === i),
      id => linksIn.filter(y => y.by === id).map(x => 'on the link to ' + x.to));
  if (!rows.length) return '';
  const total = rows.reduce((sum, r) => sum + r.blocks.length, 0);
  return '<h4>Relations (' + total + ')</h4>' + blockChartHtml(rows, [], true, 'ac-blockchart-rel');
}

/**
 * One element's card. `lead` is HTML the caller puts first in the body (the
 * map and edit actions); the head is the element's id line, which stays
 * when the card is folded. Every <h4> section below becomes a fold.
 */
/** What "Run now" answered, by mechanism id: {pending}, {error}, or the
 *  rows and counts of the run ({ran, count, true, false, columns, rows}).
 *  The DOM half fills it; the detail pane reads it. */
const LIVE_RUNS = {};
/** Whether the pane gave the view a service that runs a mechanism
 *  (createAuditView). Without one, no element offers "Run now". */
let canRunMechanism = false;

/** "Run now" for an automated mechanism of the example that has a query:
 *  the button, and what the last run answered, beside the recorded
 *  reports it can be compared with. */
function liveRunHtml(model, m) {
  if (!canRunMechanism || !isExample(model) || !m || !m.id || !(m.query || m.program) || m.automated === false) return '';
  const run = LIVE_RUNS[m.id];
  const where = m.endpoint ? ' against <code>' + esc(m.endpoint) + '</code>' : '';
  let body = '';
  if (run && run.pending) {
    body = '<p class="ac-note-status">Running the ' + (m.program ? 'program' : 'query') + where + '\u2026</p>';
  } else if (run && run.error) {
    body = '<p class="ac-refusal">' + esc(run.error) + '</p>';
  } else if (run) {
    const when = (run.ran || '').replace('T', ' ').slice(0, 16);
    let verdict = run.count + ' row(s)';
    if (typeof run.true === 'number') {
      verdict += ': ' + run.true + ' TRUE, ' + run.false + ' FALSE';
      const recorded = newestReports(m);
      const was = recorded.reduce((a, r) => a + (r.n_findings || (r.conforms ? 0 : 1)), 0);
      verdict += recorded.length
        ? (was === run.false
          ? '. This agrees with the recorded reports.'
          : '. The recorded reports say ' + was + ' FALSE: re-run the checks to record the new answer.')
        : '. No report is recorded yet.';
    }
    const cols = (run.columns || []).slice(0, 6);
    const rows = (run.rows || []).slice(0, 50);
    const cell = v => {
      const s = String(v == null ? '' : v);
      return /^https?:\/\//.test(s) ? '<code title="' + esc(s) + '">' + esc(shortIri(s)) + '</code>' : esc(s);
    };
    body = '<p class="ac-note-status">Ran at ' + esc(when) + where + ': ' + esc(verdict) + '</p>' +
      (rows.length
        ? '<div class="ac-live-wrap"><table class="ac-live"><tr>' +
          cols.map(c => '<th>' + esc(c) + '</th>').join('') + '</tr>' +
          rows.map(r => '<tr>' + cols.map(c => '<td>' + cell(r[c]) + '</td>').join('') + '</tr>').join('') +
          '</table></div>' +
          (run.count > rows.length ? '<p class="ac-muted">' + (run.count - rows.length) + ' more row(s).</p>' : '')
        : '');
  }
  return '<h4>Run now</h4><p class="ac-muted">Runs this ' + (m.program ? 'program' : 'SPARQL query') + ' now' + where +
    ', the domain ontology it reads, and shows what it answers. Nothing is written.</p>' +
    '<div class="ac-flows"><button type="button" class="ac-flow" data-runmech="' + esc(m.id) + '"' +
    (run && run.pending ? ' disabled' : '') + '>Run now</button></div>' + body;
}

function detailHtml(model, id, lead) {
  const n = model.nodes[id];
  if (!n) return '<p class="empty">Pick an element in the diagram.</p>';
  const out = [];

  const head = '<div class="ac-dhead"><code class="ac-did">' + esc(n.id) + '</code>' +
           '<span class="ac-kind">' + esc(KIND_LABEL[n.kind] || n.kind) +
           (n.kind === 'defeater' && n.shape ? ' (' + esc(n.shape) + '-shaped)' : '') +
           '</span>' + chip(n) + '</div>';
  if (lead) out.push(lead);
  out.push('<p class="ac-stmt">' + esc(n.statement) + '</p>');

  // Evidence nodes are not argument.
  const evidence = EVIDENCE_KINDS.includes(n.kind) || n.kind === IDR_KIND;
  const pattern = isPattern(model);
  if (n.kind === 'artefact' && n.artefact) {
    out.push('<h4>Properties</h4>' + artefactHtml(n.artefact));
  }
  if (n.kind === 'mechanism' && n.mechanism) {
    out.push('<h4>Properties</h4>' + mechanismsHtml([n.mechanism]));
    out.push(liveRunHtml(model, n.mechanism));
  }
  if (n.kind === 'part' && n.part) {
    // An artefact part: the item a retrieval returned, and what it is part of.
    const rows = [['Type', 'gsnaug:ArtefactPart'],
      ['Item', '<code title="' + esc(n.part.iri || '') + '">' + esc(shortIri(n.part.iri || n.id)) + '</code>'],
      ['Part of', (n.partOf || []).map(aid => model.nodes[aid]
        ? '<button type="button" class="ac-goto" data-goto="' + esc(aid) + '">' +
          esc(model.nodes[aid].label || aid) + '</button>' : esc(aid)).join(', ')]];
    out.push('<h4>Properties</h4><dl class="ac-dl">' + rows.map(r =>
      '<dt>' + r[0] + '</dt><dd>' + r[1] + '</dd>').join('') + '</dl>');
    // What the part holds (a regulation item's text): its snippet, else
    // its description.
    const a = n.artefact || {};
    if (a.snippet) {
      out.push(propTable([['snippet', '<div class="ac-sniptitle">' + esc(n.label || n.id) + '</div>' +
        '<pre class="ac-snippet ac-snippet-wrap">' + esc(a.snippet) + '</pre>', 'wide']]));
    } else if (a.desc) {
      out.push(propTable([['description', esc(a.desc)]]));
    }
  }
  if (n.kind === IDR_KIND && n.idr) {
    // A gsn:InstantiationDataReference: what it names in the knowledge
    // graph, if anything, and the artefact it refers to. The elements it
    // is attached to are in the Relations chart.
    const i = n.idr;
    const rows = [['Type', 'gsn:InstantiationDataReference']];
    if (i.label) rows.push(['Description', esc(i.label)]);
    if (i.placeholder) rows.push(['Placeholder', '&lt;' + esc(i.placeholder) + '&gt;']);
    if ((i.selects || []).length) {
      rows.push(['Lists', i.selects.map(v => '&lt;' + esc(v) + '&gt;').join(' ')]);
    }
    if (i.item) {
      rows.push(['Item', i.item_literal ? esc(i.item)
        : '<code title="' + esc(i.item) + '">' + esc(shortIri(i.item)) + '</code>']);
    }
    if (i.item_class) {
      rows.push(['Class', '<code title="' + esc(i.item_class) + '">' + esc(shortIri(i.item_class)) + '</code>']);
    }
    rows.push(['Refers to', (i.artefact_ids || []).map((aid, k) => model.nodes[aid]
      ? '<button type="button" class="ac-goto" data-goto="' + esc(aid) + '">' +
        esc((i.artefacts || [])[k] || aid) + '</button>'
      : esc((i.artefacts || [])[k] || aid)).join(', ')]);
    out.push('<h4>Properties</h4><dl class="ac-dl">' + rows.map(r =>
      '<dt>' + r[0] + '</dt><dd>' + r[1] + '</dd>').join('') + '</dl>');
  }

  // The module, the argument and the template element an instance was made
  // from are not listed: the search fields `module:`, `argument:` and
  // `instantiates:` answer those, and the glance names the modules. What
  // the element is related to: its children, its context, its instances,
  // its evidence, what challenges it: is the Relations chart below.
  const dl = [];
  if (pattern && id === model.root) {
    const p = model.meta.pattern;
    dl.push(['Pattern', esc(p.label || p.id) + (p.statement ? ': ' + esc(p.statement) : '')]);
    if (p.desc) dl.push(['Description', esc(p.desc)]);
    if (p.intent) dl.push(['Intent', esc(p.intent)]);
    if (p.applicability) dl.push(['Applicability', esc(p.applicability)]);
    dl.push(['Source', '<code>' + esc(p.source) + '</code>, from the "Audit Pattern" sheet of the drawing']);
  }
  if (n.top) dl.push(['Top goal', n.away ? 'yes: an away goal, reached from another module' : 'yes']);
  if (n.public) dl.push(['Public', 'yes: visible to other modules']);
  // A claim rests on all its evidence: what keeps it from being satisfied.
  if (n.open_evidence && n.open_evidence.length && !isPattern(model)) {
    dl.push(['Not yet judged', n.open_evidence.length + ' solution(s) carry no truth value, so the claim is not satisfied: ' +
      n.open_evidence.map(id => '<button type="button" class="ac-goto" data-goto="' + esc(id) + '">' +
        esc(id) + '</button>').join(', ')]);
  }
  if (n.tags && n.tags.length) {
    dl.push(['Tags', n.tags.map(t => '<span class="ac-chip ac-tag">' + esc(t) + '</span>').join(' ')]);
  }
  if (n.owners && n.owners.length) {
    dl.push(['Owned by', n.owners.map(o =>
      '<span title="' + esc(o.iri || '') + '">' + esc(o.label || shortIri(o.iri)) + '</span>').join(', ')]);
  }
  // An evidence node's description is a row of its property table.
  if (n.desc && !evidence) dl.push(['Description', esc(n.desc)]);
  if (n.comment) dl.push(['Comment', esc(n.comment)]);
  if (n.refs && n.refs.length) {
    dl.push(['References', n.refs.map(r => '<code>' + esc(r) + '</code>').join(', ')]);
  }
  if (dl.length) {
    out.push('<dl class="ac-dl">' + dl.map(r =>
      '<dt>' + r[0] + '</dt><dd>' + r[1] + '</dd>').join('') + '</dl>');
  }

  if (n.idrs && n.idrs.length) {
    // The variable and the datum it took: the knowledge-graph item's id,
    // not its words (those are in the statement). The full IRI sits in the
    // cell's title. A template's own reference names what to instantiate
    // from, by its id and label.
    out.push('<h4>Instantiation data</h4><table class="ac-idrtab"><tbody>' + n.idrs.map(i => {
      const datum = i.item_literal ? i.item
        : i.item ? shortIri(i.item)
        : (i.label || '').replace(/^[^=]*=\s*/, '');
      // A template's own reference points at an artefact: the selection
      // the element is instantiated from, opened by its id when the map
      // has it (the template element draws it), else named.
      const refs = (i.artefact_ids || []).map((aid, k) => {
        const label = (i.artefacts || [])[k] || aid;
        return model.nodes[aid]
          ? '<button type="button" class="ac-goto" data-goto="' + esc(aid) + '">' + esc(label) + '</button>'
          : esc(label);
      });
      return '<tr><td><code>' +
        (i.placeholder ? '&lt;' + esc(i.placeholder) + '&gt;' : esc(i.id)) +
        '</code></td><td' +
        (i.item && !i.item_literal ? ' title="' + esc(i.item) + '"' : '') + '>' +
        esc(datum) + (refs.length ? '<br><span class="ac-muted">refers to</span> ' + refs.join(', ') : '') +
        '</td></tr>';
    }).join('') + '</tbody></table>');
  }

  if (n.issue) {
    const i = n.issue;
    const TYPE = {
      revise: 'revise: the target is invalid according to the reviewer and must be ' +
              'revised. Against a claim or evidence this becomes a challenge (Augmentation ' +
              'rule group revise_issue_challenges), so the target is in doubt until the issue is answered.',
      resolve: 'resolve: the target is defeated and must be resolved before the next ' +
               'review (Augmentation rule group resolve_issue_defeats).',
      clarify: 'clarify: the target is unclear; nothing is inferred from it.',
    };
    const rows = [['Type', esc(TYPE[i.type] || i.type || '')]];
    if (i.raised_by_label || i.raised_by) {
      rows.push(['Raised by', '<span title="' + esc(i.raised_by || '') + '">' +
                 esc(i.raised_by_label || shortIri(i.raised_by)) + '</span>']);
    }
    if (i.created) rows.push(['Raised on', esc(i.created.replace('T', ' ').slice(0, 16))]);
    if (i.against) {
      const tid = Object.keys(model.nodes).find(k => (model.nodes[k].iri || '') === i.against) ||
                  (n.challenges || [])[0];
      if (tid) rows.push(['Against', '<button type="button" class="ac-goto" data-goto="' +
                                      esc(tid) + '">' + esc(tid) + '</button>']);
    }
    if (i.desc) rows.push(['Says', esc(i.desc)]);
    if (i.links && i.links.length) {
      rows.push(['About', i.links.map(l => '<code title="' + esc(l) + '">' + esc(shortIri(l)) +
                                            '</code>').join(', ')]);
    }
    if (i.outcome) rows.push(['Outcome', esc(i.outcome)]);
    out.push('<h4>Issue</h4><p class="ac-note">A reviewer\'s ask recorded against the case ' +
             '(OntoGSN Augmentation). It is not a status: the roll-up treats the challenge ' +
             'it became like any other objection.</p><dl class="ac-dl">' +
             rows.map(r => '<dt>' + r[0] + '</dt><dd>' + r[1] + '</dd>').join('') + '</dl>');
  }

  out.push(relationsHtml(model, n));

  // The artefacts of a context or a data reference are reached through
  // "refers to": each is a summary or a selection with its own card, not
  // evidence to read here.
  if (!STACK_KINDS.includes(n.kind)) out.push(artefactsHtml(n));

  if (n.kind === 'module') {
    out.push('<h4>Arguments</h4><ul class="ac-xref">' + (n.arguments || []).map(a =>
      '<li><code>' + esc(a) + '</code></li>').join('') + '</ul>');
  }

  return cardHtml('el', head, out.map(h => fold('el', h)).join('\n'));
}

/**
 * A block chart: one block per item, one row per kind. `rows` is
 * [{label, blocks: [{cls, tip, goto}]}]; a block with a `goto` is a button
 * to its element, one without is only told on hover. `key` is the legend's
 * entries, [{cls, text}]; `scroll` boxes the rows in a scrolling pane so
 * every block is reachable however many there are; `cls` is an extra
 * class on the chart.
 */
function blockChartHtml(rows, key, scroll, cls) {
  const block = b => {
    const tip = esc(b.tip || '');
    return b.goto
      ? '<button type="button" class="ac-block ' + esc(b.cls || '') + '" data-goto="' + esc(b.goto) +
        '" data-tip="' + tip + '" aria-label="' + tip + '"></button>'
      : '<span class="ac-block ' + esc(b.cls || '') + '" tabindex="0" data-tip="' + tip +
        '" aria-label="' + tip + '"></span>';
  };
  const body = rows.map(r => '<div class="ac-blockrow"><span class="ac-blocklabel" title="' + esc(r.label) + '">' +
    esc(r.label) + '</span><span class="ac-blocks">' + r.blocks.map(block).join('') + '</span></div>').join('');
  const legend = (key || []).length ? '<p class="ac-blockkey">' + key.map(k =>
    '<span><i class="ac-block ' + esc(k.cls || '') + '"></i>' + esc(k.text) + '</span>').join('') + '</p>' : '';
  return '<div class="ac-blockchart' + (cls ? ' ' + esc(cls) : '') + '">' +
    (scroll ? '<div class="ac-blockscroll">' + body + '</div>' : body) + legend + '</div>';
}

function summaryHtml(model, extras) {
  const m = model.meta || {};
  const x = extras || {};
  const t = m.totals || {};
  const shown = STATUS_ORDER.filter(k => t[k]);
  // The count rides in the figure; the labels sit under it, in the same order
  // as the segments, so the bar needs no legend read alongside it.
  const bar = shown.map(k =>
    '<i class="ac-' + k + '" style="flex:' + t[k] + '" title="' +
    esc(t[k] + ' ' + (STATUS_LABEL[k] || 'in doubt')) + '"><b>' + t[k] +
    '</b></i>').join('');
  const keys = shown.map(k =>
    '<span class="ac-key"><i class="ac-lg ac-' + k + '"></i>' +
    esc(STATUS_LABEL[k] || 'in doubt') + '</span>').join('');
  const cs = m.case || {};
  // No count line under the bar: the counts per kind and per origin are in
  // the modules list and the search fields, and the bar carries the verdicts.
  const body = [
    cs.statement ? '<p class="ac-stamp">' + esc(cs.statement) + '</p>' : '',
    '<div class="ac-bar">' + bar + '</div>',
    '<div class="ac-barkey">' + keys + '</div>',
    // The example's one action: run its evidence checks again against its
    // domain ontologies and read the new data, so a change in an ontology
    // shows in the statuses. It is there only when the pane can do it.
    isExample(model) && x.canRecheck
      ? '<div class="ac-flows ac-flows-wide">' +
        '<button type="button" class="ac-flow ac-flow-wide" id="audit-ex-recheck"' +
        (x.rechecking ? ' disabled' : '') +
        ' title="Runs every automated check of the example again, each against the domain ontology ' +
        'its connection names, and reads the new reports.">Re-run the checks</button>' +
        '<span class="ac-note-status" id="audit-ex-recheck-status">' + esc(x.recheckStatus || '') +
        '</span></div>' +
        (x.recheckError ? '<p class="ac-refusal">' + esc(x.recheckError) + '</p>' : '')
      : '',
    m.generated ? '<p class="ac-gen">Built ' + esc(m.generated) + '.</p>' : '',
  ].map(h => fold('glance', h)).join('\n');
  // The example says what it is, fictional and inspired by a real audit,
  // in the (i) beside its title.
  const info = isExample(model) && cs.desc
    ? ' <span class="ac-info" tabindex="0" role="img" aria-label="' + esc(cs.desc) +
      '" data-tip="' + esc(cs.desc) + '">i</span>'
    : '';
  return cardHtml('glance', '<h3>' + esc(cs.label || 'The case at a glance') + info + '</h3>', body);
}

const ACView = {
  wrapText, wrapAll, nodeSize, boxSize, keepSet, visibleEdges, outEdges, sharedIds,
  withEvidenceNodes, EVIDENCE_KINDS, BESIDE_KINDS, STACK_KINDS, IDR_KIND, artefactHtml,
  crossChallenges, hidden, HIDEABLE, MODES, DEFAULT_MODE, patternOf, isPattern, instantiatedModules,
  exampleOf, isExample,
  satShare, navigate, pillBox, linkDoubtText, relOf, defeaterHome,
  challengersOf, challengeRoots, isDefeated, pathInView, selectionLinks,
  shortIri, mechanismsHtml, liveRunHtml, LIVE_RUNS,
  textWidth, defaultCollapsed, allCollapsed, layout,
  detailHtml, summaryHtml,
  ancestors, nodeMatches, statusOf, chip,
  artefactsHtml, blockChartHtml, multText,
  relationsHtml, mechanismFacts,
  parseQuery, QUERY_FIELDS, facetValues, facetSet,
  fold, cardHtml,
  STATUS_LABEL, KIND_LABEL, PITCH, DOT_R,
};

export { ACView };

/* ================= the DOM half ================= */

/**
 * Draws the case into the template of the pane and wires its controls.
 *
 *   root      the pane root. It holds the template audit.html.
 *   data      the built example: { meta, root, nodes, pattern }.
 *   services  what the pane can do for the view. Each one is optional, and
 *             the view shows a control only when its service is there.
 *               reload()          reads the data again and resolves with it
 *               runMechanism(id)  runs one mechanism of the example ("Run now")
 *               recheck()         runs every check again, then resolves with
 *                                 the new data ("Re-run the checks")
 *
 * Returns { destroy }, or null when the data holds no case.
 */
export function createAuditView({ root, data, services }) {
  const host = root;
  const SERVICES = services || {};
  // The listeners on the window end with this signal.
  const lifetime = new AbortController();
  canRunMechanism = typeof SERVICES.runMechanism === 'function';


  // Not const: the Refresh button reads the data again in place: see
  // refreshCase(). EXAMPLE is the public example: the Example view draws it,
  // and the glance reads it. PATTERN is the audit pattern that the example is
  // an instance of: the Template view draws it.
  // MODEL is the one the current view draws, and the map reads it.
  let EXAMPLE = exampleOf(data);
  let PATTERN = patternOf(EXAMPLE);
  let MODEL = EXAMPLE;
  const modelOf = mode => (mode === 'template' && PATTERN ? PATTERN : EXAMPLE);
  const $ = id => document.getElementById(id);
  //: The example's glance: whether the pane can run its checks again, whether
  //: they are running, and what the last run said.
  const exampleExtras = { canRecheck: typeof SERVICES.recheck === 'function' };
  //: How this browser was left looking at the map: a view preference, so it
  //: stays in the browser.
  const VIEW_LOCAL = 'ontogsn.audit.view';
  //: The box of the sidebar's tooltips. It hangs on the body, so destroy()
  //: takes it away.
  let tipEl = null;

  const state = {
    collapsed: new Set(), boxed: new Set(), filter: 'all', query: '',
    // The toolbar's facets: the chosen software, control and test, or ''.
    facets: { software: '', control: '', test: '' },
    selected: null, scale: 1, mode: DEFAULT_MODE,
    // `map`: the whole argument. `defeaters`: the challenged elements alone.
    view: 'map',
    hide: Object.assign({ context: false, challenge: false, artefact: false, mechanism: false, idr: false },
                        MODES[DEFAULT_MODE]),
    // The sidebar's folds: a subsection's key -> open, a card's key -> open.
    // Only what the user has touched is here; the rest keeps its default.
    folds: {}, cards: {},
  };

  let view = null;
  let elByKey = Object.create(null);
  // The layer of the drawn map that holds the lines of the selection.
  let selLayer = null;

  function svgEl(name, attrs) {
    const el = document.createElementNS(SVGNS, name);
    for (const k in attrs) el.setAttribute(k, attrs[k]);
    return el;
  }

  function nodeClasses(inst) {
    const n = inst.node;
    const cls = ['ac-node', 'ac-k-' + n.kind, 'ac-s-' + (n.status || 'none')];
    if (n.in_doubt) cls.push('ac-doubted');
    if (n.defeated) cls.push('ac-isdefeated');
    if (n.undeveloped) cls.push('ac-isundev');
    if (n.uninstantiated) cls.push('ac-isuninst');
    if (n.away) cls.push('ac-isaway');
    if (inst.boxed) cls.push('ac-isbox');
    if (inst.badge) cls.push('ac-isbadge');
    if (inst.copy) cls.push('ac-iscopy');
    if (inst.hit) cls.push('ac-hit');
    if (state.selected === inst.key) cls.push('ac-sel');
    // Another drawn copy of the selected element: one context or piece of
    // evidence stands beside each of its owners.
    else if (state.selected && inst.id === selectedNodeId()) cls.push('ac-same');
    return cls.join(' ');
  }

  function drawDot(gn, inst) {
    // A hit area as wide as the column gap and as tall as a slot: the dots are
    // 5px across, and nobody can click 5px reliably.
    // On a wing of a split chain the area stops at the spine, so it never
    // covers the mark on the other wing.
    // Turned top to bottom, the area is as tall as the row gap and as wide
    // as a slot.
    const turned = !!inst.lay;
    const mid = turned ? inst.cy : inst.cx;
    let x0 = mid - HIT_W / 2, x1 = mid + HIT_W / 2;
    if (inst.wing && inst.dx) {
      const spine = mid - inst.dx;
      if (inst.dx < 0) x1 = spine; else x0 = spine;
    }
    gn.appendChild(svgEl('rect', turned
      ? { class: 'ac-hitbox', x: inst.cx - PITCH / 2, y: x0, width: PITCH, height: x1 - x0 }
      : { class: 'ac-hitbox', x: x0, y: inst.cy - PITCH / 2, width: x1 - x0, height: PITCH }));
    // In the Example and Template views, a goal, strategy or context keeps its GSN shape at
    // dot size, and its rings follow that shape. A defeater takes the shape
    // of what it is: a goal-shaped one is a rectangle, a solution-shaped one
    // stays a circle.
    const n = inst.node;
    const kind = n.kind === 'defeater' ? n.shape : n.kind;
    const shaped = (MODEL === EXAMPLE || MODEL === PATTERN) && !!SMALL_SHAPE[kind];
    const mark = (cls, grow) => gn.appendChild(shaped
      ? svgEl('path', { class: cls, d: smallShapePath(kind, inst.cx, inst.cy, grow) })
      : svgEl('circle', { class: cls, cx: inst.cx, cy: inst.cy, r: DOT_R + grow }));
    if (inst.node.in_doubt || inst.node.defeated) mark('ac-ring', 1.1);
    if (shaped) {
      mark('ac-shape ac-dot', 0);
      if (isDefeated(n)) drawCross(gn, inst.cx, inst.cy, SMALL_SHAPE[kind].hw + 1.3, SMALL_SHAPE[kind].hh + 1.3);
      return;
    }
    // One shape for every element: at 5.5px across, kind reads from colour
    // and the rings read as rings. A data reference is not an element of
    // the argument, so it keeps its own shape, a triangle that points left.
    if (inst.node.kind === IDR_KIND) {
      const r = DOT_R * 1.15;
      gn.appendChild(svgEl('path', {
        class: 'ac-shape ac-dot', d: idrPath(inst.cx - r, inst.cy - r, r * 2, r * 2),
      }));
      return;
    }
    gn.appendChild(svgEl('circle', {
      class: 'ac-shape ac-dot', cx: inst.cx, cy: inst.cy, r: DOT_R,
    }));
    if (isDefeated(n)) drawCross(gn, inst.cx, inst.cy, DOT_R + 1.1, DOT_R + 1.1);
  }

  /**
   * GSN's cross over a defeated element: its two diagonals, from corner to
   * corner of the box `hw` by `hh` around (cx, cy), over a light casing so
   * the cross reads on a dark mark too. `cls` is added for an opened box.
   */
  function drawCross(gn, cx, cy, hw, hh, cls) {
    const d = 'M' + (cx - hw) + ',' + (cy - hh) + ' L' + (cx + hw) + ',' + (cy + hh) +
              ' M' + (cx + hw) + ',' + (cy - hh) + ' L' + (cx - hw) + ',' + (cy + hh);
    gn.appendChild(svgEl('path', { class: 'ac-cross-case' + (cls ? ' ' + cls : ''), d }));
    gn.appendChild(svgEl('path', { class: 'ac-cross' + (cls ? ' ' + cls : ''), d }));
  }

  /**
   * A badge: a challenger at three quarters of a mark's size, on the corner
   * of what it challenges. A light halo keeps it apart from the mark and the
   * lines under it. It keeps the shape of the view (a circle, or the GSN
   * shape in the Example view), its ring and its cross. A copy is hollow
   * (styles.css, .ac-iscopy).
   */
  function drawBadge(gn, inst) {
    const n = inst.node;
    gn.appendChild(svgEl('rect', {
      class: 'ac-hitbox', x: inst.cx - BADGE_HW - 1, y: inst.cy - BADGE_HH - 1,
      width: BADGE_HW * 2 + 2, height: BADGE_HH * 2 + 2,
    }));
    const kind = n.kind === 'defeater' ? n.shape : n.kind;
    const shaped = MODEL === EXAMPLE && !!SMALL_SHAPE[kind];
    const mark = (cls, grow) => gn.appendChild(shaped
      ? svgEl('path', { class: cls, d: smallShapePath(kind, inst.cx, inst.cy, grow) })
      : svgEl('circle', { class: cls, cx: inst.cx, cy: inst.cy, r: DOT_R + grow }));
    mark('ac-badgehalo', 0.3);
    if (n.in_doubt || n.defeated) mark('ac-ring', 0.3);
    mark('ac-shape ac-dot', -0.75);
    if (isDefeated(n)) {
      const hw = shaped ? SMALL_SHAPE[kind].hw : DOT_R, hh = shaped ? SMALL_SHAPE[kind].hh : DOT_R;
      drawCross(gn, inst.cx, inst.cy, hw + 0.5, hh + 0.5);
    }
  }

  //: The GSN shapes drawn at dot size: half width, half height, the slant of
  //: a strategy, the corner radius of a context. About as large as a dot.
  const SMALL_SHAPE = {
    goal:     { hw: 3.3, hh: 2.3, skew: 0,   rx: 0 },
    strategy: { hw: 3.7, hh: 2.3, skew: 1.6, rx: 0 },
    context:  { hw: 3.5, hh: 2.3, skew: 0,   rx: 1.6 },
  };

  /** The outline of a small shape around (cx, cy), grown by `grow` on every side. */
  function smallShapePath(kind, cx, cy, grow) {
    const s = SMALL_SHAPE[kind];
    const hw = s.hw + grow, hh = s.hh + grow;
    const x0 = cx - hw, x1 = cx + hw, y0 = cy - hh, y1 = cy + hh;
    if (s.skew) {
      return 'M' + (x0 + s.skew) + ',' + y0 + ' H' + x1 +
             ' L' + (x1 - s.skew) + ',' + y1 + ' H' + x0 + ' Z';
    }
    const r = s.rx ? Math.min(s.rx + grow, hh) : 0;
    if (!r) return 'M' + x0 + ',' + y0 + ' H' + x1 + ' V' + y1 + ' H' + x0 + ' Z';
    return 'M' + (x0 + r) + ',' + y0 + ' H' + (x1 - r) +
           ' A' + r + ',' + r + ' 0 0 1 ' + x1 + ',' + (y0 + r) + ' V' + (y1 - r) +
           ' A' + r + ',' + r + ' 0 0 1 ' + (x1 - r) + ',' + y1 + ' H' + (x0 + r) +
           ' A' + r + ',' + r + ' 0 0 1 ' + x0 + ',' + (y1 - r) + ' V' + (y0 + r) +
           ' A' + r + ',' + r + ' 0 0 1 ' + (x0 + r) + ',' + y0 + ' Z';
  }

  /** GSN's data reference, the drawing's triangle turned with the tree: the
   *  apex at the middle of the left side, the base on the right. */
  function idrPath(x, y, w, h) {
    return 'M' + x + ',' + (y + h / 2) + ' L' + (x + w) + ',' + y +
           ' L' + (x + w) + ',' + (y + h) + ' Z';
  }

  /* ---------- the rail: what rides to the right of a mark ----------
     In order, always: the mark, its number, its minimise handle. */

  /**
   * The number beside an element: on a goal, the share of the goals under it
   * that came out satisfied: only where something has been decided.
   */
  function badgeSpec(inst) {
    const n = inst.node;
    if (n.kind !== 'goal' || inst.copy) return null;
    const s = satShare(MODEL, inst.id);
    if (!s) return null;
    return { cls: 'ac-share', parts: [[null, s.pct + '%']],
             title: s.sat + ' of ' + s.total + ' goals satisfied' +
                    (s.tally.doubt ? ' · ' + s.tally.doubt + ' in doubt' : '') +
                    (s.tally.na ? ' · ' + s.tally.na + ' undeveloped' : '') +
                    (s.tally.none ? ' · ' + s.tally.none + ' without a verdict' : '') };
  }

  /** A handle is only drawn where there is room. */
  function hasToggle(inst) {
    return !!inst.kidCount &&
           (inst.collapsed || inst.spanH >= BADGE_MIN_SPAN || inst.boxed);
  }

  function rail(inst) {
    const half = (inst.boxed ? inst.w : DOT_R * 2) / 2;
    const size = inst.boxed ? 9.5 : 6;
    const spec = badgeSpec(inst);
    // GSN's uninstantiated triangle, on the side the arrows leave from: the
    // drawing hangs it under the box, and the tree here runs left to right.
    const tri = inst.node.uninstantiated
      ? { x: inst.cx + half + (inst.boxed ? 1.5 : 1), len: inst.boxed ? 5 : 3,
          half: inst.boxed ? 3.5 : 2 }
      : null;
    const x0 = tri ? tri.x + tri.len + RAIL_GAP : inst.cx + half + RAIL_GAP;
    let x = x0, pill = null, pad = size * 0.45;
    if (spec) {
      const box = pillBox(spec.parts.map(p => p[1]).join(' '), size, inst.boxed);
      pad = box.pad;
      pill = { x: x0, y: inst.cy - box.h / 2, w: box.w, h: box.h, r: box.h / 2 };
      x = x0 + box.w + RAIL_GAP;
    }
    const toggleX = x;
    if (hasToggle(inst)) x += TOGGLE_W + RAIL_GAP;
    return { spec, size, pill, tri, textX: x0 + pad, toggleX, end: x,
             y: inst.cy + size * 0.35 };
  }

  //: Turned top to bottom, the rail sits under its mark, and an arrow leaves
  //: from under the rail: the room the rail takes there.
  const RAIL_DOWN_DOT = 8, RAIL_DOWN_BOX = 13;

  /** What a mark's rail takes under it when the map is turned, or 0. */
  function railDown(inst) {
    const r = rail(inst);
    if (!(r.tri || r.spec || hasToggle(inst))) return 0;
    return inst.boxed ? RAIL_DOWN_BOX : RAIL_DOWN_DOT;
  }

  function drawRail(gn0, inst) {
    const r = rail(inst);
    // The rail is drawn as it is to the right of the mark, then moved under
    // the mark, centred, when the map runs top to bottom.
    let gn = gn0;
    if (inst.lay) {
      const half = (inst.boxed ? inst.w : DOT_R * 2) / 2;
      const start = inst.cx + half;
      const down = (inst.boxed ? inst.h : DOT_R * 2) / 2 + railDown(inst) / 2 + 1;
      gn = svgEl('g', { transform: 'translate(' + (inst.cx - (r.end + start) / 2 + 1) + ',' + down + ')' });
      gn0.appendChild(gn);
    }
    if (r.tri) {                    // apex on the element, base towards its arrows
      const t = r.tri, y = inst.cy;
      gn.appendChild(svgEl('path', {
        class: 'ac-uninstmark' + (inst.boxed ? '' : ' ac-uninstmark-dot'),
        d: 'M' + t.x + ',' + y + ' L' + (t.x + t.len) + ',' + (y - t.half) +
           ' L' + (t.x + t.len) + ',' + (y + t.half) + ' Z',
      }));
    }
    if (r.spec) {
      gn.appendChild(svgEl('rect', {
        class: 'ac-badge', x: r.pill.x, y: r.pill.y,
        width: r.pill.w, height: r.pill.h, rx: r.pill.r,
      }));
      const t = svgEl('text', {
        class: r.spec.cls, x: r.textX, y: r.y, 'font-size': r.size,
      });
      r.spec.parts.forEach((part, i) => {
        const s = svgEl('tspan', part[0] ? { class: part[0] } : {});
        s.textContent = (i ? ' ' : '') + part[1];
        t.appendChild(s);
      });
      const ttl = svgEl('title');
      ttl.textContent = r.spec.title;
      t.appendChild(ttl);
      gn.appendChild(t);
    }
    if (!hasToggle(inst)) return;
    const tg = svgEl('g', { class: 'ac-toggle', 'data-toggle': inst.key });
    tg.appendChild(svgEl('rect', {
      class: 'ac-togglehit', x: r.toggleX - 2, y: inst.cy - 6,
      width: TOGGLE_W + 4, height: 12,
    }));
    const tt = svgEl('text', {
      x: r.toggleX + TOGGLE_W / 2, y: inst.cy + (inst.boxed ? 3.5 : 2.4),
      'text-anchor': 'middle',
    });
    tt.textContent = inst.collapsed ? '+' : '−';
    tg.appendChild(tt);
    gn.appendChild(tg);
  }

  function drawBox(gn, inst) {
    const n = inst.node;
    // A box with a snippet: its words end at wordsH, then come the row that
    // shows or hides the snippet and the snippet (boxSize made the room).
    const snip = isRound(n) || n.kind === IDR_KIND ? null : snippetBox(n);
    const snipOpen = !!snip && snippetShown(n.id);
    const wordsH = inst.h - (snipOpen ? snip.h : snip ? SNIP_BAR_H : 0);
    if (n.kind === 'strategy') {
      const s = STRAT_SKEW;
      gn.appendChild(svgEl('path', {
        class: 'ac-shape',
        d: 'M' + (inst.x + s) + ',' + inst.y + ' H' + (inst.x + inst.w) +
           ' L' + (inst.x + inst.w - s) + ',' + (inst.y + inst.h) + ' H' + inst.x + ' Z',
      }));
    } else if (isRound(n)) {
      gn.appendChild(svgEl('circle', {
        class: 'ac-shape', cx: inst.x + inst.w / 2, cy: inst.y + inst.h / 2,
        r: SOL_D / 2,
      }));
    } else if (n.kind === IDR_KIND) {
      gn.appendChild(svgEl('path', { class: 'ac-shape', d: idrPath(inst.x, inst.y, inst.w, inst.h) }));
    } else {
      // GSN draws a context as a rectangle with rounded corners; the corner
      // grows with the box but stops short of turning it into a pill.
      const rx = n.kind === 'context' ? Math.min(18, Math.round(inst.h / 3)) : 2;
      gn.appendChild(svgEl('rect', {
        class: 'ac-shape', x: inst.x, y: inst.y, width: inst.w, height: inst.h, rx: rx,
      }));
    }
    // GSN's cross over a defeated element, under its words so they stay
    // readable: over the circle of a solution, else from corner to corner.
    if (isDefeated(n)) {
      const r = isRound(n) ? SOL_D / 2 * Math.SQRT1_2 : 0;
      drawCross(gn, inst.x + inst.w / 2, inst.y + inst.h / 2,
                r || inst.w / 2, r || inst.h / 2, 'ac-cross-box');
    }
    // A data reference sets its rows flush right against the base of its
    // triangle, inside the shape: the id, the variables, the module.
    if (n.kind === IDR_KIND) {
      const tag = headerTag(n, inst.sharedBy);
      const b = idrBlock(inst.lines, tag);
      const x = inst.x + inst.w - IDR_PAD, mid = inst.y + inst.h / 2;
      const row = (cls, y, text) => {
        const t = svgEl('text', { class: cls, x, y: mid + y, 'text-anchor': 'end' });
        t.textContent = text;
        gn.appendChild(t);
      };
      row('ac-id', b.id, n.id);
      inst.lines.forEach((line, i) => row('ac-line', b.line(i), line));
      if (tag) row('ac-crit', b.tag, tag);
      return;
    }
    // A solution writes its words on a plate laid across its circle.
    const round = isRound(n);
    const pl = { x: inst.x, w: inst.w };
    const cx = pl.x + pl.w / 2, cy = inst.y + inst.h / 2;
    const plateH = inst.lines.length * LINE_H + 8;
    const plateY = cy - plateH / 2;
    if (round && inst.lines.length) {
      gn.appendChild(svgEl('rect', {
        class: 'ac-plate', x: pl.x, y: plateY, width: pl.w, height: plateH, rx: 2,
      }));
    }
    const indent = textIndent(n);
    const headAttrs = round ? { x: cx, y: plateY - 6, 'text-anchor': 'middle' }
                            : { x: inst.x + 9 + indent, y: inst.y + 13 };
    // An id wider than the box is squeezed to fit; the tooltip keeps it whole.
    if (!round && n.id.length * ID_CHAR_W > inst.w - 18 - indent) {
      headAttrs.textLength = inst.w - 18 - indent;
      headAttrs.lengthAdjust = 'spacingAndGlyphs';
    }
    const head = svgEl('text', Object.assign({ class: round ? 'ac-id ac-id-plate' : 'ac-id' }, headAttrs));
    head.textContent = n.id;
    gn.appendChild(head);
    // The module is a tag on the element, not part of its statement, so the
    // header is where it shows: or, when the id leaves it no room there, a
    // row of its own under the statement (boxSize made the room).
    const right = headerTag(n, inst.sharedBy);
    if (right && !round) {
      const c = svgEl('text', {
        class: 'ac-crit', 'text-anchor': 'end',
        // On the bottom row, a strategy's slant takes the right corner.
        x: inst.x + inst.w - 9 - (inst.tagRow && n.kind === 'strategy' ? STRAT_SKEW : 0),
        y: inst.tagRow ? inst.y + wordsH - 10 : inst.y + 13,
      });
      c.textContent = right;
      gn.appendChild(c);
    }
    const left = pl.x + (round ? 7 : 9 + indent);
    const top = round ? plateY + LINE_H - 1 : inst.y + HEAD_H + 16;
    inst.lines.forEach((line, i) => {
      // Every line is set flush left at its natural width. SVG cannot
      // justify by word spacing: textLength spreads the letters instead.
      const attrs = { class: 'ac-line' + (round ? ' ac-line-plate' : ''),
                      x: left, y: top + i * LINE_H };
      const t = svgEl('text', attrs);
      t.textContent = line;
      gn.appendChild(t);
    });
    if (snip) {
      const by = inst.y + wordsH;
      gn.appendChild(svgEl('line', { class: 'ac-snipline', x1: inst.x, y1: by, x2: inst.x + inst.w, y2: by }));
      const bar = svgEl('g', { class: 'ac-sniptoggle', 'data-snip': n.id });
      // Hidden: a row of its own, with the word. Shown: the arrow alone,
      // beside the first line of the snippet, so no row is spent on it.
      bar.appendChild(svgEl('rect', { class: 'ac-togglehit', x: inst.x, y: by,
        width: snipOpen ? SNIP_ARROW_W + 2 : inst.w,
        height: snipOpen ? Math.min(snip.h, SNIP_BAR_H) : SNIP_BAR_H }));
      const bt = svgEl('text', { x: inst.x + (snipOpen ? 4 : 9), y: by + (snipOpen ? 12 : 10.5) });
      bt.textContent = snipOpen ? '\u25BE' : '\u25B8 Snippet';
      const tip = svgEl('title');
      tip.textContent = (snipOpen ? 'Hide' : 'Show') + ' the snippet of this box';
      bar.appendChild(tip);
      bar.appendChild(bt);
      gn.appendChild(bar);
      if (snipOpen) {
        const fo = svgEl('foreignObject', { x: inst.x + SNIP_ARROW_W, y: by, width: inst.w - SNIP_ARROW_W, height: snip.h });
        const box = document.createElementNS('http://www.w3.org/1999/xhtml',
                                             snip.table ? 'div' : 'pre');
        box.className = 'ac-snipbox' + (snip.table ? ' ac-snipbox-table' : '') +
                        (snip.wrap ? ' ac-snipbox-wrap' : '');
        if (snip.table) box.innerHTML = snippetTableHtml(snip.table, snip.lay);
        else if (snip.hang) fillHanging(box, snip.text);
        else box.textContent = snip.text;
        fo.appendChild(box);
        gn.appendChild(fo);
      }
    }
    if (right && round) {
      const c = svgEl('text', {
        class: 'ac-crit', x: cx, y: plateY + plateH + 12, 'text-anchor': 'middle',
      });
      c.textContent = right;
      gn.appendChild(c);
    }
    // A module tab under the box for an away goal. The uninstantiated
    // triangle rides in the rail (drawRail), for boxes and dots alike.
    if (n.away && !round) {
      const tw = Math.min(inst.w, Math.max(40, textWidth(n.module || 'away', 8.5) + 12));
      gn.appendChild(svgEl('rect', {
        class: 'ac-awaytab', x: inst.x, y: inst.y + inst.h, width: tw, height: 11, rx: 1,
      }));
      const t = svgEl('text', { class: 'ac-awaytext', x: inst.x + 6, y: inst.y + inst.h + 8.5 });
      t.textContent = n.module || 'away';
      gn.appendChild(t);
    }
  }

  function drawNode(g, inst) {
    const gn = svgEl('g', {
      class: nodeClasses(inst), tabindex: '0', role: 'button',
      'data-key': inst.key, 'data-id': inst.id,
    });
    const title = svgEl('title');
    title.textContent = inst.id + ': ' + inst.node.statement;
    gn.appendChild(title);

    if (inst.badge) drawBadge(gn, inst);
    else if (inst.boxed) drawBox(gn, inst);
    else drawDot(gn, inst);
    if (!inst.badge) drawRail(gn, inst);

    g.appendChild(gn);
    elByKey[inst.key] = gn;
  }

  /** A path turned with the map: every x and y change places. */
  function turnPath(d) {
    return d.replace(/([MLCHV])([^MLCHVZ]*)/g, (m, cmd, args) => {
      const nums = args.trim().split(/[\s,]+/).filter(Boolean);
      if (cmd === 'H') return 'V' + nums.join(' ');
      if (cmd === 'V') return 'H' + nums.join(' ');
      const out = [];
      for (let i = 0; i + 1 < nums.length; i += 2) out.push(nums[i + 1] + ',' + nums[i]);
      return cmd + out.join(' ') + ' ';
    });
  }

  /** Where an arrow leaves a mark towards the next level: after its rail. */
  function edgeStart(a) {
    if (!a.lay) return rail(a).end;
    return a.cx + (a.edgeW || a.w) / 2 + EDGE_GAP + railDown(a.real);
  }

  /** An edge of the map. Turned top to bottom, it is worked out where the
   *  layout put its ends and turned as it is drawn. */
  function drawEdge(g, e) {
    if (!view || !view.vertical || !e.a || !e.b) return drawEdgeAcross(g, e);
    const laid = i => Object.assign(Object.create(i), i.lay, { real: i });
    const turned = { appendChild: el => {
      el.setAttribute('d', turnPath(el.getAttribute('d')));
      return g.appendChild(el);
    } };
    const m = drawEdgeAcross(turned, Object.assign({}, e, { a: laid(e.a), b: laid(e.b) }));
    return m ? { x: m.y, y: m.x } : m;
  }

  function drawEdgeAcross(g, e) {
    // A challenge runs the other way: the defeater is what casts doubt on the
    // claim, so the arrowhead belongs on the claim.
    // So does a part: it is part of the artefact, so the arrow ends there.
    const flip = e.rel === 'challenge' || e.rel === 'part';
    const a = flip ? e.b : e.a;
    const b = flip ? e.a : e.b;
    if (!a || !b) return;
    const cls = 'ac-edge ac-edge-' + e.rel + (e.shared ? ' ac-edge-shared' : '') +
                (e.copy ? ' ac-edge-copy' : '') + (e.doubt ? ' ac-edge-doubt' : '');

    // GSN joins a data reference to its element with a plain line: no head.
    const head = e.rel === IDR_REL ? {} : { 'marker-end': 'url(#audit-arrow-' + e.rel + ')' };
    if (a.depth === b.depth && (a.wing || b.wing)) {
      // A mark on a wing of a split chain: down the spine from the element,
      // then a short branch across to the mark (or back, for a part, whose
      // arrow ends on the element).
      const mark = a.wing ? a : b, owner = a.wing ? b : a;
      const side = mark.cx < owner.cx ? 1 : -1;
      const top = owner.cy + owner.h / 2 + EDGE_GAP;
      const tip = mark.cx + side * (mark.w / 2 + EDGE_GAP);
      const d = mark === b
        ? 'M' + owner.cx + ',' + top + ' V' + mark.cy + ' H' + tip
        : 'M' + tip + ',' + mark.cy + ' H' + owner.cx + ' V' + top;
      g.appendChild(svgEl('path', Object.assign({ class: cls, d }, head)));
      return { x: owner.cx, y: mark.cy };
    }
    if (a.depth === b.depth) {                 // a satellite parked in its own column
      const down = b.cy > a.cy;
      // An opened data reference is a triangle: at the middle of its box it
      // is half as tall, and the line ends on its edge, not on the box.
      const reach = i => (i.boxed && i.node.kind === IDR_KIND ? i.h / 4 : i.h / 2);
      const y1 = a.cy + (down ? reach(a) : -reach(a)) + (down ? EDGE_GAP : -EDGE_GAP);
      const y2 = b.cy + (down ? -reach(b) - EDGE_GAP : reach(b) + EDGE_GAP);
      g.appendChild(svgEl('path', Object.assign({
        class: cls,
        d: 'M' + a.cx + ',' + y1 + ' V' + y2,
      }, head)));
      return { x: a.cx, y: (y1 + y2) / 2 };
    }
    const back = b.cx < a.cx;
    const aw = a.edgeW || a.w, bw = b.edgeW || b.w;
    // A challenge is a straight line, from the defeater to what it
    // challenges, ending on the edge of the target's mark.
    if (e.rel === 'challenge') {
      const dx = b.cx - a.cx, dy = b.cy - a.cy, len = Math.hypot(dx, dy) || 1;
      const ra = (a.edgeW || a.w) / 2 + EDGE_GAP, rb = (b.edgeW || b.w) / 2 + EDGE_GAP;
      const sx = a.cx + dx / len * ra, sy = a.cy + dy / len * ra;
      const ex = b.cx - dx / len * rb, ey = b.cy - dy / len * rb;
      g.appendChild(svgEl('path', Object.assign({
        class: cls, d: 'M' + sx + ',' + sy + ' L' + ex + ',' + ey,
      }, head)));
      return { x: (sx + ex) / 2, y: (sy + ey) / 2 };
    }
    const x1 = back ? a.cx - aw / 2 - EDGE_GAP : edgeStart(a);
    const x2 = b.cx + (back ? bw / 2 + EDGE_GAP : -bw / 2 - EDGE_GAP);
    const mid = (x1 + x2) / 2;
    g.appendChild(svgEl('path', Object.assign({
      class: cls,
      d: 'M' + x1 + ',' + a.cy + ' C' + mid + ',' + a.cy + ' ' + mid + ',' + b.cy +
         ' ' + x2 + ',' + b.cy,
    }, head)));
    return { x: mid, y: (a.cy + b.cy) / 2 };     // the curve's midpoint, t = 0.5
  }

  //: The radius of a relationship's dot: well under an element's.
  const RELDOT_R = 1.6;

  /**
   * The dot on a relationship, at the middle of its edge, the way GSN draws
   * the pattern decorators: solid for a multiple link, hollow for an optional
   * one, a small diamond for a choice, a plain small dot otherwise. It takes
   * the doubt colour while a standing challenge to that link puts it in
   * doubt. Its tooltip names the relationship.
   */
  function drawRelDot(g, m, rel) {
    const meta = ((rel.holder && rel.holder.rel_meta) || {})[rel.key] || {};
    const doubt = ((rel.holder && rel.holder.links_in_doubt) || []).indexOf(rel.key) >= 0;
    let cls = 'ac-reldot';
    if (meta.multiple || meta.min != null || meta.max != null) cls += ' ac-reldot-multi';
    else if (meta.optional) cls += ' ac-reldot-opt';
    if (doubt) cls += ' ac-reldot-doubt';
    const r = cls === 'ac-reldot' ? RELDOT_R * 0.75 : RELDOT_R;
    const el = meta.choice
      ? svgEl('path', { class: cls + ' ac-reldot-choice',
                        d: 'M' + m.x + ',' + (m.y - r * 1.4) + ' L' + (m.x + r * 1.4) + ',' + m.y +
                           ' L' + m.x + ',' + (m.y + r * 1.4) + ' L' + (m.x - r * 1.4) + ',' + m.y + ' Z' })
      : svgEl('circle', { class: cls, cx: m.x, cy: m.y, r: r });
    const t = svgEl('title');
    const pred = rel.key.split(':')[0];
    const words = multText(rel.holder, pred, rel.key.slice(pred.length + 1));
    t.textContent = (meta.id || (rel.holder.id + ' ' + rel.key.replace(':', ' '))) +
      (words ? ': ' + words : '') + (doubt ? ': in doubt: a challenge to this link stands' : '');
    el.appendChild(t);
    g.appendChild(el);
  }

  /** A challenge to a link: from the challenger to the dot on that link. */
  function drawLinkChallenge(g, c, m) {
    // A straight line, as every challenge, from the defeater to the link's dot.
    const dx = m.x - c.cx, dy = m.y - c.cy, len = Math.hypot(dx, dy) || 1;
    const rc = (c.edgeW || c.w) / 2 + EDGE_GAP, rm = RELDOT_R + EDGE_GAP;
    const sx = c.cx + dx / len * rc, sy = c.cy + dy / len * rc;
    const ex = m.x - dx / len * rm, ey = m.y - dy / len * rm;
    g.appendChild(svgEl('path', {
      class: 'ac-edge ac-edge-challenge ac-edge-link',
      d: 'M' + sx + ',' + sy + ' L' + ex + ',' + ey,
      'marker-end': 'url(#audit-arrow-challenge)',
    }));
    return { x: (sx + ex) / 2, y: (sy + ey) / 2 };
  }

  function marker(id, cls) {
    const m = svgEl('marker', {
      id: id, viewBox: '0 0 10 10', refX: '9', refY: '5',
      markerWidth: '3.5', markerHeight: '3.5', orient: 'auto-start-reverse',
    });
    m.appendChild(svgEl('path', { d: 'M0,0 L10,5 L0,10 z', class: cls }));
    return m;
  }

  /**
   * The lines of the selection (selectionLinks): from an element to each of
   * its hollow copies, the arrow towards the copy. A line leaves the element
   * beside its row and comes onto the copy from above or below, so it runs
   * along no other row. Drawn again on every selection, under the marks.
   */
  function drawSelection() {
    if (!selLayer) return;
    while (selLayer.firstChild) selLayer.removeChild(selLayer.firstChild);
    if (!view || !state.selected) return;
    selectionLinks(view, state.selected).forEach(l => {
      const a = view.byKey[l.from], b = view.byKey[l.to];
      if (!a || !b) return;
      const down = b.cy >= a.cy ? 1 : -1, right = b.cx >= a.cx ? 1 : -1;
      const sx = a.cx + right * ((a.edgeW || a.w) / 2 + 2);
      const sy = a.boxed ? a.cy : a.cy + down * (a.h / 2 + 2);
      const ex = b.cx, ey = b.cy - down * (b.h / 2 + EDGE_GAP);
      const bend = sy + down * Math.min(40, Math.abs(ey - sy) / 2);
      selLayer.appendChild(svgEl('path', {
        class: 'ac-edge ac-edge-challenge ac-edge-sel',
        d: 'M' + sx + ',' + sy + ' C' + ex + ',' + sy + ' ' + ex + ',' + bend + ' ' + ex + ',' + ey,
        'marker-end': 'url(#audit-arrow-sel)',
      }));
    });
  }

  function render() {
    view = layout(MODEL, state);
    // A selection that this view draws under another key stays on its element.
    if (state.selected && !view.byKey[state.selected]) {
      const same = view.instances.filter(i => i.id === selectedNodeId());
      const pick = same.find(i => !i.copy) || same[0];
      if (pick) state.selected = pick.key;
    }
    const canvas = $('audit-canvas');
    canvas.innerHTML = '';
    selLayer = null;
    if (view.focus && !view.instances.length) {
      elByKey = Object.create(null);
      canvas.innerHTML = '<p class="empty">' + (view.filtered
        ? 'No challenged element matches the filter.'
        : 'Nothing challenges an element of this view.') + '</p>';
      $('audit-count').textContent = '0 shown';
      renderDetail();
      return;
    }

    const svg = svgEl('svg', {
      width: view.width * state.scale, height: view.height * state.scale,
      viewBox: '0 0 ' + view.width + ' ' + view.height, class: 'ac-svg',
    });
    const defs = svgEl('defs');
    defs.appendChild(marker('audit-arrow-support', 'ac-arrowhead'));
    defs.appendChild(marker('audit-arrow-context', 'ac-arrowhead ac-arrowhead-ctx'));
    defs.appendChild(marker('audit-arrow-challenge', 'ac-arrowhead ac-arrowhead-ch'));
    defs.appendChild(marker('audit-arrow-artefact', 'ac-arrowhead ac-arrowhead-ev'));
    defs.appendChild(marker('audit-arrow-mechanism', 'ac-arrowhead ac-arrowhead-ev'));
    defs.appendChild(marker('audit-arrow-part', 'ac-arrowhead ac-arrowhead-ev'));
    defs.appendChild(marker('audit-arrow-sel', 'ac-arrowhead ac-arrowhead-sel'));
    svg.appendChild(defs);

    const gE = svgEl('g'), gD = svgEl('g', { class: 'ac-reldots' }), gN = svgEl('g');
    selLayer = svgEl('g', { class: 'ac-sellinks' });
    svg.appendChild(gE); svg.appendChild(gD); svg.appendChild(selLayer); svg.appendChild(gN);
    // The edges first, each relationship with its dot; then the challenges
    // to a link, which end on the dot of the link they challenge. The dot is
    // GSN's pattern decorator: a template's multiple, optional or choice link
    // has one. A plain link, or an instantiated or declared one, has none,
    // unless a challenge ends on it or puts it in doubt.
    const mids = Object.create(null);
    const challenged = new Set(view.edges.filter(e => e.link).map(e => e.from + '|' + e.link));
    view.instances.forEach(i => { if (i.onLink) challenged.add(i.onLink.from + '|' + i.onLink.link); });
    const pattern = isPattern(MODEL);
    view.edges.filter(e => !e.link).forEach(e => {
      const rel = relOf(e);
      e.doubt = !!(rel && ((rel.holder.links_in_doubt || []).indexOf(rel.key) >= 0));
      const m = drawEdge(gE, e);
      if (!m || !rel) return;
      const at = (e.rel === 'challenge' ? e.to : e.from) + '|' + rel.key;
      mids[at] = m;
      const meta = (rel.holder.rel_meta || {})[rel.key] || {};
      const decorated = meta.multiple || meta.optional || meta.choice ||
                        meta.min != null || meta.max != null;
      const template = pattern || rel.holder.uninstantiated;
      if ((template && decorated) || e.doubt || challenged.has(at)) drawRelDot(gD, m, rel);
    });
    view.edges.filter(e => e.link).forEach(e => {
      const m = mids[e.from + '|' + e.link];
      if (!m || !e.b) return;
      drawRelDot(gD, drawLinkChallenge(gE, e.b, m), relOf(e));
    });
    // A badge on a link takes its place from the dot of that link, which
    // only the drawing knows; what is stacked on it moves with it.
    view.instances.forEach(i => {
      const m = i.onLink && mids[i.onLink.from + '|' + i.onLink.link];
      if (!m) return;
      const dx = m.x + BADGE_LINK.dx - i.cx, dy = m.y + BADGE_LINK.dy - i.cy;
      view.instances.forEach(s => {
        if (s !== i && s.onBadge !== i.key) return;
        s.cx += dx; s.cy += dy; s.x += dx; s.y += dy;
      });
    });
    elByKey = Object.create(null);
    view.instances.forEach(i => drawNode(gN, i));
    canvas.appendChild(svg);
    drawSelection();

    $('audit-count').textContent = view.instances.length + ' shown' +
      (view.filtered ? ' · ' + view.matched + ' match' : '');
    renderDetail();
  }

  function selectedNodeId() {
    if (!state.selected) return null;
    return state.selected.replace(/^@/, '').split('/').pop();
  }

  /**
   * Selection must NOT rebuild the diagram: a double click arrives as click,
   * click, dblclick, and if the first click swaps the DOM out there is no
   * element left for the second one to land on.
   */
  /** Every drawn copy of one element (a context or evidence drawn beside each
   *  owner), as DOM nodes. */
  function copiesOf(id) {
    if (!view || !id) return [];
    return view.instances.filter(i => i.id === id)
      .map(i => elByKey[i.key]).filter(Boolean);
  }

  /** Mark or unmark the copies of an element, so they read as one. */
  function markCopies(id, cls, on, exceptKey) {
    copiesOf(id).forEach(el => {
      if (el.dataset.key !== exceptKey) el.classList.toggle(cls, on);
    });
  }

  function selectKey(key) {
    if (state.selected && elByKey[state.selected]) {
      elByKey[state.selected].classList.remove('ac-sel');
    }
    if (state.selected) markCopies(selectedNodeId(), 'ac-same', false);
    state.selected = key;
    if (key && elByKey[key]) elByKey[key].classList.add('ac-sel');
    if (key) markCopies(selectedNodeId(), 'ac-same', true, key);
    drawSelection();
    renderDetail();
    // The sidebar scrolls as one column; a selection brings the detail card
    // into view without yanking the column when it is already visible.
    const card = $('audit-detail');
    if (key && card && card.scrollIntoView) {
      try { card.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); } catch (err) { /* old browser */ }
    }
  }

  function renderDetail() {
    const id = selectedNodeId();
    const inst = state.selected && view ? view.byKey[state.selected] : null;
    // A copy leads to the element it stands for, a badge to the Defeaters
    // view, where the argument of the defeater is drawn.
    const actButtons = inst && inst.copy
      ? '<button type="button" class="btn btn-ghost btn-sm" id="audit-act-open">Go to the element</button>'
      : inst && inst.badge
      ? '<button type="button" class="btn btn-ghost btn-sm" id="audit-act-open">Show in Defeaters</button>'
      : inst
      ? (inst.kidCount ? '<button type="button" class="btn btn-ghost btn-sm" id="audit-act-min">' +
          (inst.collapsed ? 'Expand branch' : 'Minimize branch') + '</button>' : '') +
        '<button type="button" class="btn btn-ghost btn-sm" id="audit-act-box">' +
          (inst.boxed ? 'Hide box' : 'Show box') + '</button>'
      : '';
    const acts = actButtons ? '<div class="ac-acts">' + actButtons + '</div>' : '';
    const host = $('audit-detail');
    host.innerHTML = id ? detailHtml(MODEL, id, acts)
                        : '<p class="empty">Pick an element in the diagram.</p>';
    applyFolds(host, 'el');
  }

  /**
   * Give a freshly drawn card the folds the user chose: each subsection the
   * user opened or closed before, and the card's own fold. Untouched folds
   * keep the default the markup came with.
   */
  function applyFolds(host, cardKey) {
    host.querySelectorAll('details[data-fold]').forEach(d => {
      const want = state.folds[d.dataset.fold];
      if (want !== undefined && d.open !== want) d.open = want;
    });
    const open = state.cards[cardKey] !== false;
    host.classList.toggle('ac-folded', !open);
    const btn = host.querySelector('.ac-cardfold');
    if (btn) btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  }

  function toggleCard(host, cardKey) {
    state.cards[cardKey] = state.cards[cardKey] === false;
    applyFolds(host, cardKey);
    saveView();
  }

  const ARROW_DIR = {
    ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right',
  };

  function focusKey(key) {
    const el = elByKey[key];
    if (el && el.focus) {
      try { el.focus({ preventScroll: true }); } catch (err) { el.focus(); }
    }
    revealInView(key);
  }

  /** Scroll only far enough to bring an element inside the canvas. */
  function revealInView(key) {
    const inst = view && view.byKey[key];
    const c = $('audit-canvas');
    if (!inst || !c) return;
    const pad = 48;
    const x = inst.cx * state.scale, y = inst.cy * state.scale;
    if (x - pad < c.scrollLeft) c.scrollLeft = Math.max(0, x - pad);
    else if (x + pad > c.scrollLeft + c.clientWidth) {
      c.scrollLeft = x + pad - c.clientWidth;
    }
    if (y - pad < c.scrollTop) c.scrollTop = Math.max(0, y - pad);
    else if (y + pad > c.scrollTop + c.clientHeight) {
      c.scrollTop = y + pad - c.clientHeight;
    }
  }

  /** Scroll the canvas: not the page: so an element is in view. */
  function centerOn(key) {
    const inst = view && view.byKey[key];
    const c = $('audit-canvas');
    if (!inst || !c) return;
    c.scrollLeft = Math.max(0, inst.cx * state.scale - c.clientWidth / 2);
    c.scrollTop = Math.max(0, inst.cy * state.scale - c.clientHeight / 2);
  }

  /** Open every ancestor of `id` and select it. */
  /**
   * Switch between the Template and Instantiated views. The mode is a view
   * preference like the zoom, so it is remembered per browser.
   */
  /** The facet lists of the toolbar, filled from the drawn model. A facet
   *  without values (a case without instances) is hidden; a choice the
   *  model does not have is let go. */
  function paintFacets() {
    const values = facetValues(MODEL);
    Object.keys(state.facets).forEach(f => {
      const sel = $('audit-facet-' + f);
      if (!sel) return;
      if (values[f].indexOf(state.facets[f]) < 0) state.facets[f] = '';
      sel.innerHTML = '<option value="">all</option>' + values[f].map(v =>
        '<option value="' + esc(v) + '">' + esc(v) + '</option>').join('');
      sel.value = state.facets[f];
      if (sel.parentNode) sel.parentNode.hidden = !values[f].length;
    });
  }

  function setMode(mode, opts) {
    if (!MODES[mode] || (mode === 'template' && !PATTERN) || (mode === 'example' && !EXAMPLE)) {
      mode = DEFAULT_MODE;
    }
    state.mode = mode;
    Object.assign(state.hide, MODES[mode]);
    // Each view draws its own model; a selection the other one made is let go.
    const was = MODEL;
    MODEL = modelOf(mode);
    if (MODEL !== was && !MODEL.nodes[selectedNodeId()]) state.selected = MODEL.root;
    const host = $('audit-subtabs');
    if (host) {
      host.querySelectorAll('[data-mode]').forEach(b => {
        const on = b.dataset.mode === mode;
        b.classList.toggle('active', on);
        b.setAttribute('aria-selected', on ? 'true' : 'false');
      });
    }
    saveView();
    if (MODEL !== was) paintFacets();
    if (MODEL !== was && $('audit-summary')) paintSummary();
    if (!opts || opts.render !== false) render();
  }

  /**
   * Switch between the map and the Defeaters view. Like the mode, it is a
   * view preference and is remembered per browser.
   */
  function setView(name, opts) {
    state.view = name === 'defeaters' ? 'defeaters' : 'map';
    const tabs = $('audit-viewtabs');
    if (tabs) {
      tabs.querySelectorAll('[data-view]').forEach(b => {
        const on = b.dataset.view === state.view;
        b.classList.toggle('active', on);
        b.setAttribute('aria-selected', on ? 'true' : 'false');
      });
    }
    saveView();
    if (!opts || opts.render !== false) {
      render();
      centerOn(state.selected && view.byKey[state.selected] ? state.selected
        : ((view.instances[0] || {}).key || ''));
    }
  }

  /** Open a badge or a copy: a copy leads to the element it stands for, in
   *  the map; a badge leads to its defeater in the Defeaters view. */
  function openMark(inst) {
    revealById(inst.id, { pattern: MODEL === PATTERN, example: MODEL === EXAMPLE,
                          view: inst.copy ? 'map' : 'defeaters' });
  }

  function revealById(id, opts) {
    // A link from the pattern's detail pane stays in the Template view. Every
    // other link names an element of the example.
    const want = opts && opts.pattern && PATTERN && PATTERN.nodes[id] ? 'template' : 'example';
    if (want !== state.mode) setMode(want, { render: false });
    // The view that draws the element: what stands under a defeater is in
    // the Defeaters view alone. The caller can ask for a view (`opts.view`).
    const at = pathInView(MODEL, id, (opts && opts.view) || state.view);
    if (at.view !== state.view) setView(at.view, { render: false });
    at.keys.forEach(key => state.collapsed.delete(key));
    const key = at.keys[at.keys.length - 1];
    state.selected = state.view === 'map' && view && view.byKey['@' + id] ? '@' + id : key;
    render();
    centerOn(state.selected);
  }

  function applyZoom() {
    const canvas = $('audit-canvas');
    const svg = canvas && canvas.querySelector('svg');
    if (svg && view) {
      svg.setAttribute('width', view.width * state.scale);
      svg.setAttribute('height', view.height * state.scale);
    }
    const label = $('audit-zoomlabel');
    if (label) label.textContent = Math.round(state.scale * 100) + '%';
  }

  function setZoom(z) {
    state.scale = Math.min(3, Math.max(0.3, Number(z) || 1));
    applyZoom();
    saveView();
  }

  /**
   * Ctrl+wheel over the map zooms by the buttons' step, and keeps the point
   * under the pointer where it is. The wheel's movement is summed until it
   * makes half a notch, so one notch of a mouse is one step and a touchpad's
   * pinch (which the browser sends as Ctrl+wheel in small pieces) is not a
   * dozen.
   */
  function wireWheelZoom(canvas) {
    if (!canvas) return;
    let acc = 0;
    canvas.addEventListener('wheel', e => {
      if (!e.ctrlKey && !e.metaKey) return;
      e.preventDefault();                         // not the browser's page zoom
      const px = e.deltaMode === 1 ? e.deltaY * 33 : e.deltaMode === 2 ? e.deltaY * 800 : e.deltaY;
      if (acc && Math.sign(px) !== Math.sign(acc)) acc = 0;
      acc += px;
      if (Math.abs(acc) < 50) return;
      const step = acc < 0 ? 0.2 : -0.2;
      acc = 0;
      const svg = canvas.querySelector('svg');
      const old = state.scale;
      const before = svg && svg.getBoundingClientRect();
      setZoom(old + step);
      if (!svg || state.scale === old) return;
      const ux = (e.clientX - before.left) / old;   // the map point under the pointer
      const uy = (e.clientY - before.top) / old;
      const after = svg.getBoundingClientRect();
      canvas.scrollLeft += after.left + ux * state.scale - e.clientX;
      canvas.scrollTop += after.top + uy * state.scale - e.clientY;
    }, { passive: false });
  }

  function loadView() {
    let cfg = null;
    try {
      const raw = window.localStorage && localStorage.getItem(VIEW_LOCAL);
      cfg = raw ? JSON.parse(raw) : null;
    } catch (err) { /* private mode, or something older wrote it: start clean */ }
    const z = cfg && Number(cfg.zoom);
    if (z && isFinite(z)) state.scale = Math.min(3, Math.max(0.3, z));
    if (cfg && MODES[cfg.mode]) {
      state.mode = cfg.mode;
      Object.assign(state.hide, MODES[cfg.mode]);
    }
    if (cfg && cfg.folds && typeof cfg.folds === 'object') state.folds = cfg.folds;
    if (cfg && cfg.cards && typeof cfg.cards === 'object') state.cards = cfg.cards;
    if (cfg && typeof cfg.snippets === 'boolean') showSnippets = cfg.snippets;
    if (cfg && typeof cfg.vertical === 'boolean') state.vertical = cfg.vertical;
    if (cfg && cfg.view === 'defeaters') state.view = 'defeaters';
  }

  function saveView() {
    try {
      if (window.localStorage) {
        localStorage.setItem(VIEW_LOCAL, JSON.stringify({
          zoom: state.scale, mode: state.mode, view: state.view, folds: state.folds, cards: state.cards,
          snippets: showSnippets, vertical: !!state.vertical,
        }));
      }
    } catch (err) { /* quota or private mode: the map works, it just forgets */ }
  }

  /**
   * Read the data again without disturbing the view.
   *
   * Everything that says where you are is kept: collapse, boxes, filter,
   * search, zoom, the selection and the scroll position. Keys that the new
   * data no longer has simply stop matching, which the layout already
   * tolerates.
   */
  function useData(fresh) {
    if (!fresh || !fresh.nodes) throw new Error('the data holds no case');
    const wasShown = MODEL === EXAMPLE;
    EXAMPLE = exampleOf(fresh);
    PATTERN = patternOf(EXAMPLE);
    MODEL = wasShown || !PATTERN ? EXAMPLE : PATTERN;
    setMode(state.mode, { render: false });
    paintModes();
  }

  function refreshCase() {
    const btn = $('audit-refresh');
    const say = msg => { const s = $('audit-refresh-status'); if (s) s.textContent = msg; };
    const canvas = $('audit-canvas');
    const at = canvas ? { x: canvas.scrollLeft, y: canvas.scrollTop } : null;
    if (btn) btn.disabled = true;
    say('');
    return Promise.resolve()
      .then(() => SERVICES.reload())
      .then(fresh => {
        useData(fresh);
        paintSummary();
        render();
        applyZoom();
        if (at && canvas) { canvas.scrollLeft = at.x; canvas.scrollTop = at.y; }
      })
      .catch(err => { say('could not read the case again: ' + err.message); })
      .then(() => { if (btn) btn.disabled = false; });
  }

  /** "Run now": one mechanism of the example, through the service of the pane. */
  function runMechanism(id) {
    LIVE_RUNS[id] = { pending: true };
    renderDetail();
    return Promise.resolve()
      .then(() => SERVICES.runMechanism(id))
      .then(res => { LIVE_RUNS[id] = res || { error: 'the run gave no answer' }; },
            err => { LIVE_RUNS[id] = { error: (err && err.message) || String(err) }; })
      .then(renderDetail);
  }

  /** "Re-run the checks": the example's evidence checks again, through the
   *  service of the pane, then the new data in place. */
  function recheckExample() {
    exampleExtras.rechecking = true;
    exampleExtras.recheckError = '';
    exampleExtras.recheckStatus = 'Running the checks…';
    paintSummary();
    const canvas = $('audit-canvas');
    const at = canvas ? { x: canvas.scrollLeft, y: canvas.scrollTop } : null;
    return Promise.resolve()
      .then(() => SERVICES.recheck())
      .then(fresh => {
        useData(fresh);
        Object.keys(LIVE_RUNS).forEach(k => { delete LIVE_RUNS[k]; });
        const t = (EXAMPLE.meta || {}).totals || {};
        exampleExtras.recheckStatus = 'Checked again at ' + new Date().toTimeString().slice(0, 5) + ': ' +
          Object.keys(t).map(k => t[k] + ' ' + (STATUS_LABEL[k] || k)).join(', ') + '.';
        render();
        if (at && canvas) { canvas.scrollLeft = at.x; canvas.scrollTop = at.y; }
      }).catch(err => {
        exampleExtras.recheckStatus = '';
        exampleExtras.recheckError = 'Could not run the checks: ' + err.message;
      }).then(() => {
        exampleExtras.rechecking = false;
        paintSummary();
        renderDetail();
      });
  }

  function toggleCollapse(key) {
    if (state.collapsed.has(key)) state.collapsed.delete(key);
    else state.collapsed.add(key);
    render();
  }

  /**
   * Minimise or expand a branch from the mark itself. Shift+← closes, Shift+→
   * opens, which is the direction the map grows in. Shift+← on a leaf closes
   * its PARENT and moves there.
   */
  function collapseBranch(key, open) {
    const inst = view && view.byKey[key];
    if (!inst) return;
    let target = key;
    if (open) {
      if (!state.collapsed.has(key)) return;
      state.collapsed.delete(key);
    } else if (inst.kidCount && !inst.collapsed) {
      state.collapsed.add(key);
    } else if (inst.parentKey) {
      target = inst.parentKey;
      state.collapsed.add(target);
    } else {
      return;
    }
    state.selected = target;
    render();
    focusKey(target);
  }

  function toggleBox(key) {
    // A badge or a copy opens no box: it leads to where its element is drawn.
    const inst = view && view.byKey[key];
    if (inst && (inst.badge || inst.copy)) { openMark(inst); return; }
    if (state.boxed.has(key)) state.boxed.delete(key);
    else state.boxed.add(key);
    state.selected = key;
    render();
    centerOn(key);
  }

  function paintSummary() {
    const host = $('audit-summary');
    host.innerHTML = summaryHtml(EXAMPLE, exampleExtras);
    applyFolds(host, 'glance');
  }

  function wire() {
    const canvas = $('audit-canvas');
    let lastKey = null, lastAt = 0;

    // The pointer on a dot lights up every other copy of that element.
    let hovered = null;
    canvas.addEventListener('mouseover', e => {
      const node = e.target.closest('.ac-node');
      const id = node ? node.dataset.id : null;
      if (id === hovered) return;
      if (hovered) markCopies(hovered, 'ac-twin', false);
      hovered = id;
      if (id) markCopies(id, 'ac-twin', true, node.dataset.key);
    });
    canvas.addEventListener('mouseleave', () => {
      if (hovered) markCopies(hovered, 'ac-twin', false);
      hovered = null;
    });
    canvas.addEventListener('click', e => {
      const sn = e.target.closest('.ac-sniptoggle');
      if (sn) {
        snippetChoice.set(sn.dataset.snip, !snippetShown(sn.dataset.snip));
        lastKey = null;
        render();
        return;
      }
      const tg = e.target.closest('.ac-toggle');
      if (tg) { toggleCollapse(tg.dataset.toggle); return; }
      const node = e.target.closest('.ac-node');
      if (!node) return;
      const key = node.dataset.key;
      const now = Date.now();
      if (key === lastKey && now - lastAt < DBLCLICK_MS) {
        lastKey = null;
        toggleBox(key);
        return;
      }
      lastKey = key;
      lastAt = now;
      selectKey(key);
      focusKey(key);
    });
    canvas.addEventListener('dblclick', e => e.preventDefault());

    canvas.addEventListener('keydown', e => {
      const dir = ARROW_DIR[e.key];
      const from = state.selected || ((view && view.instances[0]) || {}).key;
      if (e.shiftKey && (dir === 'left' || dir === 'right')) {
        e.preventDefault();
        if (from) collapseBranch(from, dir === 'right');
        return;
      }
      if (dir) {
        e.preventDefault();
        const to = view && navigate(view, from, dir);
        if (to) { selectKey(to); focusKey(to); }
        return;
      }
      const node = e.target.closest && e.target.closest('.ac-node');
      if (!node) return;
      if (e.key === 'Enter') {
        e.preventDefault();
        selectKey(node.dataset.key);
      } else if (e.key === 'b' || e.key === 'B') {
        e.preventDefault();
        toggleBox(node.dataset.key);
      }
    });

    $('audit-detail').addEventListener('click', e => {
      const live = e.target.closest('[data-runmech]');
      if (live) { runMechanism(live.dataset.runmech); return; }
      const b = e.target.closest('[data-goto]');
      if (b) { revealById(b.dataset.goto, { pattern: MODEL === PATTERN, example: MODEL === EXAMPLE }); return; }
      if (e.target.id === 'audit-act-min') toggleCollapse(state.selected);
      if (e.target.id === 'audit-act-box' || e.target.id === 'audit-act-open') toggleBox(state.selected);
    });
    $('audit-summary').addEventListener('click', e => {
      if (e.target.id === 'audit-ex-recheck') { recheckExample(); return; }
      const b = e.target.closest('[data-goto]');
      if (b) revealById(b.dataset.goto, { example: MODEL === EXAMPLE });
    });

    $('audit-filter').addEventListener('change', e => {
      state.filter = e.target.value; render();
    });
    Object.keys(state.facets).forEach(f => {
      const sel = $('audit-facet-' + f);
      if (sel) sel.addEventListener('change', e => { state.facets[f] = e.target.value; render(); });
    });
    paintFacets();
    let t = null;
    $('audit-search').addEventListener('input', e => {
      clearTimeout(t);
      t = setTimeout(() => { state.query = e.target.value; render(); }, 180);
    });
    $('audit-minimize').addEventListener('click', () => {
      state.collapsed = state.view === 'defeaters'
        ? allCollapsed(MODEL, challengeRoots(MODEL).roots) : allCollapsed(MODEL);
      render(); centerOn(MODEL.root);
    });
    $('audit-expand').addEventListener('click', () => {
      state.collapsed = new Set();
      render();
    });
    // Rotate: the map runs left to right, or top to bottom.
    const rot = $('audit-rotate');
    if (rot) {
      const paintRotate = () => {
        rot.textContent = state.vertical ? 'Left to right' : 'Top to bottom';
        rot.setAttribute('aria-pressed', state.vertical ? 'true' : 'false');
      };
      paintRotate();
      rot.addEventListener('click', () => {
        state.vertical = !state.vertical;
        paintRotate();
        saveView();
        render();
        centerOn(state.selected || MODEL.root);
      });
    }
    // The Refresh button is there only when the pane can read the data again.
    if (typeof SERVICES.reload === 'function') $('audit-refresh').addEventListener('click', refreshCase);
    else $('audit-refresh').hidden = true;
    $('audit-reset').addEventListener('click', () => {
      state.collapsed = new Set();
      state.boxed = new Set();
      state.filter = 'all';
      state.query = '';
      state.facets = { software: '', control: '', test: '' };
      state.hide = { context: false, challenge: false, artefact: false, mechanism: false, idr: false };
      ['context', 'challenge', 'artefact', 'mechanism', 'idr'].forEach(k => {
        const el = $('audit-hide-' + k);
        if (el) el.checked = true;
      });
      showSnippets = true;
      snippetChoice.clear();
      if ($('audit-snippets')) $('audit-snippets').checked = true;
      saveView();
      setView('map', { render: false });
      setMode(DEFAULT_MODE, { render: false });
      state.selected = MODEL.root;
      $('audit-filter').value = 'all';
      $('audit-search').value = '';
      paintFacets();
      render(); setZoom(1); centerOn(MODEL.root);
    });
    $('audit-subtabs').addEventListener('click', e => {
      const b = e.target.closest('[data-mode]');
      if (b && b.dataset.mode !== state.mode) setMode(b.dataset.mode);
    });
    const viewTabs = $('audit-viewtabs');
    if (viewTabs) {
      viewTabs.addEventListener('click', e => {
        const b = e.target.closest('[data-view]');
        if (b && b.dataset.view !== state.view) setView(b.dataset.view);
      });
    }
    // The sidebar's tooltips: anything with data-tip tells it on hover or
    // focus, in one box kept beside the body. Below the element, or above
    // it when the bottom of the window is near.
    const side = host.querySelector('.ac-side');
    if (side) {
      const tip = document.createElement('div');
      tip.className = 'ac-tip';
      tip.hidden = true;
      document.body.appendChild(tip);
      tipEl = tip;
      const showTip = el => {
        tip.textContent = el.dataset.tip || '';
        tip.hidden = false;
        const r = el.getBoundingClientRect();
        const w = tip.offsetWidth, h = tip.offsetHeight;
        const x = Math.max(6, Math.min(r.left + r.width / 2 - w / 2, window.innerWidth - w - 6));
        let y = r.bottom + 6;
        if (y + h > window.innerHeight - 6) y = r.top - h - 6;
        tip.style.left = x + 'px';
        tip.style.top = y + 'px';
      };
      const hideTip = () => { tip.hidden = true; };
      side.addEventListener('mouseover', e => { const el = e.target.closest('[data-tip]'); if (el) showTip(el); });
      side.addEventListener('mouseout', e => { if (e.target.closest('[data-tip]')) hideTip(); });
      side.addEventListener('focusin', e => { const el = e.target.closest('[data-tip]'); if (el) showTip(el); });
      side.addEventListener('focusout', e => { if (e.target.closest('[data-tip]')) hideTip(); });
      window.addEventListener('scroll', hideTip, { capture: true, signal: lifetime.signal });
    }
    // The sidebar's folds. A subsection is a <details>: a click on its
    // summary is the choice to remember, read once the browser has acted on
    // it (the toggle event itself also fires for every fold drawn open, so it
    // would record the defaults as choices). A card folds on its chevron.
    [['audit-summary', 'glance'], ['audit-detail', 'el']].forEach(([hostId, cardKey]) => {
      const host = $(hostId);
      host.addEventListener('click', e => {
        if (e.target.closest('.ac-cardfold')) { toggleCard(host, cardKey); return; }
        const sum = e.target.closest('.ac-fold > summary');
        const d = sum && sum.parentNode;
        if (!d || !d.dataset.fold) return;
        setTimeout(() => { state.folds[d.dataset.fold] = d.open; saveView(); }, 0);
      });
    });
    $('audit-zoomin').addEventListener('click', () => setZoom(state.scale + 0.2));
    $('audit-zoomout').addEventListener('click', () => setZoom(state.scale - 0.2));
    $('audit-zoomreset').addEventListener('click', () => setZoom(1));
    wireWheelZoom($('audit-canvas'));
    ['context', 'challenge', 'artefact', 'mechanism', 'idr'].forEach(k => {
      const el = $('audit-hide-' + k);
      if (!el) return;
      el.addEventListener('change', e => {
        state.hide[k] = !e.target.checked;      // the box says SHOW
        render();
      });
    });
    // Snippets: every opened box shows its snippet, or folds it away. The
    // reader's choice is kept with the view; the choices per box are not.
    const snip = $('audit-snippets');
    if (snip) {
      snip.checked = showSnippets;
      snip.addEventListener('change', e => {
        showSnippets = e.target.checked;
        snippetChoice.clear();
        saveView();
        render();
      });
    }
  }

  /** The Template subtab is there only when the data holds a pattern. */
  function paintModes() {
    const b = host.querySelector('[data-mode="template"]');
    if (b) b.disabled = !PATTERN;
  }

  if (!MODEL || !MODEL.nodes) {
    const grid = host.querySelector('.ac-grid');
    if (grid) grid.innerHTML = '<p class="empty">The data file holds no assurance case.</p>';
    return null;
  }

  function boot() {
    state.collapsed = defaultCollapsed();
    state.selected = MODEL.root;
    loadView();
    wire();
    paintModes();
    setView(state.view, { render: false });
    setMode(state.mode, { render: false });
    paintSummary();
    render();
    applyZoom();
    centerOn(MODEL.root);
  }

  boot();

  return {
    destroy() {
      lifetime.abort();
      if (tipEl && tipEl.parentNode) tipEl.parentNode.removeChild(tipEl);
      canRunMechanism = false;
    },
  };
}
