"""End-to-end check of 3D models, HDR, footage and window.READY through the REAL render pipelines.
Run in the render image (needs chromium, ffmpeg, LIBS_DIR): python3 scripts/test_visual_inputs.py
Fixtures are generated here (no downloads): a frame-numbered clip, an animated textured GLB, a multi-file glTF, an HDR."""
import base64, gzip, hashlib, json, os, pathlib, shutil, struct, subprocess, sys, tempfile, time, zlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_html as rh  # noqa: E402
import render_stages as rs  # noqa: E402
import page_ready  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

results = []


def check(name, ok, info=""):
    results.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(info)) if info != "" else ""), flush=True)


def png(w, h, rgb):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    raw = b"".join(b"\0" + bytes(rgb) * w for _ in range(h))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def fixtures(folder):
    folder.mkdir(parents=True, exist_ok=True)
    # clip: 60 frames at 30 fps; the frame number is written as 8 black/white bars (bit 0 on the left)
    bars = "if(gt(mod(floor(N/pow(2,floor(X/(W/8)))),2),0),235,16)"
    src = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:size=320x180:rate=30:duration=2",
           "-vf", f"format=yuv420p,geq=lum='{bars}':cb=128:cr=128"]
    subprocess.run(src + ["-c:v", "libvpx-vp9", "-b:v", "1M", str(folder / "clip.webm")], check=True)
    subprocess.run(src + ["-c:v", "libx264", "-pix_fmt", "yuv420p", str(folder / "clip.mp4")], check=True)
    # model.glb: a textured quad that slides in x from -2 to 2 over 4 s, padded to ~8 MB so that loading takes a while
    pos = struct.pack("<12f", -.6, -.6, 0, .6, -.6, 0, .6, .6, 0, -.6, .6, 0)
    uv = struct.pack("<8f", 0, 1, 1, 1, 1, 0, 0, 0)
    idx = struct.pack("<6H", 0, 1, 2, 0, 2, 3)
    times = struct.pack("<2f", 0, 4)
    move = struct.pack("<6f", -2, 1.2, 0, 2, 1.2, 0)
    image = png(16, 16, (230, 20, 20))
    blob, views = b"", []
    for data in (pos, uv, idx, times, move, image, bytes(8_000_000)):
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
        blob += data + b"\0" * (-len(data) % 4)
    doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": "quad"}],
           "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "TEXCOORD_0": 1}, "indices": 2, "material": 0}]}],
           "materials": [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0}, "emissiveFactor": [1, 1, 1],
                          "emissiveTexture": {"index": 0}, "doubleSided": True}],
           "textures": [{"source": 0}], "images": [{"bufferView": 5, "mimeType": "image/png"}],
           "animations": [{"samplers": [{"input": 3, "output": 4}], "channels": [{"sampler": 0, "target": {"node": 0, "path": "translation"}}]}],
           "buffers": [{"byteLength": len(blob)}], "bufferViews": views,
           "accessors": [{"bufferView": 0, "componentType": 5126, "count": 4, "type": "VEC3", "min": [-.6, -.6, 0], "max": [.6, .6, 0]},
                         {"bufferView": 1, "componentType": 5126, "count": 4, "type": "VEC2"},
                         {"bufferView": 2, "componentType": 5123, "count": 6, "type": "SCALAR"},
                         {"bufferView": 3, "componentType": 5126, "count": 2, "type": "SCALAR", "min": [0], "max": [4]},
                         {"bufferView": 4, "componentType": 5126, "count": 2, "type": "VEC3"}]}
    js = json.dumps(doc).encode()
    js += b" " * (-len(js) % 4)
    (folder / "model.glb").write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(blob)) +
                                       struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(blob), 0x004E4942) + blob)
    # multi-file glTF (the Poly Haven shape): the .gltf points into a sub-folder, but assets have flat names
    (folder / "ext.bin").write_bytes(pos)
    (folder / "ext.gltf").write_text(json.dumps({
        "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "translation": [0, -5, 0]}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}], "buffers": [{"byteLength": len(pos), "uri": "bin/ext.bin"}],
        "bufferViews": [{"buffer": 0, "byteLength": len(pos)}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": 4, "type": "VEC3", "min": [-.6, -.6, 0], "max": [.6, .6, 0]}]}))
    (folder / "sky.hdr").write_bytes(b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y 4 +X 4\n" + bytes((128, 128, 160, 129)) * 16)


ASSETS = ["clip.webm", "clip.mp4", "model.glb", "ext.gltf", "ext.bin", "sky.hdr"]

PAGE = """<!doctype html><html><head><style>body{margin:0;background:#000}canvas{display:block;position:absolute;left:0}</style></head><body>
<canvas id="gl" width="640" height="180" style="top:0"></canvas><canvas id="v" width="320" height="180" style="top:180px"></canvas>
<script src="lib/fx-stage3d.js"></script><script src="lib/fx-clip.js"></script>
<script type="module">
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RGBELoader} from 'three/addons/loaders/RGBELoader.js';
window.THREE = THREE;
window.DURATION = 4;
window.CHECKS = [];  // nothing acts here; the gate wants it declared on 3D pages
const S = FX.stage3d(document.getElementById('gl'), {width: 640, height: 180, background: '#000000'});
const clip = FX.clip('assets/' + (window.CLIP_NAME || 'clip.webm'));
const state = window.state = {meshes: 0, multi: 0, hdr: 0, mixer: null};
const models = new GLTFLoader().loadAsync('assets/model.glb').then((g) => {
  S.scene.add(g.scene);
  state.mixer = new THREE.AnimationMixer(g.scene);
  state.mixer.clipAction(g.animations[0]).play();
  g.scene.traverse((o) => o.isMesh && state.meshes++);
});
const manager = new THREE.LoadingManager();
manager.setURLModifier((u) => (u.startsWith('blob:') || u.startsWith('data:') ? u : 'assets/' + u.split('/').pop()));
const multi = new GLTFLoader(manager).loadAsync('assets/ext.gltf').then((g) => { g.scene.traverse((o) => o.isMesh && state.multi++); });
const sky = new RGBELoader().loadAsync('assets/sky.hdr').then((tex) => {
  tex.mapping = THREE.EquirectangularReflectionMapping;
  S.scene.environment = tex;
  state.hdr = tex.image.width;
});
window.READY = [models, multi, sky, clip.ready];
window.seek = async (t) => {
  if (state.mixer) state.mixer.setTime(Math.min(t, 3.999));
  S.cam([{t: 0, pos: [0, 1.2, 7], look: [0, 1.2, 0]}], t);
  S.render();
  await clip.draw(document.getElementById('v'), t, window.CLIP_OPTS || {loop: true});
};
</script></body></html>"""

READ_BARS = """() => { const g = document.getElementById('v').getContext('2d'); let n = 0;
  for (let i = 0; i < 8; i++) if (g.getImageData(40 * i + 20, 90, 1, 1).data[0] > 128) n |= 1 << i; return n; }"""


def bits(path, frame):
    """(clip frame number, centre x of the red quad or -1) of one frame of the finished video."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-vf", f"select=eq(n\\,{frame})", "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
    a = np.frombuffer(raw, dtype=np.uint8).reshape(360, 640, 3).astype(int)
    number = sum(1 << i for i in range(8) if a[270, 40 * i + 20, 0] > 128)
    red = (a[:180, :, 0] > 120) & (a[:180, :, 1] < 80)
    xs = np.nonzero(red)[1]
    return number, float(xs.mean()) if len(xs) > 50 else -1.0


def video_ok(label, path, frames=(0, 1, 31, 59, 60, 74, 75, 76, 101, 119)):
    got = [bits(path, n) for n in frames]
    check(f"{label}: footage frame is exact (across chunk edge 75 and the loop at 60)", [g[0] for g in got] == [n % 60 for n in frames],
          [g[0] for g in got])
    xs = [g[1] for g in got]
    check(f"{label}: textured GLB is in every frame and moves right", all(x > 0 for x in xs) and xs == sorted(xs) and xs[-1] - xs[0] > 100,
          [round(x) for x in xs])


def spec_env(folder):
    spec = {"html": PAGE, "voiceover": [], "voice": "en-US-AriaNeural", "engine": "edge", "rate": 0, "sfx": [], "draft": True,
            "preview": False, "preview_times": [], "width": 640, "height": 360, "fps": 30, "music": "none", "music_volume": 0.35,
            "assets": [{"name": n, "url": f"https://fixtures.invalid/{n}"} for n in ASSETS]}
    os.environ["HTML_PAYLOAD"] = base64.b64encode(gzip.compress(json.dumps(spec).encode())).decode()
    rh.download = lambda url, path: shutil.copy(folder / url.rsplit("/", 1)[1], path)  # only the download is faked


def main():
    tmp = pathlib.Path(tempfile.mkdtemp())
    fx = tmp / "fx"
    fixtures(fx)
    libs = {"lib/toolbox.js": HERE / "toolbox.js", **rh.extra_libs()}
    html = rh.inject(PAGE, [])

    def open_page(browser, page_html=html):
        context = browser.new_context(viewport={"width": 640, "height": 360})
        context.route("**/*", rs.make_route(page_html, {k: str(v) for k, v in libs.items()}, fx, set(ASSETS)))
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)[:200]))
        page.goto(rh.ORIGIN, wait_until="load")
        return page, errors

    with sync_playwright() as p:
        for label, args in (("without GL flags", []), ("with GL flags", rh.GL_ARGS)):
            b = p.chromium.launch(args=args)
            ok = b.new_page().evaluate("() => !!document.createElement('canvas').getContext('webgl2')")
            print(f"INFO webgl2 {label}: {ok}")
            b.close()
        browser = p.chromium.launch(args=rh.GL_ARGS)
        page, errors = open_page(browser)
        early = page.evaluate("window.state ? window.state.meshes : null")
        check("baseline: without the READY wait the model is not there yet", early == 0, early)
        page_ready.wait_ready(page)
        state = page.evaluate("[state.meshes, state.multi, state.hdr]")
        check("READY: GLB, multi-file glTF (flat asset names) and HDR are loaded", state == [1, 1, 4] and not errors, [state, errors])

        for name, js in (("rejects", "window.READY = Promise.reject(new Error('boom'))"),
                         ("times out", "window.READY = new Promise(() => {})")):
            plain, _ = open_page(browser, "<html></html>")
            plain.evaluate("() => { " + js + "; }")
            try:
                page_ready.wait_ready(plain, 500)
                check(f"READY that {name} fails the render", False)
            except Exception as error:
                check(f"READY that {name} fails the render", "window.READY failed" in str(error), str(error).splitlines()[0][:110])
        plain, _ = open_page(browser, "<html></html>")
        page_ready.wait_ready(plain, 500)
        check("no READY: nothing changes", True)
        plain, _ = open_page(browser, "<html><body><div id=t>A much longer headline that must wrap inside the box</div></body></html>")
        plain.add_script_tag(path=str(HERE / "toolbox.js"))
        big, small, none = plain.evaluate("""() => { const el = document.getElementById('t');
            const run = (o) => ({ ...FX.fitText(el, o), sw: el.scrollWidth, oh: el.offsetHeight });
            return [run({ w: 500, h: 300 }), run({ w: 200, h: 100 }), run({ w: 40, h: 10 })]; }""")
        check("fitText: text stays inside the box, smaller box gives smaller type",
              big["fits"] and big["sw"] <= 500 and big["oh"] <= 300 and small["fits"] and small["size"] < big["size"], [big, small])
        check("fitText: reports when even the smallest size does not fit", not none["fits"], none)
        browser.close()

        def shots(order, name="clip.webm", opts=None, times=(0, 7 / 30, 0.5, 1.0, 59 / 30, 2.1, 3.3)):
            b = p.chromium.launch(args=rh.GL_ARGS)
            setup = f"<script>window.CLIP_NAME='{name}';window.CLIP_OPTS={json.dumps(opts or {'loop': True})}</script>"
            q, errs = open_page(b, rh.inject(setup + PAGE.replace("<!doctype html>", ""), []))
            page_ready.wait_ready(q)
            out, start = {}, time.time()
            for i in order:
                q.evaluate("t => seek(t)", times[i])
                out[i] = (q.evaluate(READ_BARS), hashlib.sha1(q.screenshot(type="png")).hexdigest())
            ms = (time.time() - start) * 1000 / len(order)
            b.close()
            return [out[i] for i in range(len(times))], times, ms, errs

        for name in ("clip.webm", "clip.mp4"):
            a, times, ms, errs = shots([0, 1, 2, 3, 4, 5, 6], name)
            c, _, _, _ = shots([4, 1, 6, 0, 5, 2, 3], name)
            check(f"{name}: exact frame at exact frame times", [x[0] for x in a] == [int(t * 30 + 0.02) % 60 for t in times], [x[0] for x in a])
            check(f"{name}: same t = same pixels (two browsers, other order), no errors", a == c and not errs, f"{ms:.0f} ms/frame 640x360")
        a, times, _, _ = shots(range(7), opts={"at": 1, "from": 0.5, "rate": 0.5})
        want = [int((0.5 + max(0, t - 1) * 0.5) * 30 + 0.02) for t in times]
        check("clip at/from/rate", [x[0] for x in a] == want, [[x[0] for x in a], want])

    os.chdir(tmp)
    for label in ("single runner", "sharded stages"):
        shutil.rmtree(rh.OUT, ignore_errors=True)
        spec_env(fx)
        start = time.time()
        if label == "single runner":
            rh.main()
        else:
            rh.OUT.mkdir()
            rs.stage_timeline()
            rs.stage_frames(0, 1)
            rs.stage_final()
        print(f"INFO {label}: {time.time() - start:.0f} s for 4 s of 640x360 at 30 fps")
        video_ok(label, rh.OUT / "video.mp4")

    print(f"\n{sum(results)}/{len(results)} passed")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":  # render_frames starts worker processes that import this file again
    main()
