/* ===== AIRROB layout editor: place workstations and chargers before the drawing is made. Shapes and default distances come with the drawing parts, after sign-in. ===== */
var LAY_LOGO = '', LAY = null;                                       // last layout, so it is still there when the screen is opened again
function layShapes(files) {                           // the shapes sit in a comment on top of the parts file
  return new Response(new Blob([files['parts.dxf.gz']]).stream().pipeThrough(new DecompressionStream('gzip'))).text().then(function (t) {
    var a = t.indexOf('FLSHAPES'); if (a < 0 || a > 20) throw new Error('The workstation shapes are missing in the drawing parts file. Please tell the portal admin.');
    return JSON.parse(t.slice(a + 8, t.indexOf('\n', a)));
  });
}
var LAY_CSS = '#lay{position:fixed;inset:0;z-index:36;background:var(--bg);display:grid;grid-template:auto minmax(0,1fr) auto/226px minmax(0,1fr) 270px;font-size:14px}' +
  '#lay>header{grid-column:1/-1;background:#fff;border-bottom:3px solid var(--brand);padding:8px 16px;display:flex;align-items:center;gap:14px}#lay>header img{height:46px}#lay>header .a{font-size:10px;font-weight:800;letter-spacing:1.6px;color:var(--brand)}#lay>header h1{font-size:16px;margin:0}#lay>header em{margin-left:auto;font-style:normal;color:var(--muted);font-weight:600;font-size:12.5px;text-align:right}' +
  '#lay aside{background:#fff;padding:12px;overflow:auto}#lay .L{border-right:1px solid var(--line)}#lay .R{border-left:1px solid var(--line)}#lay h2{font-size:12px;color:var(--grey);margin:4px 0 8px;font-weight:700}' +
  '#lay .it{display:flex;gap:9px;align-items:center;width:100%;text-align:left;background:#fff;border:1.5px solid var(--line);border-radius:12px;padding:7px;margin-bottom:7px;font:inherit;color:inherit;cursor:pointer}#lay .it:hover{border-color:var(--brand)}#lay .it svg{width:50px;height:50px;flex:none}#lay .it b{display:block;font-size:13px;line-height:1.25}#lay .it span{font-size:11.5px;color:var(--muted)}#lay .it i{margin-left:auto;background:var(--brand);color:#fff;border-radius:99px;font-style:normal;font-weight:700;font-size:12px;padding:2px 9px}' +
  '#lay .m{position:relative;min-height:0;overflow:hidden}#lay .m>svg{position:absolute;inset:0;width:100%;height:100%;touch-action:none;cursor:grab;user-select:none}#lay .g{cursor:move}#lay .tools{position:absolute;right:12px;top:12px;display:flex;gap:6px}#lay .tools button{background:#fff;border:1.5px solid var(--line);border-radius:10px;min-width:40px;height:40px;padding:0 11px;font:inherit;font-weight:700;cursor:pointer;color:var(--ink)}#lay .tools button:disabled{opacity:.4}' +
  '#lay .r{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:5px 0;border-bottom:1px solid #EEF1EE;font-size:13px}#lay .r span{color:var(--grey)}#lay .r small{display:block;color:var(--muted);font-size:11px}#lay .r input{width:92px;font-size:14px;font-weight:700;text-align:right;padding:6px 9px;border-radius:9px}' +
  '#lay .p{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-bottom:8px}#lay .p button,#lay .o button{background:#fff;border:1.5px solid var(--line);border-radius:10px;padding:7px 5px;font:inherit;font-size:12px;font-weight:600;cursor:pointer;color:var(--ink);line-height:1.25}#lay .p svg{display:block;width:62px;height:40px;margin:0 auto 4px}#lay .on{border-color:var(--brand)!important;background:var(--brand-lt)!important;color:var(--brand-dk)!important}#lay .o{display:flex;gap:6px;margin-bottom:8px}#lay .o button{flex:1;min-height:38px}#lay .o .x{background:var(--bad-bg);border-color:var(--bad-bg);color:var(--bad)}' +
  '#lay .ws{position:absolute;left:12px;bottom:12px;pointer-events:none}#lay .ws .btn{pointer-events:auto;margin-top:7px;padding:9px 15px;font-size:13px}#lay .w{background:var(--warn-bg);color:#7A520F;border-radius:10px;padding:7px 11px;font-size:12.5px;font-weight:600;margin-top:6px;width:fit-content}#lay>footer .btn{min-height:46px;padding:10px 20px;margin:0}#lay>footer{grid-column:1/-1;background:#fff;border-top:1px solid var(--line);padding:10px 16px calc(10px + env(safe-area-inset-bottom));display:flex;gap:10px;align-items:center}#lay>footer p{margin:0 auto 0 0;color:var(--muted);font-size:12.5px;font-weight:600}' +
  '#lay .load{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;text-align:center;padding:20px;font-weight:600;color:var(--grey)}#lay button:focus-visible{outline:2px solid var(--brand);outline-offset:2px}' +
  '@media(max-width:760px){#lay{grid-template:auto auto minmax(220px,1fr) minmax(0,38vh) auto/minmax(0,1fr)}#lay>header em,#lay>footer p{display:none}#lay>header img{height:34px}#lay .L{display:flex;gap:7px;padding:8px;border:0;border-bottom:1px solid var(--line)}#lay .L h2{display:none}#lay .it{flex:0 0 172px;margin:0}#lay .R{border:0;border-top:1px solid var(--line)}#lay>footer .btn{flex:1}}';

