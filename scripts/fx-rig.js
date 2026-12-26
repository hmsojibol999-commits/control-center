/* FX.rig: motion helpers as pure functions of t (plain numbers, no THREE, no state between frames).
Load: <script src="lib/fx-rig.js"></script>. For arms and legs (two-bone IK) use FX.act.reach, lib/fx-act.js.
FX.rig.timeline([['in',1],['turn',2,-0.5]])(t) -> {in:0..1, turn:0..1}; third number = gap after the previous step (negative overlaps).
FX.rig.path([[x,y,z],...], {closed})(u) -> {pos, dir} at constant speed, u 0..1 along a smooth curve.
FX.rig.gear(angle, teeth, drivenTeeth) -> angle of the meshed gear (opposite direction).
FX.rig.crank(angle, r, rod) -> {pin:[x,y], slider} slider-crank linkage (needs rod > r).
FX.rig.spring(target, t, {freq, damping, settle}) -> value that follows target(t) late, with overshoot (secondary motion). */
(function () {
  const FX = (window.FX = window.FX || {});
  const clamp = (v) => Math.max(0, Math.min(1, v));

  function timeline(steps) {
    let end = 0;
    const spans = steps.map(([name, dur, gap = 0]) => {
      const at = end + gap;
      end = at + dur;
      return { name, at, dur };
    });
    return (t) => Object.fromEntries(spans.map((s) => [s.name, s.dur > 0 ? clamp((t - s.at) / s.dur) : +(t >= s.at)]));
  }

  function path(points, o = {}) {
    const n = points.length, closed = !!o.closed, segs = closed ? n : n - 1;
    const get = (i) => {
      if (closed) return points[(i + n) % n];
      if (i < 0) return points[0].map((v, k) => 2 * v - points[1][k]);  // mirrored end points
      if (i >= n) return points[n - 1].map((v, k) => 2 * v - points[n - 2][k]);
      return points[i];
    };
    const gapOf = (a, b) => Math.max(1e-6, Math.sqrt(Math.hypot(...b.map((v, k) => v - a[k]))));  // centripetal: no loops or backtracking
    const curve = (s) => {
      const i = Math.min(segs - 1, Math.floor(s)), p = s - i;
      const [a, b, c, d] = [get(i - 1), get(i), get(i + 1), get(i + 2)];
      const u = gapOf(a, b), v = gapOf(b, c), w = gapOf(c, d);
      return b.map((x, k) => {
        const m1 = v * ((x - a[k]) / u - (c[k] - a[k]) / (u + v) + (c[k] - x) / v);
        const m2 = v * ((c[k] - x) / v - (d[k] - x) / (v + w) + (d[k] - c[k]) / w);
        return x + m1 * p + (3 * (c[k] - x) - 2 * m1 - m2) * p * p + (2 * (x - c[k]) + m1 + m2) * p * p * p;
      });
    };
    const table = [curve(0)], length = [0];
    for (let i = 1; i <= segs * 100; i++) {
      table.push(curve(i / 100));
      length.push(length[i - 1] + Math.hypot(...table[i].map((v, k) => v - table[i - 1][k])));
    }
    const total = length[length.length - 1];
    return (u) => {
      const want = clamp(u) * total;
      let lo = 1, hi = length.length - 1;
      while (lo < hi) {
        const mid = (lo + hi) >> 1;
        if (length[mid] < want) lo = mid + 1; else hi = mid;
      }
      const a = table[lo - 1], b = table[lo], step = length[lo] - length[lo - 1], p = step ? (want - length[lo - 1]) / step : 0;
      const size = Math.hypot(...b.map((v, k) => v - a[k])) || 1;
      return { pos: a.map((v, k) => v + (b[k] - v) * p), dir: b.map((v, k) => (v - a[k]) / size) };
    };
  }

  const gear = (angle, teeth, driven) => -angle * teeth / driven;

  function crank(angle, r, rod) {
    const x = r * Math.cos(angle), y = r * Math.sin(angle);
    return { pin: [x, y], slider: x + Math.sqrt(rod * rod - y * y) };
  }

  /* Damped spring replayed from a little before t on a fixed time grid, so the answer depends only on t. */
  function spring(target, t, o = {}) {
    const w = (o.freq || 2) * Math.PI * 2, z = o.damping === undefined ? 0.35 : o.damping, settle = o.settle || 3, dt = 1 / 240;
    let at = Math.floor((t - settle) / dt) * dt, x = target(Math.max(0, at)), v = 0;
    while (at < t - 1e-9) {
      const h = Math.min(dt, t - at);
      v += (w * w * (target(Math.max(0, at + h)) - x) - 2 * z * w * v) * h;
      x += v * h;
      at += h;
    }
    return x;
  }

  FX.rig = { timeline, path, gear, crank, spring };
})();
