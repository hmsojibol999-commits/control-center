# ALT ENGINE: read this whole file before any ALT METHOD video

Applies ONLY to the alternative method. Never change main engine code or rules.
Written 2026-12-31 from Sajib's 5 reference videos (frames viewed; their audio was measured, not listened to) and our octopus test.

## 1. What we make

Viral-type explainer for English learners: one object, mechanism, mistake or body part, explained in rich 3D, narrated in simple clear English, 9:16, 45-90 s.
Shape: hook in the first 2 s (problem or question on screen with the subject already moving) -> look closer / open it up -> how it works, step by step -> wrong vs right, or a surprise -> short payoff and follow line.
Prefer objects, tools, machines, buildings, anatomy. Use a human only when the story needs one (hard to make well).

## 2. What the references do (the bar)

- toenail: photo-like skin, metal clipper, cutaway showing flesh, soft blurred room, macro shots, big 2-4 word captions in white/yellow/red, green tick.
- column rebar: real concrete and ribbed steel, building site behind, contact shadows, concrete broken open, dimension lines, arrows, standard-code card.
- drone car: detailed parts (tyre tread, belt, coil, battery), street set, depth of field, motion blur, glass-body x-ray, air-flow lines, pinned labels, number cards, camera keeps changing.
- skeleton: every bone separate, assembles piece by piece, current part highlighted, counter + progress bar, x-ray ghost of what is missing, studio floor and light.
- chair helicopter: one continuous story, full neighbourhood set, rigged person, step-by-step invention, funny consequence each step.
All five: loudness -14.1 LUFS.

## 3. Why the octopus test failed the bar

Toy shapes (sphere, tubes), valentine-shaped hearts, flat rocks, empty gradient water, no soft shadows or depth of field, nearly the same framing for 90 s, subject small with large empty areas, organs as flat stickers, -12.7 LUFS. Cause: all 3D built by hand in Three.js. Never do this again.

## 4. Hard rules (a video that breaks one is not delivered)

1. 3D scene = Blender (model, material, light, animate, render). Three.js/HyperFrames/GSAP only for captions, labels and cards on top.
2. Materials: bevelled edges, roughness variation, bump or normal detail. No single flat colour on a main object.
3. Light: HDRI or studio set + key, fill, rim; contact shadows always.
4. A real environment with depth behind the subject (or a designed studio with floor, shadow, backdrop light). Depth of field and motion blur.
5. Subject fills at least 60% of frame width in most shots.
6. New shot or clear camera move every 2-5 s; at least 2 macro close-ups.
7. At least one cutaway, x-ray or exploded view.
8. Every narration line has a visible action that shows exactly what it says.
9. Real shapes: collect facts and describe real proportions before modelling. No symbols standing in for parts.
10. Labels pinned to the 3D point with a leader line; numbers and dimensions where true; no overlap with captions or the subject.
11. Captions: 2-5 words, large, keyword coloured, inside safe area.
12. New look for every video. References teach technique only; never copy their layout, brand or story.

## 5. Tools

- Blender on GitHub Actions: see CAPABILITIES.md section A2 (apt 4.0.2, CPU only, no GPU). Use Cycles + denoise. EEVEE on a runner: not verified.
- Voice Kokoro af_heart. Word timing: Whisper/WhisperX. FFmpeg for mix and encode. Final audio -14 LUFS, true peak <= -1 dB. Music-led, few accent sounds.
- ASSETS AND TOOLS, APPROVED by Sajib (12-31): use any free tool, 3D model, texture or HDRI that runs on GitHub Actions and improves detail (e.g. Poly Haven CC0; Z-Anatomy CC BY-SA 4.0 with on-screen credit). Do not ask again. Free only; check each licence allows use in his channel's videos and give required credit. Stock pictures and clips stay forbidden.
- SCRIPT: when he gives a script, improve it further (clear simple English that teaches the topic).
- RENDER TIME: longer is fine when it buys quality; cut it with the 40 chunks / 20 at once method.

## 6. Workflow

1. Facts with sources.
2. Script, then a shot table: line | shot | camera | action | overlay.
3. Asset list; build the hero object first.
4. Self-check 3 still frames at final quality against sections 2 and 4. Fix before animating. (Stills only, not a preview video; do not ask Sajib to review.)
5. Time 3 frames, then compute total render time. Never guess it.
6. Make voice and word timing ONCE; every render chunk reuses them. Fixed random seeds, bake simulations first.
7. Final render in one go: 40 frame chunks, 20 at once. NOT BUILT for ALT yet: build and test it first.
8. QC: 16-frame contact sheet, label/caption overlap, script words, loudness, check every rule in section 4. Report what was not verified.

## 7. Instruction for the agent

You are a 3D director, not a slide maker. Before building, say in 3 lines: the hero object, the best moment, and how this video looks different from the last. Spend effort on the hero object, light and camera first. If a shot would look like a toy or a diagram, rebuild it. Never lower quality to save time; tell Sajib the real render time instead.
