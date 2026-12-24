"""Full-page pictures drawn from code: `ripple` (rain on water) and `contour` (map lines)."""
import math
import numpy as np
from PIL import Image

RIPPLE = {  # name: width, height, drops, seed, colour, scale, calm area behind text (x, y, w, h as 0..1)
    "opener": (2980, 2140, 75, 3, "primary", 1.0, (.78, .71, .15, .07)),
    "contents": (1530, 2140, 7, 8, "accent", 1.5, None),
    "low": (1530, 2140, 13, 34, "primary", 1.7, None),
    "mid": (1300, 900, 26, 5, "primary", 1.7, (.65, .72, .17, .16)),
    "high": (1300, 900, 130, 9, "primary", 1.5, (.65, .72, .17, .16)),
}
CONTOUR = {  # name: width, height, lines, seed, colour, calm areas
    "opener": (2980, 2140, 15, 11, "primary", [(.78, .71, .17, .09), (.22, .78, .26, .16)]),
    "contents": (1530, 2140, 8, 4, "accent", []),
    "low": (1530, 2140, 6, 21, "primary", [(.3, .08, .34, .07), (.45, .81, .5, .11)]),
    "mid": (1300, 900, 13, 7, "primary", [(.45, .7, .5, .22)]),
    "high": (1300, 900, 30, 16, "primary", [(.45, .7, .5, .22)]),
}
NAMES = tuple(RIPPLE)


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)


def grid(w, h):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return x, y


def ripple(w, h, drops, seed, dark, mid, light, scale=1.0, calm=None):
    g = np.random.default_rng(seed)
    z = np.zeros((h, w), np.float32)
    unit = scale * w / 2600
    for _ in range(drops):
        cx, cy = g.uniform(-.05, 1.05) * w, g.uniform(-.05, 1.05) * h
        r = g.uniform(60, 430) * unit
        a = g.uniform(.5, 1) * (1 - .45 * r / (430 * unit))
        lam = g.uniform(20, 34) * unit
        x0, x1 = int(max(cx - r * 1.25, 0)), int(min(cx + r * 1.25, w))
        y0, y1 = int(max(cy - r * .9, 0)), int(min(cy + r * .9, h))
        if x1 <= x0 or y1 <= y0:
            continue
        y, x = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        q = np.hypot(x - cx, (y - cy) * 1.45)
        z[y0:y1, x0:x1] += a * np.sin((q - r) * 2 * math.pi / lam) * np.exp(-((q - r * .72) / (r * .26 + 6)) ** 2) * lam / 9
    x, y = grid(w, h)
    z += 1.6 * np.sin(x / w * 9 + y / h * 14) + 1.2 * np.sin(x / w * -17 + y / h * 23 + 1)
    if calm:
        px, py, pw, ph = calm
        z *= 1 - .86 * np.exp(-(np.abs((x / w - px) / pw) ** 4 + np.abs((y / h - py) / ph) ** 4))
    gy, gx = np.gradient(z)
    lit = (-gx * .45 - gy * .8 + .35) / np.sqrt(gx * gx + gy * gy * 1.6 + 1)
    t = np.clip(.14 + .62 * lit + .16 * (1 - y / h), 0, 1)[..., None]
    k = np.clip((lit - .86) / .14, 0, 1)[..., None] ** 2
    a, b, c = rgb(dark), rgb(mid), rgb(light)
    im = np.where(t < .5, a + (b - a) * t * 2, b + (c - b) * (t - .5) * 2)
    im += (255 - im) * k * .8 + g.normal(0, 2.2, (h, w, 1))
    return im


def contour(w, h, lines, seed, dark, mid, light, calm=()):
    g = np.random.default_rng(seed)
    z = np.zeros((h, w), np.float32)
    for cells, weight in ((3, 1.0), (6, .42), (11, .13)):
        n = g.normal(0, 1, (cells + 3, round(cells * w / h) + 3)).astype(np.float32)
        z += weight * np.asarray(Image.fromarray(n).resize((w, h), Image.BICUBIC))
    z = (z - z.min()) / (z.max() - z.min())
    gy, gx = np.gradient(z * lines)
    slope = np.sqrt(gx * gx + gy * gy) + 1e-6
    level = z * lines
    dist = np.abs(level - np.round(level)) / slope                    # pixels to the nearest line
    thick = np.where(np.round(level) % 5 == 0, 2.7, 1.3) * h / 2140 + .5  # every fifth line is heavier, as on a map
    line = np.clip(thick - dist + .5, 0, 1)
    x, y = grid(w, h)
    for px, py, pw, ph in calm:
        line *= 1 - .8 * np.exp(-(np.abs((x / w - px) / pw) ** 4 + np.abs((y / h - py) / ph) ** 4))
    a, b, c = rgb(dark), rgb(mid), rgb(light)
    ground = a + (b - a) * np.clip(.62 + .5 * z, 0, 1)[..., None]
    return ground + (c - ground) * line[..., None] * .8 + g.normal(0, 1.6, (h, w, 1))


def draw(kind, name, theme):
    table = {"ripple": RIPPLE, "contour": CONTOUR}[kind]
    w, h, n, seed, colour, *rest = table[name]
    ramp = theme[colour + "_dark"], theme[colour], theme[colour + "_light"]
    im = {"ripple": ripple, "contour": contour}[kind](w, h, n, seed, *ramp, *rest)
    return Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
