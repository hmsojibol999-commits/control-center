# multi-format
Use when: One video wanted in 9:16, 16:9 and 1:1 (YouTube, Reels, post): sizes, layout, safe areas, one render per ratio.

=== FULL ===
MULTI-FORMAT (one story, several ratios).
SIZES: 1080x1920 (Reels, Shorts), 1920x1080 (YouTube), 1080x1080 (posts). render_html draws all three exactly (checked in the dev image); width and height must be even, 240-1920.
Never crop or stretch one render. Make one page per ratio from the same script and the same voice settings; only the layout changes.
TRAP: a page built for portrait only sits in a narrow left column in 16:9 and loses its bottom in 1:1 (seen on test-short.html). Size the layout from the viewport, not from fixed 1080x1920 numbers.
PER RATIO: 16:9 = text on one side, picture on the other, headline still 64 px or more. 1:1 = headline in the top half, captions in the middle third. 9:16 = captions clear of the bottom strip.
CHECK each ratio: scripts/design_check.py safe W H boxes.json (boxes outside the safe area, small text, low contrast), then skill:shot-review.
Each ratio costs its own render: do portrait first, the others when the user asks.
Not verified: platform UI strip heights; trust the design_check numbers.
