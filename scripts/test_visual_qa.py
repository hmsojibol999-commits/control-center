import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import visual_qa as q  # noqa: E402


def solid(v):
    return np.full((192, 108, 3), v, dtype=np.uint8)


def boxed(bg, fg):
    a = solid(bg)
    a[60:130, 20:90] = fg
    return a


assert q.findings(solid(0)) == ["dark", "near_empty"]
assert q.findings(solid(128)) == ["near_empty"]
assert q.findings(boxed(120, 140)) == ["flat"]
assert q.findings(boxed(20, 230)) == []          # dark background with a bright subject is fine
assert q.findings(boxed(255, 40)) == []          # white page, dark subject, not washed out
assert q.findings(boxed(10, 45)) == ["dark", "flat"]
assert q.findings(boxed(255, 200)) == ["blown"]
assert "no dark" in q.report([(0.5, boxed(20, 230))])[0]
assert q.report([(1.0, solid(128))]) == ["visual qa (warning): near_empty at 1.0s"]
box = {"x": 20, "y": 60, "w": 70, "h": 70}
one, two = {**box, "id": 0, "up": [], "text": "one"}, {**box, "id": 1, "up": [], "text": "two"}
assert q.overlaps([one, two]) == [("one", "two")]
assert q.overlaps([one, {**two, "up": [0]}]) == []
assert q.overlaps([one, {**two, "x": 95}]) == []
assert q.contrast(boxed(0, 255)) > 20
faint = boxed(120, 135)
assert "low text contrast" in q.text_lines([(1.0, faint, [one]), (2.0, faint, [one])])[0]
assert "no repeated" in q.text_lines([(1.0, faint, [one])])[0]
assert "no repeated" in q.text_lines([(1.0, faint, [one, {**one, "id": 99}])])[0]  # stacked layers, one moment
empty, full = solid(128), boxed(20, 230)
assert q.blocking([(i, empty if i < 6 else full) for i in range(12)]).startswith("VISUAL QA FAIL: 6 of 12")
assert q.blocking([(i, empty if i < 5 else full) for i in range(12)]) is None
assert q.blocking([]) is None
print("visual_qa PASS")
