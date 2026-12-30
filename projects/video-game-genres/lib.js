// Tiny 160x120 drawing library shared by all the genre demos.
const W = 160, H = 120;
const PAL = { 0: '#14101c', 1: '#2b2f6b', 2: '#7a2a5c', 3: '#1f7a54', 4: '#8f5130', 5: '#5f5a66', 6: '#c3c4cc', 7: '#fff6e8',
  8: '#f2405a', 9: '#ff9a2e', a: '#ffe14d', b: '#4fdc5c', c: '#38a8f5', d: '#8a7fa8', e: '#ff86b4', f: '#ffc9a0' };
const DARK = { 0: 0, 1: 0, 2: 0, 3: 1, 4: 2, 5: 0, 6: 5, 7: 6, 8: 2, 9: 4, a: 9, b: 3, c: 1, d: 5, e: 8, f: 4 };
let c = null, live = false, audio = null;
const R = (n = 1) => Math.random() * n, RI = n => Math.floor(Math.random() * n), pick = a => a[RI(a.length)];
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, sin = Math.sin, cos = Math.cos, abs = Math.abs, flr = Math.floor;
const hyp = (x, y) => Math.hypot(x, y), hit = (a, b, d) => abs(a.x - b.x) < d && abs(a.y - b.y) < d;
const box = (x, y, w, h, k) => { c.fillStyle = PAL[k]; c.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h)); };
const cls = k => box(0, 0, W, H, k), dot = (x, y, k) => box(x, y, 1, 1, k);
const rect = (x, y, w, h, k) => { box(x, y, w, 1, k); box(x, y + h - 1, w, 1, k); box(x, y, 1, h, k); box(x + w - 1, y, 1, h, k); };
const disc = (x, y, r, k) => { for (let j = -flr(r); j <= r; j++) { const w = Math.sqrt(r * r - j * j); box(x - w, y + j, w * 2 + 1, 1, k); } };
const oval = (x, y, rx, ry, k) => { for (let j = -flr(ry); j <= ry; j++) { const w = rx * Math.sqrt(1 - (j * j) / (ry * ry)); box(x - w, y + j, w * 2 + 1, 1, k); } };
const ring = (x, y, r, k) => { const n = Math.max(8, r * 6); for (let j = 0; j < n; j++) dot(x + cos(j / n * 6.283) * r, y + sin(j / n * 6.283) * r, k); };
const line = (x1, y1, x2, y2, k, w = 1) => { const n = Math.min(400, Math.max(abs(x2 - x1), abs(y2 - y1), 1)); for (let j = 0; j <= n; j++) box(x1 + (x2 - x1) * j / n, y1 + (y2 - y1) * j / n, w, w, k); };
const poly = (pts, k) => { c.fillStyle = PAL[k]; c.beginPath(); pts.forEach(([x, y]) => c.lineTo(x, y)); c.fill(); };
const sky = (...ks) => ks.forEach((k, j) => box(0, flr(j * H / ks.length), W, Math.ceil(H / ks.length) + 1, k));
const bar = (x, y, w, f, k, b = 0) => { box(x, y, w, 4, b); box(x + 1, y + 1, (w - 2) * clamp(f, 0, 1), 2, k); };
// 3x5 font, one octal digit per row
const FONT = { A: '25755', B: '65656', C: '34443', D: '65556', E: '74647', F: '74644', G: '34553', H: '55755', I: '72227', J: '11152', K: '55655', L: '44447', M: '57755', N: '65555', O: '25552', P: '65644', Q: '25563', R: '65655', S: '34216', T: '72222', U: '55557', V: '55552', W: '55775', X: '55255', Y: '55222', Z: '71247',
  0: '75557', 1: '26227', 2: '61247', 3: '61216', 4: '55711', 5: '74616', 6: '34757', 7: '71122', 8: '75757', 9: '75716', '.': '00002', ',': '00024', '!': '22202', '?': '61202', ':': '02020', '-': '00700', '+': '02720', '/': '11244', "'": '22000', '%': '51245', '*': '05250', '>': '42124', '<': '12421', '=': '07070', '(': '12221', ')': '42224', '$': '36736', '@': '25743', '#': '57575', '_': '00007', '|': '22222', '^': '25000', '~': '00630' };
