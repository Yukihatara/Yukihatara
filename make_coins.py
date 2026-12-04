"""Баннер «гора золотых монет» для профильного README — в двух темах.

Запуск:
    python make_coins.py          # тёмная тема -> assets/coins-dark.gif
    python make_coins.py light    # светлая тема -> assets/coins-light.gif

Идея: статичная иллюстрация кургана из монет (как в мультике про Скруджа)
+ мерцающие блики. Анимация минимальная: только искры, фон стоит на месте.

Две версии нужны, чтобы в README подставлять нужную через <picture>
и media="(prefers-color-scheme: ...)".
"""

from __future__ import annotations

import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

THEME = (sys.argv[1] if len(sys.argv) > 1 else "dark").lower()
if THEME not in ("dark", "light"):
    raise SystemExit("usage: python make_coins.py [dark|light]")

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "assets")
OUT_GIF = os.path.join(OUT_DIR, f"coins-{THEME}.gif")
OUT_PREVIEW = os.path.join(OUT_DIR, f"coins-{THEME}-preview.png")

S = 2  # суперсэмплинг: рисуем в 2x и уменьшаем — сглаживает края
W, H = 800, 220
CW, CH = W * S, H * S

# ниже нижней границы кадра: курган уходит за край, без обрезанной полосы
GROUND = 236
SEED = 20261204

if THEME == "dark":
    BG_TOP = (8, 12, 20)
    BG_MID = (11, 17, 27)
    BG_BOT = (16, 23, 33)
    GLOW_RGB = (255, 166, 44)
    GLOW = ((30, 1.0, 1.0), (26, 0.66, 0.8), (20, 0.4, 0.6))
    VIGNETTE_STRENGTH = 0.5
    FADE_TO = (5, 9, 15)
    FADE_STRENGTH = 178
    FADE_START, FADE_LEN = 166, 58
    RIM_ALPHA = 0.7
    HALO = None
else:
    BG_TOP = (255, 255, 255)
    BG_MID = (251, 252, 254)
    BG_BOT = (243, 246, 250)
    GLOW_RGB = (255, 176, 64)
    GLOW = ((14, 1.0, 1.0), (10, 0.66, 0.8), (7, 0.4, 0.6))
    VIGNETTE_STRENGTH = 0.0
    FADE_TO = (255, 255, 255)
    FADE_STRENGTH = 150
    FADE_START, FADE_LEN = 196, 28
    RIM_ALPHA = 0.0
    HALO = (176, 108, 12, 120)  # тёмное золото под искрой: белая звезда на белом не видна

# палитра золота: тёмное → светлое (тёплое, без «оливковости»)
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
SPARK = (255, 250, 226)

# курганы: (центр X, высота, ширина сигмы)
MOUNDS = [
    (118, 52, 76),
    (688, 60, 84),
    (400, 132, 168),
]

random.seed(SEED)


def hill_y(x: float, peak_x: float, peak_h: float, sigma: float) -> float:
    g = math.exp(-((x - peak_x) / sigma) ** 2)
    noise = 6.0 * math.sin(x / 37.0 + peak_x) + 4.2 * math.sin(x / 14.0 + peak_x * 0.5)
    return GROUND - peak_h * g - noise * g


def skyline(x: float) -> float:
    return min(hill_y(x, *m) for m in MOUNDS)


def background() -> Image.Image:
    img = Image.new("RGB", (CW, CH))
    draw = ImageDraw.Draw(img)
    half = CH * 0.62
    for y in range(CH):
        if y < half:
            t = y / half
            c = tuple(int(BG_TOP[i] + (BG_MID[i] - BG_TOP[i]) * t) for i in range(3))
        else:
            t = (y - half) / (CH - half)
            c = tuple(int(BG_MID[i] + (BG_BOT[i] - BG_MID[i]) * t) for i in range(3))
        draw.line([(0, y), (CW, y)], fill=c)
    return img


def gold_glow() -> Image.Image:
    """Тёплое свечение над курганом — золото подсвечивает воздух вокруг."""
    layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for alpha, sx, sy in GLOW:
        rx, ry = 400 * sx * S, 165 * sy * S
        cx, yy = 400 * S, 165 * S
        draw.ellipse([cx - rx, yy - ry, cx + rx, yy + ry], fill=GLOW_RGB + (alpha,))
    return layer.filter(ImageFilter.GaussianBlur(52 * S / 2))


def vignette() -> Image.Image:
    small = Image.new("L", (80, 22), 0)
    draw = ImageDraw.Draw(small)
    draw.ellipse([-14, -12, 94, 34], fill=255)
    small = small.filter(ImageFilter.GaussianBlur(9)).resize((CW, CH), Image.BICUBIC)
    dark = Image.new("RGBA", (CW, CH), (4, 7, 12, 255))
    dark.putalpha(small.point(lambda v: int((255 - v) * VIGNETTE_STRENGTH)))
    return dark


def bottom_fade() -> Image.Image | None:
    if FADE_TO is None:
        return None
    fade = Image.new("L", (1, CH), 0)
    for y in range(CH):
        t = (y - FADE_START * S) / (FADE_LEN * S)
        t = max(0.0, min(1.0, t))
        fade.putpixel((0, y), int((t ** 1.6) * FADE_STRENGTH))
    layer = Image.new("RGBA", (CW, CH), FADE_TO + (255,))
    layer.putalpha(fade.resize((CW, CH)))
    return layer


