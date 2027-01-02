# Video style plan (discussion stage, no video yet)
Reference from owner: "Stop Cutting Your Toenails Round" (43.7s, 720x1280, 3D). Goal: 2.5D that explains as clearly and looks as rich.
What makes it work (from 24 frames + Whisper transcript):
- One hero object stays on screen; camera pushes in and out, few hard cuts.
- Every line is shown as an action (tool cuts, spike grows, skin swells).
- Cutaway opens the skin; macro view shows fibers and white blood cells.
- Soft blurred background; one light direction; realistic texture.
- Big captions, 2-4 words, colour by meaning (yellow key, red danger, blue term).
- Exaggeration and a comedy ending (nail becomes a sword, ninja).
Next: agree art method, then ONE still frame for approval. Topic not decided.
Still test done (2027-01-02): code SVG frame = anatomy correct, clean illustration. AI image (MCP make_image) = richer texture but wrong anatomy. Waiting for owner's choice. Tools locked again.

2027-01-02: Owner chose option 1 (code SVG) over AI image, after showing the SVG still ("A TINY SPIKE"). Next: improve detailing of this still for approval.
GENERAL STYLE (any topic, not only nails; nail stills are only a test, exact match to reference not needed): code SVG 2.5D; one hero object stays on screen; camera push in/out, few hard cuts; every line shown as an action; cutaway/magnified inset when useful; soft blurred background, one light direction, texture; 2-4 word captions above the bottom app area (yellow key, red danger, blue term); reuse the same drawn parts across scenes for consistency.
AUTO CHECKLIST (owner does not want to repeat details; apply to every video without asking): ask only topic (length default ~10-30 s, 9:16). Plan the scenes, then build. Before delivering, look at sample frames and fix: parts physically connected and moving correctly; anatomy/mechanics accurate; nothing overlaps captions; captions above app area; rich texture/depth; hero large and clear. Fix these yourself, then deliver once. Engine test (crank-slider, metal gradients) was judged "mostly good". When the owner dislikes something, add one line here.
TOOL RULE (owner, firm): from DocuVideo MCP use ONLY the context tool. No render_html, make_image, toolbox, voice or anything else from it. Make everything (drawing, animation, sound effects, voice, render) inside the chat sandbox.
SOUND RULE: not every video needs every sound; pick only what each scene needs. Voice = Kokoro af_heart (kokoro-onnx, model files from GitHub releases thewh1teagle/kokoro-onnx, model-files-v1.0).
ALWAYS (owner complained they were missing): subtitles synced to the voice, and name labels with pointer lines on the parts being explained. Keep them clear of each other and of the title. Car engine 4-cyl video (49 s) built this way.
CONTEXT FIRST (owner: viewers understand nothing without it): start every explainer with the whole thing and where the part sits in it (e.g. full car, engine under the hood), then zoom in; end by showing how it connects back (engine to gearbox to wheels).
MAIN REFERENCE (2027-01-02, from owner): read master_prompt.md in full before any video. Where it differs from older notes above, master_prompt.md wins: show script + scene plan first, build only after the exact command MAKE IT; final 1080x1920.
CORRECTION (owner): master_prompt.md is NOT just a reference. It is THE MAIN INSTRUCTION for every video. Follow it completely. All notes above are secondary and apply only where they do not conflict with it.