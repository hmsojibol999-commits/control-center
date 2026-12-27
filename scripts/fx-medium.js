/* FX.medium: draw the SAME polygon scene in different real media (not colour filters). Seek-pure: seeded noise, no clocks.
Load: <script src="lib/fx-medium.js"></script>
const m = FX.medium(canvas, 'paper'|'pixel'|'blueprint'|'chalk', {bg, ink, cell, seed}); m.draw(shapes, p, boil)
chalk: colours are '#rrggbb' (dark fills stay board colour with a chalk outline); p = draw-on 0..1; boil = whole number, e.g. floor(t*8), re-jitters lines.
shape = {pts:[[x,y],...], fill, z (paper height), open (stroke only), w, dim (blueprint label), dimUp (label above)}; p = blueprint draw-on 0..1.
Helpers: FX.medium.ellipse(cx,cy,rx,ry,n), .box(x,y,w,h), .move(shape,dx,dy,rot,px,py), .step(t,fps) for stepped motion. */
(function () {
  const FX = (window.FX = window.FX || {});
  const rnd = (i, s) => { const v = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return v - Math.floor(v); };
  const trace = (g, pts, open) => { g.beginPath(); pts.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); if (!open) g.closePath(); };
  const shade = (hex, k) => '#' + [1, 3, 5].map((i) => Math.round(Math.min(255, parseInt(hex.slice(i, i + 2), 16) * k)).toString(16).padStart(2, '0')).join('');

  /* paper: edge cut by hand (small seeded wobble every few px) */
  function cut(pts, seed, open) {
    const out = [], n = pts.length - (open ? 1 : 0);
    for (let i = 0, k = 0; i < n; i++) {
      const a = pts[i], b = pts[(i + 1) % pts.length], len = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, parts = Math.max(1, Math.round(len / 14));
      for (let j = 0; j < parts; j++, k++) {
        const o = (rnd(k, seed) - 0.5) * 4, u = j / parts;
        out.push([a[0] + (b[0] - a[0]) * u - ((b[1] - a[1]) / len) * o, a[1] + (b[1] - a[1]) * u + ((b[0] - a[0]) / len) * o]);
      }
    }
    if (open) out.push(pts[pts.length - 1]);
    return out;
  }

  FX.medium = function (canvas, kind, o) {
    o = o || {};
    const g = canvas.getContext('2d'), W = canvas.width, H = canvas.height, seed = o.seed || 1, cell = o.cell || 8;
    const grain = document.createElement('canvas'); grain.width = grain.height = 256;
    const gg = grain.getContext('2d');
    for (let i = 0; i < 5200; i++) {
      gg.fillStyle = i % 2 ? 'rgba(255,255,255,.22)' : 'rgba(60,40,20,.16)';
      gg.fillRect(rnd(i, seed) * 256, rnd(i, seed + 1) * 256, 1 + rnd(i, seed + 2) * 3, 1);
    }
    const low = document.createElement('canvas'); low.width = Math.ceil(W / cell); low.height = Math.ceil(H / cell);
    const lg = low.getContext('2d');

    function paper(shapes) {
      g.fillStyle = o.bg || '#e9dcc3'; g.fillRect(0, 0, W, H);
      shapes.forEach((s, i) => {
        const pts = cut(s.pts, seed + i, s.open), z = s.z === undefined ? 1 : s.z;
        g.save();
        g.shadowColor = 'rgba(40,22,8,.35)'; g.shadowBlur = 3 + z * 5; g.shadowOffsetX = z * 3; g.shadowOffsetY = z * 6;
        trace(g, pts, s.open);
        if (s.open) { g.strokeStyle = s.fill; g.lineWidth = s.w || 8; g.lineCap = 'round'; g.stroke(); }
        else { g.fillStyle = s.fill; g.fill(); g.shadowColor = 'transparent'; g.clip(); g.fillStyle = g.createPattern(grain, 'repeat'); g.fillRect(0, 0, W, H); trace(g, pts); g.strokeStyle = 'rgba(255,250,235,.55)'; g.lineWidth = 3; g.stroke(); }
        g.restore();
      });
    }

    function line(a, b, color) {
      let x = Math.round(a[0]), y = Math.round(a[1]);
      const x1 = Math.round(b[0]), y1 = Math.round(b[1]), dx = Math.abs(x1 - x), dy = -Math.abs(y1 - y), sx = x < x1 ? 1 : -1, sy = y < y1 ? 1 : -1;
      let e = dx + dy;
      lg.fillStyle = color;
      for (let n = 0; n < 2000; n++) {
        lg.fillRect(x, y, 1, 1);
        if (x === x1 && y === y1) break;
        const e2 = 2 * e;
        if (e2 >= dy) { e += dy; x += sx; }
        if (e2 <= dx) { e += dx; y += sy; }
      }
    }

    /* pixel: own scanline rasteriser (hard edges), 1 px outline, checker shading on the lower third */
    function pixel(shapes) {
      lg.fillStyle = o.bg || '#26233f'; lg.fillRect(0, 0, low.width, low.height);
      shapes.forEach((s) => {
        const pts = s.pts.map((p) => [p[0] / cell, p[1] / cell]);
        if (!s.open) {
          const ys = pts.map((p) => p[1]), top = Math.floor(Math.min(...ys)), bot = Math.ceil(Math.max(...ys)), dark = shade(s.fill, 0.72);
          for (let y = top; y <= bot; y++) {
            const xs = [];
            pts.forEach((a, i) => { const b = pts[(i + 1) % pts.length], c = y + 0.5; if ((a[1] <= c) !== (b[1] <= c)) xs.push(a[0] + ((c - a[1]) / (b[1] - a[1])) * (b[0] - a[0])); });
            xs.sort((a, b) => a - b);
            for (let i = 0; i + 1 < xs.length; i += 2) for (let x = Math.round(xs[i]); x < Math.round(xs[i + 1]); x++) {
              lg.fillStyle = y > bot - (bot - top) / 3 && (x + y) % 2 ? dark : s.fill;
              lg.fillRect(x, y, 1, 1);
            }
          }
        }
        for (let i = 0; i < pts.length - (s.open ? 1 : 0); i++) line(pts[i], pts[(i + 1) % pts.length], s.open ? s.fill : shade(s.fill, 0.4));
      });
      g.imageSmoothingEnabled = false;
      g.drawImage(low, 0, 0, low.width * cell, low.height * cell);
    }

    /* blueprint: grid, outlines that draw themselves in order, dimension lines */
    function blueprint(shapes, p) {
      g.fillStyle = o.bg || '#123a6b'; g.fillRect(0, 0, W, H);
      for (let v = 0; v <= Math.max(W, H); v += 30) {
        g.fillStyle = v % 150 ? 'rgba(190,220,255,.09)' : 'rgba(190,220,255,.22)';
        g.fillRect(v, 0, 1, H); g.fillRect(0, v, W, 1);
      }
      const ink = o.ink || '#dcecff';
      g.strokeStyle = g.fillStyle = ink; g.lineJoin = 'round'; g.font = '20px "JetBrains Mono", monospace'; g.textAlign = 'center';
      const labels = [];
      shapes.forEach((s, i) => {
        const k = Math.min(1, Math.max(0, (p === undefined ? 1 : p) * (shapes.length + 3) - i) / 3);
        if (!k) return;
        const pts = s.open ? s.pts : s.pts.concat([s.pts[0]]);
        let len = 0;
        for (let j = 1; j < pts.length; j++) len += Math.hypot(pts[j][0] - pts[j - 1][0], pts[j][1] - pts[j - 1][1]);
        /* draftsman's occlusion: a finished solid hides what is behind it */
        if (!s.open && k === 1) { trace(g, pts, true); g.fillStyle = o.bg || '#123a6b'; g.fill(); g.fillStyle = ink; }
        g.setLineDash([len * k, len + 1]); g.lineWidth = 2.5; trace(g, pts, true); g.stroke(); g.setLineDash([]);
        if (s.dim && k === 1) {
          const xs = pts.map((q) => q[0]), x0 = Math.min(...xs), x1 = Math.max(...xs), ys = pts.map((q) => q[1]), y = s.dimUp ? Math.min(...ys) - 22 : Math.max(...ys) + 26;
          g.lineWidth = 1; trace(g, [[x0, y - 9], [x0, y + 9], [x0, y], [x1, y], [x1, y - 9], [x1, y + 9]], true); g.stroke();
          labels.push([s.dim, (x0 + x1) / 2, s.dimUp ? y - 14 : y + 26]);
        }
      });
      /* text last, on a backing box, so no later line crosses it */
      labels.forEach(([text, x, y]) => {
        const w = g.measureText(text).width + 12;
        g.fillStyle = o.bg || '#123a6b'; g.fillRect(x - w / 2, y - 19, w, 26);
        g.fillStyle = ink; g.fillText(text, x, y);
      });
    }

    /* chalk: blackboard, hand-jittered outlines and hatched colour, grain eaten out of the chalk layer only */
    let layer, speck;
    function chalk(shapes, p, boil) {
      if (!layer) {
        layer = document.createElement('canvas'); layer.width = W; layer.height = H;
        speck = document.createElement('canvas'); speck.width = speck.height = 256;
        const s = speck.getContext('2d'); s.fillStyle = 'rgba(0,0,0,.75)';
        for (let i = 0; i < 7000; i++) s.fillRect(rnd(i, seed + 3) * 256, rnd(i, seed + 4) * 256, 1 + rnd(i, seed + 5) * 1.6, 1 + rnd(i, seed + 6) * 1.6);
      }
      const board = o.bg || '#1f332c', c = layer.getContext('2d');
      g.fillStyle = board; g.fillRect(0, 0, W, H);
      for (let i = 0; i < 14; i++) {
        const x = rnd(i, seed + 7) * W, y = rnd(i, seed + 8) * H, r = 80 + rnd(i, seed + 9) * 190, smear = g.createRadialGradient(0, 0, 0, 0, 0, r);
        smear.addColorStop(0, 'rgba(220,232,222,.07)'); smear.addColorStop(1, 'rgba(220,232,222,0)');
        g.save(); g.translate(x, y); g.rotate((rnd(i, seed + 10) - 0.5) * 0.7); g.scale(1.5, 0.3); g.fillStyle = smear; g.fillRect(-r, -r, r * 2, r * 2); g.restore();
      }
      c.clearRect(0, 0, W, H); c.lineCap = c.lineJoin = 'round';
      shapes.forEach((s, i) => {
        const k = Math.min(1, Math.max(0, (p === undefined ? 1 : p) * (shapes.length + 3) - i) / 3);
        if (!k) return;
        const base = seed * 97 + i * 13 + (boil || 0) * 7919, rgb = [1, 3, 5].map((j) => parseInt(s.fill.slice(j, j + 2), 16));
        const dark = rgb[0] * 0.3 + rgb[1] * 0.59 + rgb[2] * 0.11 < 70;
        const ink = dark ? '#e8ece4' : 'rgb(' + rgb.map((v) => Math.round(v + (255 - v) * 0.35)).join(',') + ')';
        if (!s.open) {
          c.globalCompositeOperation = 'destination-out'; c.globalAlpha = k; trace(c, s.pts); c.fillStyle = '#000'; c.fill(); c.globalCompositeOperation = 'source-over'; c.globalAlpha = 1;
          if (!dark) {
            const xs = s.pts.map((q) => q[0]), ys = s.pts.map((q) => q[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), h = y1 - y0, n = Math.ceil((x1 - x0 + h) / 9);
            c.save(); trace(c, s.pts); c.clip(); c.strokeStyle = ink; c.lineWidth = 4.5; c.globalAlpha = 0.6;
            for (let j = 0; j < n * k; j++) {
              const x = x0 - h + j * 9 + (rnd(j, base) - 0.5) * 5;
              c.beginPath(); c.moveTo(x, y1 + 4); c.lineTo(x + h + (rnd(j, base + 1) - 0.5) * 9, y0 - 4); c.stroke();
            }
            c.restore();
          }
        }
        for (let pass = 0; pass < 2; pass++) {
          const pts = cut(s.pts, base + pass * 31, s.open), ring = s.open ? pts : pts.concat([pts[0]]);
          let len = 0;
          for (let j = 1; j < ring.length; j++) len += Math.hypot(ring[j][0] - ring[j - 1][0], ring[j][1] - ring[j - 1][1]);
          c.strokeStyle = ink; c.globalAlpha = pass ? 0.55 : 0.95; c.lineWidth = (s.w || 5) * (pass ? 0.6 : 1);
          c.setLineDash([len * k, len + 1]); trace(c, pts, s.open); c.stroke(); c.setLineDash([]);
        }
        c.globalAlpha = 1;
      });
      c.globalCompositeOperation = 'destination-out'; c.fillStyle = c.createPattern(speck, 'repeat'); c.fillRect(0, 0, W, H);
      c.globalCompositeOperation = 'source-over';
      g.drawImage(layer, 0, 0);
    }

    return { draw: (shapes, p, boil) => ({ paper, pixel, blueprint, chalk })[kind](shapes, p, boil) };
  };
  FX.medium.ellipse = (cx, cy, rx, ry, n) => Array.from({ length: n || 36 }, (_, i) => { const a = (i / (n || 36)) * Math.PI * 2; return [cx + Math.cos(a) * rx, cy + Math.sin(a) * ry]; });
  FX.medium.box = (x, y, w, h) => [[x, y], [x + w, y], [x + w, y + h], [x, y + h]];
  FX.medium.move = (s, dx, dy, rot, px, py) => {
    const c = Math.cos(rot || 0), n = Math.sin(rot || 0);
    return Object.assign({}, s, { pts: s.pts.map(([x, y]) => [(x - (px || 0)) * c - (y - (py || 0)) * n + (px || 0) + dx, (x - (px || 0)) * n + (y - (py || 0)) * c + (py || 0) + dy]) });
  };
  FX.medium.step = (t, fps) => Math.floor(t * (fps || 12)) / (fps || 12);
})();
