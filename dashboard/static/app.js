/* FARS 2024 dashboard front end.
   Every chart fetches /api/chart/<id>?<filters>; the server runs that chart's
   SQL against MySQL and returns rows + the exact SQL + timing. No chart data is
   hard-coded here: this file only draws what the database returns. */
'use strict';

// ------------------------------------------------------------------ helpers
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = (n) => Number(n || 0).toLocaleString('en-US');
const pct = (a, b) => (b ? (100 * a) / b : 0);
const p1 = (x) => (Math.round(x * 10) / 10).toFixed(1);
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const MON = MONTHS.map((m) => m.slice(0, 3));
const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

// ------------------------------------------------------------------ state
const state = { state: '', area: '', m1: 1, m2: 12, page: 'overview', highlight: 'all' };
let META = { states: [] };
let generation = 0;
const stateName = (code) => (META.states.find((s) => String(s.code) === String(code)) || {}).name || '';

function qs() {
  const p = new URLSearchParams();
  if (state.state) p.set('state', state.state);
  if (state.area) p.set('area', state.area);
  p.set('m1', state.m1);
  p.set('m2', state.m2);
  return p.toString();
}

async function getJSON(url) {
  const r = await fetch(url);
  let d;
  try { d = await r.json(); } catch { throw new Error(`${r.status} ${r.statusText}`); }
  if (!r.ok || d.error) { const e = new Error(d.error || r.statusText); e.data = d; throw e; }
  return d;
}

// ------------------------------------------------------------------ SQL highlighting
const KW = new Set('SELECT FROM WHERE JOIN LEFT ON AND OR NOT IN AS GROUP BY ORDER LIMIT WITH CASE WHEN THEN ELSE END SUM COUNT AVG MAX MIN ROUND EXISTS DISTINCT UNION ALL INTERSECT EXCEPT OVER PARTITION ROW_NUMBER RANK DENSE_RANK LAG ROLLUP GROUPING BETWEEN IS NULL DESC ASC HAVING CAST SIGNED CHAR IF COALESCE FLOOR CEIL SUBSTRING EXPLAIN ANALYZE IGNORE INDEX USE CREATE VIEW REPLACE TABLE ELT MAKEDATE INTERVAL MONTH DAY DATE_FORMAT'.split(' '));
function highlightSQL(sql) {
  return String(sql).replace(/(--[^\n]*|#[^\n]*|'(?:[^']|'')*'|`[^`]*`|\b\d+(?:\.\d+)?\b|\b[A-Za-z_][A-Za-z_0-9]*\b|[\s\S])/g, (t) => {
    if (t.startsWith('--') || (t.startsWith('#') && t.length > 1)) return `<span class="c">${esc(t)}</span>`;
    if (t.startsWith("'")) return `<span class="s">${esc(t)}</span>`;
    if (/^\d/.test(t)) return `<span class="n">${t}</span>`;
    if (KW.has(t.toUpperCase()) && t === t.toUpperCase()) return `<span class="k">${t}</span>`;
    return esc(t);
  });
}

// ------------------------------------------------------------------ Plotly
// Every chart is a Plotly figure built in Python (dashboard/figures.py) from that
// chart's SQL rows. The browser only hands the figure to Plotly.react().
const PLOTLY_CONFIG = {
  responsive: false,
  displaylogo: false,
  displayModeBar: 'hover',
  modeBarButtonsToRemove: ['zoom2d', 'pan2d', 'select2d', 'lasso2d', 'zoomIn2d', 'zoomOut2d', 'autoScale2d', 'resetScale2d', 'toggleSpikelines', 'hoverClosestCartesian', 'hoverCompareCartesian'],
  toImageButtonOptions: { format: 'png', scale: 2 },
};
const MAP_LAYERS = {
  // colors match LAYER_COLORS in figures.py; 'all' is no highlight (every crash in amber)
  all: { idx: null, label: 'All crashes', color: '#e9a23b', colorName: 'amber' },
  drinking: { idx: 2, label: 'Drinking driver', phrase: 'involved a drinking driver', color: '#5aa2ff', colorName: 'blue' },
  dark: { idx: 3, label: 'After dark', phrase: 'happened after dark', color: '#2dd4bf', colorName: 'teal' },
  nonmotorist: { idx: 4, label: 'Pedestrian or cyclist killed', phrase: 'killed a pedestrian or cyclist', color: '#e879b9', colorName: 'pink' },
};
const hourName = (h) => (h % 12 || 12) + (h < 12 ? ' am' : ' pm');

