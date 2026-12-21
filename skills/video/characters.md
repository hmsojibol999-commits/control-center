# characters
Use when: People in a video: FX.character (SVG boy, girl, man, woman, poses, expressions) and FX.bubble (typed speech bubble, X and tick).

=== DIGEST ===
CHARACTERS: lib/fx-characters.js and lib/fx-bubble.js after the toolbox; both pure functions of t.
FX.character(el, t, opts): el = empty absolute box (tested 500x760), feet on the bottom edge. who boy|girl|man|woman; poses idle talk explain point wave cheer hips shrug think; expr neutral happy surprised sad angry; talk windows from VOICE line start and end.
FX.bubble(el, t, text, opts): sits on the BOTTOM edge, grows UPWARD (3 lines at 56 need about 270 px; leave 70 px above and 40 for the badge). mark x or tick with markAt.
One element per person and per bubble; never two helpers on one element. AI pictures do not keep the same face: use these for anyone who appears twice.
Full opts list and pose guide: full text. Not verified: Bangla text in bubbles, lip movement at full speed, full-speed render with people.
[DIGEST] Details, numbers and field names: list_toolbox topic "skill:characters:full". Read it before building with this skill.
=== FULL ===
CHARACTERS (scripts/fx-characters.js and fx-bubble.js, test page examples/characters-test.html). Load after toolbox: script src lib/fx-characters.js and lib/fx-bubble.js. Both are pure functions of t (seek-pure), vector, sharp at any size.
FX.character(el, t, opts): el = empty absolute box (tested 500x760); the person stands on its bottom edge. opts: who boy|girl|man|woman, colors {skin,hair,shirt,pants,shoes}, hair short|long|bun, at (appear time), pop 0.4, flip true (face left), look -1..1, talk [[start,end],...] mouth moves in those windows, keys [{t,pose,expr,look}] in time order (blend 0.35 s).
POSES: idle talk explain point wave cheer hips shrug think. EXPRS: neutral happy surprised sad angry. Blink and breathing are automatic.
WHEN: talk or explain for the speaker, point for the example, think for the quiz, cheer for the right answer, shrug plus sad for confusion, hips plus angry for the stubborn mistake-maker, wave for hello and outro. Give talk windows from VOICE line start and end.
FX.bubble(el, t, text, opts): el = absolute box with a width; the bubble sits on the BOTTOM edge and grows UPWARD (three lines at size 56 need about 270 px; leave 70 px free above the box and 40 px for the badge). opts: at, wps 3.2 or times [one start per word from VOICE], side left|right (tail), size, color, ink, hi, text with [[word]] in the hi colour, mark x or tick, markAt (X turns it red, strikes the words 0.25 s later; tick turns it green).
One element per person and per bubble; never two helpers on one element.
AI pictures (make_image) do NOT keep the same face between images (2 samples, no seed), so use these for anyone who appears more than once.
Not verified: Bangla text in bubbles, lip movement at full speed, a full-speed render with people.
