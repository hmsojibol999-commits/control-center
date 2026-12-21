# video-editing
Use when: Editing the user's own photos or videos: upload, probe, transcript, edit plan, preview, delivery. Tool edit_media.

=== DIGEST ===
VIDEO EDITING (user's media, tool edit_media; you cannot watch video: use measurements, frame sheets, transcript).
1 UPLOAD: Drive link (Anyone with the link); action import {url,name} gives media_id (private draft). Repo and Actions logs are public: never commit or log his media or words; offer delete when done.
2 LOOK: mode probe, then result (about 2 min). 3 WORDS: mode transcribe; Bangla comes as Devanagari: keep times, rewrite in Bangla script, mark unsure. 4 EDIT: mode render {pre, plan, preview true, name}; preview is half size; change only what was asked; final preview false.
5 DELIVER: mode share makes a PUBLIC link: ask the user first. Delete: action delete.
The PLAN schema (clips, trans, grade, texts, subs, music, fx ranges, overlays) and PRE steps (parallax, edit, join, words, overlay) are ONLY in the full text: read :full before writing a plan.
CHECK A RESULT: analyze_media cannot open a private draft. A render stores <name>-<kind>-summary.txt + frames of its result in the draft (loudness, silence, cuts): read them with edit_media result. No sound tags, no words of the result.
Not verified: real phone footage, files over 100 MB.
[DIGEST] Details, numbers and field names: list_toolbox topic "skill:video-editing:full". Read it before building with this skill.
=== FULL ===
VIDEO EDITING (the user's own media, tool edit_media). You cannot watch video: use measurements, frame sheets, transcript.
1. UPLOAD: the user puts the video on Google Drive (Anyone with the link) and sends the link; action import, payload {url,name} gives a media_id (private draft). Repo and Actions logs are public: never commit or log his media or words. Offer delete when done.
2. LOOK: mode probe, then result (about 2 min): size, length, loudness, silence, cuts, frame sheets.
3. WORDS: mode transcribe, payload {file, lang auto, model small, src a}. Bangla comes as Devanagari: keep times, rewrite in Bangla script, mark unsure.
4. EDIT: mode render, payload {pre, plan, preview true, name edit1}. Preview is half size: check frames and summary, change only what was asked. Final: preview false.
PLAN: v 1, size [1080,1920], fps 30, media {key: file}, clips [{src,in,out,speed .25-4,zoom [1,1.2],focus [x,y],fit cover|contain,vol,mute,trans {type,dur}}] (photo: dur, motion kenburns), trans, grade {brightness,contrast,saturation,gamma}, texts [{at,dur,text,pos bottom|center|top,size,color,bg}], subs {lines [{src,s,e,text}]}, music {src,vol,duck}, fx [{type punch|shake|glitch,at,dur,power: punch .01-.5 zoom (.12), shake 1-80 px (18), glitch 1-40 px}], overlays [{src,at}]. in/out/s/e are SOURCE seconds; at/dur OUTPUT seconds. trans: fade dissolve wipeleft wiperight slideleft slideright circleopen circleclose fadeblack pixelize radial smoothleft smoothright.
PRE (optional, in order, each makes a new file): {type parallax,photo,out .mp4,dur,size,focus '0.5,0.4'}; {type edit,out,plan}; {type join,a,b,out,name crosswarp,dur} (same size and fps); {type words,out .json,plan without overlays,transcript result-<job>-transcript.json,src}; {type overlay,out .webm,size,html,words}: transparent seek(t) page with lib/toolbox.js and window.DURATION; captions: const W=__WORDS__; FX.kinetic(el,t,W,{per:3}).
CHECK A RESULT: analyze_media takes no private draft. A render stores <name>-<kind>-summary.txt + frames (loudness, silence, cuts): read via edit_media result. No sound tags, no words.
5. DELIVER: final mp4 stays in the private draft. Ask the user, then mode share, payload {file:'result-<job>-<name>.mp4'}; result gives a PUBLIC tap link. Remove: action delete, media_id share-...
Not verified: real phone footage, files over 100 MB.