// The live EXPLAIN ANALYZE comparison under the index chart: the same query with the
// index hidden (IGNORE INDEX) and with it, timed by MySQL itself.
function indexRace(b) {
  if (!b) return '';
  if (b.error) return `<p class="note">Index timing failed: ${esc(b.error)}</p>`;
  const [off, on] = b.runs, max = Math.max(off.ms, on.ms) || 1;
  const drives = on.step.includes(b.index);
  const head = drives && on.ms < off.ms * 0.8
    ? `<b>${(off.ms / on.ms).toFixed(1)}× faster</b> with <code>${esc(b.index)}</code>`
    : `With these filters both plans start with <i>${esc(on.step)}</i>, so the ${esc(b.table)} index changes little. Reset the filters to see it work.`;
  const row = (r, cls) => `<div class="race-row ${cls}"><span class="race-label">${esc(r.label)}</span>
      <span class="race-track"><i style="width:${Math.max(1.5, (100 * r.ms) / max).toFixed(1)}%"></i></span><span class="race-ms">${r.ms} ms</span>
      <span class="race-step">First step: ${esc(r.step)}${r.rows != null ? ` · ${fmt(r.rows)} rows` : ''}</span></div>`;
  return `<div class="race" role="group" aria-label="Query time with and without the index">
    <div class="race-head"><span class="eyebrow">EXPLAIN ANALYZE · run live on this query</span><span>${head}</span></div>
    ${row(off, 'off')}${row(on, 'on')}</div>`;
}
// Column positions by name, for queries with many columns: col(d).crash_type -> index.
const col = (d) => Object.fromEntries(d.columns.map((name, i) => [name, i]));

// Each chart: id (matches /api/chart/<id> and figures.py), title, grid span, and an
// insight sentence computed from the same rows the figure was built from.
const CHARTS = {
  overview: [
    { id: 'map', title: 'A dot for every crash', span: '', size: (w) => Math.round(w * 0.6) + 40,
      controls: () => `<div class="seg" role="group" aria-label="Highlight on map">${Object.entries(MAP_LAYERS).map(([k, v]) =>
        `<button type="button" data-layer="${k}" aria-pressed="${state.highlight === k}" style="--layer:${v.color}"><span class="swatch" aria-hidden="true"></span>${esc(v.label)}</button>`).join('')}</div>`,
      insight(d) {
        const L = MAP_LAYERS[state.highlight], n = d.rows.length;
        if (L.idx == null) return `Each dot is one of these <b>${fmt(n)}</b> crashes; together they trace the cities and interstates. Pick a layer to see where each kind of crash happens.`;
        const k = d.rows.filter((r) => r[L.idx]).length;
        return `<b>${p1(pct(k, n))}%</b> of these ${fmt(n)} crashes ${L.phrase} (<span style="color:${L.color};font-weight:600">${L.colorName} dots</span>); the other ${fmt(n - k)} are dimmed to gray.`;
      } },
    { id: 'pedindex', title: 'When are pedestrians killed?', span: 'span-6', size: (w) => Math.round(w * 0.2) + 80,
      insight(d) {
        const total = d.rows.reduce((a, r) => a + r[2], 0);
        const night = d.rows.filter((r) => r[1] >= 18 || r[1] < 6).reduce((a, r) => a + r[2], 0);
        const pk = d.rows.reduce((b, r) => (!b || r[2] > b[2] ? r : b), null);
        return `<b>${p1(pct(night, total))}%</b> of these ${fmt(total)} pedestrian deaths happened between 6 pm and 6 am. ` +
          `Worst hour of the week: <b>${DAYS[pk[0] - 1]} ${hourName(pk[1])}</b> (${fmt(pk[2])}).`;
      },
      extra: (d) => indexRace(d.bench) },
    { id: 'monthly', title: 'Deaths by month', span: 'span-4',
      insight(d) {
        const vals = d.rows.map((r) => r[2]);
        const mx = d.rows.find((r) => r[2] === Math.max(...vals)), mn = d.rows.find((r) => r[2] === Math.min(...vals));
        return `Deaths peak in <b>${MONTHS[mx[0] - 1]}</b> (${fmt(mx[2])}) and are lowest in ${MONTHS[mn[0] - 1]} (${fmt(mn[2])}).`;
      } },
    { id: 'vehstates', title: 'Most vehicles in fatal crashes', span: 'span-2', clickState: true,
      insight(d) {
        const [a, b, c] = d.rows;
        return `<b>${esc(a[1])}</b> leads with ${fmt(a[2])} vehicles${b ? ', then ' + esc(b[1]) : ''}${c ? ' and ' + esc(c[1]) : ''}.`;
      },
      extra: () => '<p class="note">Raw counts follow population and miles driven, not road danger. Click a bar to filter by that state.</p>' },
  ],
};
const ALL_CHARTS = Object.values(CHARTS).flat();

const PAGES = {
  overview: { eyebrow: 'NHTSA FARS · 2024', title: 'Every fatal crash in America, 2024', lede: 'FARS records every crash on a U.S. public road where someone died within 30 days. Each chart below runs a live query against our 53-table MySQL database. Change a filter and every chart re-queries.' },
};

