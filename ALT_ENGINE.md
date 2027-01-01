# ALT ENGINE: read this whole file before any ALT / Alternative Engine video

Universal high-detail 2D scientific and technical explainer. Redesigned 2027-01-01 on Sajib's order; it replaces the Blender 3D rules.
Applies ONLY to ALT. Never change main engine code, rules or workflows for ALT.
2D is the rendering medium. It is NOT a limit on the depth of the explanation.

## 0. DIRECTOR'S ORDERS (any subject; never reduce detail)

You are the researcher, illustrator, engineer and film director. A named box or a labelled icon is NOT an explanation. Never cut detail to save tokens or time: build in small files/commits, scene by scene. Work in this order; all three layers are mandatory.

1. RECONSTRUCT the subject: real shape, proportions, positions, layers, connections. Before drawing, write for every important part: where it sits in the whole, what is inside it, what touches it.
2. DEMONSTRATE: show where it is -> open it (cutaway/section/exploded) -> every internal piece -> one step of the mechanism at a time, with the moving piece, the flow and the cause visible -> reassemble -> back in the whole. Sound off, the viewer must still follow.
3. DIRECT: each scene gets the treatment its content needs (editorial whole, schematic, mechanical cutaway, macro, exploded, graph). Camera travels from whole to part; new angle = new drawing. Use the frame: locator on top, large subject in the middle, process state below, captions clear of labels. Cinematic science-film look (depth, light, glow) is welcome; facts stay real.

Hard gates (validator, section 9; a failure blocks the render): every important part has a locator scene before it, a close view and an inside view (or a written reason); detail views list at least 5 drawn pieces that exist in the page; every process step has its own action; at least 3 kinds of view; one drawing per 8 s; the last scene shows the whole system.

Open-source tools: use what explains best (GSAP, D3, Rough.js, Matter.js, KaTeX, Manim, FFmpeg, HyperFrames, Kokoro). Check each licence, give credit, add its install to the ALT workflow only. Only HyperFrames, GSAP, Kokoro and FFmpeg are wired today.

This file wins for ALT over: older ALT notes (handoff, project notes, Blender scripts) and these general guide lines: 'show only text that is spoken' (ALT needs labels), 'every motion gets a sound' (ALT uses sound only where it helps), best-video intake questions (ALT asks only the length).

## 1. Intake: one question

Input is a script. Any subject: living things, anatomy, machines, electronics, construction, physics, chemistry, space, earth, abstract ideas, unfamiliar things. Never refuse a subject because it fits no template.
If Sajib did not give the length, ask exactly: Short or Long?
Ask nothing about camera, style, colour, scenes, effects, labels or assets: decide. Ask one more question only for a serious ambiguity or factual conflict that makes accurate production impossible.

- SHORT: about 45-90 s, or his exact number. Keep the main message, mechanism and cause and effect. Never rush the voice.
- LONG: the full important explanation, more parts and interactions, no filler. Technical limit of the renderer: 600 s, 100 voice lines of 600 characters, page 500 KB, 40 asset files. If the script needs more, say so and propose parts.
- Default frame: 9:16, width 1080, height 1920 (pass both; the tool default is landscape), 30 fps. Other shape or fps only if he asks.

## VOICE (Sajib): Kokoro, never Chatterbox

Female: af_heart. The male Kokoro voice name is not recorded yet: ask him once, then write it here. NEVER use the main engine (render_html, make_video, check_render). ALT runs only through videos/alt/hf/make.mjs and .github/workflows/alt-render.yml. This section overrides every other line in this file that names Chatterbox or render_html voice.

## 2. Script check and adaptation

- Estimate the length by word count first. The preview round (section 8) reports the real duration and line timings; then set voice_measured true. Run a separate measuring preview (placeholder page, DURATION = VOICE.at(-1).end + 1) only when the estimate is close to the limit or over it.
- The script is narration, not a storyboard. A short or weak script never means weak visuals.
- Too long, repetitive or badly ordered: condense low-priority parts, keep the mechanism, keep the meaning, change storyboard and timing together. Report: original seconds, new seconds, kept, cut.
- A wrong or misleading claim: do not draw it as true. Report the correction.
- Do not add narration claims silently; mark a proposed addition. Supporting labels and visuals from research are allowed.

## 3. Research

Research every subject before drawing (web search; official, academic, engineering or standards sources). Never invent anatomy, names, measurements, positions, connections, flow directions, sequences, reactions or mechanisms. Keep a source for each claim. Uncertain = say it. Conceptual or not to scale = mark it on screen. If research is not possible, say so and do not deliver invented detail.

