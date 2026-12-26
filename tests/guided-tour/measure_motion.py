#!/usr/bin/env python3
"""Measure the glide between steps: frames, main-thread time and layout, on a normal and a slowed-down CPU.

Not part of run.py, because a busy machine changes the numbers. Run it alone and read the table.
"""
from browser import BrowserCase

ROWS = "const t = document.createElement('table'); t.innerHTML = Array.from({ length: 1500 }, (_, i) => `<tr><td>Row ${i}</td><td>${i * 7}</td><td>words words words</td></tr>`).join(''); document.body.append(t);"
WALK = """async () => {
  const gaps = []; let last = 0, isOn = true;
  const watch = (t) => { if (last) gaps.push(t - last); last = t; if (isOn) requestAnimationFrame(watch); };
  requestAnimationFrame(watch);
  for (let i = 0; i < 10; i += 1) { (i % 2 ? tour.back : tour.next)(); await new Promise((ok) => setTimeout(ok, 420)); }
  isOn = false;
  gaps.sort((a, b) => a - b);
  return { frames: gaps.length, p50: gaps[gaps.length >> 1], p95: gaps[Math.floor(gaps.length * 0.95)], max: gaps.at(-1), late: gaps.filter((g) => g > 25).length };
}"""


class Motion(BrowserCase):
    path = "tests/guided-tour/elements.html"

    def runTest(self):
        print(f"{'screen':>10} {'cpu':>4} {'frames':>7} {'p50':>6} {'p95':>6} {'max':>6} {'late':>5} {'main ms/s':>10} {'layout ms/s':>12}")
        for width, dots in ((1280, 1), (360, 3)):
            for slow in (1, 4, 6):
                context = self.browser.new_context(viewport={"width": width, "height": 800}, device_scale_factor=dots)
                page = context.new_page()
                page.goto(self.base + self.path)
                page.wait_for_function("isReady")
                page.evaluate(ROWS)
                page.evaluate("make([{ id: 'a', target: '#tool' }, { id: 'b', target: '#sort' }]).start()")
                page.wait_for_timeout(600)
                tools = context.new_cdp_session(page)
                tools.send("Emulation.setCPUThrottlingRate", {"rate": slow})
                tools.send("Performance.enable")
                read = lambda: {m["name"]: m["value"] for m in tools.send("Performance.getMetrics")["metrics"]}
                before = read()
                seen = page.evaluate(WALK)
                after = read()
                cost = lambda name: 1000 * (after[name] - before[name]) / 4.2
                print(f"{width}@{dots}x".rjust(10), f"{slow}x".rjust(4), str(seen["frames"]).rjust(7), *(f"{seen[k]:.1f}".rjust(6) for k in ("p50", "p95", "max")),
                      str(seen["late"]).rjust(5), f"{cost('TaskDuration'):.0f}".rjust(10), f"{cost('LayoutDuration'):.0f}".rjust(12))
                context.close()


if __name__ == "__main__":
    import unittest
    unittest.main(argv=["measure_motion", "Motion"])
