"""Генератор баннера для профильного README (assets/banner.gif).

Запуск:
    python make_banner.py

Переименовать: поменяй NAME / LABEL ниже и запусти заново.
Размер подобран так, чтобы GIF гарантированно проходил лимит GitHub (10 МБ)
и быстро грузился в README.
"""

from __future__ import annotations

import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "assets")
OUT_GIF = os.path.join(OUT_DIR, "banner.gif")
OUT_PREVIEW = os.path.join(OUT_DIR, "preview.png")

# --- что на баннере -------------------------------------------------------
NAME = "Yukihatara"
LABEL = "HELLO, I'M"
# -------------------------------------------------------------------------

W, H = 800, 220
PAD_L = 56
BAR_H = 4

BG_TOP = (13, 17, 23)      # #0d1117
BG_BOTTOM = (22, 27, 34)   # #161b22
TEXT = (230, 237, 243)     # #e6edf3
ACCENT = (88, 166, 255)    # #58a6ff
BAR_STOPS = [(88, 166, 255), (163, 113, 247), (247, 120, 186), (88, 166, 255)]

FONTS_BOLD = [
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\calibrib.ttf",
]
FONTS_REGULAR = [
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\calibri.ttf",
]


def load_font(paths: list[str], size: int):
    for path in paths:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
    return ImageFont.load_default(size)


NAME_PX = 60
font_name = load_font(FONTS_BOLD, NAME_PX)
font_label = load_font(FONTS_BOLD, 15)

# если ник длинный — ужимаем шрифт, чтобы всё влезло
while font_name.getlength(NAME) > W - 2 * PAD_L - 30 and NAME_PX > 24:
    NAME_PX -= 2
    font_name = load_font(FONTS_BOLD, NAME_PX)

LABEL_Y = 50
NAME_Y = 90


def background() -> Image.Image:
    img = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        color = tuple(int(BG_TOP[i] + (BG_BOTTOM[i] - BG_TOP[i]) * t) for i in range(3))
        draw.line([(0, y), (W, y)], fill=color)
    return img


def bar_color(t: float) -> tuple[int, int, int]:
    n = len(BAR_STOPS) - 1
    seg = min(t, 0.999999) * n
    i = min(int(seg), n - 1)
    f = seg - i
    a, b = BAR_STOPS[i], BAR_STOPS[i + 1]
    return tuple(int(a[k] + (b[k] - a[k]) * f) for k in range(3))


def draw_bar(img: Image.Image, phase: int) -> None:
    draw = ImageDraw.Draw(img)
    period = 600.0
    for x in range(W):
        t = ((x + phase) % period) / period
        draw.line([(x, H - BAR_H), (x, H - 1)], fill=bar_color(t))


def make_glow(size: int = 340) -> Image.Image:
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(glow)
    inset = size * 0.28
    draw.ellipse((inset, inset, size - inset, size - inset), fill=(31, 111, 235, 78))
    return glow.filter(ImageFilter.GaussianBlur(size * 0.11))


GLOW = make_glow()


def foreground(chars: str, cursor_on: bool) -> Image.Image:
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    text_w = font_name.getlength(chars) if chars else 0
    glow_x = PAD_L + text_w - 10
    layer.alpha_composite(GLOW, (int(glow_x - GLOW.width / 2), int(112 - GLOW.height / 2)))

    draw = ImageDraw.Draw(layer)

    x = PAD_L
    for ch in LABEL:
        draw.text((x, LABEL_Y), ch, font=font_label, fill=ACCENT + (255,))
        x += font_label.getlength(ch) + 3.2

    draw.text((PAD_L, NAME_Y), chars, font=font_name, fill=TEXT + (255,))

    if cursor_on:
        cx = PAD_L + text_w + 6
        draw.rectangle([cx, NAME_Y + 8, cx + 4, NAME_Y + 54], fill=ACCENT + (255,))

    return layer


def compose(base: Image.Image, fg: Image.Image, alpha: int) -> Image.Image:
    if alpha < 255:
        fg = fg.copy()
        fg.putalpha(fg.getchannel("A").point(lambda v: int(v * alpha / 255)))
    out = base.convert("RGBA")
    out.alpha_composite(fg)
    return out.convert("RGB")


frames: list[Image.Image] = []
durations: list[int] = []
preview_frame: Image.Image | None = None


def add(chars: str, cursor_on: bool, alpha: int, duration: int) -> None:
    global preview_frame
    base = background()
    draw_bar(base, phase=len(frames) * 11)
    frame = compose(base, foreground(chars, cursor_on), alpha)
    frames.append(frame)
    durations.append(duration)
    if chars == NAME and cursor_on and alpha == 255 and preview_frame is None:
        preview_frame = frame


# интро: пустой ник + мигающий курсор
add("", True, 255, 420)
add("", False, 255, 260)

# печать ника
for i in range(1, len(NAME) + 1):
    add(NAME[:i], True, 255, 90)

# пауза с курсором
add(NAME, True, 255, 620)

# мигание
for on in (False, True, False, True):
    add(NAME, on, 255, 240)

# финальная пауза
add(NAME, True, 255, 900)

# плавное затухание — чтобы луп не «дёргался»
for alpha in (180, 130, 85, 45, 15):
    add(NAME, False, alpha, 95)

os.makedirs(OUT_DIR, exist_ok=True)

# одна общая палитра на все кадры — иначе градиент «мигает»
master = frames[len(frames) // 2].quantize(
    colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
)
quantized = [f.quantize(palette=master, dither=Image.Dither.NONE) for f in frames]

quantized[0].save(
    OUT_GIF,
    save_all=True,
    append_images=quantized[1:],
    duration=durations,
    loop=0,
    optimize=True,
    disposal=2,
)

if preview_frame is not None:
    preview_frame.save(OUT_PREVIEW)

size_kb = os.path.getsize(OUT_GIF) / 1024
print(f"frames: {len(frames)}")
print(f"banner: {OUT_GIF}")
print(f"size: {size_kb:.1f} KB")
