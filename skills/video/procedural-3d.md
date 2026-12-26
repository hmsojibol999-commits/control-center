# procedural-3d
Use when: a 3D or motion scene needs its own shapes or mechanisms: tubes, repeated parts, rough surfaces, paths, gears, springs.
=== FULL ===
PROCEDURAL-3D. Invent the shape and motion from the brief; these are helpers, not templates. Everything must be a pure function of t.
LOAD: <script src="lib/three.js"></script><script src="lib/fx-stage3d.js"></script><script src="lib/fx-model.js"></script><script src="lib/fx-rig.js"></script>. A 3D page must declare window.CHECKS.
SHAPES, const m = FX.model(THREE):
m.sweep([[x,y,z],...], {radius: number or (u)=>r, segments, radial, caps}) tube or tapered limb (geometry).
m.array(geo, mat, n, (obj,i)=>{...}) copies in rows or rings. m.scatter(geo, mat, n, {seed, area:[w,d], y, scale:[min,max]}) on flat ground.
m.deform(geo, {amp, freq, seed, shift:[x,y,z]}) new rough copy; build once, or drive shift from t (costs time each frame).
m.bevel([[x,y],...], {depth, bevel, segments}) rounded-edge solid from an outline. No CSG (no cutting one shape with another).
MOTION:
FX.rig.timeline([[name,dur,gap],...])(t) -> progress 0..1 per step. FX.rig.path(points,{closed})(u) -> {pos,dir}, constant speed.
FX.rig.gear(angle, teeth, drivenTeeth). FX.rig.crank(angle, r, rod) -> {pin:[x,y], slider}.
FX.rig.spring(targetFn, t, {freq, damping, settle}) late follow with overshoot; targetFn is a function of time.
Arms and legs: FX.act.reach (lib/fx-act.js).
LIGHT: metal faces that see only dark studio look almost black; check the preview and move softboxes or use satin.
Not verified: these helpers in a finished video.
