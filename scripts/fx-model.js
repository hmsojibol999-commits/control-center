/* FX.model: procedural 3D shapes, pure functions of their inputs (seek-pure: seeded noise only, no clocks).
Load: <script src="lib/three.js"></script><script src="lib/fx-model.js"></script>   const m = FX.model(THREE);
m.sweep([[x,y,z],...], {radius: 0.2 or (u)=>r, segments, radial, caps}) -> tube along a smooth curve, tapered if radius is a function.
m.array(geo, mat, n, (obj, i) => {...}) -> InstancedMesh; set obj.position / rotation / scale.
m.scatter(geo, mat, n, {seed, area:[w,d], y, scale:[min,max]}) -> InstancedMesh spread on a flat area, random yaw.
m.deform(geo, {amp, freq, seed, shift:[x,y,z]}) -> NEW displaced geometry (input kept; move shift from t to animate).
m.bevel([[x,y],...], {depth, bevel, segments}) -> centred extrusion with rounded edges. No CSG. */
(function () {
  const FX = (window.FX = window.FX || {});
  const hash = (x, y, z, s) => {
    let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(z, 1274126177) ^ Math.imul(s, 1103515245);
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  };
  const lerp = (a, b, p) => a + (b - a) * p;
  const fade = (p) => p * p * (3 - 2 * p);
  function noise(x, y, z, seed) {
    const X = Math.floor(x), Y = Math.floor(y), Z = Math.floor(z), u = fade(x - X), v = fade(y - Y), w = fade(z - Z);
    const at = (i, j, k) => hash(X + i, Y + j, Z + k, seed);
    const face = (k) => lerp(lerp(at(0, 0, k), at(1, 0, k), u), lerp(at(0, 1, k), at(1, 1, k), u), v);
    return lerp(face(0), face(1), w) * 2 - 1;
  }

  FX.model = function (T) {
    T = T || window.THREE;
    if (!T) throw new Error('FX.model needs <script src="lib/three.js">');

    function sweep(points, o) {
      o = o || {};
      const curve = new T.CatmullRomCurve3(points.map((p) => new T.Vector3(...p)));
      const n = o.segments || 96, m = o.radial || 24;
      const radius = typeof o.radius === 'function' ? o.radius : () => (o.radius === undefined ? 0.2 : o.radius);
      const frames = curve.computeFrenetFrames(n, false);
      const pos = [], index = [], rings = [];
      for (let i = 0; i <= n; i++) {
        const c = curve.getPointAt(i / n), r = radius(i / n), ring = [];
        for (let j = 0; j <= m; j++) {
          const a = ((j % m) / m) * Math.PI * 2, cos = -Math.cos(a), sin = Math.sin(a);
          const N = frames.normals[i], B = frames.binormals[i];
          ring.push([c.x + r * (cos * N.x + sin * B.x), c.y + r * (cos * N.y + sin * B.y), c.z + r * (cos * N.z + sin * B.z)]);
        }
        rings.push(ring);
        ring.forEach((p) => pos.push(...p));
      }
      for (let i = 1; i <= n; i++) {
        for (let j = 1; j <= m; j++) {
          const a = (i - 1) * (m + 1) + j - 1, b = i * (m + 1) + j - 1;
          index.push(a, b, a + 1, b, b + 1, a + 1);
        }
      }
      if (o.caps !== false) {
        for (const end of [0, n]) {
          const start = pos.length / 3, c = curve.getPointAt(end / n);
          pos.push(c.x, c.y, c.z);
          rings[end].forEach((p) => pos.push(...p));
          for (let j = 1; j <= m; j++) {
            if (end === 0) index.push(start, start + j, start + j + 1);
            else index.push(start, start + j + 1, start + j);
          }
        }
      }
      const g = new T.BufferGeometry();
      g.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
      g.setIndex(index);
      g.computeVertexNormals();
      return g;
    }

    function array(geo, mat, n, place) {
      const mesh = new T.InstancedMesh(geo, mat, n), obj = new T.Object3D();
      for (let i = 0; i < n; i++) {
        obj.position.set(0, 0, 0); obj.rotation.set(0, 0, 0); obj.scale.set(1, 1, 1);
        place(obj, i);
        obj.updateMatrix();
        mesh.setMatrixAt(i, obj.matrix);
      }
      mesh.instanceMatrix.needsUpdate = true;
      return mesh;
    }

    function scatter(geo, mat, n, o) {
      o = o || {};
      const seed = o.seed || 1, [w, d] = o.area || [10, 10], [lo, hi] = o.scale || [1, 1];
      return array(geo, mat, n, (obj, i) => {
        obj.position.set((hash(i, 1, 0, seed) - 0.5) * w, o.y || 0, (hash(i, 2, 0, seed) - 0.5) * d);
        obj.rotation.y = hash(i, 3, 0, seed) * Math.PI * 2;
        obj.scale.setScalar(lerp(lo, hi, hash(i, 4, 0, seed)));
      });
    }

    /* Offset depends on the position only, so vertices that share a spot (seams, box corners) stay together. */
    function deform(geo, o) {
      o = o || {};
      const amp = o.amp === undefined ? 0.1 : o.amp, freq = o.freq || 2, seed = o.seed || 1, [sx, sy, sz] = o.shift || [0, 0, 0];
      const g = geo.clone(), p = g.attributes.position;
      for (let i = 0; i < p.count; i++) {
        const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
        const d = [0, 1, 2].map((k) => amp * noise(x * freq + sx, y * freq + sy, z * freq + sz, seed + k * 101));
        p.setXYZ(i, x + d[0], y + d[1], z + d[2]);
      }
      g.computeVertexNormals();
      return g;
    }

    function bevel(points, o) {
      o = o || {};
      const depth = o.depth || 0.4, b = Math.min(o.bevel === undefined ? 0.05 : o.bevel, depth / 2);
      const shape = new T.Shape(points.map((p) => new T.Vector2(p[0], p[1])));
      const g = new T.ExtrudeGeometry(shape, { depth: depth - 2 * b, bevelEnabled: b > 0, bevelThickness: b, bevelSize: b,
        bevelOffset: -b, bevelSegments: o.segments || 4 });
      g.center();
      return g;
    }

    return { sweep, array, scatter, deform, bevel };
  };
  FX.model.noise = noise;
})();
