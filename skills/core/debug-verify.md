# debug-verify
Use when: A failure or odd result, or before saying that something works.

=== FULL ===
DEBUG AND VERIFY.
Debug: read the whole error and reproduce it. Check what changed (git log, diff). Trace the bad value to where it starts. Compare with a similar thing that works. One cause guess, one small change, test. After 3 failed fixes, question the design.
Test: for a bug, first write a test that fails for that reason when practical, then fix.
Verify: run the command that proves the claim, read the output, report exactly that. A partial check proves only that part; compiling is not testing. Not run = say not verified.
