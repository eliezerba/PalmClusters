'use strict';
// Attribute table under the map: every point, every area, and the version history.
(() => {
  const panel = $('tablePanel'), body = $('tableBody'), thead = body.querySelector('thead'), tbody = body.querySelector('tbody');
  const extra = (rows, known) => [...new Set(rows.flatMap(Object.keys))].filter(k => !known.includes(k)).map(k => ({ k, t: k }));
  const num = true;
  const pointRows = points.map(f => ({ ...f.properties, lat: f.geometry.coordinates[1], lon: f.geometry.coordinates[0] }));
  const notes = { k: 'notes', t: 'Notes / הערות', he: 'הערות', wide: true };
  const VIEWS = {
    points: {
      id: 'id', rows: pointRows, area: r => r.location,
      cols: [{ k: 'id', t: 'ID', he: 'מספר', num }, { k: 'location', t: 'Area', he: 'אזור' }, { k: 'lat', t: 'Latitude', he: 'קו רוחב', num }, { k: 'lon', t: 'Longitude', he: 'קו אורך', num }, { k: 'crowns', t: 'Crowns', he: 'כותרות', num },
        ...extra(pointRows, ['id', 'location', 'lat', 'lon', 'crowns', 'notes']), notes],
    },
    areas: {
      id: 'location', rows: areas, area: r => r.location,
      cols: [{ k: 'location', t: 'Area', he: 'אזור' }, { k: 'count', t: 'Points', he: 'נקודות', num }, { k: 'crowns', t: 'Crowns', he: 'כותרות', num }, { k: 'crowns_no_coordinates', t: 'Crowns without coordinates', he: 'כותרות בלי נ״צ', num }, { k: 'photos', t: 'Photos', he: 'תמונות', num },
        ...extra(areas, ['location', 'count', 'crowns', 'crowns_no_coordinates', 'photos', 'notes', 'links', 'area_ha', 'bounds']), notes],
    },
    versions: {
      rows: changes.map(c => ({ ...c, Date: versions.find(v => v.Version === c.Version).Date })), area: r => r.Area,
      cols: [{ k: 'Version', t: 'Version', he: 'גרסה', num }, { k: 'Date', t: 'Date', he: 'תאריך' }, { k: 'Change', t: 'Change', he: 'שינוי' }, { k: 'Area', t: 'Area', he: 'אזור' }, { k: 'Detail', t: 'Detail', he: 'פירוט' }, { k: 'Point IDs', t: 'Point IDs', he: 'מספרי נקודות', wide: true }],
      sort: 'Version', he: 'גרסה', dir: -1,
    },
  };
  let view = 'points', current = null, ring = null, shown = [];

  const isOpen = window.tableOpen = () => !panel.classList.contains('closed');
  function toggle(open) {
    panel.classList.toggle('closed', !open);
    $('tableToggle').setAttribute('aria-expanded', open);
    if (open) draw(); else { clearRing(); maximize(false); }
    map?.invalidateSize();
  }
  function setView(v) {
    view = v; current = null;
    for (const b of panel.querySelectorAll('[data-view]')) b.setAttribute('aria-selected', b.dataset.view === v);
    $('tableNotes').parentElement.hidden = v === 'versions';
    body.scrollTop = 0;
  }
  const cell = (r, c) => {
    const v = r[c.k];
    if (v == null || v === '') return '';
    if (c.k === 'lat' || c.k === 'lon') return v.toFixed(6);
    if (view === 'areas' && c.k === 'count' && v) return `<button class="link" data-points="${esc(r.location)}" title="${tr('List these points', 'הצגת הנקודות')}">${v}</button>`;
    if (view === 'areas' && c.k === 'photos' && v) return `<button class="link" data-photos="${esc(r.location)}" title="${tr('Show photographs', 'הצגת התמונות')}">${v}</button>`;
    if (c.k === 'location' || c.k === 'Area') return esc(areaName(v));
    if (c.k === 'Detail') return esc(String(v).replace(/קודם: (.+)$/, (_, n) => 'קודם: ' + areaName(n)));
    return esc(v);
  };
  function draw() {
    const V = VIEWS[view], q = $('tableSearch').value.trim().toLowerCase(), area = $('tableArea').value, only = $('tableNotes').checked && view !== 'versions';
    shown = V.rows.filter(r => (!area || V.area(r) === area) && (!only || r.notes) && (!q || (V.area(r) && areaMatches(V.area(r), q)) || V.cols.some(c => String(r[c.k] ?? '').toLowerCase().includes(q))));
    const key = V.sort ?? V.cols[0].k, dir = V.dir ?? 1, blank = v => v == null || v === '';
    shown.sort((a, b) => {
      const named = key === 'location' || key === 'Area', x = named ? areaName(a[key]) : a[key], y = named ? areaName(b[key]) : b[key];
      if (blank(x) || blank(y)) return blank(x) - blank(y);
      return dir * (typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y)));
    });
    thead.innerHTML = '<tr>' + V.cols.map(c => `<th class="${c.num ? 'num' : ''}" aria-sort="${c.k === key ? (dir > 0 ? 'ascending' : 'descending') : 'none'}"><button data-sort="${esc(c.k)}">${esc(tr(c.t, c.he ?? c.t))}</button></th>`).join('') + '</tr>';
    tbody.innerHTML = shown.map((r, i) => `<tr data-i="${i}" ${V.id ? 'tabindex="0"' : ''} class="${r.notes ? 'noted ' : ''}${V.id && r[V.id] === current ? 'selected' : ''}">` + V.cols.map(c => `<td class="${c.num ? 'num' : ''}${c.wide ? ' wide' : ''}" dir="auto">${cell(r, c)}</td>`).join('') + '</tr>').join('')
      || `<tr><td class="empty" colspan="${V.cols.length}">${tr('No rows match these filters.', 'אין שורות שמתאימות לסינון.')}</td></tr>`;
    $('tableCount').textContent = shown.length === V.rows.length ? `${fmt(shown.length)} ${tr('rows', 'שורות')}` : tr(`${fmt(shown.length)} of ${fmt(V.rows.length)} rows`, `${fmt(shown.length)} מתוך ${fmt(V.rows.length)} שורות`);
  }
  function clearRing() { if (ring) { map.removeLayer(ring); ring = null; } }
  function mark() { for (const tr of tbody.rows) tr.classList.toggle('selected', !!VIEWS[view].id && shown[tr.dataset.i]?.[VIEWS[view].id] === current); }
  function pick(r, zoom = true) {
    maximize(false); // the map has to be visible to show the selection
    current = r[VIEWS[view].id]; mark(); clearRing();
    if (view === 'areas') { select(r.location, zoom, false); return; }
    selected = null; render(); refresh();
    if (!map) return;
    ring = L.circleMarker([r.lat, r.lon], { radius: 12, color: '#fff', weight: 4, fill: false, interactive: false }).addTo(map);
    if (zoom) map.setView([r.lat, r.lon], Math.max(map.getZoom(), 17));
  }
  // Called when a point or an area is clicked on the map while the table is open
  window.showInTable = (v, id) => {
    if (view !== v) setView(v);
    const r = VIEWS[v].rows.find(x => x[VIEWS[v].id] === id);
    draw();
    if (!shown.includes(r)) { $('tableSearch').value = ''; $('tableArea').value = ''; $('tableNotes').checked = false; draw(); }
    pick(r, false);
    tbody.querySelector('.selected')?.scrollIntoView({ block: 'center' });
  };
  function csv() {
    const V = VIEWS[view], q = v => `"${String(v ?? '').replace(/"/g, '""')}"`;
    const text = '\ufeff' + [V.cols.map(c => q(c.t)), ...shown.map(r => V.cols.map(c => q(r[c.k])))].map(l => l.join(',')).join('\r\n');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([text], { type: 'text/csv' })); a.download = `PalmClusters_v${versions.at(-1).Version}_${view}.csv`;
    a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  $('tableToggle').onclick = () => toggle(!isOpen());
  for (const b of panel.querySelectorAll('[data-view]')) b.onclick = () => { setView(b.dataset.view); isOpen() ? draw() : toggle(true); };
  $('tableSearch').oninput = $('tableArea').onchange = $('tableNotes').onchange = draw;
  $('tableCsv').onclick = csv;
  thead.onclick = e => {
    const k = e.target.dataset.sort, V = VIEWS[view]; if (!k) return;
    V.dir = (V.sort ?? V.cols[0].k) === k ? -(V.dir ?? 1) : 1; V.sort = k; draw();
  };
  tbody.onclick = e => {
    const d = e.target.dataset;
    if (d.points) { setView('points'); $('tableArea').value = d.points; $('tableSearch').value = ''; $('tableNotes').checked = false; draw(); return; }
    if (d.photos) { openRegion(d.photos); return; }
    const tr = e.target.closest('tr[tabindex]'); if (tr) pick(shown[tr.dataset.i]);
  };
  tbody.onkeydown = e => { if (e.key === 'Enter' && e.target.matches('tr')) pick(shown[e.target.dataset.i]); };
  // Resize: drag the handle (dragging down to the bottom closes the table, dragging up opens it), or use the arrow keys on it
  const grip = $('tableGrip'), CLOSE_BELOW = 110;
  function resize(h) {
    if (h < CLOSE_BELOW) { if (isOpen()) { panel.style.height = ''; toggle(false); } return; } // reopens at its normal height
    maximize(false);
    panel.style.height = Math.min(h, $('mapWrap').clientHeight - 90) + 'px';
    if (!isOpen()) toggle(true); else map?.invalidateSize();
  }
  function maximize(on) {
    if (on && !isOpen()) toggle(true);
    panel.parentElement.classList.toggle('table-max', on);
    const b = $('tableMax'), t = on ? tr('Back to map and table', 'חזרה למפה ולטבלה') : tr('Enlarge the table', 'הגדלת הטבלה');
    b.setAttribute('aria-pressed', on); b.textContent = on ? '⤡' : '⤢'; b.title = t; b.setAttribute('aria-label', t);
    map?.invalidateSize();
  }
  grip.onpointerdown = e => {
    const start = e.clientY; grip.setPointerCapture(e.pointerId);
    grip.onpointermove = m => { if (Math.abs(m.clientY - start) > 3) { grip.classList.add('dragging'); resize($('mapWrap').getBoundingClientRect().bottom - m.clientY); } };
    grip.onpointerup = grip.onpointercancel = () => { grip.onpointermove = null; grip.classList.remove('dragging'); };
  };
  grip.ondblclick = () => toggle(!isOpen());
  grip.onkeydown = e => {
    const step = { ArrowUp: 40, ArrowDown: -40 }[e.key];
    if (step) { e.preventDefault(); resize(isOpen() ? panel.offsetHeight + step : step > 0 ? 260 : 0); }
    if (e.key === 'Enter') toggle(!isOpen());
  };
  $('tableMax').onclick = () => maximize($('tableMax').getAttribute('aria-pressed') !== 'true');
  $('tableClose').onclick = () => toggle(false);
  $('reset').addEventListener('click', () => { current = null; clearRing(); mark(); });
  // Everything here that holds text is redrawn when the language changes
  onLanguage.push(() => {
    const chosen = $('tableArea').value, last = versions.at(-1);
    $('tableArea').innerHTML = `<option value="">${tr('All areas', 'כל האזורים')}</option>` + [...areas].sort((a, b) => areaName(a.location).localeCompare(areaName(b.location), LANG)).map(a => `<option value="${esc(a.location)}">${esc(areaName(a.location))}</option>`).join('');
    $('tableArea').value = chosen;
    $('methodVersions').innerHTML = `<h3>${tr('Versions', 'גרסאות')}</h3><ul class="versions">` + [...versions].reverse().map(v => `<li><a href="${esc(v.file)}" download>${tr('Version', 'גרסה')} ${v.Version}</a> · ${esc(v.Date)}<br><span class="small">${tr('Source:', 'מקור:')} <bdi>${esc(v['Source file'])}</bdi></span></li>`).join('') + '</ul>';
    document.querySelector('.status').textContent = tr(`Bustanim · Data version ${last.Version}, ${last.Date}`, `בוסתנים · גרסת נתונים ${last.Version}, ${last.Date}`);
    maximize($('tableMax').getAttribute('aria-pressed') === 'true');
    if (isOpen()) draw();
  });
  setView('points');
})();
setLanguage(new URLSearchParams(location.search).get('lang') === 'he' || (!location.search.includes('lang=') && remember('lang') === 'he') ? 'he' : 'en');
