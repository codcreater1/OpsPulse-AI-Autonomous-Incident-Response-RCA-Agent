"""Draw the README figures: python3 scripts/draw_readme.py

Plain animated SVG in a light and a dark version, without dependencies.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

Theme = dict[str, Any]
Colors = tuple[str, str, str]
Point = Sequence[float]

OUT = Path(__file__).resolve().parents[1] / "docs" / "images"
FONT = "ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"

THEMES: dict[str, Theme] = {
    "light": {
        "sky": ("#cddcfa", "#f3f7ff"),
        "grid": "#b7c9ee",
        "surface": "#ffffff",
        "ink": "#14203a",
        "muted": "#4c5b78",
        "hairline": "#dfe4ec",
        "accent": "#257de0",
        "trace": "#94abd8",
        "tile": ("#ffffff", "#d5dff2", "#bccae6"),
        "off": ("#e6ecf7", "#c9d4e8", "#b3c0d8"),
    },
    "dark": {
        "sky": ("#111a30", "#0d1117"),
        "grid": "#1d2946",
        "surface": "#0d1117",
        "ink": "#f0f4ff",
        "muted": "#a3b1cc",
        "hairline": "#2a2f37",
        "accent": "#338ced",
        "trace": "#3d5a8f",
        "tile": ("#24335a", "#1a2646", "#131d37"),
        "off": ("#33425f", "#27334d", "#1e283f"),
    },
}
# top, front, side
BLUE = ("#7db4f7", "#338ced", "#1f62b0")
NAVY = ("#4a5f8c", "#33466e", "#243353")
WHITE = ("#ffffff", "#f3f6fc", "#c9d3e6")
GREEN = ("#7fe0a0", "#2fb85f", "#1f8a44")
ORANGE = ("#ffb38a", "#f47230", "#bb4f18")
VIOLET = ("#b3a2f7", "#7c5fe8", "#5a40bd")
RED = ("#ffb1ad", "#e5534b", "#b3352e")
PAPER_INK, PAPER_MUTED = "#1b2333", "#5c6880"


class Scene:
    """Boxes in a fixed parallel projection: x runs right, y towards the reader, z up."""

    def __init__(
        self,
        origin: tuple[float, float],
        x: tuple[float, float] = (46, 8),
        y: tuple[float, float] = (-26, 22),
        z: float = 44,
    ) -> None:
        self.origin, self.x, self.y, self.z = origin, x, y, z

    def at(self, x: float, y: float, z: float = 0.0) -> tuple[float, float]:
        ox, oy = self.origin
        return (
            round(ox + x * self.x[0] + y * self.y[0], 1),
            round(oy + x * self.x[1] + y * self.y[1] - z * self.z, 1),
        )

    def face(self, corners: Sequence[Point], fill: str, extra: str = "") -> str:
        points = " ".join("{},{}".format(*self.at(*c)) for c in corners)
        return f'<polygon points="{points}" fill="{fill}"{extra}/>'

    def box(self, x: Point, y: Point, z: Point, colors: Colors) -> str:
        (x0, x1), (y0, y1), (z0, z1) = x, y, z
        top, front, side = colors
        return (
            self.face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], top)
            + self.face([(x1, y0, z1), (x1, y1, z1), (x1, y1, z0), (x1, y0, z0)], side)
            + self.face([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], front)
        )

    def write(
        self, x: float, y: float, z: float, words: str, size: float, fill: str, weight: int = 400, anchor: str = "start"
    ) -> str:
        """Text lying on a front face."""
        px, py = self.at(x, y, z)
        slope = round(self.x[1] / self.x[0], 3)
        return (
            f'<text transform="matrix(1 {slope} 0 1 {px} {py})" font-size="{size}" fill="{fill}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{words}</text>'
        )

    def line(self, points: Sequence[Point], stroke: str, width: float = 2, extra: str = "") -> str:
        path = "M" + "L".join("{} {}".format(*self.at(*p)) for p in points)
        return (
            f'<path d="{path}" fill="none" stroke="{stroke}" stroke-width="{width}" '
            f'stroke-linejoin="round" stroke-linecap="round"{extra}/>'
        )

    def trace(self, points: Sequence[Point], color: str, light: str, delay: float = 0.0) -> str:
        """A line on the floor with a light running along it."""
        pulse = f' class="pulse" style="animation-delay:-{delay}s" pathLength="100" stroke-dasharray="10 90"'
        return self.line(points, color, 6) + self.line(points, light, 6, pulse)


def label(point: tuple[float, float], name: str, note: str, t: Theme) -> str:
    """Upright text over an object."""
    x, y = point
    return (
        f'<text x="{x}" y="{y}" font-size="22" font-weight="700" fill="{t["ink"]}" '
        f'text-anchor="middle">{name}</text>'
        f'<text x="{x}" y="{y + 22}" font-size="17" fill="{t["muted"]}" '
        f'text-anchor="middle">{note}</text>'
    )


def person(s: Scene, x: float, y: float, colors: Colors) -> str:
    """A figure made of a box and a ball."""
    px, py = s.at(x, y, 2.05)
    return (
        s.box((x - 0.42, x + 0.42), (y - 0.3, y + 0.3), (0, 1.5), colors)
        + f'<circle cx="{px}" cy="{py}" r="19" fill="#f2c6a0"/>'
        f'<path d="M{px - 19} {py}a19 19 0 0 1 38 0q-19 -12 -38 0" fill="#4b3326"/>'
    )


STYLE = (
    ".pulse{animation:pulse 3.2s linear infinite}"
    "@keyframes pulse{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}"
    ".blink{animation:blink 2.4s ease-in-out infinite alternate}"
    "@keyframes blink{from{opacity:.3}to{opacity:1}}"
    ".hover{animation:hover 3s ease-in-out infinite alternate}"
    "@keyframes hover{from{transform:translateY(3px)}to{transform:translateY(-6px)}}"
)


def svg(width: float, height: int, words: str, body: str, style: str = "") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{words}" font-family="{FONT}"><style>{style}'
        "@media (prefers-reduced-motion:reduce){*{animation-play-state:paused!important}}"
        f"</style>\n{body}\n</svg>\n"
    )


def stage(t: Theme, s: Scene, height: int, parts: list[str], words: str, style: str = "") -> str:
    """A scene on a grid floor inside a rounded frame."""
    floor = []
    for i in range(-22, 23, 2):
        floor.append(s.line([(i, -13, -0.6), (i, 13, -0.6)], t["grid"], 1))
    for i in range(-13, 14, 2):
        floor.append(s.line([(-22, i, -0.6), (22, i, -0.6)], t["grid"], 1))
    body = [
        '<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
        f'<stop stop-color="{t["sky"][0]}"/><stop offset="1" stop-color="{t["sky"][1]}"/>'
        f'</linearGradient><clipPath id="frame"><rect width="1200" height="{height}" rx="18"/>'
        "</clipPath></defs>",
        f'<g clip-path="url(#frame)"><rect width="1200" height="{height}" fill="url(#sky)"/>',
        *floor,
        *parts,
        "</g>",
    ]
    return svg(1200, height, words, "\n".join(body), STYLE + style)


def save(figures: dict[str, Callable[[Theme], str]]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, draw in figures.items():
        for theme, colors in THEMES.items():
            (OUT / f"{name}-{theme}.svg").write_text(draw(colors), encoding="utf-8")


def rack(s: Scene, x: float) -> str:
    parts = [s.box((x - 0.95, x + 0.95), (-0.9, 0.9), (0, 3.0), NAVY)]
    for i in range(5):
        z = 0.22 + i * 0.54
        slot = [(x - 0.8, 0.9, z), (x + 0.8, 0.9, z), (x + 0.8, 0.9, z + 0.4), (x - 0.8, 0.9, z + 0.4)]
        parts.append(s.face(slot, "#141f38"))
        broken = i == 3
        for k in range(4):
            a = x - 0.66 + k * 0.34
            lamp = [(a, 0.9, z + 0.12), (a + 0.2, 0.9, z + 0.12), (a + 0.2, 0.9, z + 0.28), (a, 0.9, z + 0.28)]
            delay = 0 if broken else round((i * 3 + k) * 0.37, 2)
            look = f' class="blink" style="animation-delay:-{delay}s"'
            parts.append(s.face(lamp, "#ff5a5f" if broken else "#5fe39a", look))
    return "".join(parts)


def chip(s: Scene, x: float) -> str:
    parts = [s.box((x - 1.25, x + 1.25), (-1.2, 1.2), (0, 0.3), NAVY)]
    parts.append(s.box((x - 0.9, x + 0.9), (-0.85, 0.85), (0.3, 1.0), BLUE))
    parts.append(s.write(x, 0.85, 0.5, "LLM", 18, "#ffffff", 800, "middle"))
    for i, (a, b) in enumerate(((-0.5, -0.4), (0.4, -0.5), (0.5, 0.4), (-0.4, 0.45), (0, 0))):
        cube = s.box((x + a - 0.12, x + a + 0.12), (b - 0.12, b + 0.12), (1.2, 1.44), BLUE)
        parts.append(f'<g class="hover" style="animation-delay:-{i * 0.9:.1f}s">{cube}</g>')
    return "".join(parts)


def gate(s: Scene, x: float) -> str:
    beam = [(x, -0.9, 0), (x, 0.9, 0), (x, 0.9, 2.3), (x, -0.9, 2.3)]
    return (
        s.box((x - 0.35, x + 0.35), (-1.35, -0.9), (0, 2.3), GREEN)
        + s.face(beam, "#5fe39a", ' class="blink"')
        + s.box((x - 0.35, x + 0.35), (0.9, 1.35), (0, 2.3), GREEN)
        + s.box((x - 0.8, x + 0.8), (-1.55, 1.55), (2.3, 2.95), GREEN)
        + s.write(x, 1.55, 2.47, "CHECK", 17, "#ffffff", 800, "middle")
    )


def reviewer(s: Scene, x: float) -> str:
    desk = s.box((x - 1.3, x + 1.3), (0.35, 1.1), (0, 0.95), WHITE)
    screen = s.box((x - 0.2, x + 1.1), (0.45, 0.6), (0.95, 1.85), NAVY)
    return person(s, x - 0.35, -0.55, ORANGE) + desk + screen


def draft(s: Scene, x: float) -> str:
    parts = [s.box((x - 1.15, x + 1.15), (-0.15, 0.15), (0.1, 2.9), WHITE)]
    parts.append(s.write(x - 0.9, 0.15, 2.35, "DRAFT PR", 16, PAPER_MUTED, 800))
    for i, (sign, color, width) in enumerate((("-", RED[1], 1.3), ("+", GREEN[1], 1.55), ("+", GREEN[1], 0.9))):
        z = 1.75 - i * 0.5
        bar = [(x - 0.6, 0.15, z), (x - 0.6 + width, 0.15, z), (x - 0.6 + width, 0.15, z + 0.22)]
        parts.append(s.write(x - 0.92, 0.15, z, sign, 20, color, 800))
        parts.append(s.face([*bar, (x - 0.6, 0.15, z + 0.22)], color))
    return f'<g class="hover">{"".join(parts)}</g>'


STATIONS = [
    (-10, rack, "Crash", "trace and source"),
    (-5, chip, "Root cause", "written by a model"),
    (0, gate, "Quality gate", "plain code, no model"),
    (5, reviewer, "Reviewer", "approves or rejects"),
    (10, draft, "Draft PR", "never merged by itself"),
]


def hero(t: Theme) -> str:
    s = Scene((600, 330))
    parts = []
    for i in range(4):
        x = STATIONS[i][0]
        parts.append(s.trace([(x, 0, -0.02), (x + 5, 0, -0.02)], t["trace"], "#5fb0ff", round(i * 0.8, 1)))
    back = [(0, 1.5, -0.3), (0, 3.6, -0.3), (-5, 3.6, -0.3), (-5, 1.5, -0.3)]
    parts.append(s.trace(back, "#c9824f", "#ffc08f"))
    parts.append(s.write(-2.5, 4.35, -0.45, "not good enough: try again", 18, t["ink"], 600, "middle"))
    for x, draw, name, note in STATIONS:
        parts.append(s.box((x - 1.6, x + 1.6), (-1.6, 1.6), (-0.3, 0), t["tile"]))
        parts.append(draw(s, x))
        px, py = s.at(x, 0, 0)
        parts.append(label((px, py - 208), name, note, t))
    words = (
        "A crash goes to a model that writes a root cause. A quality gate made of plain code checks it "
        "and sends weak answers back. A reviewer approves or rejects, and only then a draft pull request opens."
    )
    return stage(t, s, 480, parts, words)


# Numbers and intervals from docs/MEASUREMENTS.md
RESULTS = [
    ("Quotes that exist word for word in the code", "held-out cases", 21, 21, 85, 100),
    ("Injected bugs: the right file to fix", "real repository", 12, 12, 76, 100),
    ("Category of the root cause", "held-out cases", 9, 10, 60, 98),
    ("Accepted patches that pass the real test", "real bug-fix history", 18, 27, 48, 81),
]


def results(t: Theme) -> str:
    left, right, top, step = 520, 1050, 34, 78
    height = top + step * len(RESULTS) + 40

    def place(percent: float) -> float:
        return round(left + (right - left) * percent / 100, 1)

    parts = [f'<rect width="1200" height="{height}" fill="{t["surface"]}"/>']
    for tick in (0, 25, 50, 75, 100):
        x = place(tick)
        parts.append(f'<path d="M{x} 12V{height - 40}" stroke="{t["hairline"]}"/>')
        parts.append(
            f'<text x="{x}" y="{height - 14}" font-size="17" fill="{t["muted"]}" text-anchor="middle">{tick} %</text>'
        )
    for i, (name, note, good, total, low, high) in enumerate(RESULTS):
        y = top + i * step + 12
        color = ORANGE[1] if i == len(RESULTS) - 1 else t["accent"]
        parts.append(
            f'<text x="24" y="{y - 2}" font-size="21" font-weight="600" fill="{t["ink"]}">{name}</text>'
            f'<text x="24" y="{y + 22}" font-size="17" fill="{t["muted"]}">{note}</text>'
            f'<path d="M{place(low)} {y}H{place(high)}" stroke="{color}" stroke-width="6" stroke-linecap="round" '
            'opacity=".4"/>'
            f'<circle cx="{place(100 * good / total)}" cy="{y}" r="10" fill="{color}" stroke="{t["surface"]}" '
            'stroke-width="2"/>'
            f'<text x="{right + 26}" y="{y + 7}" font-size="21" font-weight="700" fill="{t["ink"]}">'
            f"{good} of {total}</text>"
        )
    words = "Results with 95 percent intervals. " + " ".join(
        f"{name}: {good} of {total}, {low} to {high} percent." for name, _, good, total, low, high in RESULTS
    )
    return svg(1200, height, words, "\n".join(parts))


if __name__ == "__main__":
    save({"readme-hero": hero, "readme-results": results})
