"""SVG-версия баннера: гора монет БЕЗ фона (прозрачный) + мерцающие искры.

Запуск:
    python make_coins_svg.py      -> assets/coins.svg

Зачем SVG:
  * фон прозрачный по-настоящему, поэтому картинка одинаково смотрится
    и в тёмной, и в светлой теме (GIF так не умеет — только 1-битная альфа);
  * вектор: чёткий на любом зуме, вес меньше;
  * анимация искр — CSS keyframes внутри SVG, работает в <img>.

Объём монетам даёт не отдельная тень, а градиент: у каждой монеты
свой вертикальный перелив от светлого верха к тёмному низу.
"""

from __future__ import annotations

import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "assets")
OUT_SVG = os.path.join(OUT_DIR, "coins.svg")

W, H = 800, 220
BASE_Y = 208
SEED = 20261204

GOLD = [
    (112, 66, 10),
    (140, 86, 12),
    (166, 104, 14),
    (190, 124, 18),
    (212, 146, 24),
    (230, 168, 32),
    (243, 190, 48),
    (252, 210, 78),
    (255, 228, 124),
    (255, 242, 190),
]
STROKE = "#6d4509"
SPARK_FILL = "#FFF6D8"
SPARK_STROKE = "#A96A12"

MOUNDS = [
    (118, 48, 76),
    (688, 56, 84),
    (400, 126, 168),
]

DENSITY = 0.036

random.seed(SEED)


def hill_y(x: float, peak_x: float, peak_h: float, sigma: float) -> float:
    g = math.exp(-((x - peak_x) / sigma) ** 2)
    noise = 6.0 * math.sin(x / 37.0 + peak_x) + 4.2 * math.sin(x / 14.0 + peak_x * 0.5)
    return BASE_Y - peak_h * g - noise * g


def skyline(x: float) -> float:
    return min(hill_y(x, *m) for m in MOUNDS)


def base_y(x: float) -> float:
    """Низ кургана чуть волнистый — чтобы не выглядел обрезанным по линейке."""
    return BASE_Y + 3.0 * math.sin(x / 43.0 + 1.1)


def hexc(rgb: tuple[int, int, int]) -> str:
    return "#%02x%02x%02x" % rgb


def mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def build_coins() -> list[tuple[float, float, float, float, int]]:
    coins: list[tuple[float, float, float, float, int]] = []
    for peak_x, peak_h, sigma in MOUNDS:
        count = int(peak_h * sigma * DENSITY)
        for _ in range(count):
            x = random.gauss(peak_x, sigma * 0.66)
            if not (-20 < x < W + 20):
                continue
            top = hill_y(x, peak_x, peak_h, sigma)
            if top > BASE_Y - 10:
                continue
            y = random.uniform(top + 4, BASE_Y)
            rx = random.uniform(11.0, 18.0)
            ry = rx * random.uniform(0.5, 0.62)
            depth = (BASE_Y - y) / max(1.0, BASE_Y - top)
            tone = int(round(3.1 + depth * 5.0 + random.uniform(-1.6, 1.6)))
            coins.append((x, y, rx, ry, max(0, min(len(GOLD) - 1, tone))))
    coins.sort(key=lambda c: c[1])  # верхние раньше — нижние перекрывают
    return coins


def silhouette_path() -> str:
    pts = [f"M0,{base_y(0):.1f}"]
    for x in range(0, W + 1, 4):
        pts.append(f"L{x},{skyline(x):.1f}")
    for x in range(W, -1, -4):
        pts.append(f"L{x},{base_y(x):.1f}")
    pts.append("Z")
    return " ".join(pts)


def build_sparkles() -> list[dict]:
    out = []
    for _ in range(26):
        x = random.uniform(30, W - 30)
        top = skyline(x)
        y = random.uniform(top + 14, min(H - 26, top + 92))
        if y <= top + 6:
            continue
        out.append(
            {
                "x": x,
                "y": y,
                "size": random.uniform(0.42, 0.85),
                "delay": -round(random.uniform(0, 2.1), 2),
            }
        )
    return out


SPARKLES = build_sparkles()


def sparkles() -> list[str]:
    out = []
    for sp in SPARKLES:
        out.append(
            f'<g class="s" style="animation-delay:{sp["delay"]}s">'
            f'<use xlink:href="#spark" href="#spark" '
            f'transform="translate({sp["x"]:.1f},{sp["y"]:.1f}) scale({sp["size"]:.2f})"/>'
            f"</g>"
        )
    return out


coins = build_coins()

parts: list[str] = []
parts.append(
    f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
    f'width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">'
)

grads = []
for i, c in enumerate(GOLD):
    light = mix(c, (255, 250, 225), 0.45)
    dark = mix(c, (72, 42, 6), 0.45)
    grads.append(
        f'<linearGradient id="c{i}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{hexc(light)}"/>'
        f'<stop offset="0.55" stop-color="{hexc(c)}"/>'
        f'<stop offset="1" stop-color="{hexc(dark)}"/>'
        f"</linearGradient>"
    )

parts.append(
    "<defs>"
    + "".join(grads)
    + "<style>"
    "@keyframes twinkle{0%{opacity:.05}45%{opacity:.95}60%{opacity:.8}100%{opacity:.05}}"
    ".s{animation:twinkle 2.1s ease-in-out infinite}"
    "@media (prefers-reduced-motion: reduce){.s{animation:none;opacity:.4}}"
    "</style>"
    '<g id="spark">'
    f'<path d="M0,-10 L1.7,-1.7 L10,0 L1.7,1.7 L0,10 L-1.7,1.7 L-10,0 L-1.7,-1.7 Z" '
    f'fill="{SPARK_FILL}" stroke="{SPARK_STROKE}" stroke-width="0.9" stroke-linejoin="round"/>'
    "</g>"
    f'<clipPath id="pile"><path d="{silhouette_path()}"/></clipPath>'
    '<filter id="soft" x="-25%" y="-25%" width="150%" height="150%">'
    '<feGaussianBlur stdDeviation="8"/></filter>'
    "</defs>"
)

# мягкая тень под курганом: на светлой теме «ставит» монеты на место,
# на тёмной почти незаметна
parts.append(
    f'<ellipse cx="400" cy="{BASE_Y + 6}" rx="330" ry="12" fill="#000000" opacity="0.26" filter="url(#soft)"/>'
)

parts.append('<g clip-path="url(#pile)">')
for x, y, rx, ry, tone in coins:
    parts.append(
        f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
        f'fill="url(#c{tone})" stroke="{STROKE}" stroke-width="0.5"/>'
    )
parts.append("</g>")

parts.extend(sparkles())
parts.append("</svg>")

os.makedirs(OUT_DIR, exist_ok=True)
with open(OUT_SVG, "w", encoding="utf-8") as fh:
    fh.write("".join(parts))

size_kb = os.path.getsize(OUT_SVG) / 1024
print(f"coins: {len(coins)}")
print(f"out: {OUT_SVG}")
print(f"size: {size_kb:.1f} KB")
