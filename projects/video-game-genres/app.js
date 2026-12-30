// The map, the list of all genres, and the panel that runs the demos.
{
  const $ = id => document.getElementById(id);
  const esc = s => String(s).replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[m]);
  const ONWARD = '#17111f', calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ---- data
  const G = {}, order = [];
  let rows = 0;
  for (const f of FAMILIES) {
    f.top = rows; f.g = [];
    for (const [id, name, year, parents, games, text, o = {}] of [...f.list].sort((a, b) => a[2] - b[2])) {
      const g = { id, name, year, text, ...o, f, row: rows++, kids: [], parents: parents ? parents.split(',') : [],
        games: games.split('; ').map(s => [s.slice(0, -5), +s.slice(-4)]).sort((a, b) => a[1] - b[1]) };
      G[id] = g; f.g.push(g); order.push(g);
    }
    f.bot = rows; rows += 1.6;
  }
  rows -= 1.6;
  for (const g of order) { g.parents = g.parents.map(p => G[p]); g.parents.forEach(p => p.kids.push(g)); }
  const kin = g => { const s = new Set([g]); const up = q => q.parents.forEach(p => { if (!s.has(p)) { s.add(p); up(p); } }); const dn = q => q.kids.forEach(p => { if (!s.has(p)) { s.add(p); dn(p); } }); up(g); dn(g); return s; };

  // ---- time scale: the busy decades get more room
  const KNOTS = [[1950, .015], [1970, .17], [1980, .36], [1990, .56], [2000, .73], [2010, .87], [2020, .965], [2027, 1]];
  const xOf = y => { for (let j = 1; j < KNOTS.length; j++) if (y <= KNOTS[j][0]) { const [a, u] = KNOTS[j - 1], [b, v] = KNOTS[j]; return u + (v - u) * (y - a) / (b - a); } return 1; };

  // ---- map
  const cv = $('map'), m = cv.getContext('2d'), AX = 28;
  const V = { k: 1, x: 0, y: 0, w: 1, h: 1 };
  let sel = null, hov = null, hits = [], dirty = true, theme = {}, T = 1; // T: size of the genre names, set by the slider
  const mapH = () => V.h - AX - 8 - 82; // the strip below the map holds the zoom buttons, the text size and the credit
  const rh = () => mapH() / rows * V.k, sx = u => u * V.w * V.k - V.x, sy = r => AX + 4 + (r + .5) * rh() - V.y;
  const maxK = () => Math.max(3, 34 / (mapH() / rows));
  const clampView = () => { V.k = Math.min(maxK(), Math.max(1, V.k)); V.x = Math.min(V.w * (V.k - 1), Math.max(0, V.x)); V.y = Math.min(mapH() * (V.k - 1), Math.max(0, V.y)); dirty = true; };
  const zoomAt = (f, px = V.w / 2, py = V.h / 2) => { const k0 = V.k; V.k = Math.min(maxK(), Math.max(1, V.k * f)); const r = V.k / k0; V.x = (px + V.x) * r - px; V.y = (py - AX - 4 + V.y) * r - (py - AX - 4); clampView(); };
  const readTheme = () => { const s = getComputedStyle(document.body); theme = { bg: s.backgroundColor, ink: s.color }; dirty = true; };
  const resize = () => { const r = cv.getBoundingClientRect(); if (!r.width) return; const d = Math.min(2, devicePixelRatio || 1), fx = V.x / V.w, fy = V.y / V.h; V.w = r.width; V.h = r.height; cv.width = r.width * d; cv.height = r.height * d; m.setTransform(d, 0, 0, d, 0, 0); V.x = fx * V.w; V.y = fy * V.h; clampView(); };
  const edge = (f, y) => { // left edge of a family's band at height y
    const a = f.g; let p = a[0]; if (y <= sy(p.row)) return sx(xOf(p.year)) - 12; for (const q of a) { if (sy(q.row) >= y) { const t = (y - sy(p.row)) / (sy(q.row) - sy(p.row) || 1); return sx(xOf(p.year)) + (sx(xOf(q.year)) - sx(xOf(p.year))) * t - 12; } p = q; } return sx(xOf(p.year)) - 12; };
  const link = (p, g) => { const x2 = sx(xOf(g.year)), y2 = sy(g.row), y1 = sy(p.row), px = sx(xOf(p.year)); return [Math.max(px, x2 - Math.max(6, Math.min(70 * Math.sqrt(V.k), Math.abs(y2 - y1) * .4))), y1, x2, y2]; };

  function draw() {
    dirty = false; $('fit').classList.toggle('idle', V.k < 1.02);
    const H0 = rh(), focus = hov || sel, near = focus ? kin(focus) : null;
    m.fillStyle = theme.bg; m.fillRect(0, 0, V.w, V.h);
    // bands
    for (const f of FAMILIES) {
      const y0 = sy(f.top) - H0 * .5 - Math.min(5, H0 * .6), y1 = sy(f.bot - 1) + H0 * .5 + Math.min(5, H0 * .6);
      f.y0 = y0; f.y1 = y1; if (y1 < AX || y0 > V.h) continue;
      m.fillStyle = f.color; m.beginPath(); m.moveTo(V.w + 2, y0); m.lineTo(sx(xOf(f.g[0].year)) - 12, y0);
      for (const g of f.g) m.lineTo(sx(xOf(g.year)) - 12, sy(g.row));
      m.lineTo(sx(xOf(f.g.at(-1).year)) - 12, y1); m.lineTo(V.w + 2, y1); m.fill();
    }
    // decades
    m.lineWidth = 1; m.strokeStyle = ONWARD; m.globalAlpha = .13;
    for (let y = 1960; y < 2027; y += 10) { const x = Math.round(sx(xOf(y))) + .5; m.beginPath(); m.moveTo(x, AX); m.lineTo(x, V.h); m.stroke(); }
    m.globalAlpha = 1;
    // life lines
    const lw = Math.max(1, Math.min(2.6, H0 / 9));
    for (const g of order) {
      const y = sy(g.row); if (y < AX - 10 || y > V.h + 10) continue;
      const on = near?.has(g), x = sx(xOf(g.year)), e = g.end ? sx(xOf(g.end)) : V.w + 2;
      m.globalAlpha = near ? (on ? 1 : .22) : .5; m.lineWidth = on ? lw + 1 : lw; m.strokeStyle = ONWARD;
      m.beginPath(); m.moveTo(x, y); m.lineTo(e, y); if (g.end) { m.moveTo(e, y - Math.min(5, H0 * .4)); m.lineTo(e, y + Math.min(5, H0 * .4)); } m.stroke();
    }
    // descent
    m.lineJoin = 'round';
    for (const pass of [0, 1]) for (const g of order) g.parents.forEach((p, j) => {
      const on = near && near.has(g) && near.has(p); if ((pass === 1) !== !!on) return;
      const [x1, y1, x2, y2] = link(p, g); if (Math.max(y1, y2) < AX || Math.min(y1, y2) > V.h) return;
      const far = p.f !== g.f; m.beginPath(); m.moveTo(x1, y1); m.lineTo(x2, y2);
      const slim = V.w < 600 ? .55 : 1; m.globalAlpha = on ? 1 : near ? .1 : (far ? (j ? .28 : .55) : .6) * slim; m.strokeStyle = ONWARD; m.lineWidth = (on ? lw + 1 : lw) + (far && (on || !near) ? 2 : 0); m.stroke();
      if (far && (on || !near)) { m.strokeStyle = g.f.color; m.lineWidth = on ? lw + 1 : lw; m.stroke(); }
    });
    m.globalAlpha = 1;
    // nodes
    const r = Math.max(2, Math.min(6, H0 * .32));
    for (const g of order) {
      const x = sx(xOf(g.year)), y = sy(g.row); if (y < AX - 8 || y > V.h + 8 || x < -9 || x > V.w + 9) continue;
      const big = g === sel || g === hov ? 3 : 0; m.globalAlpha = near && !near.has(g) ? .35 : 1;
      m.fillStyle = ONWARD; m.beginPath(); m.arc(x, y, r + 1 + big, 0, 7); m.fill();
      if (HINTS[g.id]) { m.fillStyle = '#fff'; m.beginPath(); m.arc(x, y, Math.max(1.2, r - .6 + big), 0, 7); m.fill(); }
    }
    m.globalAlpha = 1;
    // family names in the open ground to the left of each band
    const taken = [];
    m.textBaseline = 'middle';
    for (const f of FAMILIES) {
      const a = Math.max(f.y0, AX), b = Math.min(f.y1, V.h), hh = b - a; if (hh < 9) continue;
      let s = Math.min(46, hh * .52), cy = (a + b) / 2; m.font = `100px "Dela Gothic One","Arial Black",sans-serif`; const w1 = m.measureText(f.name).width / 100;
      for (let n = 0; n < 6; n++) { const ed = Math.min(edge(f, cy - s * .55), edge(f, cy + s * .55)) - 10; if (w1 * s > ed - 10) s = Math.max(12, (ed - 10) / w1); }
      s = Math.max(12, s); const ed = Math.min(edge(f, cy - s * .55), edge(f, cy + s * .55)) - 10, w = w1 * s;
      m.font = `${s}px "Dela Gothic One","Arial Black",sans-serif`;
      if (ed - w >= 4) { m.fillStyle = theme.ink; m.textAlign = 'right'; m.fillText(f.name, ed, cy); taken.push([ed - w, cy - s / 2, w, s]); }
      else { s = 13; m.font = `${s}px "Dela Gothic One","Arial Black",sans-serif`; const w2 = w1 * s + 14, y = Math.min(b - 12, a + 13); m.fillStyle = ONWARD; m.fillRect(6, y - 11, w2, 22); m.fillStyle = f.color; m.textAlign = 'left'; m.fillText(f.name, 13, y + 1); taken.push([6, y - 11, w2, 22]); }
    }
    // genre names, most important first, wherever there is room
    hits = []; m.textAlign = 'left';
    const pr = g => (g === hov ? 9 : g === sel ? 8 : 0) + (near?.has(g) ? 4 : 0) + (g.big ? 2 : 0) + (g.parents[0]?.f !== g.f ? .5 : 0);
    for (const g of [...order].sort((a, b) => pr(b) - pr(a))) {
      const x = sx(xOf(g.year)), y = sy(g.row); if (y < AX + 6 || y > V.h + 4 || x < -160 * T || x > V.w - 12) continue;
      const strong = g === hov || g === sel; if (near && !near.has(g) && H0 < 13 * T) continue;
      const fs = (strong ? 16 : g.big ? 14.5 : 13.5) * T; m.font = `${strong || g.big ? 700 : 600} ${fs}px "Barlow Semi Condensed",sans-serif`;
      const w = m.measureText(g.name).width, up = H0 >= 24 * T; let lx = Math.max(4, x + r + 5 + (strong ? 3 : 0)), ly = up ? y - fs * .62 : y; if (lx + w > V.w - 3) lx = x - r - 6 - w;
      if (x < 0 && lx + w < 0) continue;
      const bx = [lx - 2, ly - fs * .56, w + 4, fs * 1.12]; if (!strong && taken.some(t => bx[0] < t[0] + t[2] && bx[0] + bx[2] > t[0] && bx[1] < t[1] + t[3] && bx[1] + bx[3] > t[1])) continue;
      taken.push(bx); hits.push([bx, g]);
      m.globalAlpha = near && !near.has(g) ? .5 : 1;
      if (strong) { m.fillStyle = ONWARD; m.fillRect(bx[0] - 3, bx[1] - 2, bx[2] + 6, bx[3] + 4); } else if (!up) { m.fillStyle = g.f.color; m.fillRect(...bx); }
      m.fillStyle = strong ? '#fff' : ONWARD; m.fillText(g.name, lx, ly + 1); m.globalAlpha = 1;
    }
    // axis
    m.fillStyle = theme.bg; m.fillRect(0, 0, V.w, AX); m.fillStyle = theme.ink; m.fillRect(0, AX - 2, V.w, 2); m.font = '600 15px "Barlow Semi Condensed",sans-serif'; m.textAlign = 'center'; let last = -99;
    for (let y = 1950; y < 2027; y++) { const x = sx(xOf(y)), ten = y % 10 === 0; if (x < -20 || x > V.w + 20) continue; m.fillRect(x, AX - (ten ? 8 : 5), 1, 6); const room = sx(xOf(y + 1)) - x; if (ten || room > 44 || (y % 5 === 0 && room > 9)) { const lx = Math.max(18, Math.min(V.w - 18, x)); if (lx - last > 36) { m.fillText(y, lx, 11); last = lx; } } }
  }

  const pickAt = (x, y) => { if (y < AX) return null; const b = hits.find(([q]) => x > q[0] - 2 && x < q[0] + q[2] + 2 && y > q[1] - 2 && y < q[1] + q[3] + 2); if (b) return b[1]; let best = null, bd = 1e9; for (const g of order) { const nx = sx(xOf(g.year)), dy = Math.abs(sy(g.row) - y), e = g.end ? sx(xOf(g.end)) : V.w; const dx = x < nx ? nx - x : x > e ? x - e : 0; const d = Math.hypot(dx * 1.4, dy * 1.2) + (Math.abs(nx - x) < 10 ? -4 : 0); if (d < bd) { bd = d; best = g; } } return bd < Math.max(7, rh() * .7) ? best : null; };
  const reveal = g => { const x = sx(xOf(g.year)), y = sy(g.row); if (V.k < 1.05) return; const x0 = V.w * .12, x1 = V.w * .7; if (x < x0 || x > x1) V.x += x - V.w * .35; if (y < AX + 40 || y > V.h * (innerWidth <= 760 && $('panel').classList.contains('open') ? .2 : .88)) V.y += y - (innerWidth <= 760 ? AX + 60 : V.h * .5); clampView(); };

  const pts = new Map(); let drag = null;
  cv.addEventListener('pointerdown', e => { cv.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.offsetX, e.offsetY]); drag = { x: e.offsetX, y: e.offsetY, moved: pts.size > 1 }; });
  cv.addEventListener('pointermove', e => {
    if (!pts.has(e.pointerId)) { const g = pickAt(e.offsetX, e.offsetY); if (g !== hov) { hov = g; cv.style.cursor = g ? 'pointer' : 'grab'; dirty = true; } return; }
    const a = pts.get(e.pointerId), b = [e.offsetX, e.offsetY];
    if (pts.size === 1) { if (!drag.moved && Math.hypot(b[0] - drag.x, b[1] - drag.y) < 5) return; drag.moved = true; hov = null; V.x -= b[0] - a[0]; V.y -= b[1] - a[1]; clampView(); }
    else { const o = [...pts].find(([id]) => id !== e.pointerId)[1], d0 = Math.hypot(a[0] - o[0], a[1] - o[1]), d1 = Math.hypot(b[0] - o[0], b[1] - o[1]); V.x -= (b[0] - a[0]) / 2; V.y -= (b[1] - a[1]) / 2; zoomAt(d1 / (d0 || 1), (b[0] + o[0]) / 2, (b[1] + o[1]) / 2); drag.moved = true; }
    pts.set(e.pointerId, b);
  });
  const up = e => { if (e.type === 'pointerup' && drag && !drag.moved && pts.has(e.pointerId)) { const g = pickAt(e.offsetX, e.offsetY); if (g) go(g.id); } pts.delete(e.pointerId); if (e.pointerType === 'touch') hov = null; };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
  cv.addEventListener('pointerleave', () => { if (hov) { hov = null; dirty = true; } });
  cv.addEventListener('wheel', e => { e.preventDefault(); zoomAt(Math.exp(-Math.max(-120, Math.min(120, e.deltaY * (e.deltaMode ? 30 : 1))) * .0022), e.offsetX, e.offsetY); }, { passive: false });
  cv.addEventListener('dblclick', e => zoomAt(2, e.offsetX, e.offsetY));
  $('zin').onclick = () => zoomAt(1.6); $('zout').onclick = () => zoomAt(1 / 1.6); $('fit').onclick = () => { V.k = 1; clampView(); };
  const setSize = v => { v = Math.min(250, Math.max(70, +v || 100)); T = v / 100; $('size').value = v; $('size').setAttribute('aria-valuetext', v + '%'); dirty = true; };
  $('size').oninput = e => { setSize(e.target.value); try { localStorage.setItem('genre-text-size', e.target.value); } catch { } };
  try { setSize(localStorage.getItem('genre-text-size')); } catch { setSize(100); }
  cv.addEventListener('keydown', e => {
    const g = sel || order[0], j = order.indexOf(g), t = { ArrowDown: order[j + 1], ArrowUp: order[j - 1], ArrowLeft: g.parents[0], ArrowRight: g.kids[0] }[e.key];
    if (e.key === '+' || e.key === '=') zoomAt(1.4); else if (e.key === '-') zoomAt(1 / 1.4); else if (e.key.startsWith('Arrow')) { e.preventDefault(); if (t) go(t.id); }
  });

  // ---- demo screen
  const dc = $('demo').getContext('2d'); let run = null, tick = 0, acc = 0, prev = 0, playing = false, cur = null;
  const held = new Set(), edges = new Set();
  const input = () => { const h = k => held.has(k) || edges.has(k), e = k => edges.has(k); const i = { bot: !playing, x: 0, y: 0, a: false, h: false, X: 0, Y: 0 }; if (playing) { i.x = h('ArrowRight') - h('ArrowLeft'); i.y = h('ArrowDown') - h('ArrowUp'); i.a = e(' '); i.h = h(' '); i.X = e('ArrowRight') - e('ArrowLeft'); i.Y = e('ArrowDown') - e('ArrowUp'); } edges.clear(); return i; };
  const stepDemo = n => { c = dc; live = true; try { for (; n > 0; n--) run(input(), tick++); } catch (e) { console.error(cur, e); run = null; } live = false; };
  const startDemo = id => { cur = id; run = DEMOS[id](); tick = 0; acc = 0; stepDemo(calm && !playing ? 140 : 1); };
  const setPlaying = on => { playing = on; held.clear(); edges.clear(); $('play').textContent = on ? 'Stop' : 'Play'; $('pad').hidden = !(on && matchMedia('(pointer: coarse)').matches); if (cur) startDemo(cur); };
  $('play').onclick = () => { setPlaying(!playing); if (playing) $('play').blur(); };
  $('demo').onclick = () => { if (HINTS[cur] && !playing) setPlaying(true); };
  const KEYS = { a: 'ArrowLeft', d: 'ArrowRight', w: 'ArrowUp', s: 'ArrowDown', z: ' ', x: ' ', Enter: ' ' };
  addEventListener('keydown', e => { if (e.key === 'Escape') { if (playing) setPlaying(false); else if (sel) go(''); return; } if (!playing || e.target.matches('input') || e.ctrlKey || e.metaKey) return; const k = KEYS[e.key] || e.key; if (k === ' ' || k.startsWith('Arrow')) { e.preventDefault(); e.stopPropagation(); if (!held.has(k)) edges.add(k); held.add(k); } }, true);
  addEventListener('keyup', e => held.delete(KEYS[e.key] || e.key)); addEventListener('blur', () => held.clear());
  for (const b of document.querySelectorAll('#pad button')) { b.addEventListener('pointerdown', e => { e.preventDefault(); b.setPointerCapture(e.pointerId); held.add(b.dataset.k); edges.add(b.dataset.k); }); for (const t of ['pointerup', 'pointercancel']) b.addEventListener(t, () => held.delete(b.dataset.k)); }

  let sound = false; const setSound = on => { sound = on; $('sound').textContent = on ? 'Sound on' : 'Sound off'; $('sound').setAttribute('aria-pressed', on); if (on) { try { audio = audio || new AudioContext(); audio.resume(); } catch { } } else if (audio) audio.suspend(); };
  $('sound').onclick = () => setSound(!sound);

  // ---- panel
  const chips = a => `<div class="chips">${a.map(g => `<button type="button" data-go="${g.id}">${esc(g.name)}</button>`).join('')}</div>`;
  const picks = ['maze-chase', 'falling-block', 'survivors-like', 'combo-fighter', 'doom-clone', 'soulslike', 'microgame', 'roguelike'];
  // the write-up, with each checked phrase linked to its source
  const linked = g => (SOURCES[g.id] || []).reduce((t, [phrase, url]) => t.replace(esc(phrase), m => `<a href="${esc(url)}" target="_blank" rel="noopener">${m}</a>`), esc(g.text));
  function show() {
    const P = $('panel'), g = sel, id = g ? g.id : 'fixed-shooter';
    P.style.setProperty('--c', g ? g.f.color : '#ffd23f'); P.scrollTop = 0;
    playing = false; held.clear(); $('pad').hidden = true; $('play').textContent = 'Play'; $('play').hidden = !HINTS[id]; $('hint').textContent = HINTS[id] ? HINTS[id] + '.' : 'This one plays itself.';
    startDemo(id);
    if (!g) $('body').innerHTML = `<h2>${order.length} genres, one family tree</h2>
      <p>Each line is a genre. It begins in the year the genre did, comes off whatever it was descended from, and stops if people stopped making them.</p>
      <p>Pick one to read about it and see it move. The ${Object.keys(HINTS).length} with a white dot can be played. Drag to move the map, scroll or pinch to zoom.</p>
      <h3>Good places to start</h3>${chips(picks.map(q => G[q]))}
      <h3>About</h3><p>Made after <a href="https://music.ishkur.com/" target="_blank" rel="noopener">Ishkur’s Guide to Electronic Music</a>, which did this for music first and better; it has no connection with this page. A genre’s year is when it became recognisable, so an odd ancestor may be older. The demos were drawn for this guide and show no footage from the games named. The opinions are meant to be argued with.</p>
      <p>Underlined words in a write-up link to the source for that fact. Some games are dated from early access and others from the finished release.</p>`;
    else {
      const j = order.indexOf(g);
      $('body').innerHTML = `<h2>${esc(g.name)}</h2><p class="when">${esc(g.f.name)}, ${g.end ? `${g.year} to about ${g.end}` : `since ${g.year}`}${g.aka ? `<br>Also called: ${esc(g.aka)}` : ''}</p>
        <p class="text">${linked(g)}</p>
        <h3>Key games</h3><ul class="games">${g.games.map(([n, y]) => `<li>${esc(n)}<span>${y}</span></li>`).join('')}</ul>
        ${g.parents.length ? `<h3>Came from</h3>${chips(g.parents)}` : ''}${g.kids.length ? `<h3>Led to</h3>${chips(g.kids)}` : ''}
        <div class="pn">${j ? `<button type="button" data-go="${order[j - 1].id}">Previous</button>` : '<i></i>'}${order[j + 1] ? `<button type="button" data-go="${order[j + 1].id}">Next</button>` : ''}</div>`;
    }
    for (const b of document.querySelectorAll('#wall [aria-current=true]')) b.removeAttribute('aria-current');
    if (g) document.querySelector(`#wall [data-go="${g.id}"]`)?.setAttribute('aria-current', 'true');
  }
  document.addEventListener('click', e => { const b = e.target.closest('[data-go]'); if (b) go(b.dataset.go); });
  $('close').onclick = () => { $('panel').classList.remove('open'); sel = null; dirty = true; run = null; setHash(''); };
  $('home').onclick = e => { e.preventDefault(); setWall(false); V.k = 1; clampView(); go(''); };
  $('random').onclick = () => { let g; do g = order[Math.floor(Math.random() * order.length)]; while (g === sel); go(g.id); };

  const setHash = h => { try { history.replaceState(null, '', h ? '#' + h : location.pathname + location.search); } catch { } };
  function go(id, keep) { sel = G[id] || null; hov = null; $('panel').classList.toggle('open', !!sel || !id && !keep); show(); if (sel) reveal(sel); if (!keep) setHash(sel ? sel.id : ''); dirty = true; }

  // ---- list of all genres, with a still from each demo that runs under the pointer
  const wall = $('wall'); let built = false, hoverRun = null; const queue = [];
  const STILL = { 'social-deduction': 100, 'anime-fighter': 60, 'text-adventure': 620, mud: 330, 'survival-horror': 205, 'hide-horror': 60, 'tower-defense': 560, rts: 700, '4x': 600, 'city-builder': 520, idle: 700, moba: 300, factory: 620, 'falling-block': 900, merge: 900, snake: 700, roguelike: 330, 'brick-breaker': 700, 'survivors-like': 900, roguelite: 90, 'auto-battler': 230, 'cinematic-platformer': 108, 'physics-puzzle': 112, microgame: 110, metroidvania: 210, 'open-world-rpg': 285, 'crowd-herding': 330, 'action-adventure': 290, 'farm-life': 1500, 'game-maker': 330, 'colony-sim': 500, 'choice-drama': 130, 'typing-game': 110, 'daily-puzzle': 400, deckbuilder: 100 }; // frame used for the picture where the default does not show the genre well
  const BLANK = { globalAlpha: 1, fillStyle: '' }; for (const k of ['save', 'restore', 'translate', 'rotate', 'scale', 'beginPath', 'lineTo', 'fill', 'fillRect', 'clip', 'rect', 'drawImage']) BLANK[k] = () => { };
  // run a demo without drawing until the last frame, which is all the list needs
  const snap = (cvs, id) => { const real = cvs.getContext('2d'); c = BLANK; live = false; try { const s = DEMOS[id]() , n = STILL[id] || 150; for (let t = 0; t <= n; t++) { if (t === n) c = real; s({ bot: true, x: 0, y: 0, a: false, h: false, X: 0, Y: 0 }, t); } } catch (e) { console.error(id, e); } };
  function buildWall() {
    built = true;
    wall.innerHTML = FAMILIES.map(f => `<div class="fam" style="--c:${f.color}"><h2>${esc(f.name)}</h2><ul>${f.g.map(g => `<li><button type="button" data-go="${g.id}"><canvas width="160" height="120" data-id="${g.id}"></canvas>${esc(g.name)} <span>${g.year}</span></button></li>`).join('')}</ul></div>`).join('');
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { io.unobserve(e.target); queue.push(e.target); } }), { root: wall, rootMargin: '300px' });
    wall.querySelectorAll('canvas').forEach(q => io.observe(q));
    if (!calm) { wall.addEventListener('pointerover', e => { const b = e.target.closest('[data-go]'); if (e.pointerType !== 'mouse') return; const id = b?.dataset.go; if (id === hoverRun?.id) return; hoverRun = b ? { id, x: b.querySelector('canvas').getContext('2d'), s: DEMOS[id](), t: 0 } : null; }); wall.addEventListener('pointerleave', () => hoverRun = null); }
  }
  function setWall(on) { wall.hidden = !on; $('mapwrap').hidden = on; $('view').textContent = on ? 'Map' : 'All genres'; if (on && !built) buildWall(); if (on && innerWidth <= 760) { $('panel').classList.remove('open'); } if (!on) { hoverRun = null; resize(); if (sel) reveal(sel); } }
  $('view').onclick = () => { const on = wall.hidden; setWall(on); setHash(on ? 'all-genres' : sel ? sel.id : ''); };

  // ---- search
  const S = $('search'), L = $('results'); let found = [], at = 0;
  const norm = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f’'.:-]/g, '');
  const list = () => { const q = norm(S.value.trim()); found = !q ? [] : order.map(g => { const n = norm(g.name + ' ' + (g.aka || '')), h = g.games.find(([x]) => norm(x).includes(q)); return n.startsWith(q) ? [0, g] : n.includes(q) ? [1, g] : h ? [2, g, h[0]] : null; }).filter(Boolean).sort((a, b) => a[0] - b[0]).slice(0, 12); at = 0; paint(); };
  const paint = () => { const q = S.value.trim(); L.hidden = !q; S.setAttribute('aria-expanded', !!q); L.innerHTML = found.length ? found.map(([, g, h], j) => `<li role="option" aria-selected="${j === at}" data-f="${g.id}">${esc(g.name)}<small>${h ? esc(h) : esc(g.f.name) + ', ' + g.year}</small></li>`).join('') : '<li>No genre or game matches</li>'; };
  const choose = id => { S.value = ''; paint(); S.blur(); go(id); };
  S.addEventListener('input', list);
  S.addEventListener('keydown', e => { if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); at = (at + (e.key === 'ArrowDown' ? 1 : -1) + found.length) % (found.length || 1); paint(); } else if (e.key === 'Enter' && found[at]) choose(found[at][1].id); else if (e.key === 'Escape') { S.value = ''; paint(); e.stopPropagation(); } });
  L.addEventListener('pointerdown', e => { const li = e.target.closest('[data-f]'); if (li) { e.preventDefault(); choose(li.dataset.f); } });
  S.addEventListener('blur', () => { L.hidden = true; }); S.addEventListener('focus', () => { if (S.value) list(); });

  // ---- loop
  function frame(now) {
    const dt = Math.min(100, now - prev); prev = now; acc += dt;
    let n = Math.floor(acc / (1000 / 60)); acc -= n * (1000 / 60); n = Math.min(4, n);
    if (dirty && wall.hidden) draw();
    if (run && n && (!calm || playing) && (innerWidth > 760 || $('panel').classList.contains('open'))) stepDemo(n);
    if (hoverRun && n) { c = hoverRun.x; for (let j = 0; j < n; j++) hoverRun.s({ bot: true, x: 0, y: 0, a: false, h: false, X: 0, Y: 0 }, hoverRun.t++); }
    if (queue.length) { const t0 = performance.now(); const b = wall.getBoundingClientRect(), seen = q => { const k = q.getBoundingClientRect(); return k.bottom > b.top && k.top < b.bottom; }; while (queue.length && performance.now() - t0 < 40) { const j = Math.max(0, queue.findIndex(seen)), [q] = queue.splice(j, 1); snap(q, q.dataset.id); } }
    requestAnimationFrame(frame);
  }
  const ro = new ResizeObserver(() => resize()); ro.observe($('mapwrap'));
  const mo = new MutationObserver(readTheme); mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', readTheme);
  document.fonts?.ready.then(() => dirty = true); document.fonts?.load('20px "Dela Gothic One"').then(() => dirty = true).catch(() => { });
  const route = () => { const h = location.hash.slice(1); if (h === 'all-genres') { setWall(true); go('', true); } else { setWall(false); go(G[h] ? h : '', true); } };
  addEventListener('hashchange', route);
  readTheme(); resize(); route(); requestAnimationFrame(frame);
}
