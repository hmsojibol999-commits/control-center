# bangla-video
Use when: Any video with Bangla text or a bn-BD voice: font, voices, word reveal, layout checks.

=== DIGEST ===
BANGLA VIDEO. Font: Noto Sans Bengali (only Bangla font installed) on every Bangla element; about 10% larger than Latin, line-height about 1.5.
Voices (edge, always for non-English): bn-BD-NabanitaNeural, bn-BD-PradeepNeural.
Reveal by word (FX.reveal by:'word'; SplitText type 'words'), not by character. Page text = voiceover line exactly, so captions and timing match.
English words inside Bangla: own span with Inter or Montserrat.
Check preview: no clipped joined letters, no overlap, headline 2 lines at most.
Not verified: how the voice reads English words or digits inside a line; Edge voice licence for sold videos.
[DIGEST] Details, numbers and field names: list_toolbox topic "skill:bangla-video:full". Read it before building with this skill.
=== FULL ===
BANGLA VIDEO.
Font: "Noto Sans Bengali" (the only installed Bangla font). Set it on every Bangla element. Suggestion: make Bangla about 10% larger than Latin text of the same role and use line-height about 1.5 (check in the preview).
Voices: bn-BD-NabanitaNeural and bn-BD-PradeepNeural (Edge). Non-English lines always use the edge engine; set voice to one of these in render_html.
Text reveal: FX.reveal with by:'word', not 'char'. Splitting by character may break joined letters (not verified in a render). With SplitText use type 'words'.
Only spoken text is shown: write the Bangla in the page exactly as in the voiceover line (same words, same spelling) so captions and word timing match.
Mixed Bangla and English: put English words in their own span with an English font (Inter or Montserrat) so letters stay consistent.
Check in the preview: no clipped joined letters, no overlapping lines (Bangla lines are taller), headline 2 lines at most.
Not verified: how the Bangla voice reads English words or digits inside a line; check the analyze_media transcript and mark it unsure if it is unsure.
License of Edge voices for videos that are sold: not verified.
