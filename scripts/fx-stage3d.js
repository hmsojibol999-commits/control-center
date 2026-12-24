/* FX.stage3d: real 3D (WebGL, PBR, studio reflections, soft shadows) as a pure function of t. Use for hero/product scenes;
FX.d3 stays for light work. Load: <script src="lib/three.js"></script><script src="lib/fx-stage3d.js"></script>
const s = FX.stage3d(canvas, {width, height, dpr, background, exposure, softboxes});
s.add(mesh); s.roundedBox(w,h,d,r,mat); s.lathe([[r,y],...],mat); s.mat('metal'|'satin'|'matte'|'gloss'|'glow', color, extra);
s.floor(y, opacity); s.cam(keys, t) with keys [{t,pos,look,fov,shift:[x,y]}] (shift = fraction of frame); s.render().
No clocks, no Math.random: move objects from t only. Defaults are neutral on purpose: set softboxes, keyColor, ambient and
materials for each project's own identity. */
(function () {
  const FX = (window.FX = window.FX || {});
  const ease = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
  const mix = (a, b, p) => (Array.isArray(a) ? a.map((v, i) => v + (b[i] - v) * p) : a + (b - a) * p);

  /* Pure keyframe lookup: eased between neighbours, held outside the range. */
  function track(keys, t, name, fallback) {
    const k = keys.filter((key) => key[name] !== undefined);
    if (!k.length) return fallback;
    if (t <= k[0].t) return k[0][name];
    for (let i = 1; i < k.length; i++) {
      if (t <= k[i].t) return mix(k[i - 1][name], k[i][name], ease((t - k[i - 1].t) / (k[i].t - k[i - 1].t)));
    }
    return k[k.length - 1][name];
  }

  FX.stage3d = function (canvas, o) {
    const T = window.THREE;
    if (!T) throw new Error('FX.stage3d needs <script src="lib/three.js">');
    o = o || {};
    const width = o.width || innerWidth, height = o.height || innerHeight;
    const renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: !o.background, preserveDrawingBuffer: true });
    renderer.setPixelRatio(o.dpr || 1);
    renderer.setSize(width, height, false);
    canvas.style.width = width + 'px';
    canvas.style.height = height + 'px';
    renderer.outputColorSpace = T.SRGBColorSpace;
    renderer.toneMapping = T.ACESFilmicToneMapping;
    renderer.toneMappingExposure = o.exposure || 1;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = T.PCFSoftShadowMap;

    const scene = new T.Scene();
    if (o.background) scene.background = new T.Color(o.background);
    const camera = new T.PerspectiveCamera(30, width / height, 0.1, 200);

    /* Studio reflections without image files: glowing panels baked into an environment map. */
    const room = new T.Scene();
    room.background = new T.Color(o.ambient || '#15171a');
    const boxes = o.softboxes || [
      { pos: [-6, 4, 3], size: [3, 9], color: '#ffffff', power: 5 },
      { pos: [7, 2, -2], size: [1.2, 9], color: '#ffffff', power: 7 },
      { pos: [0, 9, 0], size: [8, 8], color: '#ffffff', power: 2 },
    ];
    for (const b of boxes) {
      const panel = new T.Mesh(new T.PlaneGeometry(b.size[0], b.size[1]),
        new T.MeshBasicMaterial({ color: new T.Color(b.color).multiplyScalar(b.power), side: T.DoubleSide }));
      panel.position.set(...b.pos);
      panel.lookAt(0, 0, 0);
      room.add(panel);
    }
    const pmrem = new T.PMREMGenerator(renderer);
    scene.environment = pmrem.fromScene(room, 0.02).texture;
    pmrem.dispose();

    const key = new T.DirectionalLight(o.keyColor || '#ffffff', o.key === undefined ? 2.2 : o.key);
    key.position.set(-4, 8, 5);
    key.castShadow = true;
    key.shadow.mapSize.set(1024, 1024);
    key.shadow.radius = 6;
    Object.assign(key.shadow.camera, { left: -6, right: 6, top: 6, bottom: -6 });
    scene.add(key);

    const add = (mesh) => {
      mesh.traverse((m) => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } });
      scene.add(mesh);
      return mesh;
    };
    const presets = {
      metal: { metalness: 1, roughness: 0.24 },
      satin: { metalness: 0.7, roughness: 0.42 },
      matte: { metalness: 0, roughness: 0.85 },
      gloss: { metalness: 0.1, roughness: 0.08, clearcoat: 1 },
      glow: { metalness: 0, roughness: 0.5 },
    };
    const mat = (kind, color, extra) => {
      const p = Object.assign({ color }, presets[kind] || presets.satin, extra);
      if (kind === 'glow') Object.assign(p, { emissive: new T.Color(color), emissiveIntensity: (extra && extra.emissiveIntensity) || 2 });
      return new T.MeshPhysicalMaterial(p);
    };

    return {
      THREE: T, scene, camera, renderer, key, add, mat,
      roundedBox(w, h, d, r, material) {
        const s = new T.Shape(), x = w / 2 - r, y = h / 2 - r;
        s.absarc(x, y, r, 0, Math.PI / 2); s.absarc(-x, y, r, Math.PI / 2, Math.PI);
        s.absarc(-x, -y, r, Math.PI, 1.5 * Math.PI); s.absarc(x, -y, r, 1.5 * Math.PI, 2 * Math.PI);
        const bevel = Math.min(r, d / 4);
        const g = new T.ExtrudeGeometry(s, { depth: d - 2 * bevel, bevelThickness: bevel, bevelSize: bevel, bevelOffset: -bevel, bevelSegments: 5, curveSegments: 16 });
        g.center();
        return new T.Mesh(g, material);
      },
      lathe(points, material, segments) {
        return new T.Mesh(new T.LatheGeometry(points.map((p) => new T.Vector2(p[0], p[1])), segments || 96), material);
      },
      floor(y, opacity) {
        const f = new T.Mesh(new T.PlaneGeometry(60, 60), new T.ShadowMaterial({ opacity: opacity === undefined ? 0.45 : opacity }));
        f.rotation.x = -Math.PI / 2;
        f.position.y = y || 0;
        f.receiveShadow = true;
        scene.add(f);
        return f;
      },
      cam(keys, t) {
        camera.position.set(...track(keys, t, 'pos', [0, 2, 10]));
        camera.lookAt(...track(keys, t, 'look', [0, 0, 0]));
        camera.fov = track(keys, t, 'fov', 30);
        const [sx, sy] = track(keys, t, 'shift', [0, 0]);
        camera.setViewOffset(width, height, -sx * width, -sy * height, width, height);
        camera.updateProjectionMatrix();
      },
      render() { renderer.render(scene, camera); },
    };
  };
  FX.stage3d.track = track;
})();