// ------------------------------------------------------------------ cards
const typeLabel = (k) => (META.query_types && META.query_types[k] ? META.query_types[k].label : k);
const typeTag = (cid) => (META.chart_types && META.chart_types[cid] ? `<span class="qtype">${esc(typeLabel(META.chart_types[cid]))}</span>` : '');
const CODE_ICON = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M5.5 4 2 8l3.5 4M10.5 4 14 8l-3.5 4"/></svg>';
function cardShell(def) {
  return `<article class="card ${def.span}" id="card-${def.id}" aria-busy="true">
    <header class="card-head">
      <div><div class="qtype-row">${typeTag(def.id)}<span class="qtech" id="tech-${def.id}"></span></div>
        <h3>${esc(def.title)}</h3><p class="insight" id="ins-${def.id}">&nbsp;</p></div>
      <div class="chips">${def.controls ? def.controls() : ''}
        <button type="button" class="sql-btn" data-sql="${def.id}" aria-haspopup="dialog" aria-label="Show the SQL behind “${esc(def.title)}”, who wrote it, and our notes">
          ${CODE_ICON}<span>SQL</span><span class="who" id="who-${def.id}"></span></button>
      </div>
    </header>
    <div class="card-body" id="body-${def.id}"><div class="spinner"></div></div>
    <footer class="card-foot"><span class="meta" id="meta-${def.id}">Running query…</span></footer>
  </article>`;
}

async function loadChart(def, gen) {
  const card = $('#card-' + def.id);
  if (!card) return;
  const body = $('#body-' + def.id);
  card.classList.add('loading');
  card.setAttribute('aria-busy', 'true');
  if (!$('.spinner', body)) body.insertAdjacentHTML('beforeend', '<div class="spinner"></div>');
  try {
    const d = await getJSON(`/api/chart/${def.id}?${qs()}`);
    if (gen !== generation) return;
    def.data = d;
    let insight = '';
    const old = $('.plot', body);
    if (old) Plotly.purge(old);
    if (!d.rows.length || !d.figure) {
      body.innerHTML = `<div class="empty">${esc(def.empty || 'No crashes match these filters.')}</div>`;
    } else {
      body.innerHTML = `<div class="plot" role="img" aria-label="${esc(def.title)}"></div>${def.extra ? def.extra(d) : ''}`;
      const plot = $('.plot', body);
      if (def.id === 'map') setMapLayer(d.figure.data);
      const fixedH = d.figure.layout.height || 300;
      const heightFor = (w) => (def.size ? Math.max(220, def.size(w)) : fixedH);
      plot.style.height = heightFor(plot.clientWidth) + 'px';
      delete d.figure.layout.height;
      d.figure.layout.autosize = true;
      await Plotly.react(plot, d.figure.data, d.figure.layout, PLOTLY_CONFIG);
      if (def._ro) def._ro.disconnect();
      let lastW = plot.clientWidth;
      def._ro = new ResizeObserver(() => {
        const w = plot.clientWidth;
        if (!w || Math.abs(w - lastW) < 2) return;
        lastW = w;
        plot.style.height = heightFor(w) + 'px';
        Plotly.Plots.resize(plot);
      });
      def._ro.observe(plot);
      if (def.clickState) {
        plot.on('plotly_click', (ev) => {
          const pt = ev.points && ev.points[0];
          const code = pt && (pt.customdata ?? (pt.data && pt.data.meta));
          if (code) { setFilter({ state: String(code) === String(state.state) ? '' : String(code) }); window.scrollTo({ top: 0, behavior: 'smooth' }); }
        });
      }
      insight = def.insight(d) || '';
    }
    $('#ins-' + def.id).innerHTML = insight || '&nbsp;';
    $('#who-' + def.id).textContent = '· ' + d.member;
    $('#tech-' + def.id).textContent = d.techniques || '';
    $('#meta-' + def.id).innerHTML = `Live query · <code>${esc(d.sources.map((s) => s.name).join(' + '))}</code> · ${fmt(d.rows.length)} row${d.rows.length === 1 ? '' : 's'} · ${d.ms} ms`;
  } catch (e) {
    if (gen !== generation) return;
    body.innerHTML = `<div class="err">Query failed: ${esc(e.message)}</div>`;
    def.data = Object.assign({ rows: [], columns: [], sources: [], note: '' }, e.data || {}, { error: e.message });
    $('#meta-' + def.id).textContent = 'Error';
  } finally {
    if (gen === generation) { card.classList.remove('loading'); card.setAttribute('aria-busy', 'false'); $('.spinner', body)?.remove(); }
    if (scrollTarget) $('#card-' + scrollTarget)?.scrollIntoView({ behavior: 'instant', block: 'center' });
  }
}

