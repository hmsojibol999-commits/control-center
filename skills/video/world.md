# world
Use when: Places and weather behind people: FX.world (SVG room, classroom, street, office, park; day, night, sunrise, rain, snow).

=== DIGEST ===
WORLD: lib/fx-world.js after the toolbox; pure function of t. FX.world(el, t, opts): el = absolute 9:16 box.
place room|classroom|street|office|park; time day|night|sunrise|sunset|0..1 (at + dur moves sun, sky, lamps together); weather none|rain|storm|snow.
People stand on the line at 68% of box height (y 1300 of 1920); put FX.character boxes later in the DOM.
Camera: lib/fx-camera.js, FX.cam wraps world + people in ONE element; not with FX.camera/push/shake on the same element.
Full opts: full text. Not verified: full size look, 60 fps with weather, other aspect ratios.
[DIGEST] Details, numbers and field names: list_toolbox topic "skill:world:full". Read it before building with this skill.
=== FULL ===
WORLD (scripts/fx-world.js, test page examples/world-test.html). Load after toolbox: script src lib/fx-world.js. Pure function of t, vector.
FX.world(el, t, opts): el = absolute 9:16 box (full screen 1080x1920 or a small one); the scene fills it. opts: place room|classroom|street|office|park (rebuilt only when it changes), time day|night|sunrise|sunset|0..1, at + dur (seconds, default 6) = when sunrise or sunset moves, weather none|rain|storm|snow, weatherAt (fades in over 1 s), cars false (hide the street car), seed.
Sunrise and sunset move the sun, sky colours, stars, clouds, lit windows and lamps together. Rain and snow fall over everything and turn the sky grey.
STAND PEOPLE: the floor or ground line is at 68% of the box height (y 1300 of 1920). Put the FX.character boxes later in the DOM, feet on that line.
CAMERA: script src lib/fx-camera.js, FX.cam(target,t,{moments,hand,breathe,pan,depths}): wrap world + people in ONE element (or an array of layers back to front). Emotional beat = moments:[{at,dur:2.5,to:1.3,x:50,y:40}]; hand 0.3 calm .. 1 nervous; hold:false returns after the beat. Not with FX.camera/push/shake on the same element (examples/camera-test.html).
Not verified: full size look, 60 fps speed with weather, characters standing on the line, other aspect ratios.
