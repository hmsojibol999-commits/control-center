HANDOFF 2027-01-02 (chat limit nearly reached)

CURRENT TASK: LingoBits "Action words" learning video. All English (voice, text, meanings in simple English). Professional.
OWNER'S LATEST WISH: actions must be shown with moving VIDEO, not still pictures (e.g. someone actually peeling).
Draft words (not yet approved): wake up, brush, wash, eat, drink, read, write, sleep. Owner mentioned "peel" as an example, so consider adding it. Each: video clip, big word, short meaning, example sentence; 3-question quiz at end.
Video source: not decided or tested. Options to try: real free stock clips (DocuVideo make_video footage_query, or render_html assets); this needs DocuVideo unlocked, so get owner's OK. make_image makes still pictures only. Chat sandbox cannot download from video-generator.hmsojibol999.workers.dev.
Before full render: show word list + a sample and wait for approval.

DONE EARLIER: finger-wrinkle Short in English, Hindi, Bangla delivered (owner said done).
Owner likes: whole thing first then zoom, say what viewer will learn at start, lively camera, no boring static screens. Owner writes Banglish; reply in Banglish.
plan.md was removed at owner's request.

UPDATE 2027-01-02: Owner: cartoon style is OK if the action is clearly understood; wants unique actions. Draft made in chat sandbox (PIL + ffmpeg): action_words_draft.mp4, 21.7 s, 1080x1920, silent. PEEL, SQUEEZE, POUR, TEAR + recap. Kokoro not installed there, no internet. Next: wait for owner feedback (voice, more actions, quiz). Script /home/claude/v/a.py is temporary, may be lost.

UPDATE 2027-01-02 (later): No video now. Owner wants a new `clip` tool (Pixabay video search) in the context group: context mode = context + clip on, rest off; code mode = rest on, clip off, context allows only lock. Plan NOT approved yet, no code changed. Worker needs PIXABAY_API_KEY as Cloudflare secret (GitHub secret works: test render eb8f8f5fdfaf403b8b68f2d8f87f8c63 done). Lock mode is currently "code" (unlocked). Chat sandbox network test failed (even pypi, github); retry in a NEW chat: curl https://cdn.pixabay.com and https://pypi.org.

RETEST 2027-01-02: sandbox now reaches github.com + pypi (test video downloaded from release, 200); pixabay.com/cdn still blocked. Frames of test video: peel clip shows a woman holding an already peeled banana; squeeze clip shows a lemon slice dropped in a glass. First search hit is not reliable: preview and pick clips.

SCOPE CHANGE 2027-01-02: owner wants not a Pixabay-only tool but one general picture/footage tool in the context group, filling powers the chat lacks. Proposed (not approved): `media` with search (previews as images) and get (file stored in a PRIVATE GitHub repo, temporary download link the sandbox can reach; untested).
