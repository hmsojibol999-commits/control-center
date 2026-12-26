"""FX.model browser test: outward closed tube, no cracks after deform, input kept, seeded = repeatable, renders.
Usage: LIBS_DIR=<node_modules with three> python3 scripts/test_fx_model.py [out_dir]"""
import os, pathlib, shutil, sys, tempfile

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
GL = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
PAGE = """<!doctype html><body style="margin:0;background:#10131a"><canvas id=c></canvas>
<script src="lib/three.js"></script><script src="lib/fx-stage3d.js"></script><script src="lib/fx-model.js"></script><script>
const s = FX.stage3d(c, {width: 960, height: 540, background: '#10131a'}), m = FX.model(THREE);
const tube = m.sweep([[-4,0,0],[-2,1.5,0],[0,0,0]], {radius: (u) => 0.5 * (1 - u) + 0.1});
const ball = new THREE.SphereGeometry(1, 48, 32), before = Array.from(ball.attributes.position.array);
const rock = m.deform(ball, {amp: 0.25, seed: 7});
const star = m.bevel([[0,1],[0.3,0.3],[1,0.2],[0.4,-0.2],[0.6,-1],[0,-0.5],[-0.6,-1],[-0.4,-0.2],[-1,0.2],[-0.3,0.3]], {depth: 0.5, bevel: 0.08});
s.add(new THREE.Mesh(tube, s.mat('satin', '#e0663c')));
const r = new THREE.Mesh(rock, s.mat('matte', '#7d8aa0')); r.position.set(1.6, 0, 0); s.add(r);
const k = new THREE.Mesh(star, s.mat('metal', '#e8c35a')); k.position.set(3.9, 0, 0); s.add(k);
const bits = m.scatter(new THREE.BoxGeometry(0.2,0.2,0.2), s.mat('gloss', '#3fbf9b'), 40, {seed: 3, area: [9, 4], y: -1.6, scale: [0.5, 1.5]});
s.add(bits);
window.seek = (t) => { s.cam([{t: 0, pos: [0, 2.5, 11], look: [0, 0, 0], fov: 40}], t); s.render(); };
window.probe = () => {
  const volume = (g) => { const p = g.attributes.position, ix = g.index; let v = 0; const a = new THREE.Vector3(), b = a.clone(), d = a.clone();
    for (let i = 0; i < ix.count; i += 3) { a.fromBufferAttribute(p, ix.getX(i)); b.fromBufferAttribute(p, ix.getX(i+1)); d.fromBufferAttribute(p, ix.getX(i+2)); v += a.dot(b.cross(d)) / 6; }
    return v; };
  const cracks = () => { const a = ball.attributes.position, b = rock.attributes.position, seen = new Map(); let bad = 0;
    for (let i = 0; i < a.count; i++) { const key = [a.getX(i), a.getY(i), a.getZ(i)].map((v) => v.toFixed(4)).join(), val = [b.getX(i), b.getY(i), b.getZ(i)];
      const old = seen.get(key); if (old && Math.hypot(val[0]-old[0], val[1]-old[1], val[2]-old[2]) > 1e-3) bad++; seen.set(key, val); }
    return bad; };
  const again = m.deform(ball, {amp: 0.25, seed: 7}).attributes.position.array;
  return {volume: volume(tube), cracks: cracks(), kept: before.every((v, i) => v === ball.attributes.position.array[i]),
    same: again.every((v, i) => v === rock.attributes.position.array[i]), count: bits.count};
};
</script>"""


def main():
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("CLAUDE_OUT", "."))
    tmp = pathlib.Path(tempfile.mkdtemp())
    (tmp / "lib").mkdir()
    shutil.copy(pathlib.Path(os.environ["LIBS_DIR"]) / "three/build/three.min.js", tmp / "lib/three.js")
    for name in ("fx-stage3d.js", "fx-model.js"):
        shutil.copy(HERE / name, tmp / "lib" / name)
    (tmp / "p.html").write_text(PAGE)
    with sync_playwright() as p:
        br = p.chromium.launch(args=GL)
        pg = br.new_page(viewport={"width": 960, "height": 540})
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)[:300]))
        pg.goto(f"file://{tmp}/p.html")
        pg.evaluate("() => seek(0)")
        assert not errors, errors
        result = pg.evaluate("() => probe()")
        print(result)
        assert result["volume"] > 0 and result["cracks"] == 0 and result["kept"] and result["same"] and result["count"] == 40
        pg.screenshot(path=str(out / "model.jpg"), type="jpeg", quality=90)
        br.close()
    print("PASS fx-model")


if __name__ == "__main__":
    main()