function openLayout(again) {
  var miss = SC.missing(S.code, S.inputs);
  if (miss.length || !S.v) { var e1 = $$('input.need')[0]; if (e1) e1.focus(); toast('Fill in ' + (miss.join(', ') || 'the inputs') + ' first', true); return; }
  var v = S.v, NB = v.racksPerRow, ND = v.doubleRows, NA = v.aisles, AW = v.aisleWidth, D = v.toteL + 20, BW = 4 * v.toteW + 5 * v.toteGap, BP = BW + 90, ROW = NB * BP + 90, SL = v.spaceL, SW = v.spaceW, SUM = (2 + 2 * ND) * D + NA * AW;
  if (!(NB >= 1) || ND < 0 || ROW > SL || SUM > SW) { toast('The racks do not fit in the space', true); return; }
  var free = SW - SUM, key = [SL, SW, NB, ND, AW, D, BW].join(), st, sel = -1, undo = [], KD = null, RU = null, shown = false, auto = true, redo = false, view, timer;
  if (!LAY) { try { LAY = JSON.parse(ls(K + 'layout') || 'null'); } catch (e) { } }
  if (LAY && LAY.key === key) st = JSON.parse(JSON.stringify(LAY.st));
  else {
    st = { x: Math.round((SL - ROW) / 2), wall: Math.min(450, free), items: [] };
    if (LAY && LAY.key.split(',').slice(0, 2).join() === SL + ',' + SW) { st.items = JSON.parse(JSON.stringify(LAY.st.items)); redo = LAY.st.push || true; }      // same space, other racks (for example a new setback): place the same items again
  }

  var o = document.createElement('div'); o.id = 'lay'; o.setAttribute('role', 'dialog'); o.setAttribute('aria-modal', 'true');
  o.innerHTML = '<style>' + LAY_CSS + '</style><header><img src="' + (LAY_LOGO || '/logo.png') + '" alt="Forwardlog"><div><div class="a">SOLUTION CALC</div><h1>Place workstation and charger</h1></div><em>' + esc(S.inputs.robotType || 'AIRROB') + ', ' + fmtNum(NB) + ' bays, ' + fmtNum(v.levels) + ' levels<br>Space ' + fmtNum(SL) + ' × ' + fmtNum(SW) + ' mm</em></header>' +
    '<aside class="L"><h2>Click to add</h2></aside><div class="m"><svg xmlns="http://www.w3.org/2000/svg" aria-label="Top view"></svg><div class="tools"><button type="button" data-t="undo" disabled>Undo</button><button type="button" data-t="in" aria-label="Zoom in">+</button><button type="button" data-t="out" aria-label="Zoom out">−</button><button type="button" data-t="fit">Fit</button></div><div class="ws" role="status"></div><div class="load">Loading the workstation shapes…</div></div><aside class="R"></aside>' +
    '<footer><p>Drag to move. Arrow keys move 10 mm, with Shift 100 mm. Warnings do not stop the drawing.</p><button class="btn sec" type="button" data-t="back">Back</button><button class="btn" type="button" data-t="next" disabled>Next: drawing details</button></footer>';
  document.body.appendChild(o); document.body.style.overflow = 'hidden';
  var svg = $('.m>svg', o), L = $('.L', o), R = $('.R', o);
  if (again !== true) history.pushState({ lay: 1 }, '');
  function onPop() { var s = $('.overlay'); if (s && s.close) { s.close(); history.pushState({ lay: 1 }, ''); return; } shut(); }
  function shut(keep1) { if (keep1 !== true) save(); o.remove(); document.body.style.overflow = ''; document.removeEventListener('keydown', onKey); window.removeEventListener('popstate', onPop); window.removeEventListener('resize', onSize); }
  function save() { if (KD) { LAY = { key: key, st: JSON.parse(JSON.stringify(st)) }; ls(K + 'layout', JSON.stringify(LAY)); } }
  function onSize() { if (KD) { fit(); draw(); } }
  window.addEventListener('popstate', onPop); window.addEventListener('resize', onSize); document.addEventListener('keydown', onKey);

  /* ---- geometry: 0,0 = bottom left corner of the space, y goes up. A block is mirrored, then turned, then moved, like an AutoCAD insert. ---- */
  function top() { return SW - st.wall; }
  function bot() { return top() - SUM; }
  function rows() { var y = top() - D, r = [[y, y + D]]; for (var i = 0; i < ND; i++) { y -= AW + 2 * D; r.push([y, y + 2 * D]); } y -= AW + D; r.push([y, y + D]); return r; }
  function pt(i, x, y) { if (i.f) y = -y; var r = i.r; return r === 90 ? [i.x - y, i.y + x] : r === 180 ? [i.x - x, i.y - y] : r === 270 ? [i.x + y, i.y - x] : [i.x + x, i.y + y]; }
  function box(i, w) { var b = KD[i.k][w || 'body'], p = pt(i, b[0], b[1]), q = pt(i, b[2], b[3]); return [Math.min(p[0], q[0]), Math.min(p[1], q[1]), Math.max(p[0], q[0]), Math.max(p[1], q[1])].map(Math.round); }
  function rackBox() { return [st.x, bot(), st.x + ROW, top()]; }
  function hit(a, b) { return a[0] < b[2] - 5 && b[0] < a[2] - 5 && a[1] < b[3] - 5 && b[1] < a[3] - 5; }
  function out(b) { return Math.max(0, -b[0], -b[1], b[2] - SL, b[3] - SW); }
  function clash(i, m) { var b = box(i), w = m ? [b[0] - m, b[1] - m, b[2] + m, b[3] + m] : b; return hit(b, rackBox()) || st.items.some(function (q) { return q !== i && !q.wait && hit(q.k === 'charger' ? b : w, box(q)); }); }
  function moveBody(i, x, y) { var b = box(i); i.x += Math.round(x - b[0]); i.y += Math.round(y - b[1]); }   // lower left corner of the body to x,y
  function gapRack(b) {                                 // straight distance to the racks, and which way
    var a = rackBox(), h = b[0] < a[2] && a[0] < b[2];
    if (h) return b[3] <= a[1] + 5 ? ['below', a[1] - b[3]] : b[1] >= a[3] - 5 ? ['above', b[1] - a[3]] : null;
    return b[0] >= a[2] - 5 ? ['right', b[0] - a[2]] : ['left', a[0] - b[2]];
  }
  function personSide(i) { return { 0: 'left', 90: 'bottom', 180: 'right', 270: 'top' }[i.r]; }

  /* ---- standard positions ---- */
  function place(i, m, opt, other) {
    var a = rackBox(), k = KD[i.k], b = k.body, len = b[2] - b[0], wid = b[3] - b[1], below = (a[1] >= SW - a[3]) !== !!other, right = (SL - a[2] >= a[0]) !== !!other, c = [], q, best = null, g;
    i.f = 0;
    if (m === 'A') { g = RU.side_par[opt || 0][1]; i.r = 0; for (q = a[0]; q <= Math.max(a[0], a[2] - len); q += 100) c.push([q, below ? a[1] - g - wid : a[3] + g]); }
    else if (m === 'B') { g = RU.side_face[opt || 0][1]; i.r = below ? 90 : 270; for (q = a[0]; q <= Math.max(a[0], a[2] - wid); q += 100) c.push([q, below ? a[1] - g - len : a[3] + g]); }
    else if (m === 'C') { g = k.end || RU.end_face; i.r = right ? 180 : 0; for (q = 0; q <= Math.max(0, SW - wid); q += 100) c.push([right ? a[2] + g : a[0] - g - len, q]); }
    else { g = RU.end_turn - wid / 2; i.r = 90; for (q = 0; q <= Math.max(0, SW - len); q += 100) c.push([right ? a[2] + g : a[0] - g - wid, q]); }
    if (m === 'C' || m === 'D') c.sort(function (p, z) { var s = (m === 'C' ? wid : len) / 2 - (a[1] + a[3]) / 2; return Math.abs(p[1] + s) - Math.abs(z[1] + s); });
    [RU.beside, 0].some(function (w) { return c.some(function (p) { moveBody(i, p[0], p[1]); if (!clash(i, w)) { best = p; return true; } }); });      // side by side with room between them; closer only when it does not fit
    if (!best) best = c[0]; moveBody(i, best[0], best[1]); i.m = m; i.o = opt || 0; i.s = other ? 1 : 0;
    return !clash(i) && !out(box(i));
  }
  function dock(i, other) {                             // charger: end of a double row, on the workstation side if there is one, touching the rack, opening to the aisle above
    var a = rackBox(), k = KD[i.k].body, w = k[3] - k[1], we = st.items.filter(function (q) { return q !== i && (q.m === 'C' || q.m === 'D'); }).map(function (q) { return box(q)[0] >= a[2] - 5; }), left = (we.length ? !we[0] : a[0] >= w || a[0] >= SL - a[2]) !== !!other, rr = rows().slice(1, -1), ok = false;
    if (!rr.length) rr = rows().slice(-1);
    i.r = 90; i.f = 0; i.m = 'dock'; i.s = other ? 1 : 0;
    [left, !left].some(function (l) { return rr.some(function (r) { moveBody(i, l ? a[0] - w : a[2], r[0]); return ok = !clash(i); }); });
    if (!ok) moveBody(i, left ? a[0] - w : a[2], rr[0][0]);
  }
  function add(k) {
    if (st.items.length >= 60) { toast('At most 60 items', true); return; }
    keep(); var i = { k: k, x: 0, y: 0, r: 0, f: 0 }; st.items.push(i);
    if (k === 'charger') {
      dock(i); var e = box(i), need = e[0] < 0 ? -e[0] : e[2] > SL ? SL - e[2] : 0, x0 = st.x;
      if (need && st.x + need >= 0 && st.x + need <= SL - ROW && !st.items.some(function (q) { return q.m === 'C' || q.m === 'D'; })) { slide(st.x + need, st.wall); if (!out(box(i))) toast('Racks moved ' + fmtNum(Math.abs(st.x - x0)) + ' mm to make room for the charger'); }
    } else if (!['A', 'B', 'C', 'D'].some(function (m) { return place(i, m, 0); })) {
      var last = st.items.slice(0, -1).filter(function (q) { return q.k !== 'charger' && q.m; }).pop(); place(i, last ? last.m : bot() >= SL - st.x - ROW ? 'A' : 'C', 0);
    }
    sel = st.items.length - 1; refit(); draw();
  }
  function refit() { if (auto) fit(); }
  function slide(x, wall) {                             // chargers that touch the racks go with them
    var a = rackBox(), t = st.items.filter(function (i) { var b = box(i), g = i.k === 'charger' && gapRack(b); return g && Math.abs(g[1]) <= 5; }), ox = st.x, ow = st.wall;
    st.x = Math.max(0, Math.min(SL - ROW, Math.round(x))); st.wall = Math.max(0, Math.min(free, Math.round(wall)));
    t.forEach(function (i) { i.x += st.x - ox; i.y -= st.wall - ow; });
  }
  function keep() { undo.push(JSON.stringify(st)); if (undo.length > 60) undo.shift(); }

  /* ---- picture ---- */
  function fit() {
    var b = [0, 0, SL, SW]; st.items.forEach(function (i) { var f = box(i, 'full'); b = [Math.min(b[0], f[0]), Math.min(b[1], f[1]), Math.max(b[2], f[2]), Math.max(b[3], f[3])]; });
    var c = svg.getBoundingClientRect(), W = Math.max(50, c.width), H = Math.max(50, c.height), low = Math.min(5, warns()[0].length) * 34, u = Math.max((b[2] - b[0]) / Math.max(40, W - 90), (b[3] - b[1]) / Math.max(40, H - 170 - low));
    view = { u: u, x: (b[0] + b[2]) / 2 - W / 2 * u, y: -(b[1] + b[3]) / 2 - H / 2 * u - (12 - low / 2) * u };
  }
  function dim(x1, y1, x2, y2, t, c) {                  // number box on a line, always the same size on screen
    var u = view.u, vert = x1 === x2, x = (x1 + x2) / 2, y = -(y1 + y2) / 2, w = (t.length * 7.4 + 12) * u, h = 18 * u, len = Math.abs(vert ? y2 - y1 : x2 - x1), k = 5 * u;
    if (len < (vert ? h : w) * 1.15) { if (vert) x += w * .5 + 7 * u; else y -= h * .5 + 8 * u; }
    return '<path d="M' + x1 + ' ' + -y1 + 'L' + x2 + ' ' + -y2 + (vert ? 'M' + (x1 - k) + ' ' + -y1 + 'h' + 2 * k + 'M' + (x1 - k) + ' ' + -y2 + 'h' + 2 * k : 'M' + x1 + ' ' + (-y1 - k) + 'v' + 2 * k + 'M' + x2 + ' ' + (-y1 - k) + 'v' + 2 * k) + '" stroke="' + c + '" stroke-width="' + 1.6 * u + '" fill="none"/><rect x="' + (x - w / 2) + '" y="' + (y - h / 2) + '" width="' + w + '" height="' + h + '" rx="' + 5 * u + '" fill="#fff" stroke="' + c + '" stroke-width="' + u + '"/><text x="' + x + '" y="' + (y + 4.4 * u) + '" font-size="' + 12 * u + '" font-weight="700" text-anchor="middle" fill="' + c + '">' + t + '</text>';
  }
  function racksSvg() {
    var p = '', q = '', fine = NB * (ND + 1) < 500;
    rows().forEach(function (r) {
      for (var y = r[0]; y < r[1] - 1; y += D) for (var b = 0; b < NB; b++) {
        var x = st.x + 90 + b * BP; p += 'M' + (x - 90) + ' ' + -y + 'h' + (BW + 180) + 'v' + -D + 'h' + -(BW + 180) + 'zM' + x + ' ' + -y + 'v' + -D + 'M' + (x + BW) + ' ' + -y + 'v' + -D;
        if (fine) for (var t = 0; t < 4; t++) { var X = x + v.toteGap + (v.toteW + v.toteGap) * t; q += 'M' + X + ' ' + (-y - 10) + 'l' + v.toteW + ' ' + -v.toteL + 'm0 ' + v.toteL + 'l' + -v.toteW + ' ' + -v.toteL; }
      }
    });
    var tr = rows().slice(0, -1).map(function (r) { return 'M' + (st.x - 120) + ' ' + (-r[0] + 25) + 'h' + (ROW + 240); }).join('');
    return '<path d="' + q + '" stroke="#C3CAC4" stroke-width="' + .8 * view.u + '" fill="none"/><path d="' + p + '" stroke="#7E877F" stroke-width="' + view.u + '" fill="none"/><path d="' + tr + '" stroke="#D99A1B" stroke-width="' + Math.max(45, 2.5 * view.u) + '"/>';
  }
  function warns() {
    var w = [], bad = {};
    st.items.forEach(function (i, n) {
      var b = box(i), e = out(b), nm = label(n);
      if (e) { w.push(nm + ' is ' + fmtNum(e) + ' mm outside the space'); bad[n] = 1; }
      if (hit(b, rackBox())) { w.push(nm + ' overlaps the racks'); bad[n] = 1; }
      st.items.forEach(function (q, z) { if (z > n && hit(b, box(q))) { w.push(nm + ' overlaps ' + label(z).toLowerCase()); bad[n] = bad[z] = 1; } });
    });
    var o1 = st.items.filter(function (i) { return i.m && i.m !== 'dock' && out(box(i)); })[0];
    if (o1) w.push('ROOM');
    return [w, bad, o1 ? 1 : 0];
  }
  function label(n) { var k = st.items[n].k, same = st.items.filter(function (i) { return i.k === k; }); return KD[k].name + (same.length > 1 ? ' no. ' + (same.indexOf(st.items[n]) + 1) : ''); }
  function draw(live) {
    var u = view.u, c = svg.getBoundingClientRect(), s = '', W = warns(), i = st.items[sel], a = rackBox(), B = '#1F4FA3';
    svg.setAttribute('viewBox', [view.x, view.y, c.width * u, c.height * u].join(' '));
    s += '<rect x="0" y="' + -SW + '" width="' + SL + '" height="' + SW + '" fill="#fff" stroke="#262A27" stroke-width="' + 2 * u + '"/>' + racksSvg();
    st.items.forEach(function (q, n) {
      var b = box(q), on = n === sel, col = W[1][n] ? '#B7791F' : '#5F7A61', k = KD[q.k], ps = pt(q, k.body[0] - 230, 0);
      s += '<g class="g" data-n="' + n + '"><rect x="' + b[0] + '" y="' + -b[3] + '" width="' + (b[2] - b[0]) + '" height="' + (b[3] - b[1]) + '" fill="' + (W[1][n] ? '#FDF1DC' : '#E9F0E9') + '" stroke="' + col + '" stroke-width="' + (on ? 3 : 1.2) * u + '"/>' +
        '<g transform="translate(' + q.x + ' ' + -q.y + ') rotate(' + -q.r + ') scale(1 ' + (q.f ? 1 : -1) + ')"><path d="' + k.d + '" fill="none" stroke="#262A27" stroke-width="' + Math.max(8, .7 * u) + '"/></g>' +
        (q.k !== 'charger' ? '<circle cx="' + ps[0] + '" cy="' + -ps[1] + '" r="170" fill="' + col + '"/><circle cx="' + ps[0] + '" cy="' + -ps[1] + '" r="75" fill="#fff"/>' : '') + '</g>';
    });
    var yt = SW + 26 * u;
    if (st.x > 0) s += dim(0, yt, st.x, yt, fmtNum(st.x), B); if (SL - a[2] > 0) s += dim(a[2], yt, SL, yt, fmtNum(SL - a[2]), B);
    s += '<g class="g" data-n="rack" transform="translate(' + (st.x + ROW / 2) + ' ' + -yt + ')"><rect x="' + -62 * u + '" y="' + -13 * u + '" width="' + 124 * u + '" height="' + 26 * u + '" rx="' + 13 * u + '" fill="#475C4A"/><text y="' + 4.4 * u + '" font-size="' + 12.5 * u + '" font-weight="700" text-anchor="middle" fill="#fff">◀ Slide racks ▶</text></g>';
    if (i) {
      var b = box(i), g = gapRack(b), mx = (b[0] + b[2]) / 2, my = (b[1] + b[3]) / 2;
      if (g && g[1] > 0) { var gx = Math.max(b[0], a[0]) * .3 + Math.min(b[2], a[2]) * .7, inY = my > a[1] && my < a[3] ? my : Math.max(a[1], Math.min(a[3], my)); s += g[0] === 'below' ? dim(gx, a[1], gx, b[3], fmtNum(g[1]), B) : g[0] === 'above' ? dim(gx, a[3], gx, b[1], fmtNum(g[1]), B) : g[0] === 'right' ? dim(a[2], my, b[0], my, fmtNum(g[1]), B) : dim(b[2], my, a[0], my, fmtNum(g[1]), B); }
      if (b[0] > 0 && !(g && g[0] === 'right')) s += dim(0, my, b[0], my, fmtNum(b[0]), B);
      if (b[2] < SL && !(g && g[0] === 'left')) s += dim(b[2], my, SL, my, fmtNum(SL - b[2]), B);
      if (b[1] > 0 && !(g && g[0] === 'above')) s += dim(mx, 0, mx, b[1], fmtNum(b[1]), B);
      if (b[3] < SW && !(g && g[0] === 'below')) s += dim(mx, b[3], mx, SW, fmtNum(SW - b[3]), B);
    }
    svg.innerHTML = s;
    if (!live) { list(); }
    panel(W[0], live); $('[data-t="undo"]', o).disabled = !undo.length;
    clearTimeout(timer); timer = setTimeout(save, 400);
  }
  function thumb(k) { var b = KD[k].full, w = b[2] - b[0], h = b[3] - b[1], m = Math.max(w, h) * 1.08; return '<svg viewBox="' + [b[0] - (m - w) / 2, -b[3] - (m - h) / 2, m, m].join(' ') + '" aria-hidden="true"><path transform="scale(1 -1)" d="' + KD[k].d + '" fill="none" stroke="#262A27" stroke-width="' + m / 120 + '"/></svg>'; }
  function list() {
    var f = document.activeElement && document.activeElement.dataset.k;
    if (!shown) { L.innerHTML = '<h2>Click to add</h2>' + Object.keys(KD).map(function (k) { var b = KD[k].body; return '<button type="button" class="it" data-k="' + k + '">' + thumb(k) + '<div><b>' + esc(KD[k].name) + '</b><span>' + fmtNum(b[2] - b[0]) + ' × ' + fmtNum(b[3] - b[1]) + '</span></div><i></i></button>'; }).join(''); shown = true; }
    $$('.it', L).forEach(function (e) { var n = st.items.filter(function (i) { return i.k === e.dataset.k; }).length, c = $('i', e); c.textContent = n; c.style.display = n ? '' : 'none'; });
    if (f) { var x = $('[data-k="' + f + '"]', L); if (x) x.focus(); }
  }
  var ICON = { A: '<path d="M4 6h54v8H4z"/><path class="w" d="M10 24h26v10H10z"/><circle cx="5" cy="29" r="3"/>', B: '<path d="M4 4h54v8H4z"/><path class="w" d="M26 18h10v16H26z"/><circle cx="31" cy="37" r="3"/>', C: '<path d="M2 6h26v7H2zM2 27h26v7H2z"/><path class="w" d="M36 15h18v10H36z"/><circle cx="58" cy="20" r="3"/>', D: '<path d="M2 6h26v7H2zM2 27h26v7H2z"/><path class="w" d="M42 6h10v24H42z"/><circle cx="47" cy="35" r="3"/>' };
  function row(id, t, val, sub) { return '<div class="r"><span>' + t + (sub ? '<small>' + sub + '</small>' : '') + '</span><input inputmode="numeric" data-d="' + id + '" aria-label="' + t + '" value="' + fmtNum(val) + '"></div>'; }
  function counts() {
    var ch = st.items.filter(function (i) { return i.k === 'charger'; }).length, t2 = 0; st.items.forEach(function (i) { t2 += KD[i.k].carpet2; });
    return { ch: ch, ws: st.items.length - ch, t: [NB * NA + RU.carpet[0] * ch, t2, NB * NA + RU.carpet[1] * ch] };
  }
  function panel(w, live) {
    if (live && document.activeElement && R.contains(document.activeElement)) document.activeElement.blur();
    var i = st.items[sel], h = '', c = counts(), f = !live && document.activeElement && R.contains(document.activeElement) ? document.activeElement : null, id = f && (f.dataset.d ? '[data-d="' + f.dataset.d + '"]' : f.dataset.p ? '[data-p="' + f.dataset.p + '"]' : f.dataset.a ? '[data-a="' + f.dataset.a + '"]' : f.dataset.o ? '[data-o="' + f.dataset.o + '"]' : null);
    if (i) {
      var b = box(i), g = gapRack(b), ps = personSide(i), ws = i.k !== 'charger', wl = function (s) { return ws && ps === s ? 'behind the person' : ''; };
      h += '<h2>Selected: ' + esc(label(sel)) + '</h2>';
      if (ws) {
        h += '<div class="p">' + [['A', 'Beside racks'], ['B', 'Facing racks'], ['C', 'Facing aisles'], ['D', 'Across row ends']].map(function (p) { return '<button type="button" data-p="' + p[0] + '" class="' + (i.m === p[0] ? 'on' : '') + '" aria-pressed="' + (i.m === p[0]) + '"><svg viewBox="0 0 62 40" fill="#C3CAC4">' + ICON[p[0]].replace('class="w"', 'fill="#5F7A61"').replace('<circle', '<circle fill="#262A27"') + '</svg>' + p[1] + '</button>'; }).join('') + '</div>';
        var op = i.m === 'A' ? RU.side_par : i.m === 'B' ? RU.side_face : null;
        if (op) h += '<div class="o">' + op.map(function (q, n) { return '<button type="button" data-o="' + n + '" class="' + (g && Math.abs(g[1] - q[1]) < 1 ? 'on' : '') + '">' + q[0] + '<br>' + fmtNum(q[1]) + '</button>'; }).join('') + '</div>';
      }
      h += '<div class="o"><button type="button" data-a="rot">Rotate</button><button type="button" data-a="flip">Flip</button><button type="button" data-a="side">Other side</button><button type="button" data-a="del" class="x">Delete</button></div>';
      if (g) h += row('rack', 'To rack', g[1]); h += row('left', 'To left wall', b[0], wl('left')) + row('right', 'To right wall', SL - b[2], wl('right')) + row('top', 'To top wall', SW - b[3], wl('top')) + row('bottom', 'To bottom wall', b[1], wl('bottom'));
      var nb = near(sel); if (nb) h += '<div class="r"><span>To next workstation</span><b>' + fmtNum(nb) + '</b></div>';
      h += '<div style="height:12px"></div>';
    }
    h += '<h2>Racks</h2><div class="o"><button type="button" data-a="rl">Left</button><button type="button" data-a="rc">Centre</button><button type="button" data-a="rr">Right</button></div>' + row('rx', 'To left wall', st.x) + row('rr', 'To right wall', SL - st.x - ROW) + row('rw', 'To top wall', st.wall) + '<div class="r"><span>Free below the racks</span><b>' + fmtNum(bot()) + '</b></div>';
    h += '<div style="height:12px"></div><h2>Counted for the notes</h2>' + [['Workstations', c.ws], ['Charging stations', c.ch], ['Magic carpet type 1', c.t[0]], ['Magic carpet type 2', c.t[1]], ['Magic carpet type 3', c.t[2]]].map(function (r) { return '<div class="r"><span>' + r[0] + '</span><b>' + fmtNum(r[1]) + '</b></div>'; }).join('');
    var wt = (w.length > 4 ? '<div class="w">' + (w.length - 4) + ' more warnings, and</div>' : '') + w.slice(-4).map(function (t) { return t === 'ROOM' ? '<button type="button" class="btn" data-t="room">Make room (fewer racks)</button>' : '<div class="w">' + esc(t) + '</div>'; }).join(''), we = $('.ws', o); if (we.innerHTML !== wt) we.innerHTML = wt;
    var sc = R.scrollTop; R.innerHTML = h; R.scrollTop = sc; if (id) { var e = $(id, R); if (e) e.focus(); }
  }
  function makeRoom() {                                 // raises the length or width setback in the calc by what the workstations need, then places everything again
    var out1 = st.items.filter(function (i) { return i.m && i.m !== 'dock' && out(box(i)); }), end = out1.some(function (i) { return i.m === 'C' || i.m === 'D'; }), a = rackBox(), id = end ? '#f_setbackL' : '#f_setbackW', f = $(id), need = 0, right = false;
    if (!f) { toast('Raise the setback in the calc', true); return; }
    st.items.forEach(function (i) { var b = box(i), F = box(i, 'full'), c = i.m === 'C' || i.m === 'D'; if (!i.m || i.m === 'dock' || c !== end) return; if (end) { if (b[0] >= a[2] - 5) { right = true; need = Math.max(need, F[2] - a[2]); } else need = Math.max(need, a[0] - F[0]); } else need = Math.max(need, b[3] <= a[1] + 5 ? a[1] - F[1] : F[3] - a[3]); });
    need = Math.ceil((need + (end ? 0 : Math.max(0, st.wall - v.rackToWall))) / 100) * 100 + (end ? 600 : 0);                                             // at the row end: room for the person behind the workstation
    f.value = need; f.dispatchEvent(new Event('input', { bubbles: true })); f.dispatchEvent(new Event('change', { bubbles: true }));
    save(); if (!S.v || !(S.v.racksPerRow >= 1) || S.v.doubleRows < 0) { toast('The space is too small for racks and this workstation', true); return; }
    LAY.st.push = end ? (right ? 'left' : 'right') : ''; var was = NB * (2 + 2 * ND) * 1, nowN = S.v.racksPerRow * (2 + 2 * S.v.doubleRows);
    shut(true); openLayout(true); toast((end ? 'Length' : 'Width') + ' setback is now ' + fmtNum(need) + ' mm in the calc: ' + fmtNum(was) + ' rack bays became ' + fmtNum(nowN));
  }
  function near(n) {
    var b = box(st.items[n]), m = null; if (st.items[n].k === 'charger') return null;
    st.items.forEach(function (q, z) { if (z === n || q.k === 'charger') return; var c = box(q), h = Math.max(c[0] - b[2], b[0] - c[2]), w = Math.max(c[1] - b[3], b[1] - c[3]), d = h >= 0 && w < 0 ? h : w >= 0 && h < 0 ? w : null; if (d !== null && (m === null || d < m)) m = d; });
    return m;
  }

  /* ---- actions ---- */
  function turn(i, fn) { var b = box(i), cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2; fn(); b = box(i); i.x += Math.round(cx - (b[0] + b[2]) / 2); i.y += Math.round(cy - (b[1] + b[3]) / 2); i.m = ''; }
  function del() { keep(); st.items.splice(sel, 1); sel = -1; draw(); }
  function doUndo() { if (!undo.length) return; st = JSON.parse(undo.pop()); if (sel >= st.items.length) sel = -1; draw(); }
  L.onclick = function (e) { var b = e.target.closest('[data-k]'); if (b && KD) add(b.dataset.k); };
  R.onclick = function (e) {
    var b = e.target.closest('button'), i = st.items[sel], d; if (!b) return; d = b.dataset;
    if (d.a === 'del') return del(); keep();
    if (d.p) place(i, d.p, 0, 0); else if (d.o) place(i, i.m, Number(d.o), i.s);
    else if (d.a === 'rot') turn(i, function () { i.r = (i.r + 90) % 360; }); else if (d.a === 'flip') turn(i, function () { i.f ^= 1; });
    else if (d.a === 'side') { if (i.k === 'charger') dock(i, !i.s); else if (i.m) place(i, i.m, i.o, !i.s); else { undo.pop(); toast('Pick one of the four positions first', true); return; } }
    else if (d.a) slide(d.a === 'rl' ? 0 : d.a === 'rr' ? SL - ROW : (SL - ROW) / 2, st.wall);
    refit(); draw();
  };
  R.addEventListener('change', function (e) {
    var d = e.target.dataset.d, n = Number(e.target.value.replace(/[, ]/g, '')), i = st.items[sel], b, a; if (!d) return;
    if (e.target.value.trim() === '' || !Number.isInteger(n) || Math.abs(n) > 1e6) { toast('Enter a whole number in mm', true); draw(); return; }
    keep();
    if (d === 'rx') slide(n, st.wall); else if (d === 'rr') slide(SL - ROW - n, st.wall); else if (d === 'rw') slide(st.x, n);
    else { b = box(i); a = gapRack(b); if (d === 'left') i.x += n - b[0]; else if (d === 'right') i.x += SL - n - b[2]; else if (d === 'bottom') i.y += n - b[1]; else if (d === 'top') i.y += SW - n - b[3]; else if (a) { if (a[0] === 'below') i.y += a[1] - n; else if (a[0] === 'above') i.y += n - a[1]; else if (a[0] === 'right') i.x += n - a[1]; else i.x += a[1] - n; } }
    draw();
  });
  function onKey(e) {
    if ($('.overlay') || !KD || /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return;
    var i = st.items[sel], s = e.shiftKey ? 100 : 10, m = { ArrowLeft: [-s, 0], ArrowRight: [s, 0], ArrowUp: [0, s], ArrowDown: [0, -s] }[e.key];
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); doUndo(); }
    else if (e.key === 'Escape' && i) { sel = -1; draw(); } else if (i && m) { e.preventDefault(); keep(); i.x += m[0]; i.y += m[1]; draw(); }
    else if (i && (e.key === 'Delete' || e.key === 'Backspace')) { e.preventDefault(); del(); }
  }
  function zoom(k, x, y) { var c = svg.getBoundingClientRect(); x = x === undefined ? c.width / 2 : x - c.left; y = y === undefined ? c.height / 2 : y - c.top; var u = Math.max(.5, Math.min(400, view.u * k)); view.x += x * (view.u - u); view.y += y * (view.u - u); view.u = u; auto = false; draw(true); }
  svg.addEventListener('wheel', function (e) { if (!KD) return; e.preventDefault(); zoom(e.deltaY > 0 ? 1.15 : 1 / 1.15, e.clientX, e.clientY); }, { passive: false });
  svg.addEventListener('pointerdown', function (e) {
    if (!KD || e.button) return; if (document.activeElement && document.activeElement !== document.body) document.activeElement.blur();
    var g = e.target.closest('[data-n]'), n = g ? g.dataset.n : null, x0 = e.clientX, y0 = e.clientY, i = null, s0, moved = false, before = JSON.stringify(st);
    if (n === 'rack') s0 = [st.x, 0]; else if (n !== null) { sel = Number(n); i = st.items[sel]; s0 = [i.x, i.y]; } else s0 = [view.x, view.y];
    svg.setPointerCapture(e.pointerId); if (i) draw();
    function mv(q) {
      var dx = q.clientX - x0, dy = q.clientY - y0; if (!moved && Math.hypot(dx, dy) < 4) return; moved = true;
      if (n === 'rack') slide(Math.round((s0[0] + dx * view.u) / 10) * 10, st.wall);
      else if (i) {
        i.x = s0[0] + Math.round(dx * view.u / 10) * 10; i.y = s0[1] - Math.round(dy * view.u / 10) * 10;
        var b = box(i), a = rackBox(), t = 7 * view.u, g = gapRack(b), std = i.k === 'charger' ? [0] : RU.side_par.concat(RU.side_face).map(function (z) { return z[1]; }).concat(RU.end_face);
        [[-b[0], 0], [SL - b[2], 0], [0, -b[1]], [0, SW - b[3]]].forEach(function (z) { if (Math.abs(z[0] + z[1]) < t) { i.x += z[0]; i.y += z[1]; } });     // stick to walls and to the standard distances
        if (g) std.some(function (z) { var d = g[1] - z; if (Math.abs(d) >= t) return false; if (g[0] === 'below') i.y += d; else if (g[0] === 'above') i.y -= d; else if (g[0] === 'right') i.x -= d; else i.x += d; return true; });
      } else { auto = false; view.x = s0[0] - dx * view.u; view.y = s0[1] - dy * view.u; }
      draw(true);
    }
    function up() { svg.removeEventListener('pointermove', mv); svg.removeEventListener('pointerup', up); svg.removeEventListener('pointercancel', up); if (moved && n !== null) { undo.push(before); } else if (!moved && n === null) sel = -1; draw(); }
    svg.addEventListener('pointermove', mv); svg.addEventListener('pointerup', up); svg.addEventListener('pointercancel', up);
  });
  o.addEventListener('click', function (e) {
    var b = e.target.closest('[data-t]'); if (!b) return; var t = b.dataset.t;
    if (t === 'undo') doUndo(); else if (t === 'room') makeRoom(); else if (t === 'in') zoom(1 / 1.3); else if (t === 'out') zoom(1.3); else if (t === 'fit') { auto = true; fit(); draw(); } else if (t === 'back') history.back();
    else if (t === 'next') { save(); var c = counts(); openDrawing({ rackX: st.x, rackToWall: st.wall, chargers: c.ch, workstations: c.ws, carpets: c.t, items: st.items.map(function (i) { return { k: i.k, x: i.x, y: i.y, r: i.r, f: i.f ? 1 : 0, b: box(i) }; }) }, warns()[0].length - warns()[2]); }
  });
  drawGetFiles().then(layShapes).then(function (j) { RU = j; KD = j.kinds; $('.load', o).remove(); st.items = st.items.filter(function (i) { return KD[i.k]; }); $('[data-t="next"]', o).disabled = false; if (redo) { if (redo === 'left') st.x = 0; else if (redo === 'right') st.x = SL - ROW; st.items.forEach(function (i) { i.wait = 1; }); st.items.forEach(function (i) { delete i.wait; if (i.m === 'dock') dock(i, i.s); else if (i.m) place(i, i.m, i.o, i.s); }); }
    fit(); draw(); })
    .catch(function (e) { var l = $('.load', o); if (l) l.textContent = e.message; });
}
