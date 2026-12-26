"""Pure python test of detail_check."""
import detail_check as d

plain3d = '<script src="lib/three.js"></script><script>const S=FX.stage3d(c,{});S.add(new THREE.Mesh(g,m));</script>'
assert len(d.gaps(plain3d)) == 5, d.gaps(plain3d)
rich3d = ('<script src="lib/three.js"></script><script>FX.stage3d(c,{dpr:1.5,...FX.look.studio()});const L=FX.look(T,S);'
          + 'S.add(new T.Mesh(g,m));' * 6 + 'L.base(-1);</script>')
assert d.gaps(rich3d) == [], d.gaps(rich3d)
plain2d = '<body style="background:#123"><div>hi</div></body>'
assert len(d.gaps(plain2d)) == 3
assert d.gaps('<canvas></canvas><script>FX.look.backdrop(c,t); e.style.boxShadow="0 0 9px #000";</script>') == []
# the renderer's importmap names three in every page
assert len(d.gaps('<script type="importmap">{"imports":{"three":"lib/three.js"}}</script><div></div>')) == 3
assert d.line(plain2d).startswith("DETAIL GAPS (3")
print("detail_check PASS")