const text = (s, x, y, k, z = 1) => { s = String(s).toUpperCase(); x = Math.round(x); y = Math.round(y); c.fillStyle = PAL[k]; for (const ch of s) { const g = FONT[ch]; if (g) for (let j = 0; j < 5; j++) for (let b = 0; b < 3; b++) if (g[j] >> (2 - b) & 1) c.fillRect(x + b * z, y + j * z, z, z); x += 4 * z; } };
const mid = (s, y, k, z = 1, x = 80) => text(s, x - String(s).length * 2 * z, y, k, z);
const wrap = (s, n) => s.split(' ').reduce((a, w) => { (a.at(-1) + ' ' + w).trim().length > n ? a.push(w) : a[a.length - 1] = (a.at(-1) + ' ' + w).trim(); return a; }, ['']);
// dialogue box with a typewriter effect
const say = (who, s, n, k = 'c', y = 84) => { box(4, y, 152, 32, 0); rect(5, y + 1, 150, 30, k); if (who) { box(10, y - 3, who.length * 4 + 5, 8, k); text(who, 13, y - 1, 0); } let left = flr(n); wrap(s, 34).slice(0, 3).forEach((l, j) => { text(l.slice(0, Math.max(0, left)), 11, y + 8 + j * 8, 7); left -= l.length; }); };
const SPR = {
  ship: '...##...|...##...|..####..|..#7c#..|.######.|########|##.##.##|#..99..#', jet: '##......|###.....|.#####..|9###7c##|9#######|.#####..|###.....|##......',
  inv: '..#..#..|.######.|##.##.##|########|#.####.#|#.#..#.#|..#..#..|.#....#.', inv2: '...##...|..####..|.######.|##.##.##|########|..#..#..|.#.##.#.|#.#..#.#',
  ghost: '..####..|.######.|#77#77##|#70#70##|########|########|########|#.##.##.', skull: '.######.|########|#00##00#|#00##00#|########|.##00##.|.######.|.#.##.#.',
  heart: '.##..##.|########|########|########|.######.|..####..|...##...|........', key: '..###...|.#...#..|.#...#..|..###...|...#....|...##...|...#....|...##...',
  chest: '........|.444444.|44444444|aaa77aaa|44477444|44444444|44444444|........', tree: '...##...|..####..|.######.|########|.######.|########|...44...|...44...',
  car: '.0####0.|.######.|..#cc#..|..####..|.0####0.|.0#cc#0.|.######.|..8..8..', coin: '..####..|.##77##.|##7###a#|##7###a#|##7###a#|##7###a#|.##aa##.|..####..',
  duck: '.....##.|....#0#9|#...###.|########|.#######|..#####.|...9.9..|...9.9..', fish: '........|#..####.|##.#####|#####0##|########|##.#####|#..####.|........',
  cat: '#..#....|####....|#0#0...#|####...#|.######.|.######.|.######.|.#.#.#.#', slime: '........|........|..####..|.######.|.#0##0#.|########|########|.######.',
  bat: '#......#|##.##.##|########|.#8##8#.|..####..|...##...|........|........', boss: '..####..|.######.|#8####8#|########|##0000##|#.####.#|#.#..#.#|##....##',
  rock: '..####..|.######.|###77###|##7#####|########|######0#|.####0#.|..####..', bird: '........|..###...|.##7##..|####0#99|######..|.#####..|..###...|........',
  flag: '#8888...|#88888..|#88888..|#888....|#.......|#.......|#.......|#.......', house: '...88...|..8888..|.888888.|88888888|.######.|.#c##4#.|.####4#.|........', cow: '#.....#.|.#####..|.#0#0#..|.ee#####|..##0##0|...####0|...#..#.|...#..#.' };