function renderChartPage(page) {
  const meta = PAGES[page];
  const defs = CHARTS[page];
  let html = `<div class="page-head"><div><div class="eyebrow">${esc(meta.eyebrow)}</div><h1>${esc(meta.title)}</h1><p>${esc(meta.lede)}</p></div></div>` + coverageStrip();
  if (page === 'overview') {
    const [mapDef, ...rest] = defs;
    html += `<div class="hero">${cardShell(mapDef)}<div class="kpis" id="kpis" aria-live="polite">${'<div class="kpi"><div class="label">&nbsp;</div><div class="value">–</div></div>'.repeat(4)}</div></div>`;
    html += `<div class="section-title"><span>01</span><h2>When crashes happen</h2></div><div class="grid">${rest.map(cardShell).join('')}</div>`;
  } else {
    html += `<div class="grid">${defs.map(cardShell).join('')}</div>`;
  }
  $('#main').innerHTML = html;
  refreshCharts();
}

// Where each required query type is shown (the rubric grades the variety of the
// queries we present): Overview charts by their tag, query tabs by their coverage.
const REQUIRED_TYPES = ['basic', 'subquery', 'cte', 'window', 'view', 'index'];
const pageOf = (cid) => Object.keys(CHARTS).find((p) => CHARTS[p].some((c) => c.id === cid));
const QPAGES = () => META.pages || [];
function coverageStrip() {
  if (!META.chart_types) return '';
  const items = REQUIRED_TYPES.map((k) => {
    const tabs = QPAGES().filter((p) => p.coverage.includes(k))
      .map((p) => `<a href="#${p.id}">${esc(p.code)} · ${esc(p.tab)} tab</a>`);
    const charts = ALL_CHARTS.filter((c) => META.chart_types[c.id] === k)
      .map((c) => `<a href="#${pageOf(c.id)}/${c.id}" data-goto="${c.id}">${esc(c.title)}</a>`);
    const links = tabs.concat(charts);
    return `<div class="cov-item"><span class="qtype ${links.length ? '' : 'missing'}">${esc(typeLabel(k))}</span>
      ${links.join('') || '<span class="cov-none">not shown yet</span>'}</div>`;
  }).join('');
  return `<nav class="coverage" aria-label="Query types shown on the dashboard"><div class="cov-title">SQL coverage · every query type, at least once</div><div class="cov-items">${items}</div></nav>`;
}

const KPI_DEF = { id: 'kpis', title: 'Headline numbers' };
async function loadKpis(gen) {
  const el = $('#kpis');
  if (!el) return;
  try {
    const d = await getJSON(`/api/chart/kpis?${qs()}`);
    if (gen !== generation) return;
    KPI_DEF.data = d;
    const [crashes, deaths, people, drink, nonmotor] = d.rows[0];
    const k = (label, value, sub, cls = '', bar = null) => `<div class="kpi"><div class="label">${label}</div><div class="value ${cls}">${value}</div><div class="sub">${sub}</div>${bar != null ? `<div class="bar"><i style="width:${bar}%"></i></div>` : ''}</div>`;
    el.innerHTML = k('Fatal crashes', fmt(crashes), 'one row each in <code>accident</code>') +
      k('People killed', fmt(deaths), crashes ? `${(deaths / crashes).toFixed(2)} per crash · ${fmt(people)} people involved` : '') +
      k('Involved a drinking driver', p1(pct(drink, crashes)) + '%', `${fmt(drink)} crashes`, 'accent', pct(drink, crashes)) +
      k('Killed a pedestrian or cyclist', p1(pct(nonmotor, crashes)) + '%', `${fmt(nonmotor)} crashes`, '', pct(nonmotor, crashes)) +
      `<button type="button" class="sql-btn" data-sql="kpis" aria-haspopup="dialog" aria-label="Show the SQL behind the headline numbers and who wrote it" style="justify-self:start">${CODE_ICON}<span>SQL</span><span class="who">· ${esc(d.member)}</span></button>`;
  } catch (e) {
    el.innerHTML = `<div class="kpi err">KPIs failed: ${esc(e.message)}</div>`;
  }
}

function refreshCharts() {
  const gen = ++generation;
  if (state.page === 'overview') loadKpis(gen);
  (CHARTS[state.page] || []).forEach((def) => loadChart(def, gen));
  updateSummary();
}

