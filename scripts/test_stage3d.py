"""FX.stage3d check and benchmark on a CPU runner: no page errors, same t = same pixels, ms per frame, contact sheet.
Usage: LIBS_DIR=<node_modules with three> python scripts/test_stage3d.py [page] [out_dir]"""
import io, os, pathlib, shutil, sys, tempfile, time

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
GL = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]


def main():
    page_path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else HERE.parent / "examples/ad-vela.html")
    out = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else os.environ.get("CLAUDE_OUT", "."))
    tmp = pathlib.Path(tempfile.mkdtemp())
    (tmp / "lib").mkdir()
    libs = pathlib.Path(os.environ["LIBS_DIR"])
    shutil.copy(libs / "three/build/three.min.js", tmp / "lib/three.js")
    shutil.copy(HERE / "fx-stage3d.js", tmp / "lib/fx-stage3d.js")
    shutil.copy(page_path, tmp / "p.html")
    times = [0.3, 1.3, 2.0, 3.6, 4.5, 5.9, 6.7, 7.4, 9.0]
    with sync_playwright() as p:
        br = p.chromium.launch(args=GL)
        pg = br.new_page(viewport={"width": 1920, "height": 1080})
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)[:300]))
        pg.goto(f"file://{tmp}/p.html")
        pg.evaluate("() => document.fonts.ready.then(() => true)")

        def shot(t):
            pg.evaluate("t => seek(t)", t)
            return pg.screenshot(type="png")

        start = time.time()
        frames = [shot(t) for t in times]
        ms = (time.time() - start) * 1000 / len(times)
        assert not errors, errors
        assert shot(times[3]) == frames[3], "same t gave different pixels"
        br.close()
    sheet = Image.new("RGB", (1920, 1080))
    for i, data in enumerate(frames):
        sheet.paste(Image.open(io.BytesIO(data)).convert("RGB").resize((640, 360)), ((i % 3) * 640, (i // 3) * 360))
    sheet.save(out / "sheet.jpg", quality=88)
    print(f"PASS stage3d: pure, {ms:.0f} ms/frame at 1920x1080 (60 fps 9 s = {ms * 540 / 1000:.0f} s single browser)")


if __name__ == "__main__":
    main()
