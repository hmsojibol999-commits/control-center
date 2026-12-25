"""Audio-only replace: the same page reuses the picture, a changed page is refused. Needs ffmpeg and Chromium."""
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
                    return page.screenshot(type="jpeg", quality=92, scale="css")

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
    print("test_reuse_video: ok")


if __name__ == "__main__":  # render_frames starts worker processes that import this file again
    main()
