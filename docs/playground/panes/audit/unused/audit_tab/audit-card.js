/* =========================================================================
   audit-card.js: the "Audit" card: run the automated mechanisms, review
   the manual ones.

   Run audit (POST /api/audit) runs every automated mechanism against the
   knowledge graph and rebuilds the case. The card draws the automated
   mechanisms as a block chart (ACView.blockChartHtml), one block per
   mechanism, told on hover by the sidebar's tooltip, and lists the manual
   mechanisms with the tester's OK / Not OK (POST /api/audit/review). The
   card folds on its chevron and the subsection on its heading; both are
   remembered in this browser.
   ========================================================================= */
(function () {
  'use strict';
  if (typeof document === 'undefined') return;
  const MODEL = window.AC_CASE;
  if (!MODEL || !MODEL.nodes) return;
  const side = document.querySelector('#tab-assurance .ac-side');
  if (!side) return;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  const CSS = `
.ac-audit-card { padding: 12px 16px 10px; font-size: 13px; }
.ac-audit-card h3 { margin: 0 0 6px; font-size: 15px; color: var(--deep-blue); }
.ac-audit-card .ci-row { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; margin: 6px 0; }
.ac-audit-card h4 { margin: 12px 0 4px; font-size: 11px; text-transform: uppercase; letter-spacing: .07em; color: var(--muted); }
.ac-audit-card ul { list-style: none; margin: 0; padding: 0; }
.ac-audit-card li { padding: 3px 0; border-top: 1px solid var(--line); font-size: 12px; line-height: 1.35; }
.ac-audit-card li button.ci-goto { font: inherit; font-size: 11.5px; color: var(--deep-blue); background: none; border: 0;
  padding: 0 4px 0 0; cursor: pointer; font-family: ui-monospace, Consolas, monospace; }
.ac-audit-card .ci-s { font-size: 10px; padding: 0 5px; border-radius: 8px; margin-right: 4px; color: #fff; background: var(--ac-na); }
.ac-audit-card .ci-s.sat { background: var(--ac-sat); } .ac-audit-card .ci-s.doubt { background: var(--ac-doubt); }
.ac-audit-card .ci-s.notsat { background: var(--ac-notsat); } .ac-audit-card .ci-s.role { background: var(--light-blue); }
.ac-audit-card .ci-sum { font-size: 12.5px; margin: 8px 0 0; }
.ac-audit-card .ci-sum b { color: var(--deep-blue); }
.ac-audit-card .ci-err { color: var(--ac-notsat); font-size: 12px; }
`;
  const style = document.createElement('style');
  style.textContent = CSS;
  document.head.appendChild(style);

  const card = document.createElement('div');
  card.className = 'card ac-audit-card';
  card.innerHTML =
    '<div class="ac-cardhead"><h3>Audit</h3>' +
    '<button type="button" class="ac-cardfold" data-card="audit" aria-expanded="true" ' +
    'aria-label="Fold or open this card" title="Fold this card to its title, or open it again"></button></div>' +
    '<div class="ac-cardbody">' +
    '<div class="ci-row"><button type="button" class="btn btn-ghost btn-sm" id="au-run" ' +
    'title="Runs every automated mechanism (the SPARQL queries and SHACL shapes of the evidence sets) against the knowledge graph, ' +
    'rebuilds the case, and opens a review of the manual mechanisms for the tester.">Run audit</button>' +
    '<input type="text" id="au-by" placeholder="tester" title="Who reviews the manual mechanisms" ' +
    'style="flex:1 1 90px;min-width:0;font:inherit;font-size:12px;padding:3px 6px;border:1px solid var(--line-blue);border-radius:3px">' +
    '<span class="ac-note-status" id="au-status"></span></div>' +
    '<div id="au-out"></div>' +
    '</div>';
  side.insertBefore(card, side.firstChild);
  const $ = id => document.getElementById(id);
  // The card reads the case alone: in the Example view (assurance.js sets
  // the body class) it stands aside.
  const exampleShown = () => document.body.classList.contains('ac-example-mode');
  card.hidden = exampleShown();
  new MutationObserver(() => { card.hidden = exampleShown(); })
    .observe(document.body, { attributes: true, attributeFilter: ['class'] });

  /* ---------- the folds: the card's chevron and each subsection's summary.
     Remembered in this browser, apart from the map's own view state. ---------- */
  const FOLD_LOCAL = 'hub.audit.folds';
  let folds = {};
  try { folds = JSON.parse(localStorage.getItem(FOLD_LOCAL) || '{}') || {}; } catch (err) { folds = {}; }
  function saveFolds() {
    try { localStorage.setItem(FOLD_LOCAL, JSON.stringify(folds)); } catch (err) { /* private mode */ }
  }
  function applyCardFold() {
    const open = folds.card !== false;
    card.classList.toggle('ac-folded', !open);
    card.querySelector('.ac-cardfold').setAttribute('aria-expanded', open ? 'true' : 'false');
  }
  applyCardFold();
  card.addEventListener('click', e => {
    if (e.target.closest('.ac-cardfold')) {
      folds.card = folds.card === false;
      saveFolds();
      applyCardFold();
      return;
    }
    const sum = e.target.closest('.ac-fold > summary');
    const d = sum && sum.parentNode;
    if (!d || !d.dataset.fold) return;
    setTimeout(() => { folds[d.dataset.fold] = d.open; saveFolds(); }, 0);
  });
  /** A subsection drawn as a <details>: its heading is the summary. */
  function fold(key, heading, body, extra) {
    const open = folds[key] !== false;
    return '<details class="ac-fold' + (extra ? ' ' + extra : '') + '" data-fold="' + esc(key) + '"' + (open ? ' open' : '') +
      '><summary>' + heading + '</summary>' + body + '</details>';
  }

  card.addEventListener('click', e => {
    const b = e.target.closest('[data-goto]');
    if (b) window.location.hash = 'ac=' + encodeURIComponent(b.dataset.goto);
  });

  /* ---------- the audit: the automated mechanisms run, the manual ones
     go to the tester ---------- */
  function tester() {
    const v = ($('au-by').value || '').trim();
    try { if (v) localStorage.setItem('hub.audit.tester', v); } catch (err) { /* private mode */ }
    return v || 'the tester';
  }
  try { $('au-by').value = localStorage.getItem('hub.audit.tester') || ''; } catch (err) { /* ignore */ }

  function refreshCase() {
    const b = $('ac-refresh');
    if (b) b.click();
  }

  /* The automated mechanisms as a block chart (ACView.blockChartHtml): one
     block per mechanism, one row per kind. Green with a tick: it ran and
     what it checked held. Amber with a mark: it ran and answered FALSE.
     Red with a cross: the run itself failed. Grey: not run. Hovering a
     block tells what it is and what it answered; a click opens the
     element. */
  const KIND_ORDER = ['generation', 'retrieval', 'check'];
  function blockState(m) {
    if (m.error) return { cls: 'error', word: 'failed: ' + m.error };
    if (m.false) return { cls: 'false', word: m.true + ' true, ' + m.false + ' false' };
    if (typeof m.true === 'number') return { cls: 'ok', word: m.true + ' true, ' + m.false + ' false' };
    if (m.rows != null) return { cls: 'ok', word: m.rows + ' row(s)' };
    if (m.ran) return { cls: 'ok', word: 'ran' };
    return { cls: 'none', word: 'not run' };
  }
  function autoChart(auto) {
    const byKind = {};
    auto.forEach(m => { const k = m.kind || 'mechanism'; (byKind[k] = byKind[k] || []).push(m); });
    const kinds = KIND_ORDER.filter(k => byKind[k]).concat(Object.keys(byKind).filter(k => KIND_ORDER.indexOf(k) < 0).sort());
    const rows = kinds.map(k => ({
      label: k,
      blocks: byKind[k].map(m => {
        const st = blockState(m);
        return { cls: st.cls, goto: m.id,
                 tip: st.word + ' · ' + m.id + ' · ' + (m.label || '') + (m.issues ? ' · ' + m.issues + ' issue(s) raised' : '') };
      }),
    }));
    return window.ACView.blockChartHtml(rows, [
      { cls: 'ok', text: 'ran, true' }, { cls: 'false', text: 'ran, FALSE' },
      { cls: 'error', text: 'failed' }, { cls: 'none', text: 'not run' },
    ], false);
  }

  function showAudit(rep) {
    const host = $('au-out');
    if (!rep || rep.error) { host.innerHTML = '<p class="ci-err">' + esc(rep ? rep.error : 'the hub did not answer') + '</p>'; return; }
    const run = rep.run;
    const auto = rep.automated || [];
    const manual = rep.manual || [];
    const falses = auto.reduce((n, m) => n + (m.false || 0), 0);
    const notOk = manual.filter(m => m.review && m.review.verdict === 'not-ok').length;
    // When the mechanisms last ran: the audit's run when there is one, else
    // the newest run an evidence set's fetch left. Nothing runs when the
    // page opens; the Run audit button is what runs them again.
    const when = ts => esc(String(ts || '').replace('T', ' ').slice(0, 16));
    const lastRan = auto.map(m => m.ran || '').sort().pop() || '';
    const head = '<p class="ci-sum">Last run: <b>' +
      (run ? when(run.ts) + '</b> by ' + esc(run.by || '') : lastRan ? when(lastRan) + '</b>' : 'never</b>') +
      (run && (falses || notOk)
        ? ' · <b>' + falses + '</b> FALSE answer(s)' + (notOk ? ', <b>' + notOk + '</b> not OK' : '') : '') +
      '</p>';
    const autoList = auto.length ? fold('auto', 'Automation', autoChart(auto)) : '';
    const manList = manual.length ? '<h4>Manual: for the tester to review</h4><ul>' + manual.map(m => {
      const r = m.review;
      const st = r ? (r.verdict === 'ok' ? '<span class="ci-s sat">OK</span>' : '<span class="ci-s notsat">not OK</span>')
                   : '<span class="ci-s">to review</span>';
      return '<li>' + st + '<button type="button" class="ci-goto" data-goto="' + esc(m.id) + '">' + esc(m.id) + '</button>' +
        '<span class="ac-muted">' + esc(m.label) + '</span><br><span class="ac-muted">checks ' +
        m.artefacts.map(a => '<button type="button" class="ci-goto" data-goto="' + esc(a) + '">' + esc(a) + '</button>').join(' ') +
        (m.claims.length ? ' · behind ' + m.claims.slice(0, 4).map(g => '<button type="button" class="ci-goto" data-goto="' + esc(g) + '">' + esc(g) + '</button>').join(' ') +
          (m.claims.length > 4 ? ' and ' + (m.claims.length - 4) + ' more' : '') : '') + '</span>' +
        (r ? '<br><span class="ac-muted">' + esc(r.by || '') + ' on ' + esc(String(r.ts || '').replace('T', ' ').slice(0, 16)) +
             (r.note ? ': ' + esc(r.note) : '') + '</span>' : '') +
        (run ? '<br><button type="button" class="btn btn-ghost btn-sm" data-review="ok" data-mech="' + esc(m.id) + '">OK</button> ' +
               '<button type="button" class="btn btn-ghost btn-sm" data-review="not-ok" data-mech="' + esc(m.id) + '">Not OK…</button>' : '') +
        '</li>';
    }).join('') + '</ul>' : '';
    host.innerHTML = head + autoList + manList;
  }

  $('au-run').addEventListener('click', () => {
    const btn = $('au-run');
    btn.disabled = true;
    $('au-status').textContent = 'running the mechanisms and rebuilding…';
    HubAPI.send('POST', '/api/audit', { by: tester() }).then(res => {
      btn.disabled = false;
      if (!res.ok) { $('au-status').textContent = ''; showAudit({ error: (res.data && res.data.error) || ('HTTP ' + res.status) }); return; }
      $('au-status').textContent = 'done';
      showAudit(res.data);
      refreshCase();
    }).catch(() => { btn.disabled = false; $('au-status').textContent = 'could not reach the hub'; });
  });
  card.addEventListener('click', e => {
    const b = e.target.closest('[data-review]');
    if (!b) return;
    let note = '';
    if (b.dataset.review === 'not-ok') {
      note = window.prompt('What is not in order with ' + b.dataset.mech + '? The note becomes the issue the audit raises.');
      if (!note) return;
    }
    $('au-status').textContent = 'recording the review…';
    HubAPI.send('POST', '/api/audit/review', { mechanism: b.dataset.mech, verdict: b.dataset.review, note: note, by: tester() })
      .then(res => {
        if (!res.ok) { $('au-status').textContent = ''; window.alert('The hub refused it: ' + ((res.data && res.data.error) || res.status)); return; }
        $('au-status').textContent = 'recorded; the case was rebuilt';
        showAudit(res.data);
        refreshCase();
      }).catch(() => { $('au-status').textContent = 'could not reach the hub'; });
  });
  HubAPI.get('/api/audit').then(showAudit);
})();
