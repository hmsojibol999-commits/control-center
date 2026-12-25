"""Audio-only replace: the same page reuses the picture, a changed page is refused. Needs ffmpeg and Chromium."""
import base64
import gzip
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).parent))

PAGE = """<body style="margin:0;background:linear-gradient(#123,#456);color:#fff;font:48px sans-serif">
<p style="margin:40px">WORD stays here</p><div id="b" style="position:absolute;top:300px;width:80px;height:80px;background:#fa0"></div>
<script>var DURATION=2;function seek(t){document.getElementById('b').style.left=(t*200)+'px'}</script>"""
W, H, FPS, TOTAL = 640, 480, 30, 2.0


def main():
    try:
        import render_html as rh
        import reuse_video
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            p.chromium.launch().close()
    except Exception as error:
        print(f"test_reuse_video: ok (skipped, {str(error)[:60]})")
        return
    if not shutil.which("ffmpeg"):
        print("test_reuse_video: ok (skipped, no ffmpeg)")
        return

    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        old = tmp / "old.mp4"
        rh.OUT = tmp
        spec = {"width": W, "height": H}
        rh.render_frames(PAGE, {}, tmp, set(), spec, int(TOTAL * FPS), FPS, TOTAL, old, False)

        def check(html):
            with sync_playwright() as p:
                browser = p.chromium.launch(args=rh.GL_ARGS)
                page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
                page.set_content(html)

                def frame(at):
                    page.evaluate("t => seek(t)", at)
                    return page.screenshot(type="png")

                try:
                    return reuse_video.prepare(old, tmp / "silent.mp4", W, H, FPS, TOTAL, frame)
                except ValueError as error:
                    return str(error)
                finally:
                    browser.close()

        same = check(PAGE)
        print(same)
        assert same.startswith("audio-only replace: picture reused"), same
        changes = {"word": PAGE.replace("WORD", "LORD"), "box": PAGE.replace("t*200", "t*200+24")}
        for name, changed in changes.items():
            result = check(changed)
            print(name, "->", result)
            assert "picture differs" in result, (name, result)
        try:
            reuse_video.prepare(old, tmp / "s.mp4", W, H, FPS, 3.0, None)
            raise AssertionError("a different length was accepted")
        except ValueError as error:
            assert "full render" in str(error)
        streams = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0",
                                  str(tmp / "silent.mp4")], capture_output=True, text=True, check=True).stdout.split()
        assert streams == ["video"], streams

        # the whole render path: a full render, then the same page with another sound and no frame rendering
        def run(name, **extra):
            rh.OUT = tmp / name
            data = {"html": PAGE, "width": W, "height": H, "fps": FPS, "music": "none", "music_volume": 0.35,
                    "sfx": [{"at": 0.5, "name": "click"}], "assets": [], "preview": False, "preview_times": [],
                    "voice": "en-US-AriaNeural", "voiceover": [], "rate": 0, **extra}
            os.environ["HTML_PAYLOAD"] = base64.b64encode(gzip.compress(json.dumps(data).encode())).decode()
            rh.main()
            return rh.OUT / "video.mp4", (rh.OUT / "report.txt").read_text(encoding="utf-8")

        def stream_md5(path, kind):
            return subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", f"0:{kind}", "-c", "copy",
                                   "-f", "md5", "-"], capture_output=True, text=True, check=True).stdout.strip()

        first, _ = run("first")
        reuse_video.fetch = lambda url, path, opener: shutil.copy(first, path)  # no network in a test
        second, report = run("second", reuse_video="https://example.invalid/v.mp4",
                             sfx=[{"at": 1.2, "name": "impact"}])
        assert "audio-only replace: picture reused" in report, report
        assert not (tmp / "second" / "chunks").exists(), "frames were rendered again"
        assert stream_md5(first, "v") == stream_md5(second, "v"), "picture changed"
        assert stream_md5(first, "a") != stream_md5(second, "a"), "sound did not change"
    print("test_reuse_video: ok")


if __name__ == "__main__":  # render_frames starts worker processes that import this file again
    main()
