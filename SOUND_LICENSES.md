# Sound licences (checked 2026-12-24; not legal advice)

Rule: the catalog (`scripts/sound_catalog.json`) takes CC0 only. No raw audio in this public repo.

| Source | Read from | Finding | Use |
|---|---|---|---|
| Kenney interface sounds | LICENSE.txt in the pinned repo | CC0; 16 files, sha256 match | yes |
| Barty-Bart/motion-graphics @3d83d98 `sfx/` (15 Freesound previews, 2 Kenney) | its LICENSES.md; each Freesound page read by `scripts/build_recorded_catalog.py` | CC0 | yes (17 files) |
| sgossner/VCSL @c1ea7bc (instruments, percussion) | LICENSE at that commit (read 12-25) | CC0 1.0 | yes (18 files) |
| Freesound | freesound.org FAQ/forum (search result) | per sound: CC0, BY, BY-NC | CC0 only, check each sound |
| Sonniss GDC v2.0 (2026-08-27) | https://sonniss.com/gdc-bundle-license/ | royalty-free in own projects; no supplying the sounds as sounds (also via a service, SDK, template); no AI training | left out: use by other users of a hosted tool is unsure |
| Mixkit | third-party summary only; official licence page not read | no standalone redistribution (not verified) | left out |
| Pixabay | licence summary (search result); full licence not read | no standalone distribution | left out |

Private storage: none needed while the catalog is CC0 with pinned public sources. For licensed files see `EDITOR_ARCHITECTURE.md` 'Upload' (draft release assets); check anonymous access before use.

Files are downloaded on use from the pinned URLs and checked by sha256 (12-25: all 51 loaded on a GitHub runner).

Not verified: no sound is ear-checked. No atmosphere recordings yet; 'music' entries are single notes and hits, not beds.
