"""Run visual_qa on repo video pages to find false alarms (task A3). Stub voice timings, no real speech.
Usage (render image): python3 scripts/visual_qa_baseline.py OUT_DIR page.html..."""
import io, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import layout_scan, page_ready, screenshot, shot_voice, visual_qa
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

out, pages = Path(sys.argv[1]), sys.argv[2:]
root = Path.cwd()
base = screenshot.serve(root)
libs = shot_voice.libs()
thumbs = []
with sync_playwright() as p:
    browser = p.chromium.launch(args=screenshot.GL_ARGS)
    for name in pages:
        try:
            html = (root / name).read_text(encoding="utf-8")
            wide = bool(re.search(r"width\s*:\s*1920px", html))
            size = {"width": 1920, "height": 1080} if wide else {"width": 1080, "height": 1920}
            url = base + "__qa_page__.html"  # at root, so relative lib/ paths resolve as in the render
            body = shot_voice.inject(html, base, gsap="lib/gsap.js" in libs)
            def handle(route):  # one parameter only: Playwright passes the request as a second one; url/body are read during this iteration
                req = route.request.url.split("#")[0]
                key = req[len(base):].split("?")[0]
                if req == url:
                    route.fulfill(body=body, content_type="text/html; charset=utf-8")
                elif key in libs:
                    route.fulfill(path=str(libs[key]), content_type="application/javascript")
                else:
                    route.continue_()
            page = browser.new_page(viewport=size)
            page.route("**/*", handle)
            page.goto(url, wait_until="load", timeout=60000)
            page_ready.wait_ready(page)
            total = page.evaluate("() => typeof DURATION === 'number' ? DURATION : 0")
            if not total:
                raise ValueError("no DURATION")
            seek = lambda t: page.evaluate("t => seek(t)", t)
            shot = lambda t: page.screenshot(type="jpeg", quality=92)
            lines = visual_qa.scan(page, seek, shot, [total * (i + 0.5) / 12 for i in range(12)], layout_scan.DOM_JS)
            print(name, size["width"], "|", " || ".join(lines), flush=True)
            found = [float(m) for line in lines for m in re.findall(r"warning.*? at (\d+\.\d)", line)]
            for at in found[:2]:
                seek(min(at, total - 0.01))
                im = Image.open(io.BytesIO(shot(at))).convert("RGB")
                im.thumbnail((360, 360))
                card = Image.new("RGB", (370, 385), "magenta")
                card.paste(im, (5, 20))
                ImageDraw.Draw(card).text((5, 5), f"{Path(name).parent.name}/{Path(name).stem} {at}s", fill="white")
                thumbs.append(card)
            page.close()
        except Exception as error:
            print(name, "| SKIPPED", str(error)[:150], flush=True)
    browser.close()
if thumbs:
    thumbs = thumbs[:24]
    sheet = Image.new("RGB", (370 * 6, 385 * ((len(thumbs) + 5) // 6)), "black")
    for i, card in enumerate(thumbs):
        sheet.paste(card, (370 * (i % 6), 385 * (i // 6)))
    sheet.save(out / "baseline.jpg", quality=85)