## 4. Choose how to explain (per subject, not one formula)

Usual path for a physical thing: whole -> major structure -> isolate parts -> close-up -> function -> connections -> complete process -> back to whole. This is reasoning help, not a template.

- Body / living thing: full body, then anatomy in correct positions, one system at a time; exploded or layered view keeps a ghost of the whole as reference; then processes (blood, gas exchange, digestion, signals). Anatomy differs between species. A transparent view is an explanation device.
- Machine: complete object, cutaway, exploded view, each part, flows (air, fluid, fuel, current, power), input -> output.
- Construction: chronological stages for the verified method and road or structure type; site view, cross-section layers, machines working, connections, dimensions only when verified.
- Abstract: particle, force, energy, field, graph, timeline, scale, flowchart. Never force an exploded view.

For each important part or process answer the relevant ones: what is it, where, what does it look like, connected to what, what does it do, how, what moves through it, before and after, what interacts, why it matters. The picture must answer, not only the voice.

## 5. Art

- Own drawn artwork: layered inline SVG, Canvas, HTML/CSS. Real recognisable shapes with internal detail, line weight, shading, texture, highlights, background and depth. No circle-and-tube engine, flat-silhouette anatomy, block building or blank rectangle phone.
- Make a separate detailed drawing for each explanatory need (whole, section, exploded, part close-up, other view). One base drawing reused all video is a fail.
- Style follows the subject (anatomical, technical drawing, editorial, site illustration, data). New look for every video.
- Free licensed tools and assets that run on GitHub Actions are approved by Sajib (12-31): check each licence, give the required credit. Stock pictures, stock clips and AI pictures stay forbidden. Do not claim an asset can be generated without a tool that does it.
- Detail must explain. No decorative complexity.
- Main goal: 2D that FEELS like 3D. Use layered parallax, perspective and isometric drawing, volume shading (light side, core shadow, rim light), contact shadows, ambient occlusion in joints, depth-of-field blur, overlapping cutaway layers, one consistent light direction.
- NO 3D (Sajib 01-01: it takes too long): no Three.js, Blender or 3D models. Make cutaways, exploded views and depth in 2D (SVG layers, GSAP, parallax, shading). This overrides any other 3D mention in this file.
- Any open-source tool that helps may be used (licence and credit as above). Make assets with it before the render. If it needs a change to a render workflow, ask first.

## 6. Camera and views

- A zoom is NOT a new viewpoint. Front, top, section or cutaway each need their own drawing (or a real 3D part seen from a new angle, with its own composition id per angle); never zoom or rotate a flat side view and call it another view.
- Moves: push-in, pull-back, pan, track, focus shift, parallax, depth slide, reveal, diagram transition. One move per shot, smooth easing, no random motion or shake.
- Use macro close-ups and inserts where detail matters; the close-up drawing must hold more detail, not bigger pixels.
- ONE CONTINUOUS SHOT by default (Sajib 01-01): one drawn world, one camera that glides from whole into the part and back. No hard cuts or slide-like scene swaps. Layers open slowly in place; key mechanisms play in slow motion with a close camera. Give the video enough length for this.
- A new shot or new visible information every 2-5 s; a complex mechanism gets the time it needs. Camera movement alone is not new information.
- No identical framing in two shots in a row. Labels stay readable while the camera moves.

## 7. Labels and information graphics

- Each introduced part: correct name, leader line ending ON the part, highlight, short function. Flows: start, direction, path, change, next, output.
- Add when needed: numbered stage, small panel, verified dimension.
- Colour has one meaning each (air/fuel, hot/cold, in/out, active/inactive), same through the whole video. Conventional colours are not real colours.
- Show labels when the narration needs them, not all at once. No label pointing vaguely.

## 8. Workflow (do all, in order)

1. Read the whole script: subject, goal, claims.
2. Length (section 1), measure voice (section 2).
3. Research (section 3). video_memory get (channel rules).
4. Choose the strategy (section 4).
5. Coverage map: every claim -> visual evidence.
6. Storyboard JSON (section 9). Run the validator. Fix every error; read every warning.
7. Build one HTML page (define DURATION and seek(t), time everything from VOICE word times, no CSS animation or timers). Commit the skeleton with the storyboard JSON first, then scene by scene.
8. Declare window.CHECKS for labels, flow directions and key actions (section 10).
9. Render only when Sajib asks for a video. ONE preview: run the validator, then create branch alt-preview/<name>-<n> (page videos/alt/<name>.html, storyboard videos/alt/<name>.storyboard.json). Look at the still sheet, fix all faults in one pass.
10. Final: create branch alt-render/<name>-<n> once; do not poll.
11. Check the release video with ffprobe/ffmpeg and stills, then report (section 11). The repo is public, so releases are public: tell Sajib.