for (const k in SPR) SPR[k] = SPR[k].split('|');
const spr = (n, x, y, k = 7, z = 1, flip = false) => { x = Math.round(x); y = Math.round(y); SPR[n].forEach((row, j) => { for (let b = 0; b < 8; b++) { const ch = row[flip ? 7 - b : b]; if (ch !== '.') { c.fillStyle = PAL[ch === '#' ? k : ch]; c.fillRect(x + b * z, y + j * z, z, z); } } }); };
// little person, feet at y. f animates the legs, d faces
const man = (x, y, k, f = 0, d = 1, hair = 4) => { x = Math.round(x); y = Math.round(y); const s = flr(f) % 2; box(x - 2, y - 10, 4, 4, 'f'); box(x - 2, y - 11, 4, 2, hair); dot(x + (d > 0 ? 1 : -2), y - 8, 0); box(x - 2, y - 6, 4, 4, k); if (s) { box(x - 3, y - 2, 2, 2, 1); box(x + 1, y - 2, 2, 2, 1); } else { box(x - 1, y - 2, 2, 2, 1); } };
// larger fighter, feet at y. pose: idle, walk, punch, kick, jump, hurt, block, down
const fig = (x, y, k, pose = 'idle', d = 1, t = 0, skin = 'f') => { x = Math.round(x); y = Math.round(y);
  if (pose === 'down') { box(x - 16, y - 5, 22, 5, k); disc(x - 18 * d, y - 4, 3, skin); return; }
  const b = pose === 'idle' ? flr(sin(t / 8) * 1.5) : 0, l = pose === 'hurt' ? -4 * d : 0, hx = x + l + d, sy = y - 22 + b;
  if (pose === 'kick') { line(x, y - 11, x - 3 * d, y - 1, k, 3); line(x, y - 12, x + 17 * d, y - 16, k, 3); box(x + 17 * d - 1, y - 18, 4, 5, 7); }
  else if (pose === 'jump') { line(x, y - 11, x + 5 * d, y - 6, k, 3); line(x, y - 11, x - 6 * d, y - 6, k, 3); }
  else { const w = pose === 'walk' ? sin(t / 4) * 5 : 4; line(x, y - 11, x - w, y - 2, k, 3); line(x, y - 11, x + w, y - 2, k, 3); }
  line(x, y - 11, hx, sy, k, 5); disc(hx + 2, sy - 5, 3, skin); box(hx - 1, sy - 9, 6, 2, 0);
  if (pose === 'punch') { line(hx + 1, sy + 1, x + 17 * d, sy, skin, 3); box(x + 17 * d - 1, sy - 1, 4, 5, 7); }
  else if (pose === 'block') { line(hx + 5 * d, sy + 7, hx + 6 * d, sy - 5, skin, 3); }
  else { line(hx, sy + 1, hx + 6 * d, sy + 6, skin, 2); line(hx + 6 * d, sy + 6, hx + 9 * d, sy + 1, skin, 2); } };
