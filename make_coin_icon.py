"""Перекраска готовой анимации монеты (Lordicon, wired-outline) в золото.

Исходник: wired-outline-290-coin-hover-pinch.gif — 256x256, 101 кадр,
прозрачный фон, два цвета: тёмно-синий контур и бирюзовая заливка.

Запуск:
    python make_coin_icon.py     -> assets/coin.gif

Палитра собирается вручную: индекс 0 — прозрачность, дальше 32 оттенка
золота. Так нет мусорных красных/зелёных пикселей, которые появляются,
если отдать конвертацию в RGBA->GIF самому Pillow.
"""

from __future__ import annotations

import os

import numpy as np
from PIL import Image, ImageSequence

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "wired-outline-290-coin-hover-pinch.gif")
OUT = os.path.join(HERE, "assets", "coin.gif")

NAVY = (18, 19, 48)   # исходный контур
TEAL = (7, 168, 137)  # исходная заливка

GOLD_DARK = (110, 68, 10)    # контур -> тёмное золото
GOLD_LIGHT = (250, 205, 82)  # заливка -> золото

TARGET = 96        # px: 2x от отображаемых 48 — чётко на retina
ALPHA_CUT = 110    # ниже порога пиксель считаем прозрачным
STEPS = 32         # сколько оттенков золота в палитре

FILL = True              # заливать внутренность монеты, а не оставлять «бублик»
GOLD_FILL = (196, 143, 38)


def build_palette() -> np.ndarray:
    stops = np.linspace(0.0, 1.0, STEPS)[:, None]
    dark = np.array(GOLD_DARK, dtype=np.float64)
    light = np.array(GOLD_LIGHT, dtype=np.float64)
    return (dark + (light - dark) * stops).astype(np.int16)  # (STEPS, 3)


PALETTE = build_palette()


def recolor(rgba: np.ndarray) -> np.ndarray:
    """Меняет navy->тёмное золото, teal->светлое, сохраняя альфу."""
    rgb = rgba[:, :, :3].astype(np.float64)
    d_navy = ((rgb - np.array(NAVY)) ** 2).sum(-1)
    d_teal = ((rgb - np.array(TEAL)) ** 2).sum(-1)
    t = d_navy / np.maximum(1e-6, d_navy + d_teal)
    t = np.clip(t, 0.0, 1.0)[:, :, None]
    dark = np.array(GOLD_DARK, dtype=np.float64)
    light = np.array(GOLD_LIGHT, dtype=np.float64)
    out = dark + (light - dark) * t
    out = np.dstack([out, rgba[:, :, 3].astype(np.float64)])
    return out


def to_paletted(rgba: np.ndarray) -> Image.Image:
    rgb = rgba[:, :, :3]
    alpha = rgba[:, :, 3]
    # ближайший оттенок золота из палитры
    dist = ((rgb[:, :, None, :] - PALETTE[None, None, :, :].astype(np.float64)) ** 2).sum(-1)
    idx = dist.argmin(-1).astype(np.uint8) + 1
    idx[alpha < ALPHA_CUT] = 0
    img = Image.fromarray(idx, mode="P")
    flat = [0, 0, 0] + PALETTE.flatten().tolist()
    img.putpalette(flat + [0] * (768 - len(flat)))
    img.info["transparency"] = 0
    return img


def fill_inside(rgba: np.ndarray) -> np.ndarray:
    """Заливает замкнутые прозрачные области изнутри (монета была «бубликом»)."""
    h, w = rgba.shape[:2]
    solid = rgba[:, :, 3] >= ALPHA_CUT
    outside = np.zeros((h, w), dtype=bool)
    stack: list[tuple[int, int]] = []

    for x in range(w):
        for y in (0, h - 1):
            if not solid[y, x] and not outside[y, x]:
                outside[y, x] = True
                stack.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if not solid[y, x] and not outside[y, x]:
                outside[y, x] = True
                stack.append((y, x))

    while stack:
        y, x = stack.pop()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not solid[ny, nx] and not outside[ny, nx]:
                outside[ny, nx] = True
                stack.append((ny, nx))

    holes = ~solid & ~outside
    if holes.any():
        rgba = rgba.copy()
        rgba[holes, 0] = GOLD_FILL[0]
        rgba[holes, 1] = GOLD_FILL[1]
        rgba[holes, 2] = GOLD_FILL[2]
        rgba[holes, 3] = 255
    return rgba


src = Image.open(SRC)
frames: list[Image.Image] = []
durations: list[int] = []

for frame in ImageSequence.Iterator(src):
    arr = np.asarray(frame.convert("RGBA"), dtype=np.float64)
    colored = recolor(arr)
    small = np.asarray(
        Image.fromarray(colored.astype(np.uint8), mode="RGBA").resize((TARGET, TARGET), Image.LANCZOS),
        dtype=np.float64,
    )
    if FILL:
        small = fill_inside(small)
    frames.append(to_paletted(small))
    durations.append(frame.info.get("duration", 40))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
frames[0].save(
    OUT,
    save_all=True,
    append_images=frames[1:],
    duration=durations,
    loop=0,
    optimize=True,
    disposal=2,
    transparency=0,
)

print(f"frames: {len(frames)} | duration: {sum(durations)} ms")
print(f"out: {OUT}")
print(f"size: {os.path.getsize(OUT) / 1024:.1f} KB")
