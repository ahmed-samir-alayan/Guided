# SPDX-FileCopyrightText: 2026 Eng. Ahmed Samir
# SPDX-License-Identifier: MIT
"""Draw the small SVG charts for the one-page brief."""

if __name__ == "__main__":  # this file is a library, so point to the command
    print("Part of brief.py. Run: brief.py --help")
    raise SystemExit(0)

from fractions import Fraction
from html import escape
import math

from comparelib.reading import show

WIDTH, TOP, GUTTER = 686, 44, 150


class Pen:
    """Collect SVG parts. Positions are physical, so the text anchor is swapped for right-to-left text."""

    def __init__(self, height, rtl, title):
        self.height, self.rtl, self.title, self.parts = height, rtl, title, []

    def text(self, x, y, words, kind="", side="left"):
        anchor = {"left": "start", "right": "end", "middle": "middle"}[side]
        if self.rtl and anchor != "middle":
            anchor = "end" if anchor == "start" else "start"
        self.parts.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" class="{kind}">{escape(words)}</text>')

    def add(self, part):
        self.parts.append(part)

    def svg(self):
        way = "rtl" if self.rtl else "ltr"
        return (f'<svg viewBox="0 0 {WIDTH} {self.height}" role="img" aria-label="{escape(self.title, quote=True)}" '
                f'direction="{way}">{"".join(self.parts)}</svg>')


def wrap(words, size=20, lines=2):
    rows = [""]
    for word in words.split():
        if rows[-1] and len(rows[-1]) + len(word) + 1 > size:
            rows.append(word)
        else:
            rows[-1] = f"{rows[-1]} {word}".strip()
    kept = rows[:lines]
    if len(rows) > lines:
        kept[-1] = kept[-1][:size - 1] + "…"
    return [row if len(row) <= size + 6 else row[:size + 5] + "…" for row in kept]


def nice_ticks(low, high, count=4):
    span = float(high - low) or 1.0
    raw = span / count
    size = 10 ** math.floor(math.log10(raw))
    step = next(size * m for m in (1, 2, 2.5, 5, 10) if size * m >= raw)
    step = Fraction(step).limit_denominator(10 ** 6)
    first = math.floor(low / step)
    return [step * n for n in range(first, math.ceil(high / step) + 1)]


def lines(chart, words, label, rtl, title):
    """Series over one input, with the expected value, the possible range, and the turning point."""
    pen, height = Pen(262, rtl, title), 262
    floor, right = height - 40, WIDTH - GUTTER
    first, last = chart["range"]
    ys = [y for _, points in chart["series"] for _, y in points]
    ticks = nice_ticks(min(ys), max(ys))
    low, high = ticks[0], ticks[-1]
    left = 16 + 7 * max(len(show(tick)) for tick in ticks)
    at_x = lambda x: left + float((x - first) / (last - first)) * (right - left)  # noqa: E731
    at_y = lambda y: floor - float((y - low) / (high - low)) * (floor - TOP)  # noqa: E731
    point = (lambda n: f"{show(n * 100)}%") if chart.get("percent") else show
    flip = chart.get("flip")
    flip_text = f"{words['flip']} {short_percent(flip) if chart.get('percent') else show(flip)}" if flip is not None else ""
    if chart.get("low") is not None:
        x1, x2 = at_x(chart["low"]), at_x(chart["high"])
        pen.add(f'<rect class="band" x="{x1:.1f}" y="{TOP}" width="{x2 - x1:.1f}" height="{floor - TOP}"/>')
        pen.text((x1 + x2) / 2, floor + 17, f"{words['range']}: {point(chart['low'])} – {point(chart['high'])}", "quiet", "middle")
    for tick in ticks:
        pen.add(f'<line class="grid" x1="{left}" x2="{right}" y1="{at_y(tick):.1f}" y2="{at_y(tick):.1f}"/>')
        pen.text(left - 8, at_y(tick) + 4, show(tick), "quiet", "right")
    ends = []
    for index, (name, points) in enumerate(chart["series"]):
        path = " ".join(f"{at_x(x):.1f},{at_y(y):.1f}" for x, y in points)
        pen.add(f'<polyline class="s{min(index, 2)}" points="{path}"/>')
        rows = wrap(label(name))
        ends.append([at_y(points[-1][1]) + 4 - (len(rows) - 1) * 7, rows, min(index, 2)])
    ends.sort(key=lambda item: item[0])
    bottom = TOP
    for item in ends:  # keep the names apart, moving down
        item[0] = max(item[0], bottom)
        bottom = item[0] + 15 * len(item[1]) + 5
    over = max(bottom - 5 - (height - 14), 0)
    for y, rows, index in ends:
        for step, row in enumerate(rows):
            pen.text(right + 10, y - over + step * 15, row, f"t{index}")
    now = chart.get("now")
    if now is not None:
        pen.add(f'<line class="now" x1="{at_x(now):.1f}" x2="{at_x(now):.1f}" y1="{TOP}" y2="{floor}"/>')
        side = "right" if flip is not None and at_x(now) <= at_x(flip) else "left"
        near = min(max(at_x(now), left + 60), right - 60) if flip is None else at_x(now)
        pen.text(near + (-4 if side == "right" else 4) * (flip is not None), TOP - 10,
                 f"{words['expected']} {point(now)}", "strong", side if flip is not None else "middle")
    for spot in chart.get("other_flips", ()):
        pen.add(f'<circle class="flip" cx="{at_x(spot):.1f}" cy="{at_y(value_at(chart["series"][0][1], spot)):.1f}" r="4"/>')
    if flip is not None:
        y = value_at(chart["series"][0][1], flip)
        side = "left" if now is None or at_x(now) <= at_x(flip) else "right"
        pen.add(f'<line class="now" stroke-dasharray="2 3" x1="{at_x(flip):.1f}" x2="{at_x(flip):.1f}" y1="{TOP}" y2="{floor}"/>')
        pen.add(f'<circle class="flip" cx="{at_x(flip):.1f}" cy="{at_y(y):.1f}" r="5"/>')
        pen.text(at_x(flip) + (4 if side == "left" else -4), TOP - 10, flip_text, "strong", side)
    pen.text((left + right) / 2, height - 6, label(chart["x"]), "quiet", "middle")
    if chart.get("unit"):
        pen.text(left - 8, TOP - 26, label(chart["unit"]), "quiet", "right" if len(label(chart["unit"])) < 8 else "left")
    return pen.svg()