// ------------------------------------------------------------------ filters
function updateSummary() {
  const parts = [];
  if (state.state) parts.push(`<b>${esc(stateName(state.state))}</b>`);
  if (state.area) parts.push(`<b>${state.area === '1' ? 'rural' : 'urban'}</b> roads`);
  if (state.m1 !== 1 || state.m2 !== 12) parts.push(`<b>${MON[state.m1 - 1]}${state.m1 !== state.m2 ? '–' + MON[state.m2 - 1] : ''}</b>`);
  $('#filter-summary').innerHTML = parts.length ? 'Showing ' + parts.join(' · ') : 'Showing all 50 states + DC, all of 2024';
}
function syncControls() {
  $('#f-state').value = state.state;
  $('#f-m1').value = state.m1;
  $('#f-m2').value = state.m2;
  $$('#f-area button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === state.area)));
}
function setFilter(patch) {
  Object.assign(state, patch);
  if (state.m1 > state.m2) [state.m1, state.m2] = [state.m2, state.m1];
  syncControls();
  if (CHARTS[state.page]) refreshCharts();
}
function initFilters() {
  $('#f-m1').innerHTML = MONTHS.map((m, i) => `<option value="${i + 1}">${m}</option>`).join('');
  $('#f-m2').innerHTML = $('#f-m1').innerHTML;
  $('#f-state').addEventListener('change', (e) => setFilter({ state: e.target.value }));
  $('#f-m1').addEventListener('change', (e) => setFilter({ m1: +e.target.value }));
  $('#f-m2').addEventListener('change', (e) => setFilter({ m2: +e.target.value }));
  $('#f-area').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) setFilter({ area: b.dataset.v }); });
  $('#f-reset').addEventListener('click', () => setFilter({ state: '', area: '', m1: 1, m2: 12 }));
  syncControls();
}

