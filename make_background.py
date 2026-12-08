"""Enterprise Pulse - 1920x1080 glassmorphic background (no text, charts or logos)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1920, 1080
rng = np.random.default_rng(7)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def hexc(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)

NAVY, INDIGO = hexc("#081226"), hexc("#141B38")
VIOLET, CYAN, MAGENTA, MINT = hexc("#7B61FF"), hexc("#32D8FF"), hexc("#E646B8"), hexc("#34D5C2")

# base gradient
t = (yy / H * 0.6 + xx / W * 0.4)[..., None]
img = NAVY * (1 - t) + INDIGO * t

def glow(cx, cy, rx, ry, color, strength):
    d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    g = np.exp(-d * 1.6)[..., None] * strength
    return color * g

# ambient glows, concentrated on the edges
add = np.zeros_like(img)
add += glow(60, 40, 650, 420, VIOLET, 0.85)
add += glow(1900, 90, 560, 380, CYAN, 0.62)
add += glow(1960, 1040, 700, 420, MAGENTA, 0.72)
add += glow(-40, 1060, 620, 360, MAGENTA, 0.45)
add += glow(1000, -120, 700, 200, VIOLET, 0.30)
add += glow(0, 560, 260, 380, CYAN, 0.30)
add += glow(1000, 1180, 800, 180, MINT, 0.18)

# keep the working area dark and calm (soft rounded-rect mask)
mx = np.clip((np.abs(xx - W / 2) - 760) / 260, 0, 1)
my = np.clip((np.abs(yy - H / 2) - 380) / 200, 0, 1)
edge = np.clip(np.sqrt(mx ** 2 + my ** 2), 0, 1)
edge = (edge * edge * (3 - 2 * edge))[..., None]
img = img + add * (0.22 + 0.78 * edge)
img = np.clip(img, 0, 255)

base = Image.fromarray(img.astype(np.uint8)).convert("RGBA")

# glass shapes
def glass(draw_fn, blur=0):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    if blur:
        layer = layer.filter(ImageFilter.GaussianBlur(blur))
    return layer

def rr(d, box, r, fill, outline=None, width=2):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)

shapes = [
    # (box, radius, fill alpha colour, border colour)
    ((-120, -90, 330, 250), 60, (123, 97, 255, 46), (170, 150, 255, 120)),
    ((1620, -70, 2020, 210), 56, (50, 216, 255, 36), (120, 230, 255, 110)),
    ((1650, 820, 2040, 1160), 70, (230, 70, 184, 42), (255, 140, 220, 110)),
    ((-90, 840, 300, 1140), 64, (230, 70, 184, 34), (255, 140, 220, 90)),
    ((18, 380, 60, 700), 20, (50, 216, 255, 26), (120, 230, 255, 80)),
    ((1860, 360, 1904, 640), 20, (123, 97, 255, 30), (180, 160, 255, 90)),
]
for box, r, fill, line in shapes:
    base = Image.alpha_composite(base, glass(lambda d: rr(d, box, r, fill, line, 2)))

# glass reflections: faint diagonal sheen across each panel
def sheen(d):
    for box, r, fill, line in shapes:
        x0, y0, x1, y1 = box
        d.polygon([(x0 + 20, y0 + 10), (x0 + (x1 - x0) * 0.55, y0 + 10), (x0 + (x1 - x0) * 0.25, y1 - 10), (x0 + 10, y1 - 10)],
                  fill=(255, 255, 255, 9))
base = Image.alpha_composite(base, glass(sheen, 6))

# fine geometric details: thin arcs, lines and nodes near edges
def lines(d):
    for i, a in enumerate((60, 40, 26)):
        d.arc((-420 - i * 70, -420 - i * 70, 520 + i * 70, 520 + i * 70), 0, 90, fill=(160, 140, 255, a), width=2)
        d.arc((1400 - i * 70, 620 - i * 70, 2340 + i * 70, 1560 + i * 70), 180, 270, fill=(255, 130, 215, a), width=2)
    d.line((1380, 0, 1920, 330), fill=(50, 216, 255, 40), width=1)
    d.line((0, 760, 280, 1080), fill=(230, 70, 184, 40), width=1)
    d.line((0, 120, 220, 0), fill=(123, 97, 255, 55), width=1)
    for (x, y, c) in [(1380, 0, (50, 216, 255)), (1740, 262, (50, 216, 255)), (280, 1080, (230, 70, 184)), (120, 60, (160, 140, 255)), (1850, 980, (255, 140, 220))]:
        d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=c + (190,))
        d.ellipse((x - 11, y - 11, x + 11, y + 11), outline=c + (70,), width=1)
    # dot grid in two corners
    for gx in range(0, 7):
        for gy in range(0, 4):
            d.ellipse((1660 + gx * 22 - 1, 40 + gy * 22 - 1, 1660 + gx * 22 + 1, 40 + gy * 22 + 1), fill=(200, 230, 255, 70))
            d.ellipse((40 + gx * 22 - 1, 940 + gy * 22 - 1, 40 + gx * 22 + 1, 940 + gy * 22 + 1), fill=(255, 200, 235, 60))
base = Image.alpha_composite(base, glass(lines))

# thin luminous top and bottom hairlines
def hair(d):
    for x in range(W):
        a = int(70 * np.exp(-((x - 960) / 700) ** 2))
        d.point((x, 0), fill=(120, 230, 255, a))
        d.point((x, H - 1), fill=(200, 150, 255, a))
base = Image.alpha_composite(base, glass(hair))

# subtle film grain to avoid gradient banding
arr = np.asarray(base.convert("RGB"), np.float32)
arr += rng.normal(0, 1.6, arr.shape[:2])[..., None]
Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save("Enterprise_Pulse_Background.png", optimize=True)
print("saved")
