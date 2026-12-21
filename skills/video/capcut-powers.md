# capcut-powers
Use when: Edit plan extras: reverse, freeze, ramp, crop, filters, stabilize, denoise, layers (PiP, chroma, mask), sfx, autocut, beatsync, rmbg.

=== DIGEST ===
CAPCUT POWERS of the edit plan. Tested on made-up media only (19 of 19); real phone clips NOT verified: always look at preview frames.
CLIP fields: reverse, freeze, rotate, flip, crop, fit blur, filter, lut, denoise, stabilize, ramp. LAYERS (max 8): PiP or split screen, opacity, chroma, mask, blend, keys, vol. SFX (max 30). TEXT styles: box, clean, outline, yellow, title.
AUTO pre steps: autocut (silence), beatsync (cuts on beat), rmbg (10 s max, slow on CPU).
Exact field names, ranges and defaults are ONLY in the full text: read :full before writing a plan.
Measured: sharp subtle, stabilize and denoise help. Not verified: real footage, 1080x1920 speed, real music beats, rmbg on a moving person.
[DIGEST] Details, numbers and field names: list_toolbox topic "skill:capcut-powers:full". Read it before building with this skill.
=== FULL ===
CAPCUT POWERS of the edit plan. Tested on made-up media only (19 of 19 passed); real phone clips are NOT verified, so always look at preview frames.
CLIP fields (inside clips): reverse true; freeze {at, dur} (at = seconds inside the clip, hold 0.1-10 s); rotate 90, 180 or 270; flip h, v or hv; crop [x0,y0,x1,y1] as fractions; fit blur (blurred copy fills the frame); filter warm, cool, bw, vintage, cinema, vivid, fade, sharp, blur, vignette; lut = media key of a .cube file; denoise true; stabilize true (deshake, mild); ramp [2-8 speeds, each .25-4] = speed curve spread over the clip.
LAYERS (top level, at most 8): {src picture or video key, at, dur, in, opacity 0-1, vol 0-4 (layer sound, default 0)}. Place it with box [x,y,w,h] fractions (split screen) OR scale .05-2 (default .4) with pos [x,y] centre fractions. Extras: chroma {color #00ff00, similarity .15, blend .05}; mask circle or rounded; blend screen, multiply, addition, darken, lighten or difference (full frame); keys [{t,x,y,scale,opacity}] in time order, t = seconds from the layer start. A .webm with alpha works (use the rmbg output).
SFX: sfx [{src sound key, at, vol 0-4}], at most 30.
TEXT: texts and subs take style box, clean, outline, yellow or title.
AUTO (pre steps, each writes a new file): autocut {video, out, db -35 (-60 to -10), min .5 (.2-5)} removes silence; beatsync {music, sources 1-20 pictures or videos, out, every 2, dur 30} cuts on the beat; rmbg {video, out .webm} removes the background, 10 s max, slow on CPU.
Measured: sharp is subtle (+0.7 on the test), stabilize cut frame change 36.8 to 26.3, denoise picture noise 12.9 to 8.1. Not verified: real footage, 1080x1920 speed, real music beats, rmbg on a moving person.