def coin(draw: ImageDraw.ImageDraw, cx: float, cy: float, rx: float, ry: float, tone: int) -> None:
    tone = max(0, min(len(GOLD) - 1, tone))
    base = GOLD[tone]
    shadow = GOLD[max(0, tone - 3)]
    rim = GOLD[min(len(GOLD) - 1, tone + 3)]

    # тень под монетой — отделяет её от соседей
    draw.ellipse(
        [cx - rx, cy - ry + ry * 0.45, cx + rx, cy + ry + ry * 0.45],
        fill=shadow,
    )
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=base)
    # контур: без него монеты слипаются в кашу
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=shadow, width=max(1, int(0.9 * S)))
    # блик по верхней дуге
    draw.arc(
        [cx - rx * 0.84, cy - ry * 0.88, cx + rx * 0.84, cy + ry * 0.2],
        start=198,
        end=342,
        fill=rim,
        width=max(1, int(1.4 * S)),
    )


def build_mounds() -> tuple[Image.Image, Image.Image]:
    coins = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    mask = Image.new("L", (CW, CH), 0)

    md = ImageDraw.Draw(mask)
    for peak_x, peak_h, sigma in MOUNDS:
        pts = [(x * S, hill_y(x, peak_x, peak_h, sigma) * S) for x in range(0, W + 1, 2)]
        pts += [(CW, CH), (0, CH)]
        md.polygon(pts, fill=255)

    draw = ImageDraw.Draw(coins)

    for peak_x, peak_h, sigma in MOUNDS:
        count = int(peak_h * sigma * 0.10)
        for _ in range(count):
            x = random.gauss(peak_x, sigma * 0.66)
            if not (-20 < x < W + 20):
                continue
            top = hill_y(x, peak_x, peak_h, sigma)
            if top > GROUND - 10:
                continue
            y = random.uniform(top + 4, GROUND)
            rx = random.uniform(7.5, 14.0)
            ry = rx * random.uniform(0.5, 0.62)
            depth = (GROUND - y) / max(1.0, GROUND - top)
            tone = int(round(3.1 + depth * 5.0 + random.uniform(-1.1, 1.1)))
            coin(draw, x * S, y * S, rx * S, ry * S, tone)

    coins.putalpha(ImageChops.multiply(coins.getchannel("A"), mask))
    return coins, mask


def rim_light(mask: Image.Image) -> Image.Image | None:
    if RIM_ALPHA <= 0:
        return None
    edge = mask.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(1.1 * S))
    edge = edge.point(lambda v: min(255, int(v * RIM_ALPHA)))
    glow = Image.new("RGBA", (CW, CH), (255, 230, 160, 0))
    glow.putalpha(edge)
    return glow


def sparkle_layer(sparkles, t: float) -> Image.Image:
    layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for sp in sparkles:
        a = max(0.0, math.sin(2 * math.pi * (t + sp["phase"]))) ** 2
        if a < 0.06:
            continue
        alpha = int(255 * a)
        L = sp["size"] * (0.5 + 0.6 * a) * S
        w = L * 0.18
        cx, cy = sp["x"] * S, sp["y"] * S
        pts = [
            (cx, cy - L), (cx + w, cy - w), (cx + L, cy), (cx + w, cy + w),
            (cx, cy + L), (cx - w, cy + w), (cx - L, cy), (cx - w, cy - w),
        ]
        if HALO is not None:
            halo = [(cx + (px - cx) * 1.4, cy + (py - cy) * 1.4) for px, py in pts]
            draw.polygon(halo, fill=HALO[:3] + (int(HALO[3] * a),))
        draw.polygon(pts, fill=SPARK + (alpha,))
        flare = L * 1.9
        lw = max(1, int(0.65 * S))
        draw.line([(cx - flare, cy), (cx + flare, cy)], fill=SPARK + (int(alpha * 0.32),), width=lw)
        draw.line([(cx, cy - flare), (cx, cy + flare)], fill=SPARK + (int(alpha * 0.32),), width=lw)
    return layer


os.makedirs(OUT_DIR, exist_ok=True)

base = background().convert("RGBA")
base.alpha_composite(gold_glow())

coins, mask = build_mounds()
base.alpha_composite(coins)

rim = rim_light(mask)
if rim is not None:
    base.alpha_composite(rim)

fade = bottom_fade()
if fade is not None:
    base.alpha_composite(fade)

if VIGNETTE_STRENGTH > 0:
    base.alpha_composite(vignette())

sparkles = []
for _ in range(44):
    x = random.uniform(30, W - 30)
    top = skyline(x)
    y = random.uniform(top + 14, min(H - 40, top + 96))
    if y <= top + 6:
        continue
    sparkles.append({"x": x, "y": y, "size": random.uniform(5, 11), "phase": random.random()})

N_FRAMES = 18
FRAME_MS = 115

frames = []
for f in range(N_FRAMES):
    t = f / N_FRAMES
    frame = base.copy()
    frame.alpha_composite(sparkle_layer(sparkles, t))
    frames.append(frame.convert("RGB").resize((W, H), Image.LANCZOS))

master = frames[len(frames) // 2].quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
quantized = [fr.quantize(palette=master, dither=Image.Dither.NONE) for fr in frames]

quantized[0].save(
    OUT_GIF,
    save_all=True,
    append_images=quantized[1:],
    duration=FRAME_MS,
    loop=0,
    optimize=True,
    disposal=2,
)

best = max(
    range(N_FRAMES),
    key=lambda i: sum(max(0.0, math.sin(2 * math.pi * (i / N_FRAMES + sp["phase"]))) ** 2 for sp in sparkles),
)
frames[best].save(OUT_PREVIEW)

size_kb = os.path.getsize(OUT_GIF) / 1024
print(f"theme: {THEME} | frames: {N_FRAMES} | sparkles: {len(sparkles)}")
print(f"out: {OUT_GIF}")
print(f"size: {size_kb:.1f} KB")
