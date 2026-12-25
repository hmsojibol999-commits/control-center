"""What every loader of a video page shares (render_html, sharded stages, overlay, screenshot). Standard library only.

1. window.READY: a page that loads things the 'load' event does not wait for (fetch: GLB/HDR models, FX.clip footage)
   sets window.READY = a promise (or an array of promises). Frames are captured only after it resolves. A rejection or
   a timeout is an error: never render with a missing asset.
2. Three.js as ES modules: lib/three.module.js and every official addon (lib/three-addons/...), offline, with an importmap.
"""
import json
import pathlib

READY_TIMEOUT_MS = 60_000

WAIT_READY_JS = """async (ms) => {
  const ready = window.READY;
  if (ready === undefined || ready === null) return;
  let timer;
  const late = new Promise((_, no) => { timer = setTimeout(() => no(new Error('not finished in ' + ms / 1000 + ' s')), ms); });
  try {
    await Promise.race([Promise.all([].concat(ready)), late]);
  } catch (e) {
    const why = (e && (e.message || (e.target && e.target.src) || e.type)) || String(e);
    throw new Error('window.READY failed: ' + why);
  } finally {
    clearTimeout(timer);
  }
}"""


def wait_ready(page, timeout_ms=READY_TIMEOUT_MS):
    page.evaluate(WAIT_READY_JS, timeout_ms)


def three_libs(base):
    """{served name: file} for the three.js module build and its addons inside LIBS_DIR (empty when three is absent)."""
    root = pathlib.Path(base) / "three"
    module = root / "build/three.module.js"
    if not module.is_file():
        return {}
    found = {"lib/three.module.js": module}
    addons = root / "examples/jsm"
    for path in sorted(addons.rglob("*.js")):
        found["lib/three-addons/" + path.relative_to(addons).as_posix()] = path
    return found


def importmap(html, origin):
    """The importmap tag for a page, or '' when the page brings its own."""
    if "importmap" in html:
        return ""
    imports = {"three": origin + "lib/three.module.js", "three/addons/": origin + "lib/three-addons/"}
    return '<script type="importmap">' + json.dumps({"imports": imports}) + "</script>"
