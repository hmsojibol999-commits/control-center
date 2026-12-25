"""Visual gate: run the page's own checks BEFORE the video; a failed check stops the full render.

A page declares window.CHECKS = [{name, at: [seconds], test: () => true | 'what is wrong'}].
Tests can use CHECK.pos / CHECK.touch / CHECK.facing on three.js objects (world space).
A 3D page must declare window.CHECKS ([] only when nothing acts or could intersect).
It proves only what the page declares; it does not judge looks.
"""
import re

USES_3D = re.compile(r"""from\s+['"]three|lib/three|lib/fx-(stage3d|world)""")
DECLARED = "() => Array.isArray(window.CHECKS)"

HELPERS = """() => {
  const pos = (o) => { o.updateWorldMatrix(true, false); const e = o.matrixWorld.elements; return [e[12], e[13], e[14]]; };
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const bounds = (o) => {  // world axis-aligned box of every mesh under o
    const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
    o.updateWorldMatrix(true, true);
    o.traverse((c) => {
      if (!c.geometry) return;
      c.geometry.computeBoundingBox();
      const b = c.geometry.boundingBox, e = c.matrixWorld.elements;
      for (let k = 0; k < 8; k++) {
        const p = [k & 1 ? b.max.x : b.min.x, k & 2 ? b.max.y : b.min.y, k & 4 ? b.max.z : b.min.z];
        for (let a = 0; a < 3; a++) {
          const v = e[a] * p[0] + e[a + 4] * p[1] + e[a + 8] * p[2] + e[a + 12];
          lo[a] = Math.min(lo[a], v); hi[a] = Math.max(hi[a], v);
        }
      }
    });
    return [lo, hi];
  };
  window.CHECK = {
    pos,
    apart(a, b, allow = 0.02) {  // boxes, so use it on compact solid parts
      const [al, ah] = bounds(a), [bl, bh] = bounds(b);
      const depth = Math.min(...[0, 1, 2].map((i) => Math.min(ah[i], bh[i]) - Math.max(al[i], bl[i])));
      return depth <= allow ? true : `overlap ${depth.toFixed(2)} (allowed ${allow})`;
    },
    touch(a, b, max = 0.1) {
      const d = Math.hypot(...sub(pos(a), pos(b)));
      return d <= max ? true : `gap ${d.toFixed(2)} (max ${max})`;
    },
    facing(o, target, maxDeg = 30) {  // +z is the front; compared on the ground plane
      const from = pos(o), m = o.matrixWorld.elements, to = sub(pos(target), from);
      const len = Math.hypot(m[8], m[10]) * Math.hypot(to[0], to[2]);
      if (!len) return 'facing cannot be measured';
      const deg = Math.acos(Math.max(-1, Math.min(1, (m[8] * to[0] + m[10] * to[2]) / len))) * 180 / Math.PI;
      return deg <= maxDeg ? true : `faces ${deg.toFixed(0)} deg away (max ${maxDeg})`;
    },
  };
}"""

LIST = """() => (Array.isArray(window.CHECKS) ? window.CHECKS : []).map((c) => ({
  name: String((c && c.name) || 'check'),
  at: c && typeof c.test === 'function' ? [].concat(c.at).filter((t) => typeof t === 'number') : []}))"""

EVAL = """async (i) => {
  try { const r = await window.CHECKS[i].test(); return r === true ? null : (typeof r === 'string' ? r : 'failed'); }
  catch (e) { return 'check crashed: ' + String(e).slice(0, 120); }
}"""


def run(page, seek, duration, html=""):
    """-> (fails, moments). seek(t) draws the frame at t."""
    page.evaluate(HELPERS)
    # the renderer's own importmap names lib/three in EVERY page: it says nothing about what the page uses
    html = re.sub(r'<script type="importmap">.*?</script>', "", html, flags=re.S)
    fails, moments = [], []
    if USES_3D.search(html) and not page.evaluate(DECLARED):
        fails.append("3D page without window.CHECKS (add contact/facing/apart checks for each action)")
    for i, check in enumerate(page.evaluate(LIST)):
        if not check["at"]:
            fails.append(f"{check['name']}: needs test() and at (seconds)")
        for at in check["at"]:
            if not 0 <= at < duration:
                fails.append(f"{check['name']}: {at:.2f}s is outside the video")
                continue
            moments.append(at)
            seek(at)
            wrong = page.evaluate(EVAL, i)
            if wrong:
                fails.append(f"{check['name']} at {at:.2f}s: {wrong}")
    return fails, sorted(set(moments))


def line(fails, moments):
    if fails:
        return "VISUAL GATE FAIL: " + "; ".join(fails[:8])
    if not moments:
        return "visual gate: NO CHECKS declared (contact/facing not verified; add window.CHECKS for every action)"
    return f"visual gate: {len(moments)} moments passed (looks are not judged: view the frames)"
