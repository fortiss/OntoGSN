/* =========================================================================
   links.js: the Links tab: one control claim's branch of the case, drawn
   with the same dots as the map, and under it what the knowledge graph says.

   Three segments, per claim:
     1. the template instantiation: the branch from the top goal down to the
        claim, and under it the knowledge-graph items each element is bound
        to (year, system, category, control, procedure, the responsible
        person), with the links the graph has between those items;
     2. the evidence: the same branch continued to each solution of the
        claim and its sibling claims, if the view names a sibling variable, and under
        the solution the artefact, where it is stored, the mechanisms that
        retrieve and check it, and the items they returned;
     3. the defeaters: the issues raised against the claim, hung off it the
        way the map hangs objections, and under them who raised each and what
        it is about.

   Everything is read from /case.js (the built case) and /links.json (the
   per-claim arrangement tools/ac_build.py writes). Nothing is queried live.
   ========================================================================= */
(function () {
  'use strict';
  const V = typeof window !== 'undefined' && window.ACView;
  if (!V || typeof document === 'undefined') return;
  const host = document.getElementById('tab-links');
  if (!host) return;

  const MODEL = window.AC_CASE || { nodes: {} };
  const SVGNS = 'http://www.w3.org/2000/svg';
  const $ = id => document.getElementById(id);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  /** An IRI or a CURIE as its local name. */
  /** The artefacts a solution is drawn with: the one it refers to, or, when
   *  it refers to parts (each an artefact in its own right), the artefact
   *  they are part of, once, whose items they are. The first part carries
   *  that artefact's entry (`wholes`). */
  const drawnArtefacts = sn => {
    const out = [], seen = {};
    (sn.artefacts || []).forEach(a => {
      (a.part_of ? (a.wholes || []) : [a]).forEach(w => {
        if (!seen[w.id]) { seen[w.id] = true; out.push(w); }
      });
    });
    return out;
  };
  const short = iri =>V.shortIri(String(iri || '').replace(/^[A-Za-z][A-Za-z0-9]*:(?!\/)/, ''));

  /* ---------- geometry: a short branch, so the dots can be read ---------- */
  const R = 6.5;          // dot radius (the map draws 2.75 px dots, this is one branch)
  const COL = 150;        // x pitch between elements of the branch
  const MARGIN = 62;
  const AC_Y = 36;        // the row the branch is drawn on
  const DOM_TOP = 150;    // where the knowledge-graph band starts
  const NODE_W = 176;
  const DEF_PITCH = 24;   // y pitch of stacked defeaters beside a claim

  let LINKS = null;
  let current = null;
  let selected = null;
  //: The right edge boxes may not cross in the drawing being made, so a wide
  //: box under the last element stays inside the card. Set per drawing.
  let rightLimit = 0;

  function el(name, attrs, text) {
    const e = document.createElementNS(SVGNS, name);
    for (const k in attrs) if (attrs[k] != null) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    return e;
  }

  /** An id broken at its separators, so a long instance id reads in lines. */
  function idLines(id, max) {
    const parts = String(id).split(/(?<=[.:\-])/);
    const lines = [];
    let cur = '';
    parts.forEach(p => {
      if ((cur + p).length > max && cur) { lines.push(cur); cur = p; } else cur += p;
    });
    if (cur) lines.push(cur);
    return lines.slice(0, 3);
  }

  function nodeClass(n, extra) {
    const cls = ['ac-node', 'ac-k-' + n.kind, 'ac-s-' + (n.status || 'none')];
    if (n.in_doubt) cls.push('ac-doubted');
    if (n.defeated) cls.push('ac-isdefeated');
    if (n.undeveloped) cls.push('ac-isundev');
    if (n.uninstantiated) cls.push('ac-isuninst');
    if (selected === n.id) cls.push('ac-sel');
    return cls.concat(extra || []).join(' ');
  }

  /** One element of the case as the map draws it: the dot, its rings, and
   *  under it the id and the words. */
  function drawDot(svg, n, x, y, opts) {
    opts = opts || {};
    const g = el('g', { class: nodeClass(n), 'data-id': n.id });
    g.appendChild(el('title', {}, n.id + '\n' + (n.statement || '')));
    // A hit area the width of the column, so the dot and its words both
    // take the click (the map does the same with its own hitbox).
    g.appendChild(el('rect', { class: 'ac-hitbox', x: x - COL / 2 + 6, y: y - R - 6,
                               width: COL - 12, height: opts.noLabels ? 2 * R + 12 : 96 }));
    if (n.in_doubt || n.defeated) {
      g.appendChild(el('circle', { class: 'ac-ring', cx: x, cy: y, r: R + 2.4 }));
    }
    g.appendChild(el('circle', { class: 'ac-shape ac-dot', cx: x, cy: y, r: R }));
    if (!opts.noLabels) {
      let ty = y + R + 12;
      idLines(n.id, opts.idChars || 24).forEach(line => {
        g.appendChild(el('text', { class: 'lk-id', x: x, y: ty, 'text-anchor': 'middle' }, line));
        ty += 10.5;
      });
      V.wrapText(n.statement || '', opts.stmtChars || 30, opts.stmtLines || 3).forEach(line => {
        g.appendChild(el('text', { class: 'lk-stmt', x: x, y: ty, 'text-anchor': 'middle' }, line));
        ty += 10.5;
      });
    }
    g.addEventListener('click', () => select(n.id));
    svg.appendChild(g);
    return { x: x, y: y, bottom: y + R };
  }

  function acEdge(svg, x1, y1, x2, y2, cls) {
    const d = (y1 === y2)
      ? 'M' + (x1 + R) + ' ' + y1 + ' L' + (x2 - R) + ' ' + y2
      : 'M' + x1 + ' ' + y1 + ' C' + (x1 + 40) + ' ' + y1 + ' ' + (x2 - 40) + ' ' + y2 + ' ' + x2 + ' ' + y2;
    svg.appendChild(el('path', { class: 'lk-edge ' + (cls || ''), d: d,
                                 'marker-end': 'url(#lk-arrow-grey)' }));
  }

  function defs(svg) {
    const d = el('defs', {});
    [['lk-arrow', 'lk-arrow'], ['lk-arrow-grey', 'lk-arrow lk-arrow-grey']].forEach(pair => {
      const m = el('marker', { id: pair[0], viewBox: '0 0 10 10', refX: '9', refY: '5',
                               markerWidth: '7', markerHeight: '7', orient: 'auto-start-reverse' });
      m.appendChild(el('path', { class: pair[1], d: 'M0 1 L9 5 L0 9 z' }));
      d.appendChild(m);
    });
    svg.appendChild(d);
  }

  /** A knowledge-graph item, mechanism, artefact or issue as a labelled box.
   *  `x` is the left edge, or the right edge when `spec.alignRight` is set. */
  function box(svg, x, y, spec) {
    const label = V.wrapText(spec.label || '', 28, 2);
    const sub = V.wrapText(spec.sub || '', 34, spec.subLines || 2);
    const widths = [spec.badge || ''].map(t => V.textWidth(t, 8.5))
      .concat(label.map(t => V.textWidth(t, 10.5)), sub.map(t => V.textWidth(t, 9)));
    const w = Math.max(spec.w || 0, Math.min(250, Math.max(130, Math.max.apply(null, widths) + 22)));
    const h = 14 + label.length * 12 + sub.length * 11 + (spec.badge ? 11 : 0) + 6;
    if (spec.alignRight) x = x - w;
    if (rightLimit && x + w > rightLimit) x = rightLimit - w;
    if (x < 8) x = 8;
    const g = el('g', { class: 'lk-node lk-' + (spec.kind || 'item') + (spec.extra ? ' ' + spec.extra : '') });
    if (spec.title) g.appendChild(el('title', {}, spec.title));
    g.appendChild(el('rect', { x: x, y: y, width: w, height: h, rx: 5, ry: 5 }));
    let ty = y + 12;
    if (spec.badge) {
      g.appendChild(el('text', { class: 'lk-badge', x: x + 10, y: ty }, spec.badge));
      ty += 11;
    }
    label.forEach(t => { g.appendChild(el('text', { class: 'lk-label', x: x + 10, y: ty + 1 }, t)); ty += 12; });
    sub.forEach(t => { g.appendChild(el('text', { class: 'lk-sub', x: x + 10, y: ty + 1 }, t)); ty += 11; });
    if (spec.onClick) {
      g.style.cursor = 'pointer';
      g.addEventListener('click', spec.onClick);
    }
    svg.appendChild(g);
    return { x: x, y: y, w: w, h: h, cx: x + w / 2, cy: y + h / 2, top: y, bottom: y + h,
             left: x, right: x + w };
  }

  /** A labelled arrow between two boxes, from the nearest sides. Successive
   *  edges out of one box carry their words at different points along the
   *  way, so a fan of edges keeps them apart. */
  const fanned = new WeakMap();
  function dEdge(svg, a, b, label) {
    const k = (fanned.get(a) || 0);
    fanned.set(a, k + 1);
    let x1, y1, x2, y2;
    // Sideways when the boxes are apart sideways but near, so an edge to a
    // box lower down the next column leaves from the side and crosses no box
    // stacked underneath. Far apart on different rows, it leaves from the
    // bottom or the top and arcs under or over the boxes in between.
    const gapX = Math.max(b.left - a.right, a.left - b.right);
    const rows = b.top >= a.bottom || a.top >= b.bottom;
    if (gapX >= 20 && !(rows && gapX > 2 * NODE_W)) {
      if (b.right <= a.left) { x1 = a.left; y1 = a.cy; x2 = b.right; y2 = b.cy; }
      else { x1 = a.right; y1 = a.cy; x2 = b.left; y2 = b.cy; }
    } else if (b.top >= a.bottom) {         // b below a
      x1 = a.cx; y1 = a.bottom; x2 = b.cx; y2 = b.top;
    } else {                                // b above a
      x1 = a.cx; y1 = a.top; x2 = b.cx; y2 = b.bottom;
    }
    const mx = (x1 + x2) / 2;
    const d = 'M' + x1 + ' ' + y1 + ' C' + ((x1 + mx) / 2) + ' ' + y1 + ' ' + ((x2 + mx) / 2) + ' ' + y2 + ' ' + x2 + ' ' + y2;
    svg.appendChild(el('path', { class: 'lk-dedge', d: d, 'marker-end': 'url(#lk-arrow)' }));
    if (label) {
      if (Math.abs(x2 - x1) < 24) {
        // A vertical edge between stacked boxes: the words sit beside it.
        svg.appendChild(el('text', { class: 'lk-dlabel', x: x1 - 6, y: (y1 + y2) / 2 + 3,
                                     'text-anchor': 'end' }, label));
      } else {
        const t = 0.25 + 0.2 * (k % 3);
        const lx = x1 + (x2 - x1) * t, ly = y1 + (y2 - y1) * t;
        svg.appendChild(el('text', { class: 'lk-dlabel', x: lx, y: ly - 5, 'text-anchor': 'middle' }, label));
      }
    }
  }

  /** The dotted line from an element's dot down to the item it is bound to.
   *  Its words sit at the box's top-right corner, clear of the edge labels. */
  function acLink(svg, x, y, b, label) {
    const d = 'M' + x + ' ' + (y + R) + ' C' + x + ' ' + (y + 60) + ' ' + b.cx + ' ' + (b.top - 40) + ' ' + b.cx + ' ' + b.top;
    svg.appendChild(el('path', { class: 'lk-link', d: d }));
    if (label) {
      svg.appendChild(el('text', { class: 'lk-linklabel', x: b.right - 2, y: b.top - 4,
                                   'text-anchor': 'end' }, label));
    }
  }

  /** A card with a title, a sentence, and a scrollable drawing. */
  function panel(container, title, note, level, draw) {
    const card = document.createElement('div');
    card.className = level === 'h4' ? 'lk-sub-panel' : 'card lk-segment';
    const head = document.createElement(level || 'h3');
    head.textContent = title;
    card.appendChild(head);
    if (note) {
      const p = document.createElement('p');
      p.className = 'lk-note';
      p.textContent = note;
      card.appendChild(p);
    }
    const scroll = document.createElement('div');
    scroll.className = 'lk-scroll';
    const svg = el('svg', { class: 'lk-svg', xmlns: SVGNS });
    defs(svg);
    scroll.appendChild(svg);
    card.appendChild(scroll);
    container.appendChild(card);
    rightLimit = 0;
    const size = draw(svg, card) || { w: 600, h: 300 };
    // The drawing keeps its proportions and scales to the card: never wider
    // than drawn, never below 72 % of it; narrower than that, the card scrolls.
    svg.setAttribute('viewBox', '0 0 ' + size.w + ' ' + size.h);
    svg.style.maxWidth = size.w + 'px';
    svg.style.minWidth = Math.round(size.w * 0.72) + 'px';
    return card;
  }

  /** The branch across the top: every element from the top goal to `last`. */
  function drawBranch(svg, ids, opts) {
    const xs = {};
    let prev = null;
    ids.forEach((id, i) => {
      const n = MODEL.nodes[id];
      if (!n) return;
      const x = MARGIN + i * COL;
      xs[id] = x;
      if (prev != null) acEdge(svg, prev, AC_Y, x, AC_Y, '');
      drawDot(svg, n, x, AC_Y, opts);
      prev = x;
    });
    return xs;
  }

  function bindingSpec(v, b) {
    const cls = b.class ? short(b.class) : (b.literal ? 'literal' : 'item');
    let sub = b.name || '';
    if (!sub && b.property) sub = short(b.property) + ' ' + b.label;
    if (!sub && b.item && !b.literal && short(b.item) !== b.label) sub = short(b.item);
    return { kind: 'item', badge: cls, label: b.label, sub: sub,
             title: v + ' = ' + (b.item || b.label) };
  }

  /** The y of the next box in a column: under the previous one, with room
   *  for the words on the edge between them. `stacks[key]` holds the bottom
   *  of the last box placed there; call `placed()` after drawing it. */
  const GAP = 34;
  function stackAt(stacks, key) {
    return stacks[key] == null ? DOM_TOP : stacks[key] + GAP;
  }
  function placed(stacks, key, b) {
    stacks[key] = b.bottom;
  }

  /* ---------- 1. the template instantiation ---------- */
  function instantiationSegment(container, goalId) {
    const g = LINKS.goals[goalId];
    panel(container, 'Template instantiation', '', 'h3',
      svg => {
        const xs = drawBranch(svg, g.branch, {});
        rightLimit = xs[goalId] + COL / 2 + 24;
        const vars = Object.keys(g.binding).sort((a, b) => {
          const ia = g.branch.indexOf(g.binding[a].via), ib = g.branch.indexOf(g.binding[b].via);
          return (ia - ib) || ((g.binding[a].hidden ? 1 : 0) - (g.binding[b].hidden ? 1 : 0));
        });
        const stacks = {}, boxes = {};
        let maxBottom = DOM_TOP;
        vars.forEach(v => {
          const b = g.binding[v];
          const col = xs[b.via] != null ? b.via : goalId;
          const bx = box(svg, xs[col] - NODE_W / 2, stackAt(stacks, col), bindingSpec(v, b));
          placed(stacks, col, bx);
          boxes[v] = bx;
          acLink(svg, xs[col], AC_Y, bx, '<' + v + '>');
          maxBottom = Math.max(maxBottom, bx.bottom);
        });
        const hiddenVar = Object.keys(g.binding).find(v => g.binding[v].hidden);
        (g.owners || []).forEach((o, i) => {
          const col = hiddenVar ? g.binding[hiddenVar].via : goalId;
          const bx = box(svg, xs[col] - NODE_W / 2, stackAt(stacks, col), {
            kind: 'agent', badge: 'Agent', label: o.label, sub: short(o.iri), title: o.iri });
          placed(stacks, col, bx);
          boxes['owner:' + i] = bx;
          acLink(svg, xs[goalId], AC_Y, bx, 'ownedBy');
          maxBottom = Math.max(maxBottom, bx.bottom);
        });
        (LINKS.chain || []).forEach(l => {
          if (boxes[l.from] && boxes[l.to]) dEdge(svg, boxes[l.from], boxes[l.to], short(l.property || ''));
        });
        (LINKS.rule_links || []).forEach(l => {
          if (l.to === 'owner' && boxes[l.from]) {
            (g.owners || []).forEach((o, i) => dEdge(svg, boxes[l.from], boxes['owner:' + i], short(l.property || '')));
          }
        });
        return { w: rightLimit + 16, h: maxBottom + 24 };
      });
  }

  /* ---------- 2. the evidence ---------- */
  function siblingsOf(goalId) {
    const g = LINKS.goals[goalId];
    const out = [goalId];
    Object.keys(g.siblings || {}).forEach(v => {
      Object.keys(g.siblings[v]).forEach(k => { if (out.indexOf(g.siblings[v][k]) < 0) out.push(g.siblings[v][k]); });
    });
    return out;
  }

  function categoryOf(goalId) {
    const g = LINKS.goals[goalId];
    const v = Object.keys(g.siblings || {})[0];
    // With no sibling variable, a panel is named by the claim's words.
    return v ? g.binding[v].label : ((MODEL.nodes[goalId] || {}).statement || goalId);
  }

  function mechSpec(id, role) {
    const m = (LINKS.mechanisms || {})[id] || { label: id, kind: role };
    const facts = [];
    if (m.automated === true) facts.push('automated');
    if (m.path && !m.query) facts.push('script ' + m.path);
    if (m.query_file) facts.push(m.query_file.replace(/^connections\//, ''));
    if (typeof m.rows === 'number' && (m.ran || m.rows)) facts.push(m.rows + ' row(s)');
    if (typeof m.true === 'number') facts.push(m.true + ' true, ' + m.false + ' false');
    return { kind: 'mech', extra: 'lk-mech-' + (m.kind || role),
             badge: (m.kind || role) + ' mechanism', label: m.label || id,
             sub: facts.join(' · '), subLines: 3, title: id + (m.desc ? '\n' + m.desc : '') };
  }

  function evidenceSegment(container, goalId) {
    const goals = siblingsOf(goalId).sort((a, b) => categoryOf(a).localeCompare(categoryOf(b)));
    const card = document.createElement('div');
    card.className = 'card lk-segment';
    const h = document.createElement('h3');
    h.textContent = 'Evidence: design and implementation, test of effectiveness';
    card.appendChild(h);
    container.appendChild(card);
    goals.forEach(gid => {
      const g = LINKS.goals[gid];
      const sols = g.solutions || [];
      panel(card, categoryOf(gid) + ': ' + gid,
        sols.length ? '' : 'No solution under this claim yet: the procedure has no file and no evidence set reaches it.',
        'h4', svg => {
          const ids = g.branch.concat(sols);
          const xs = drawBranch(svg, ids, {});
          const lastX = MARGIN + (ids.length - 1) * COL;
          rightLimit = lastX + COL / 2 + 24;
          let maxBottom = DOM_TOP + 10;
          const maxRight = rightLimit + 16;
          sols.forEach(sid => {
            const sn = MODEL.nodes[sid];
            drawnArtefacts(sn).forEach(a => {
              const art = (LINKS.artefacts || {})[a.id] || a;
              // The artefact ends under its solution; the band grows to the
              // left, into the room under the trunk, which binds nothing here.
              const abox = box(svg, xs[sid] + 90, DOM_TOP, {
                kind: 'artefact', badge: 'Artefact', label: art.label || art.id,
                sub: (art.parts ? art.parts + ' item(s)' : '') + (art.desc ? (art.parts ? ' · ' : '') + art.desc : ''),
                subLines: 3, title: art.id, alignRight: true });
              acLink(svg, xs[sid], AC_Y, abox, 'refersTo');
              maxBottom = Math.max(maxBottom, abox.bottom);
              if (art.storage) {
                const sbox = box(svg, abox.left, abox.bottom + 30, { kind: 'store', badge: 'Storage system',
                  label: art.storage.label || 'store', sub: art.storage.url || '', title: art.storage.url || '' });
                dEdge(svg, abox, sbox, 'storedIn');
                maxBottom = Math.max(maxBottom, sbox.bottom);
              }
              const mRight = abox.left - 72;              // the mechanisms' right edge
              let my = DOM_TOP;
              const itemBoxes = {};
              const mechs = (art.mechanisms || []).slice().sort((p1, p2) =>
                ({ retrieval: 0, generation: 1, check: 2 }[p1.role] || 0) -
                ({ retrieval: 0, generation: 1, check: 2 }[p2.role] || 0));
              mechs.forEach(m => {
                const mb = box(svg, mRight, my, Object.assign(mechSpec(m.id, m.role), { alignRight: true }));
                dEdge(svg, abox, mb, { retrieval: 'retrievableWith', check: 'checkedWith',
                                       generation: 'generatedWith' }[m.role] || m.role);
                const md = (LINKS.mechanisms || {})[m.id] || {};
                if (m.role === 'retrieval' && md.query && art.items && art.items.length) {
                  const sample = art.items.slice(0, 3).map(it => it.label).join(' · ');
                  const ib = box(svg, mb.left - 72, my, { kind: 'item', badge: 'retrieved items',
                    label: art.items.length + ' item(s)', sub: sample, subLines: 3, alignRight: true,
                    title: art.items.map(it => it.label).join('\n') });
                  dEdge(svg, mb, ib, 'returned');
                  itemBoxes[m.id] = ib;
                }
                my = mb.bottom + GAP - 10;
                maxBottom = Math.max(maxBottom, mb.bottom);
              });
              (LINKS.evidence_links || []).forEach(l => {
                const from = Object.keys(itemBoxes).find(k => k.endsWith('-' + l.from));
                const to = Object.keys(itemBoxes).find(k => k.endsWith('-' + l.to));
                if (from && to && itemBoxes[from] !== itemBoxes[to]) {
                  dEdge(svg, itemBoxes[from], itemBoxes[to], short(l.property || ''));
                }
              });
            });
          });
          return { w: maxRight, h: maxBottom + 24 };
        });
    });
  }

  /* ---------- 3. the defeaters ---------- */
  function defeaterSegment(container, goalId) {
    const all = siblingsOf(goalId);
    const withIssues = all.filter(gid => (LINKS.goals[gid].issues || []).length);
    const goals = withIssues.length ? withIssues : [goalId];
    const card = document.createElement('div');
    card.className = 'card lk-segment';
    const h = document.createElement('h3');
    h.textContent = 'Defeaters';
    card.appendChild(h);
    container.appendChild(card);
    goals.forEach(gid => {
      const g = LINKS.goals[gid];
      const n = MODEL.nodes[gid];
      const issues = (g.issues || []).slice();
      panel(card, categoryOf(gid) + ': ' + gid, '', 'h4', svg => {
        const xs = drawBranch(svg, g.branch, {});
        const gx = xs[gid];
        const dx = gx + COL;
        let maxBottom = DOM_TOP, maxRight = dx + NODE_W + 40;
        const shown = issues.slice(0, 8);
        const pitch = DEF_PITCH + 4;
        shown.forEach((did, i) => {
          const dn = MODEL.nodes[did];
          const y = AC_Y + i * pitch;
          acEdge(svg, dx, y, gx + R + 2, AC_Y, 'lk-edge-challenge');
          const dot = drawDot(svg, dn, dx, y, { noLabels: true });
          const lines = V.wrapText(dn.statement || did, 52, 2);
          lines.forEach((words, li) => {
            svg.appendChild(el('text', { class: 'lk-stmt', x: dx + R + 8,
                                         y: y + 3.5 + li * 10.5 - (lines.length - 1) * 5 }, words));
            maxRight = Math.max(maxRight, dx + R + 8 + Math.max(V.textWidth(words, 9.5), words.length * 5.4) + 30);
          });
          maxBottom = Math.max(maxBottom, dot.bottom);
        });
        if (issues.length > shown.length) {
          svg.appendChild(el('text', { class: 'lk-stmt', x: dx - R, y: AC_Y + shown.length * pitch + 4 },
                             '… and ' + (issues.length - shown.length) + ' more issue(s), all shown in the map'));
        }
        const domTop = Math.max(DOM_TOP, AC_Y + shown.length * pitch + 40);
        rightLimit = Math.max(maxRight, dx + NODE_W / 2 + 24);
        const stacks = {};
        // Stacked boxes: under the previous one in the column, with a gap.
        const at = key => (stacks[key] == null ? domTop : stacks[key] + GAP);
        const put = (key, b) => { stacks[key] = b.bottom; return b; };
        if (issues.length) {
          const byMech = {};
          const linked = {};
          issues.forEach(did => {
            const iss = (MODEL.nodes[did] || {}).issue || {};
            const key = iss.raised_by_label || iss.raised_by || '?';
            byMech[key] = (byMech[key] || 0) + 1;
            (iss.links || []).forEach(l => { linked[l] = true; });
          });
          const col = dx;
          Object.keys(byMech).forEach(key => {
            const mid = Object.keys(LINKS.mechanisms || {}).find(k => (LINKS.mechanisms[k].label || k) === key);
            const spec = mid ? mechSpec(mid, 'check') : { kind: 'agent', badge: 'Agent', label: key, sub: '' };
            spec.sub = (spec.sub ? spec.sub + ' · ' : '') + byMech[key] + ' issue(s) raised';
            const b = put('m', box(svg, col - NODE_W / 2, at('m'), spec));
            acLink(svg, dx, AC_Y, b, 'raisedBy');
            maxBottom = Math.max(maxBottom, b.bottom);
          });
          const items = Object.keys(linked);
          if (items.length) {
            // The items the issues are about, under the mechanism that found them.
            const ib = put('m', box(svg, col - NODE_W / 2, at('m'), { kind: 'item', badge: 'linked items',
              label: items.length + ' item(s)', sub: items.slice(0, 3).map(short).join(' · '), subLines: 3,
              title: items.join('\n') }));
            svg.appendChild(el('text', { class: 'lk-linklabel', x: ib.left + 4, y: ib.top - 5 }, 'linksTo'));
            maxRight = Math.max(maxRight, ib.right + 20);
            maxBottom = Math.max(maxBottom, ib.bottom);
          }
        } else {
          // Where an objection would attach: the template's own placeholders.
          const tpl = MODEL.nodes[n.instantiates] || {};
          const placeholders = (tpl.defeaters || []).concat(tpl.challenged_by || [])
            .filter((d, i, arr) => arr.indexOf(d) === i && MODEL.nodes[d] && MODEL.nodes[d].uninstantiated);
          placeholders.slice(0, 3).forEach((did, i) => {
            const dn = MODEL.nodes[did];
            const y = AC_Y + i * DEF_PITCH;
            acEdge(svg, dx, y, gx + R + 2, AC_Y, 'lk-edge-challenge');
            drawDot(svg, dn, dx, y, { noLabels: true });
            const lines = V.wrapText('template: ' + (dn.statement || did), 44, 2);
            lines.forEach((words, li) => {
              svg.appendChild(el('text', { class: 'lk-stmt', x: dx + R + 8, y: y + 3.5 + li * 10.5 - (lines.length - 1) * 5 }, words));
              maxRight = Math.max(maxRight, dx + R + 8 + Math.max(V.textWidth(words, 9.5), words.length * 5.4) + 30);
            });
          });
          // The check mechanisms behind the claim's solutions, with their answers.
          const seen = {};
          (g.solutions || []).forEach(sid => {
            drawnArtefacts(MODEL.nodes[sid] || {}).forEach(a => {
              (a.mechanisms || []).forEach(m => {
                if (m.role !== 'check' || seen[m.id]) return;
                seen[m.id] = true;
                const spec = mechSpec(m.id, m.role);
                const md = (LINKS.mechanisms || {})[m.id] || {};
                // The newest unstruck report the mechanism left over the
                // artefact, or over each part, is what rule group truth_from_report reads for the
                // solution's truth value.
                const seenT = {};
                const now = (m.reports || []).filter(r => {
                  if (r.struck || seenT[r.target || '']) return false;
                  return (seenT[r.target || ''] = true);
                });
                const bad = now.filter(r => !r.conforms).length;
                const rep = now[0];
                spec.sub = (spec.sub ? spec.sub + ' · ' : '') +
                  (now.length > 1 ? now.length + ' reports, ' + (bad ? bad + ' fail' : 'all conform') + ' · '
                   : rep ? 'report ' + (rep.conforms ? 'conforms' : 'fails') +
                         (rep.n_findings ? ', ' + rep.n_findings + ' finding(s)' : '') + ' · ' : '') +
                  (typeof md.false === 'number' && md.false ? md.false + ' issue(s)' : 'no issue raised');
                const b = put('m', box(svg, dx - NODE_W / 2, at('m'), spec));
                maxBottom = Math.max(maxBottom, b.bottom);
              });
            });
          });
        }
        // The GRC statements about the procedure, whatever their status.
        const hiddenVar = Object.keys(g.binding).find(v => g.binding[v].hidden);
        if (hiddenVar && (g.statements || []).length) {
          const pb = put('p', box(svg, xs[g.binding[hiddenVar].via] - NODE_W / 2, at('p'),
                                  bindingSpec(hiddenVar, g.binding[hiddenVar])));
          acLink(svg, xs[g.binding[hiddenVar].via], AC_Y, pb, '<' + hiddenVar + '>');
          maxBottom = Math.max(maxBottom, pb.bottom);
          g.statements.slice(0, 4).forEach(st => {
            const pr = st.props || {};
            const status = pr.ValidationStatusGRC || pr.validationGRC || '';
            const words = pr.CommentGRC || pr.commentGRC || '';
            const sb = put('p', box(svg, pb.left, at('p'), { kind: 'statement', badge: 'rdf:Statement',
              label: (status ? 'GRC: ' + status : 'no GRC validation') +
                     (pr.hasYear ? ' · ' + pr.hasYear : ''),
              sub: (st.object ? 'groundedBy ' + st.object.label + (words ? ' · ' : '') : '') +
                   (words.trim() ? words.trim() : (st.object ? '' : 'no comment')),
              subLines: 3, title: st.iri }));
            dEdge(svg, sb, pb, 'rdf:subject');
            maxBottom = Math.max(maxBottom, sb.bottom);
          });
        }
        return { w: Math.max(maxRight, rightLimit) + 16, h: maxBottom + 24 };
      });
    });
  }

  /* ---------- the page ---------- */
  function intro(goalId) {
    const g = LINKS.goals[goalId];
    const n = MODEL.nodes[goalId] || {};
    const b = g.binding;
    const bits = [];
    const ctrl = b.control || b.ctrl_id;
    const cycle = b.cycle || b.year;
    if (ctrl) bits.push('control ' + ctrl.label + (ctrl.name ? ' (' + ctrl.name + ')' : ''));
    if (b.software) bits.push('on ' + b.software.label);
    if (cycle) bits.push('in the ' + cycle.label + (b.audit ? ' ' + b.audit.label : '') + ' audit');
    if (b.area) bits.push(b.area.label);
    if (b.category) bits.push(b.category.label.toLowerCase());
    return (bits.length ? bits.join(', ') + '. ' : '') + '"' + (n.statement || '') + '": ' +
      Object.keys(b).length + ' data reference(s), ' + (g.owners || []).length + ' owner(s), ' +
      (g.solutions || []).length + ' solution(s), ' + (g.issues || []).length + ' issue(s).';
  }

  function render() {
    const seg = $('lk-segments');
    seg.innerHTML = '';
    if (!current || !LINKS.goals[current]) {
      seg.innerHTML = '<p class="lk-note">No control claim to draw. Instantiate the template and rebuild.</p>';
      return;
    }
    $('lk-intro').textContent = intro(current);
    instantiationSegment(seg, current);
    evidenceSegment(seg, current);
    defeaterSegment(seg, current);
    if (selected) paintSelection();
  }

  function paintSelection() {
    document.querySelectorAll('.lk-svg .ac-node').forEach(g => {
      g.classList.toggle('ac-sel', g.getAttribute('data-id') === selected);
    });
  }

  function select(id) {
    selected = id;
    paintSelection();
    const d = $('lk-detail');
    if (!MODEL.nodes[id]) { d.hidden = true; return; }
    d.hidden = false;
    d.innerHTML = V.detailHtml(MODEL, id);
    d.querySelectorAll('.ac-eact, .ac-notefold, .ac-valbox, .ac-eform, .ac-cardfold')
      .forEach(e => e.remove());
    d.scrollIntoView({ block: 'nearest' });
  }

  function setGoal(id, push) {
    current = id;
    const sel = $('lk-goal');
    if (sel.value !== id) sel.value = id;
    if (push && window.history && window.history.replaceState) {
      const u = new URL(window.location.href);
      u.searchParams.set('goal', id);
      window.history.replaceState(null, '', u.toString());
    }
    selected = null;
    $('lk-detail').hidden = true;
    render();
  }

  function fill() {
    const ids = Object.keys(LINKS.goals).sort((a, b) =>
      a.localeCompare(b, undefined, { numeric: true, sensitivity: 'base' }));
    const sel = $('lk-goal');
    sel.innerHTML = ids.map(id => '<option value="' + esc(id) + '">' + esc(id) + '</option>').join('');
    $('lk-count').textContent = ids.length + ' control claim(s)';
    sel.addEventListener('change', () => setGoal(sel.value, true));
    const want = new URL(window.location.href).searchParams.get('goal');
    setGoal(want && LINKS.goals[want] ? want : (LINKS.default || ids[0]), false);
  }

  $('lk-detail').addEventListener('click', e => {
    const b = e.target.closest('[data-goto]');
    if (b) { select(b.dataset.goto); }
  });

  HubAPI.get('/links.json').then(data => {
    LINKS = data || { goals: {} };
    fill();
  }).catch(err => {
    $('lk-segments').innerHTML = '<p class="lk-note">Could not load /links.json: ' + esc(err) +
      '. Rebuild the case (python tools/ac_build.py).</p>';
  });
})();
