"""Pure python test of visual_gate.run with a fake page (no browser). The JS helpers are not covered here."""
import visual_gate as gate


class Page:
    def __init__(self, checks, results):
        self.checks, self.results, self.t = checks, results, None

    def evaluate(self, script, arg=None):
        if script == gate.DECLARED:
            return bool(self.checks)
        if script == gate.LIST:
            return self.checks
        if script == gate.EVAL:
            return self.results.get((arg, self.t))
        return None


def run(checks, results):
    page = Page(checks, results)
    return gate.run(page, lambda t: setattr(page, "t", t), 8)


fails, moments = run([{"name": "hand", "at": [2.4, 3.0]}], {(0, 3.0): "gap 0.90"})
assert fails == ["hand at 3.00s: gap 0.90"] and moments == [2.4, 3.0]
assert "FAIL" in gate.line(fails, moments)
assert run([{"name": "x", "at": []}], {})[0]
assert run([{"name": "x", "at": [9]}], {})[0]
assert "NO CHECKS" in gate.line(*run([], {}))
assert "passed" in gate.line(*run([{"name": "ok", "at": [1]}], {}))
three = "import * as THREE from 'three';"
assert gate.run(Page([], {}), None, 8, three)[0]
assert not gate.run(Page([], {}), None, 8, "<h1>2D</h1>")[0]
import page_ready  # noqa: E402
assert not gate.run(Page([], {}), None, 8, page_ready.importmap("<h1>2D</h1>", "http://x/") + "<h1>2D</h1>")[0]
assert gate.run(Page([], {}), None, 8, page_ready.importmap(three, "http://x/") + three)[0]
print("visual gate: all tests passed")