// ------------------------------------------------------------------ SQL panel (who wrote it + saved file + SQL as run + rows)
function filterText() {
  const parts = [];
  if (state.state) parts.push(stateName(state.state));
  if (state.area) parts.push(state.area === '1' ? 'rural' : 'urban');
  if (state.m1 !== 1 || state.m2 !== 12) parts.push(MON[state.m1 - 1] + '–' + MON[state.m2 - 1]);
  return parts.length ? parts.join(' · ') : 'no filters';
}
function rowsTable(cols, rows) {
  if (!rows.length) return '<div class="empty">No rows.</div>';
  const isNum = cols.map((_, i) => rows.every((r) => r[i] == null || typeof r[i] === 'number'));
  return `<div class="result-wrap"><table class="result-table"><thead><tr>${cols.map((c) => `<th scope="col">${esc(c)}</th>`).join('')}</tr></thead><tbody>${rows.slice(0, 200).map((r) =>
    `<tr>${r.map((v, i) => `<td class="${isNum[i] ? 'num' : ''}">${v == null ? '<span style="color:#8a93a5">NULL</span>' : esc(isNum[i] && Number.isInteger(v) && Math.abs(v) >= 1000 ? fmt(v) : v)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
    <p class="note">${fmt(rows.length)} rows${rows.length > 200 ? ' (first 200 shown)' : ''}</p>`;
}
const WHY = { basic: 'why basic SQL is enough', subquery: 'why a subquery', cte: 'why CTEs', window: 'why a window function', view: 'why a view', index: 'why an index' };
async function openSqlPanel(def) {
  const d = def.data;
  const dlg = $('#sql-dialog');
  if (!d) return;
  const authors = [];
  d.sources.forEach((s) => { if (s.author && !authors.some((a) => a.who === s.author)) authors.push({ who: s.author, file: s.name }); });
  const byline = authors.length > 1 ? authors.map((a) => `<b>${esc(a.who)}</b> (${esc(a.file)})`).join(' and ') : `<b>${esc(authors[0] ? authors[0].who : d.member)}</b>`;
  const tabs = [{ key: 'run', label: 'Query', sub: 'as this chart runs it · ' + filterText() },
    { key: 'rows', label: 'Result', sub: fmt(d.rows.length) + ' rows · ' + (d.ms ?? '–') + ' ms' }];
  const saved = d.sources.map((s) => `<code>sql/${esc(s.path)}</code>`).join(' + ');
  const talk = (d.talk || []).map(([lead, text]) => `<li><b>${esc(lead)}.</b> ${esc(text)}</li>`).join('');
  dlg.innerHTML = `<div class="drawer">
    <header class="drawer-head">
      <div><div class="qtype-row">${d.type_label ? `<span class="qtype">${esc(d.type_label)}</span>` : ''}<span class="qtech">${esc(d.techniques || '')}</span></div>
        <h2 id="sql-dialog-title">${esc(def.title)}</h2>
        <p class="byline">Query written by ${byline}</p></div>
      <button type="button" class="icon-btn" data-close aria-label="Close">
        <svg aria-hidden="true" width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 4l10 10M14 4 4 14"/></svg></button>
    </header>
    ${talk ? `<section class="talk" aria-label="Our notes"><div class="eyebrow">Our notes · ${esc(WHY[d.type] || 'how it works')}</div><ul>${talk}</ul></section>` : ''}
    <div class="drawer-tabs" role="tablist" aria-label="Query and result">${tabs.map((t, i) =>
      `<button type="button" role="tab" id="tab-${t.key}" aria-selected="${i === 0}" aria-controls="panel-sql" data-tab="${t.key}"><span>${esc(t.label)}</span><small>${esc(t.sub)}</small></button>`).join('')}</div>
    <div class="drawer-panel" id="panel-sql" role="tabpanel" aria-live="polite"></div>
    <p class="note" style="margin:0">${d.note ? esc(d.note) + ' ' : ''}Full saved file: ${saved}.</p>
  </div>`;
  const panel = $('#panel-sql', dlg);
  const show = (key) => {
    $$('[data-tab]', dlg).forEach((b) => b.setAttribute('aria-selected', String(b.dataset.tab === key)));
    if (key === 'rows') { panel.innerHTML = rowsTable(d.columns, d.rows); return; }
    const ft = filterText();
    panel.innerHTML = `<pre class="sql">${highlightSQL(d.sql || '')}</pre>${d.error ? `<p class="err" style="min-height:0">${esc(d.error)}</p>` : ''}
      <p class="note">${ft === 'no filters' ? 'No filters are set, so this is the national, full-year version.' : 'Current filters: ' + esc(ft) + '.'} Filter values are sent to MySQL as parameters, not pasted into the SQL.</p>`;
  };
  dlg.setAttribute('aria-labelledby', 'sql-dialog-title');
  dlg.onclick = (e) => {
    if (e.target === dlg || e.target.closest('[data-close]')) dlg.close();
    const t = e.target.closest('[data-tab]');
    if (t) show(t.dataset.tab);
  };
  dlg.showModal();
  show('run');
}

document.addEventListener('click', (e) => {
  const go = e.target.closest('[data-goto]');
  if (go) {
    const cid = go.dataset.goto, page = pageOf(cid);
    e.preventDefault();
    if (page === state.page) $('#card-' + cid)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    else location.hash = page + '/' + cid;
    return;
  }
  const sqlBtn = e.target.closest('[data-sql]');
  if (sqlBtn) {
    const def = ALL_CHARTS.concat(KPI_DEF).find((c) => c.id === sqlBtn.dataset.sql);
    if (def) openSqlPanel(def);
    return;
  }
  const layer = e.target.closest('[data-layer]');
  if (layer) {
    state.highlight = layer.dataset.layer;
    $$('[data-layer]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.layer === state.highlight)));
    const def = CHARTS.overview[0], plot = $('#body-map .plot');
    if (def.data && plot) {
      // traces 1-3 are the three highlight layers; show only the chosen one
      setMapLayer(plot.data);
      Plotly.restyle(plot, { visible: plot.data.map((t) => t.visible) });
      Plotly.restyle(plot, { 'marker.color': plot.data[0].marker.color, 'marker.opacity': plot.data[0].marker.opacity, name: plot.data[0].name }, [0]);
      $('#ins-map').innerHTML = def.insight(def.data);
    }
  }
});
function setMapLayer(traces) {
  // highlight layers: only the picked one is visible. Base layer (every crash): amber on
  // "All crashes", dim gray when a layer is picked so the picked crashes stand out.
  const all = state.highlight === 'all';
  traces.forEach((t) => {
    if (t.meta in MAP_LAYERS) t.visible = t.meta === state.highlight;
    if (t.meta === 'base') {
      t._allName = t._allName || t.name;
      t.marker.color = all ? '#e9a23b' : '#5b6475';
      t.marker.opacity = all ? 0.5 : 0.22;
      t.name = all ? t._allName : 'Other crashes';
    }
  });
}

// ------------------------------------------------------------------ query tabs
// One tab per presented query: domain question -> SQL -> result -> insight -> two charts.
// /api/page/<id> runs the saved file exactly as saved; the filters bar does not apply.
function qTable(t) {
  if (!t.rows.length) return '<div class="empty">No rows.</div>';
  const isNum = t.columns.map((_, i) => t.rows.every((r) => r[i] == null || typeof r[i] === 'number'));
  const cell = (v, i) => (v == null ? '<span style="color:#8a93a5">NULL</span>'
    : esc(isNum[i] && Number.isInteger(v) && Math.abs(v) >= 1000 ? fmt(v) : v));
  return `${t.title ? `<p class="table-title">${esc(t.title)}</p>` : ''}<div class="result-wrap"><table class="result-table">
    <thead><tr>${t.columns.map((c, i) => `<th scope="col" class="${isNum[i] ? 'num' : ''}">${esc(c)}</th>`).join('')}</tr></thead>
    <tbody>${t.rows.map((r) => `<tr>${r.map((v, i) => `<td class="${isNum[i] ? 'num' : ''}">${cell(v, i)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
    ${t.note ? `<p class="note">${esc(t.note)}</p>` : ''}`;
}
const drawn = [];
async function drawPlot(el, figure) {
  const h = figure.layout.height || 320;
  el.style.height = h + 'px';
  delete figure.layout.height;
  figure.layout.autosize = true;
  await Plotly.react(el, figure.data, figure.layout, PLOTLY_CONFIG);
  const ro = new ResizeObserver(() => { if (el.isConnected && el.offsetParent) Plotly.Plots.resize(el); });
  ro.observe(el);
  drawn.push(ro);
}
async function renderQueryPage(p) {
  drawn.splice(0).forEach((ro) => ro.disconnect());
  const gen = generation;
  $('#main').innerHTML = `<div class="page-head qhead"><div>
      <div class="eyebrow">${esc(p.code)} · ${esc(p.member)}</div>
      <p class="step-label">01 · Domain question</p>
      <h1>${esc(p.question)}</h1>
      <div class="cov-tags" id="cov-tags"><span class="cov-label">SQL coverage</span>${p.coverage.map((k) => `<span class="qtype lg">${esc(typeLabel(k))}</span>`).join('')}</div>
    </div></div>
    ${coverageStrip()}
    <div class="grid" id="qpage"><div class="card span-6" style="min-height:200px"><div class="spinner"></div></div></div>`;
  let d;
  try {
    d = await getJSON('/api/page/' + p.id);
  } catch (e) {
    if (gen === generation) $('#qpage').innerHTML = `<div class="card span-6"><div class="err">Query failed: ${esc(e.message)}</div>${e.data && e.data.sql ? `<pre class="sql">${highlightSQL(e.data.sql)}</pre>` : ''}</div>`;
    return;
  }
  if (gen !== generation) return;
  $('#cov-tags').insertAdjacentHTML('beforeend', `<span class="qtech">${esc(d.techniques)}</span>`);
  const wide = d.visuals.some((v) => v.wide);
  $('#qpage').innerHTML = `
    <article class="card span-3"><p class="step-label">02 · SQL</p>
      <p class="qsrc"><code>${esc(d.path)}</code></p>
      <pre class="sql qsql">${highlightSQL(d.sql)}</pre></article>
    <article class="card span-3"><p class="step-label">03 · Result <span class="live">live · ${d.ms} ms</span></p>
      ${d.tables.map(qTable).join('<div style="height:16px"></div>')}</article>
    <div class="insight-box span-6"><div class="eyebrow">04 · Insight · why it matters</div>
      <p class="headline">${d.headline}</p><p>${d.why}</p></div>
    <div class="section-title span-6"><span>05</span><h2>Visualizations</h2></div>
    ${d.visuals.map((v, i) => `<article class="card ${wide ? 'span-6' : 'span-3'}">
      <header class="card-head"><div><h3>${esc(v.title)}</h3><p class="insight">${esc(v.caption)}</p></div></header>
      <div class="card-body"><div class="plot" id="qplot-${i}" role="img" aria-label="${esc(v.title)}"></div></div></article>`).join('')}`;
  for (const [i, v] of d.visuals.entries()) await drawPlot($('#qplot-' + i), v.figure);
}

// ------------------------------------------------------------------ database page
async function renderDatabase() {
  $('#main').innerHTML = `<div class="page-head"><div><div class="eyebrow">04 · Database</div><h1>Schema &amp; import status</h1>
    <p>The FARS 2024 files normalized to 3NF and loaded into MySQL. Every number on this page is read live from <code>information_schema</code> and <code>COUNT(*)</code>.</p></div></div>
    <div class="stats" id="db-stats">${'<div class="kpi"><div class="label">&nbsp;</div><div class="value">–</div></div>'.repeat(4)}</div>
    <div class="grid" style="margin-top:20px">
      <article class="card span-4"><div class="card-head"><div><h3>Final EER diagram</h3><p class="insight">Crash → unit (vehicle / parked vehicle subtypes) → person, with child tables for multi-valued facts and lookup tables from 3NF.</p></div><a class="chip" href="/eer.png" target="_blank" rel="noopener">Open full size</a></div>
        <div class="card-body"><a href="/eer.png" target="_blank" rel="noopener"><img class="eer" src="/eer.png" alt="Entity-relationship diagram of the 53-table FARS schema with primary and foreign keys"></a></div></article>
      <article class="card span-2"><div class="card-head"><div><h3>Dataset recap</h3></div></div><div class="card-body">
        <dl class="recap">
          <dt>Source</dt><dd>NHTSA Fatality Analysis Reporting System, 2024 national + auxiliary files</dd>
          <dt>Coverage</dt><dd>Every crash on a U.S. public road (50 states + DC) with a death within 30 days</dd>
          <dt>Raw data</dt><dd id="raw-recap">…</dd>
          <dt>Since the midpoint</dt><dd>3 indexes (indexes.sql), 1 view (v_crash_facts), four presented queries with two charts each, this dashboard</dd>
        </dl>
        <p class="step-label" style="margin-top:22px">Load pipeline</p>
        <ol class="pipeline">
          <li><div><b>Clean</b><br><span>src/etl/clean_raw.py trims values, moves label columns to lookups, keeps every row</span></div></li>
          <li><div><b>Stage</b><br><span>LOAD DATA LOCAL INFILE into text-only fars_stage tables</span></div></li>
          <li><div><b>Load</b><br><span>INSERT … SELECT into typed tables, strict mode, foreign keys on, parents first</span></div></li>
          <li><div><b>Verify</b><br><span>12_load_verify.sql: row counts and 29 integrity checks</span></div></li>
          <li><div><b>Tune</b><br><span>indexes.sql and views.sql for the queries and this app</span></div></li>
        </ol></div></article>
    </div>
    <article class="card" style="margin-top:20px"><div class="card-head"><div><h3>Tables, keys and row counts</h3><p class="insight" id="db-note">Loading…</p></div><input class="search" id="db-search" type="search" placeholder="Filter tables…" aria-label="Filter tables"></div>
      <div class="card-body"><div class="result-wrap" style="max-height:560px" id="db-table"><div class="spinner"></div></div></div></article>`;
  try {
    const d = await getJSON('/api/schema');
    const k = (label, value, sub) => `<div class="kpi"><div class="label">${label}</div><div class="value">${value}</div><div class="sub">${sub}</div></div>`;
    $('#db-stats').innerHTML = k('Tables', fmt(d.table_count), 'base tables in <code>fars</code>') + k('Primary keys', fmt(d.pk_count), 'every table has one') +
      k('Foreign keys', fmt(d.fk_count), 'enforced by InnoDB') + k('Rows loaded', fmt(d.total_rows), 'live COUNT(*) per table');
    $('#db-note').textContent = `${d.table_count} tables · ${fmt(d.total_rows)} rows. PK = primary key; FK = foreign key → referenced table.`;
    $('#raw-recap').textContent = d.raw ? `${fmt(d.raw.files)} CSV files · ${fmt(d.raw.rows)} rows · ${fmt(d.raw.columns)} columns (from data/processed/manifest.json)` : 'manifest.json not found';
    const draw = (filter) => {
      const rows = d.tables.filter((t) => !filter || t.table.includes(filter.toLowerCase()));
      $('#db-table').innerHTML = `<table class="result-table"><thead><tr><th scope="col">Table</th><th scope="col" style="text-align:right">Rows</th><th scope="col" style="text-align:right">Columns</th><th scope="col">Primary key</th><th scope="col">Foreign keys</th></tr></thead><tbody>${rows.map((t) =>
        `<tr><td style="color:#eef0f3;font-family:var(--mono)">${esc(t.table)}</td><td class="num">${fmt(t.rows)}</td><td class="num">${t.columns}</td><td style="font-family:var(--mono);color:#f5b84f">${esc(t.pk)}</td><td style="font-family:var(--mono);font-size:12px">${t.fks.map(esc).join('<br>') || '<span style="color:#8a93a5">—</span>'}</td></tr>`).join('')}</tbody></table>`;
    };
    draw('');
    $('#db-search').addEventListener('input', (e) => draw(e.target.value.trim()));
  } catch (e) {
    $('#db-table').innerHTML = `<div class="err">${esc(e.message)}</div>`;
  }
}

// ------------------------------------------------------------------ routing
let scrollTarget = null;
function route() {
  const page = (location.hash.replace('#', '').split('/')[0]) || 'overview';
  const qp = QPAGES().find((p) => p.id === page);
  state.page = qp || ['overview', 'database'].includes(page) ? page : 'overview';
  $$('.tabs a').forEach((a) => (a.dataset.page === state.page ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current')));
  $('#filters').hidden = !CHARTS[state.page];
  generation++;
  drawn.splice(0).forEach((ro) => ro.disconnect());   // stop resizing charts from the page we left
  window.scrollTo(0, 0);
  if (CHARTS[state.page]) {
    renderChartPage(state.page);
    // jump to a chart named in the link (#overview/pedindex). Charts above it change height
    // as they load, so loadChart re-aligns it each time one finishes, for a few seconds.
    scrollTarget = location.hash.split('/')[1] || null;
    if (scrollTarget) setTimeout(() => { scrollTarget = null; }, 6000);
  }
  else if (qp) renderQueryPage(qp);
  else renderDatabase();
  document.title = `FARS 2024 · ${qp ? qp.code + ' ' + qp.tab : state.page[0].toUpperCase() + state.page.slice(1)}`;
}

async function init() {
  initFilters();
  try {
    META = await getJSON('/api/meta');
    $('#f-state').insertAdjacentHTML('beforeend', META.states.map((s) => `<option value="${s.code}">${esc(s.name)}</option>`).join(''));
    $('#conn').classList.add('ok');
    $('#conn-text').innerHTML = `Live · MySQL ${esc(META.version.split('-')[0])} · <code>${esc(META.database)}</code>`;
    // one tab per presented query, right after Overview
    $('.tabs a[data-page="overview"]').insertAdjacentHTML('afterend', QPAGES().map((p) =>
      `<a href="#${p.id}" data-page="${p.id}"><span class="tab-code">${esc(p.code)}</span>${esc(p.tab)}</a>`).join(''));
  } catch (e) {
    $('#conn').classList.add('bad');
    $('#conn-text').textContent = 'Database not reachable: check .env';
  }
  addEventListener('hashchange', route);
  route();
}
init();
