# genres-explain
Use when: Explain pack A: documentary, news explainer, data visualization, science or tech explainer. Adds detail to genres-info.

=== DIGEST ===
GENRES (explain, pack A) adds to skill:genres-info; its facts rule stays (source on screen).
DOCUMENTARY 45-75 s: cold open in 3 s, chapters 8-12 s with place or period label, grade faded for past and warm for now, end with the open question and source.
NEWS EXPLAINER 40-60 s: what happened, why it matters, 2-3 facts, what is next; date and place in scene 1; each claim has a source or says unverified; maps are schematic, labelled so.
DATA VIZ: one chart, one message; title = the finding; bars start at zero; max 5 series, text 48 px+, unit and period shown; never crop or round to change the message.
SCIENCE or TECH 45-60 s: surprising question, everyday analogy, mechanism in 2-3 steps, one comparison for scale; say how sure it is, never invent certainty.
Full numbers: full text. One idea per scene; skill:director, then skill:video-qa.
[DIGEST] Details, numbers and field names: list_toolbox topic "skill:genres-explain:full". Read it before building with this skill.
=== FULL ===
GENRES (explain, pack A). Adds to skill:genres-info; its facts rule stays: numbers and claims only from the user or a source you checked, source on screen. Numbers are start points, not verified by ear.
DOCUMENTARY: 45-75 s. Cold open: one striking picture and one line in 3 s. Chapters of 8-12 s, each with a place or period label (lower third). Voice serious, rate -5, pause 0.6 between chapters. Pictures: find_asset CC0 with FX.parallax, FX.world for places. FX.grade faded for the past, warm for now. Music calm, 0.15, one swell. End: what changed or the open question, then the source line.
NEWS EXPLAINER: 40-60 s. Order: what happened (one line), why it matters, 2-3 facts, what is next or unknown. Date and place in scene 1. Each claim carries its source; say unverified when it is. Timeline with FX.lineChart or FX.bars; a map is a schematic SVG, label it schematic. Voice serious, rate 0, music none or very low. No real faces, no quotes unless supplied.
DATA VISUALIZATION: one chart, one message. The title states the finding (Sales doubled since 2020), not the topic. Order: title, axes, data draws in, then highlight the key point (accent colour, rest dimmed). Max 5 series, text 48 px or more on 1080 wide. Bars start at zero. Show unit and period. Numbers count up with FX.counter. Hold the final state 1.5 s after the voice line. FX.lineChart = trend, FX.bars = compare, FX.pie or FX.donut only for parts of a whole, up to 5 parts. Never crop or round to change the message.
SCIENCE or TECH EXPLAINER: 45-60 s. Hook = a surprising question. Then an everyday analogy, then the real mechanism in 2-3 steps, one diagram scene per step (arrows, labels; FX.morph from the analogy shape to the real one). Show scale with one comparison. Voice teach, rate -5. Say how sure it is (scientists think), never invent certainty. One accent colour per concept, kept across scenes. End: one summary sentence and one thing to wonder about.
All: one idea per scene, text inside the safe area, skill:director for the checklist, skill:video-qa before delivery.
Not verified: a full video of each genre (task 19); FX names checked in toolbox.js by name only.
