"""Cover for fuel-surcharge-impact-viz in the new site design: words on the left, one chart on the right, on white.

The chart is the three calculated lines from the first cover (fuel surcharge as a share of the freight bill, weekly
since 2006), with the same formulas as src/calculator.template.html and the saved files it is built from:
data/processed/diesel.json and surcharge_model.json. Nothing is downloaded.

    python3 scripts/cover_v2.py
"""
import json
from datetime import date
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.expanduser("~/.claude/d4tp-process"))
import d4tp_chart_style as d4  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SLUG = "fuel-surcharge-impact-viz"
OUT = ROOT / "posts" / SLUG / "images" / "v2" / f"{SLUG}-hero-1680x1080.png"
PROC = ROOT / "data" / "processed"
BLUE = d4.ACCENT
d4.use()
plt.rcParams["text.parse_math"] = False
W, H = 1680, 1080


def px(size):
    """Font size in points for a size in pixels."""
    return size * 72 / d4.DPI


def cover_figure(kicker, headline, subline):
    """The Step 2d cover: words in the left column. Returns the figure and a helper that places axes by pixels from the top left."""
    fig = plt.figure(figsize=(W / d4.DPI, H / d4.DPI), dpi=d4.DPI)
    y = (H - (40 + 62 + 76 * len(headline) + 26 + 48 * len(subline))) // 2 - 20
    fig.add_artist(plt.Rectangle((140 / W, 1 - (y + 8) / H), 64 / W, 8 / H, color=BLUE, transform=fig.transFigure))

    def t(y, s, size, font, c, w):
        fig.text(140 / W, 1 - y / H, s, fontsize=px(size), family=font, color=c, fontweight=w, va="top")
    t(y + 40, kicker, 30, "Inter", BLUE, "semibold")
    y += 102
    for s in headline:
        t(y, s, 64, "Schibsted Grotesk", d4.TEXT, "bold")
        y += 76
    y += 26
    for s in subline:
        t(y, s, 36, "Inter", d4.TEXT_MUTED, "normal")
        y += 48
    t(H - 138, "Data 4 The People", 28, "Inter", d4.TEXT, "semibold")

    def axes(x, y, w, h):
        ax = fig.add_axes([x / W, 1 - (y + h) / H, w / W, h / H])
        ax.grid(False)
        return ax
    return fig, axes


def shares():
    """Weekly share of the bill by mode, as the calculator's history() works it out."""
    diesel = json.loads((PROC / "diesel.json").read_text())
    model = json.loads((PROC / "surcharge_model.json").read_text())
    t, eff = model["truckload"], model["effective"]

    def truckload(d):
        f = max(0, (d - t["base_price"]) / t["mpg"])
        return 100 * f / (t["base_rate_per_mile"] + f)

    def fitted(k, d):
        p = max(0, eff[k]["a"] + eff[k]["b"] * d)
        return 100 * p / (100 + p)
    months = {}
    for d, v in diesel:
        months.setdefault(d[:7], []).append(v)

    def lagged(d):
        n = int(d[:4]) * 12 + int(d[5:7]) - 1 - eff["rail"]["lag_months"]
        a = months[f"{n // 12}-{n % 12 + 1:02d}"]
        return sum(a) / len(a)
    # the numbers printed on the first cover, for the week of September 21, 2026
    day, price = diesel[-1]
    got = day, price, *(round(v, 1) for v in (truckload(price), fitted("ltl", price), fitted("rail", price)))
    assert got == ("2026-09-21", 6.529, 26.0, 26.0, 20.2), got
    print("matches the first cover:", got)
    rows = [(date.fromisoformat(d), truckload(v), fitted("ltl", v), fitted("rail", lagged(d))) for d, v in diesel if d >= "2006"]
    return list(zip(*rows))


def main():
    x, tl, ltl, rail = shares()
    fig, axes = cover_figure("INTERACTIVE CALCULATOR", ["How diesel", "prices reach", "freight bills"],
                             ["Fuel surcharge share of", "the bill, 2006 to 2026"])
    ax = axes(770, 270, 780, 560)
    for y, slot, z in ((rail, 2, 3), (ltl, 1, 4), (tl, 0, 5)):
        ax.plot(x, y, color=d4.SERIES[slot], lw=2.5, zorder=z)
    ax.set_xlim(date(2006, 1, 1), date(2027, 1, 1))
    ax.set_ylim(0, 30)
    ax.grid(True, axis="y")
    ax.set_yticks([0, 10, 20, 30], ["0%", "10%", "20%", "30%"], fontsize=px(30))
    ax.set_xticks([date(y, 1, 1) for y in (2006, 2011, 2016, 2021, 2026)], ["2006", "2011", "2016", "2021", "2026"], fontsize=px(30))
    at = 770
    for s, slot in (("Truckload", 0), ("Less than truckload", 1), ("Rail", 2)):
        w = fig.text(at / W, 1 - 215 / H, s, fontsize=px(32), color=d4.SERIES_TEXT[slot], fontweight="semibold", va="center")
        at += w.get_window_extent(fig.canvas.get_renderer()).width + 45
    d4.save(fig, OUT)
    print("highest", round(max(max(tl), max(ltl), max(rail)), 1), "weeks", len(x), "wrote", OUT)


if __name__ == "__main__":
    main()