const stars = (t, v = 1, n = 40, vert = true) => { for (let j = 0; j < n; j++) { const s = 1 + j % 3, a = j * 53 % 160, b = j * 97 % 160; vert ? dot(a, (b + t * v * s / 3) % 124, s > 2 ? 7 : 5) : dot(((b * 7 - t * v * s / 3) % 160 + 160) % 160, a * 3 % 120, s > 2 ? 7 : 5); } };
const hills = (s, k, base, amp, f = 1) => { for (let x = 0; x < W; x += 2) { const q = (x + s) * f / 20, h = base - (sin(q) + sin(q * 1.7 + 2) * .6) * amp; box(x, h, 2, H - h, k); } };
const ground = (s, y, k, top) => { box(0, y, W, H - y, k); box(0, y, W, 3, top); for (let x = -(s % 16); x < W; x += 16) { box(x, y + 7, 5, 1, DARK[k]); box(x + 8, y + 12, 5, 1, DARK[k]); } };
const boom = (x, y, n) => { if (n < 14) { ring(x, y, n * 1.2, n < 5 ? 7 : 9); ring(x, y, n * .7, 'a'); } };
// isometric helpers
const iso = (x, y, z = 0, ox = 80, oy = 30, s = 8) => [ox + (x - y) * s, oy + (x + y) * s / 2 - z];
const cube = (x, y, h, k, o = {}) => { const s = o.s || 8, [a, b] = iso(x, y, h, o.x ?? 80, o.y ?? 30, s), d = DARK[k], e = DARK[d]; if (h > 0) { poly([[a - s, b + s / 2], [a, b + s], [a, b + s + h], [a - s, b + s / 2 + h]], d); poly([[a + s, b + s / 2], [a, b + s], [a, b + s + h], [a + s, b + s / 2 + h]], o.r ?? e); } poly([[a, b], [a + s, b + s / 2], [a, b + s], [a - s, b + s / 2]], k); return [a, b + s / 2]; };
// raycast corridor view
const MAZE = ['##########', '#........#', '#.99.888.#', '#.99.888.#', '#........#', '#.cc.bbb.#', '#.cc.bbb.#', '#........#', '##########'];
const ray = (m, px, py, a, o = {}) => { px += 1e-4; py += 1e-4; const z = [], hor = o.hor ?? 60; box(0, 0, W, hor, o.sky ?? 0); box(0, hor, W, H - hor, o.floor ?? 5);
  for (let q = 0; q < W; q += 2) { const ra = a + Math.atan((q - 80) / 92), dx = cos(ra) || 1e-9, dy = sin(ra) || 1e-9; let mx = flr(px), my = flr(py), side = 0; const ex = abs(1 / dx), ey = abs(1 / dy); let tx = dx > 0 ? (mx + 1 - px) * ex : (px - mx) * ex, ty = dy > 0 ? (my + 1 - py) * ey : (py - my) * ey, n = 0;
    while (n++ < 40) { if (tx < ty) { tx += ex; mx += Math.sign(dx); side = 0; } else { ty += ey; my += Math.sign(dy); side = 1; } if ((m[my]?.[mx] ?? '#') !== '.') break; }
    const d = Math.max(.1, (side ? ty - ey : tx - ex) * cos(ra - a)), h = Math.min(300, 105 / d); let k = m[my]?.[mx] ?? '#'; if (k === '#') k = o.k ?? 6; if (side) k = DARK[k]; if (d > (o.fog ?? 99)) k = 0; else if (d > (o.fog ?? 99) * .6) k = DARK[k];
    if (o.wire) { box(q, hor - h / 2, 2, 1, o.wire); box(q, hor + h / 2, 2, 1, o.wire); if (q && abs(z[q - 1] - d) > .35) box(q, hor - h / 2, 1, h, o.wire); }
    else box(q, hor - h / 2, 2, h, k); z[q] = z[q + 1] = d; } return z; };
