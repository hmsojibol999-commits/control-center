# seek-pure-animation
Use when: Writing or debugging seek(t): why the same time must give the same frame, banned APIs, wrapper conflicts.

=== DIGEST ===
SEEK-PURE. The render calls seek(t) in any order, in 2.5 s chunks: the same t must give the same frame.
NEVER: CSS animation or transition, setTimeout, setInterval, requestAnimationFrame, Date.now, performance.now, Math.random (use FX.rand(n)), gsap play(), delayedCall, onComplete, ScrollTrigger, ScrambleText.
DO: one paused gsap timeline, seek = (t) => tl.time(t, false); all else pure math of t (FX.p(t, at, dur, ease)). Set state from t on every call; no flags or counters.
CONFLICTS: one helper per wrapper div. transform: FX.push, quake, show, parallax. filter: focus, grade, chroma, motionBlur. Each canvas effect has its own FX.canvas.
FX.sfx once at load, never in seek.
Tested pure: SplitText, DrawSVG, TextPlugin, Lottie, GL fade. Not verified pure: MorphSVG, MotionPath, Flip, CustomEase.
A frame that differs at the same t = hidden random or time code.
[DIGEST] Details, numbers and field names: list_toolbox topic "skill:seek-pure-animation:full". Read it before building with this skill.
=== FULL ===
SEEK-PURE ANIMATION. The render may call seek(t) in any order and renders the video in separate chunks (2.5 s each). So the same t must always give the same picture, whatever ran before. Nothing may carry over between frames.
Never use: CSS animation or transition, setTimeout, setInterval, requestAnimationFrame, Date.now, performance.now, Math.random (use FX.rand(n)), gsap play(), delayedCall, onComplete timers, ScrollTrigger, GSAP ScrambleText (random letters; not seek-pure).
Do: build ONE paused gsap timeline at load and use seek = (t) => tl.time(t, false). Compute everything else from t with FX helpers or your own pure math, for example FX.p(t, at, dur, ease).
State on the page: set it from t on every call (el.style.opacity = f(t)). Never toggle with a flag or counter.
Conflicts: several helpers write the same CSS property. transform: FX.push, FX.quake, FX.show, FX.parallax. filter: FX.focus, FX.grade, FX.chroma, FX.motionBlur. Give each helper its own wrapper div; never two on one element. Canvas effects (particles, charts, background, grain, vignette) each need their own FX.canvas.
Call FX.sfx once at load, never inside seek.
Libraries: tested seek-pure: SplitText, DrawSVG, TextPlugin, Lottie, GL transition fade. Only load-tested, NOT verified pure: MorphSVG, MotionPath, Flip, CustomEase. Look at a preview before relying on them.
If a frame differs between two previews at the same time, something random or time-based is hidden in the page.