def short_percent(share):
    return f"{show(Fraction(round(share * 1000), 10))}%"


def value_at(points, x):
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        if x1 <= x <= x2:
            return y1 if x1 == x2 else y1 + (y2 - y1) * (x - x1) / (x2 - x1)
    return points[-1][1]


def bars(chart, words, label, rtl, title):
    """One bar for each path or option, from a shared zero line."""
    rows = chart["bars"][:6]
    pen = Pen(len(rows) * 30 + 12, rtl, title)
    low, high = min(0, *(v for _, v in rows)), max(0, *(v for _, v in rows))
    span = float(high - low) or 1.0
    start, room = 210, WIDTH - 210 - 110
    if low < 0:
        start, room = 300, WIDTH - 300 - 110
    zero = start + float(0 - low) / span * room if low < 0 else start
    for index, (name, value) in enumerate(rows):
        y, size = 6 + index * 30, abs(float(value)) / span * room
        x = zero if value >= 0 else zero - size
        pen.add(f'<rect class="b{0 if index == 0 else 1}" x="{x:.1f}" y="{y}" width="{max(size, 1):.1f}" height="19"/>')
        pen.text(0 if not rtl else 200, y + 14, wrap(label(name), 28, 1)[0], "strong" if index == 0 else "",
                 "left" if not rtl else "right")
        pen.text(x + max(size, 1) + 7, y + 14, f"{show(value)} {label(chart['unit']) if chart['unit'] else ''}".strip(),
                 "strong" if index == 0 else "")
    pen.add(f'<line class="now" x1="{zero:.1f}" x2="{zero:.1f}" y1="0" y2="{len(rows) * 30}"/>')
    return pen.svg()


def stack(chart, words, label, rtl, title):
    """The capacity as one bar, cut into the chosen items."""
    parts = [(name, size) for name, size in chart["parts"] if size > 0][:8]
    pen = Pen(46 + 19 * len(parts) + (19 if chart["have"] > sum(s for _, s in parts) else 0), rtl, title)
    have, x = max(chart["have"], sum(size for _, size in parts)) or 1, 0.0
    unit = label(chart["unit"])
    free = have - sum(size for _, size in parts)
    for index, (name, size) in enumerate(parts + ([(None, free)] if free > 0 else [])):
        width = float(size / have) * WIDTH
        left = x if not rtl else WIDTH - x - width
        pen.add(f'<rect class="{"b2" if name is None else "b0"} cut" x="{left:.1f}" y="0" width="{width:.1f}" height="30"/>')
        if width > 20:
            pen.text(left + width / 2, 20, str(index + 1) if name is not None else show(size), "on" if name is not None else "", "middle")
        text = words["free"] if name is None else f"{index + 1}. {label(name)}"
        y = 50 + index * 19
        pen.text(0 if not rtl else WIDTH, y, text, "" if name is not None else "quiet", "left" if not rtl else "right")
        pen.text(WIDTH if not rtl else 0, y, f"{show(size)} {unit}", "quiet", "right" if not rtl else "left")
        x += width
    return pen.svg()


DRAW = {"lines": lines, "bars": bars, "stack": stack}