const bill = (z, px, py, a, x, y, hor = 60) => { const dx = x - px, dy = y - py, d = dx * cos(a) + dy * sin(a), u = -dx * sin(a) + dy * cos(a); if (d < .3) return null; const sx = 80 + u / d * 92, s = 105 / d; return { x: sx, y: hor + s / 2, s, d, vis: sx > -20 && sx < 180 && (z[clamp(flr(sx), 0, 159)] ?? 99) > d }; };
const LOOP = [[1.5, 1.5], [8.5, 1.5], [8.5, 4.5], [1.5, 4.5], [1.5, 7.5], [8.5, 7.5], [8.5, 4.5], [4.5, 4.5], [4.5, 1.5]];
const along = (pts, s) => { let n = 0, L = 0; const len = pts.map((p, j) => { const q = pts[(j + 1) % pts.length]; const l = hyp(q[0] - p[0], q[1] - p[1]); L += l; return l; }); s = ((s % L) + L) % L; while (s > len[n]) s -= len[n++]; const p = pts[n], q = pts[(n + 1) % pts.length], f = s / len[n]; return [p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f]; };
const tour = (pts, s) => { const [x, y] = along(pts, s), [u, v] = along(pts, s + .7); return [x, y, Math.atan2(v - y, u - x)]; };
const gun = (k, t, fire) => { const b = sin(t / 9) * 2; if (fire) { disc(82, 82 + b, 7, 'a'); disc(82, 82 + b, 4, 7); } box(78, 86 + b, 9, 40, k); box(80, 82 + b, 5, 6, DARK[k]); box(73, 104 + b, 18, 20, 'f'); };
const person = (b, k, t = 0) => { const s = b.s, x = b.x, y = b.y; box(x - s * .14, y - s * .62, s * .28, s * .36, k); box(x - s * .08, y - s * .78, s * .17, s * .17, 'f'); const w = sin(t / 6) * s * .06; box(x - s * .12 + w, y - s * .27, s * .1, s * .27, DARK[k]); box(x + s * .03 - w, y - s * .27, s * .1, s * .27, DARK[k]); };
const cross = (k = 7) => { box(80, 55, 1, 4, k); box(80, 62, 1, 4, k); box(74, 60, 4, 1, k); box(83, 60, 4, 1, k); };
// pseudo-3D road. Returns a function placing objects at (lane, depth)
const road = (z, curve, o = {}) => { const hz = o.hz ?? 52, px = o.px ?? 0, ctr = p => 80 + curve * (1 - p) * (1 - p) * 70 - px * p * 60; for (let y = hz; y < H; y++) { const p = (y - hz + 1) / (H - hz), w = p * (o.w ?? 74), s = flr(z + 5 / p) % 2, m = ctr(p); box(0, y, W, 1, s ? o.g1 ?? 'b' : o.g2 ?? 3); box(m - w * 1.12, y, w * 2.24, 1, s ? o.r1 ?? 7 : o.r2 ?? 8); box(m - w, y, w * 2, 1, o.k ?? 5); if (s && !o.noline) box(m - w * .02, y, Math.max(1, w * .04), 1, o.l ?? 7); } return (lane, d) => { const p = 1 / d; return { x: ctr(p) + lane * p * (o.w ?? 74), y: hz + (H - hz) * p, s: p }; }; };
const rear = (x, y, s, k) => { const w = 30 * s, h = 15 * s; box(x - w / 2, y - h, w, h * .7, k); box(x - w * .36, y - h * 1.55, w * .72, h * .6, DARK[k]); box(x - w * .3, y - h * 1.45, w * .6, h * .4, 'c'); box(x - w * .46, y - h * .8, w * .16, h * .2, 'a'); box(x + w * .3, y - h * .8, w * .16, h * .2, 'a'); box(x - w * .45, y - h * .35, w * .2, h * .35, 0); box(x + w * .25, y - h * .35, w * .2, h * .35, 0); };
const card = (x, y, k, n, s, w = 24, h = 34) => { box(x, y, w, h, 7); rect(x, y, w, h, 0); box(x + 2, y + 8, w - 4, h * .4, k); if (n !== undefined) text(n, x + 3, y + 2, 0); if (s) spr(s, x + w / 2 - 4, y + 10, 7); };
const cursor = (x, y, k = 7) => { x = Math.round(x); y = Math.round(y); for (let j = 0; j < 7; j++) box(x, y + j, Math.max(1, 6 - abs(j - 1)), 1, j === 0 || j === 6 ? 0 : k); box(x, y, 1, 8, 0); };
// sound, only from the demo on screen and only when the viewer turned it on
const beep = (f, d = .08, type = 'square', v = .05, to) => { if (!live || !audio) return; const t = audio.currentTime, o = audio.createOscillator(), g = audio.createGain(); o.type = type; o.frequency.setValueAtTime(f, t); if (to) o.frequency.exponentialRampToValueAtTime(to, t + d); g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.0001, t + d); o.connect(g).connect(audio.destination); o.start(t); o.stop(t + d + .02); };
const zap = () => beep(880, .1, 'square', .04, 180), bang = () => beep(160, .25, 'sawtooth', .07, 40), ding = () => { beep(990, .06); }, thud = () => beep(110, .1, 'triangle', .12, 60);
// demo registry
const DEMOS = {}, HINTS = {};
const demo = (id, make) => { DEMOS[id] = make; };
const play = (id, hint, make) => { DEMOS[id] = make; HINTS[id] = hint; };
