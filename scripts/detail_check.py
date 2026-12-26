"""Static detail check of a video page's code (seconds, no browser). Warnings only: it never stops a render.

It counts signs of detail (texture, own lights, several parts, layered background). It cannot judge beauty.
Usage: python3 scripts/detail_check.py page.html
"""
import re
import sys

USES_3D = re.compile(r"""from\s+['"]three|lib/three|lib/fx-(stage3d|world)""")
TEXTURE = re.compile(r"CanvasTexture|TextureLoader|GLTFLoader|FX\.surface|FX\.look\s*\(|\b(map|bumpMap|normalMap|roughnessMap)\s*:")
LIGHT = re.compile(r"softboxes|FX\.look\.studio|RGBELoader|\b(PointLight|SpotLight|HemisphereLight|RectAreaLight)\b")
PART = re.compile(r"new\s+(?:T|THREE)\.(?:Instanced)?Mesh\b|\.(?:sweep|array|scatter|bevel|lathe|roundedBox)\s*\(")
GROUND = re.compile(r"\.floor\s*\(|\.base\s*\(|ground|plane|PlaneGeometry|stand|sea", re.I)
BACKDROP = re.compile(r"gradient|FX\.background|FX\.look\.backdrop|<img|drawImage|FX\.clip")
DEPTH = re.compile(r"shadow|gradient|filter\s*:|FX\.glow|FX\.finish|FX\.parallax", re.I)
SMALL_MOTION = re.compile(r"FX\.(snow|fire|smoke|confetti|finish|parallax|background|look\.backdrop)|particle|drift", re.I)
MIN_PARTS = 6


def gaps(html):
    """-> list of every gap at once (empty = nothing found)."""
    html = re.sub(r'<script type="importmap">.*?</script>', "", html, flags=re.S)
    out = []
    if USES_3D.search(html):
        if not TEXTURE.search(html):
            out.append("no surface texture or bump (use FX.look(THREE).mat or FX.surface)")
        if not LIGHT.search(html):
            out.append("default light only (use FX.look.studio or own softboxes)")
        if len(PART.findall(html)) < MIN_PARTS:
            out.append(f"fewer than {MIN_PARTS} part builders in the code: add real small parts")
        if not GROUND.search(html):
            out.append("no ground or base (use FX.look(...).base or floor)")
        if not re.search(r"\bdpr\b", html):
            out.append("no dpr set (use dpr: 1.5)")
    else:
        if not BACKDROP.search(html):
            out.append("flat background (use FX.look.backdrop, a gradient or a picture)")
        if not DEPTH.search(html):
            out.append("no shading or depth (shadow, gradient, glow)")
        if not SMALL_MOTION.search(html):
            out.append("no small moving detail (particles, drift, parallax)")
    return out


def line(html):
    found = gaps(html)
    if not found:
        return "detail check: no gap found in the code (looks are not judged)"
    return f"DETAIL GAPS ({len(found)}, warning, fix all in one round): " + "; ".join(found)


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as handle:
        print(line(handle.read()))
