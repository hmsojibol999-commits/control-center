/* FX.look: rich defaults so a first pass is not plain. Helpers, not templates. Seek-pure: seeded noise only.
Load: <script src="lib/fx-look.js"></script> (3D also lib/three.js, lib/fx-stage3d.js).
const S = FX.stage3d(canvas, {width, height, dpr: 1.5, ...FX.look.studio('product')});   // product|night|day|warm
const L = FX.look(THREE, S);
L.mat('leather'|'fabric'|'grille'|'brushed'|'plastic'|'paint'|'rubber'|'wood'|'stone'|'ceramic', color, extra)
L.tex('grain'|'holes'|'brushed'|'weave'|'wood', [rx, ry]) texture. L.base(y, {radius, color, glow}) grounded stand with a glow ring.
2D: FX.look.backdrop(canvas, t, {colors: [centre, edge, accent], seed}) layered moving background with grain. */
(function () {
  const FX = (window.FX = window.FX || {});
  const rnd = (n) => { const v = Math.sin(n * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); };
  const box = (x, y, z, sx, sy, color, power) => ({ pos: [x, y, z], size: [sx, sy], color, power });
  const STUDIOS = {
    product: { key: 2, keyColor: '#fff4e6', ambient: '#2b3540', softboxes: [box(-6, 4, 3, 3, 9, '#ffffff', 5), box(7, 2, -2, 1.2, 9, '#ffd2a1', 7), box(0, 9, 0, 8, 8, '#dfe9ff', 2), box(-4, 3, -6, 1, 9, '#cfe8ff', 6)] },
    night: { key: 1.4, keyColor: '#9db8ff', ambient: '#1a2444', softboxes: [box(-7, 5, -4, 4, 8, '#6f8fe0', 3), box(6, 2, 4, 2, 5, '#ffb070', 1.5), box(0, 9, 0, 8, 8, '#8fa6e8', 1)] },
    day: { key: 2.8, keyColor: '#fff2dc', ambient: '#8a94a0', softboxes: [box(-6, 6, 4, 6, 8, '#ffffff', 3), box(7, 3, -3, 2, 8, '#cfe0ff', 4), box(0, 10, 0, 12, 12, '#e8f0ff', 2)] },
    warm: { key: 2.4, keyColor: '#ffd9a8', ambient: '#4a3a38', softboxes: [box(-6, 3, 3, 3, 8, '#ffd0a0', 5), box(7, 4, -4, 1.5, 9, '#ff9a66', 5), box(0, 9, 0, 8, 8, '#fff0e0', 1.5)] },
  };

  function canvas(size) { const c = document.createElement('canvas'); c.width = c.height = size; return c; }
  const grey = (v) => 'rgb(' + v + ',' + v + ',' + v + ')';
  const DRAW = {
    grain(g, n) { g.fillStyle = grey(128); g.fillRect(0, 0, n, n); for (let i = 0; i < 2600; i++) { g.fillStyle = grey(60 + Math.floor(rnd(i + 7) * 150)); g.beginPath(); g.arc(rnd(i + 100) * n, rnd(i + 5000) * n, 1 + rnd(i + 9000) * 2.6, 0, 7); g.fill(); } },
    holes(g, n) { g.fillStyle = '#fff'; g.fillRect(0, 0, n, n); g.fillStyle = '#333'; const s = n / 16; for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { g.beginPath(); g.arc((x + (y % 2 ? 0.75 : 0.25)) * s, (y + 0.5) * s, s * 0.3, 0, 7); g.fill(); } },
    brushed(g, n) { for (let y = 0; y < n; y++) { g.fillStyle = grey(95 + Math.floor(rnd(y + 31) * 70)); g.fillRect(0, y, n, 1); } },
    weave(g, n) { const s = n / 32; for (let y = 0; y < 32; y++) for (let x = 0; x < 32; x++) { g.fillStyle = grey((x + y) % 2 ? 175 : 85); g.fillRect(x * s, y * s, s, s); g.fillStyle = grey(128); g.fillRect(x * s, y * s, (x + y) % 2 ? s : 2, (x + y) % 2 ? 2 : s); } },
    wood(g, n) { g.fillStyle = grey(200); g.fillRect(0, 0, n, n); for (let i = 0; i < 90; i++) { g.strokeStyle = grey(110 + Math.floor(rnd(i + 3) * 80)); g.lineWidth = 1 + rnd(i + 40) * 4; const x = rnd(i + 90) * n; g.beginPath(); g.moveTo(x, 0); g.bezierCurveTo(x + rnd(i) * 30 - 15, n / 3, x + rnd(i + 1) * 30 - 15, (2 * n) / 3, x, n); g.stroke(); } },
  };

  FX.look = function (THREE, stage) {
    const T = THREE || window.THREE;
    if (!T) throw new Error('FX.look needs <script src="lib/three.js">');
    function tex(kind, repeat) {
      const c = canvas(512);
      (DRAW[kind] || DRAW.grain)(c.getContext('2d'), 512);
      const t = new T.CanvasTexture(c);
      t.wrapS = t.wrapT = T.RepeatWrapping;
      t.repeat.set(...(repeat || [2, 2]));
      t.anisotropy = 8;
      return t;
    }
    const RECIPES = {
      leather: ['grain', { roughness: 0.55, clearcoat: 0.25, clearcoatRoughness: 0.45 }, 2.2],
      fabric: ['weave', { roughness: 0.9 }, 2],
      grille: ['holes', { metalness: 0.85, roughness: 0.34 }, 3, true],
      brushed: ['brushed', { metalness: 1, roughness: 0.3 }, 0.6],
      plastic: ['grain', { roughness: 0.38, clearcoat: 0.4 }, 0.35],
      paint: ['grain', { roughness: 0.25, metalness: 0.3, clearcoat: 1, clearcoatRoughness: 0.08 }, 0.15],
      rubber: ['grain', { roughness: 0.85 }, 1.4],
      wood: ['wood', { roughness: 0.55, clearcoat: 0.3 }, 1, true],
      stone: ['grain', { roughness: 0.92 }, 5],
      ceramic: ['grain', { roughness: 0.12, clearcoat: 1 }, 0.1],
    };
    function mat(name, color, extra) {
      const [kind, props, bump, mapped] = RECIPES[name] || RECIPES.plastic;
      const t = tex(kind);
      const p = Object.assign({ color: color || '#b8bec6', bumpMap: t, bumpScale: bump }, props);
      if (mapped) p.map = t;
      return new T.MeshPhysicalMaterial(Object.assign(p, extra));
    }
    function base(y, o) {
      o = o || {};
      const r = o.radius || 1.8, g = new T.Group();
      const profile = [[0, -0.3], [r * 0.96, -0.3], [r, -0.26], [r, -0.06], [r * 0.97, -0.01], [r * 0.93, 0], [0, 0]];
      const disc = new T.Mesh(new T.LatheGeometry(profile.map((p) => new T.Vector2(p[0], p[1])), 128), mat('brushed', o.color || '#2a333d', { roughness: 0.34 }));
      const ring = new T.Mesh(new T.TorusGeometry(r * 0.88, 0.016, 12, 160), new T.MeshBasicMaterial({ color: o.glow || '#ff7a3d' }));
      ring.rotation.x = Math.PI / 2;
      ring.position.y = 0.012;
      disc.receiveShadow = true;
      g.add(disc, ring);
      g.position.y = y || 0;
      if (stage) stage.scene.add(g);
      return g;
    }
    return { tex, mat, base };
  };

  FX.look.studio = (name) => JSON.parse(JSON.stringify(STUDIOS[name] || STUDIOS.product));

  let grainTile = null;
  FX.look.backdrop = function (el, t, o) {
    o = o || {};
    const g = el.getContext('2d'), w = el.width, h = el.height, seed = o.seed || 1;
    const [centre, edge, accent] = o.colors || ['#2c4b5e', '#05090e', '#ff7a3d'];
    const back = g.createRadialGradient(w / 2, h * 0.44, 0, w / 2, h * 0.44, Math.hypot(w, h) * 0.6);
    back.addColorStop(0, centre);
    back.addColorStop(1, edge);
    g.globalAlpha = 1;
    g.fillStyle = back;
    g.fillRect(0, 0, w, h);
    for (let i = 0; i < 14; i++) {  // soft lights at different depths, slow drift
      const depth = 0.3 + rnd(i + seed) * 0.7, r = w * 0.05 + w * 0.16 * rnd(i + seed + 20);
      const x = rnd(i + seed + 40) * w + Math.sin(t * 0.25 * depth + i) * w * 0.06;
      const y = rnd(i + seed + 60) * h + Math.cos(t * 0.2 * depth + i * 2) * h * 0.04;
      const soft = g.createRadialGradient(x, y, 0, x, y, r);
      soft.addColorStop(0, i % 4 ? centre : accent);
      soft.addColorStop(1, 'rgba(0,0,0,0)');
      g.globalAlpha = 0.12 + 0.18 * depth;
      g.fillStyle = soft;
      g.fillRect(x - r, y - r, r * 2, r * 2);
    }
    if (!grainTile) { grainTile = canvas(256); DRAW.grain(grainTile.getContext('2d'), 256); }
    g.globalAlpha = 0.05;
    g.fillStyle = g.createPattern(grainTile, 'repeat');
    g.fillRect(0, 0, w, h);
    g.globalAlpha = 1;
  };
})();