Speed: reuse drawn layers, cache static art, less per-frame computing. Never less explanation.

## 9. Storyboard validator (planning check, not a renderer)

`python3 scripts/alt_storyboard_validate.py storyboard.json` (run with run_command on the branch that holds the file).

```json
{"mode":"short","duration":24,"voice_measured":true,
 "script":["The heart pumps blood."],
 "claims":[{"id":"c1","text":"The heart pumps blood","evidence":"blood enters and leaves the chambers","status":"verified","source":"URL"}],
 "components":[{"id":"heart","important":true}],
 "processes":[{"id":"pump","steps":["fill","push"]}],
 "scenes":[
  {"id":1,"start":0,"end":8,"narration":"","composition":"body","view":"whole","locates":["heart"],
   "actions":[{"type":"highlight","what":"heart position","at":0.5},{"type":"reveal","what":"chest opens","at":4}]},
  {"id":2,"start":8,"end":16,"narration":"The heart pumps blood.","composition":"heart-cut","view":"cutaway",
   "detail":["atria","ventricles","valves","septum","aorta"],"claims":["c1"],"introduces":["heart"],"labels":["heart"],"steps":["pump:fill","pump:push"],
   "actions":[{"type":"flow","what":"blood fills chambers","at":8.5},{"type":"move","what":"walls squeeze","at":12}]},
  {"id":3,"start":16,"end":24,"narration":"","composition":"circulation","view":"system",
   "actions":[{"type":"flow","what":"blood goes round the body","at":16.5},{"type":"highlight","what":"heart in loop","at":20}]}]}
```

script = the final (adapted) narration sentences. composition = id of one drawing (one drawing has one view). Action types: reveal, flow, move, assemble, separate, build, highlight, label, compare, chart, camera. status: verified, uncertain, corrected (the last two need note).
It checks: script and claim coverage, sources, part introduction and labels, process steps and order, camera-only scenes, repeated scenes, one drawing used as two views, timing, length. It CANNOT check truth, art quality, or whether the page really draws what the storyboard says. Those are your job on the preview frames.

## 10. Page checks (window.CHECKS, existing visual gate)

`window.CHECKS = [{name:'heart label on heart', at:[2.0], test:() => inside(leaderEnd, heartPath) || 'leader misses the heart'}];`
The test is your own JS and returns true or an error text (write helpers such as inside() yourself; CHECK.pos/touch/facing are for three.js only). A failed check stops the full render. It proves only what you declare.

## 11. Quality gates (a video that fails one is fixed or reported, not delivered as done)

- Teaching: the real subject is explained; important parts, context, function, relations shown; the ending connects them; understandable with the sound low.
- Detail: drawings recognisable; internals, close-ups, cutaways or layers where needed; arrows and particles mean something.
- Camera: real view changes where useful; close-ups reveal something; no zoom-only repeats; readable on a phone.
- Narration: every important line has a matching action at the right words; length matches the mode or number.
- Facts: positions, directions, numbers, order correct; uncertainty shown.
- Output: every scene viewed in frames; audio measured.
A finished MP4 is not proof of success. Never lower quality to render faster.

Report to Sajib (simple Bangla): video link; length (original and adapted); kept and cut; corrections and uncertain claims; sources; credits; validator result; what was NOT verified; any missing capability.

## 12. What exists and what does not

Exists: render_html (HTML/SVG/Canvas, GSAP, Chatterbox and edge voice, word timings, sound effects, music), helpers such as FX.callout, FX.arrow, FX.draw, FX.flow, FX.parallax, FX.lineChart (read list_toolbox topics api, v4, libs before writing), preview frames with motion, layout and visual scans, window.CHECKS, sharded final render, analyze_media, the validator above.
Helper coordinates are fixed screen pixels: when the camera moves, draw labels inside the moving SVG group or compute their positions from the same camera function.
Does NOT exist: automatic judging of art or facts; automatic drawing of a subject (you draw it); a 2D asset library for every topic.
Not verified: a full video made under these rules.
