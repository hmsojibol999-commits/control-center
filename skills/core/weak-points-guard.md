# weak-points-guard
Use when: Before editing, testing or running a job: guards against mistakes already made here.

=== FULL ===
GUARDS (from WEAK_POINTS.md; read that file for new lines).
- Job id: take the full 32-hex id from the reply or actions list. Never pad or invent one.
- Edit: copy the exact old text from a fresh read; keep the anchor line and newline in the new text; read the diff.
- Test: after adding a test file, list it in package.json test and see the test count go up.
- Script: python -m py_compile or bash -n before a real run; check imports first with set -e.
- Pass rule: measure the baseline before writing it.
- Page: pass width and height; confirm it has DURATION and seek; check the last item is inside the frame.
