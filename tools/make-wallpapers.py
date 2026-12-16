#!/usr/bin/env python3
"""Fúzió — a Desktop háttérképei (0.0.88): saját, programmal rajzolt hullámok, nincs bennük átvett kép.

    python3 tools/make-wallpapers.py [kimeneti mappa]      (alapból: desktop/wallpapers)

Minden kép: sötét alap, rajta néhány lágy, fénylő „szalag" (eltolt szinuszhullámok, elmosott széllel) és egy kis
zaj (a sávosodás ellen). A paletták a fusion.style háttér-azonosítóihoz tartoznak (WALLPAPERS). Kell hozzá: numpy, Pillow.
"""
import os
import sys

import numpy as np
from PIL import Image

W, H = 2560, 1440

# azonosító → (alap felül, alap alul, [(szalag színe, erősség)…])
PALETTES = {
    "ibolya": ((14, 12, 38), (9, 10, 26), [((124, 92, 255), 1.0), ((214, 84, 214), 0.85), ((70, 120, 255), 0.75),
                                           ((255, 120, 200), 0.45)]),
    "ocean": ((8, 20, 38), (5, 12, 24), [((40, 140, 255), 1.0), ((30, 200, 200), 0.8), ((90, 110, 255), 0.6),
                                         ((120, 220, 255), 0.4)]),
    "ej": ((12, 14, 22), (7, 8, 14), [((90, 100, 160), 0.55), ((120, 90, 170), 0.45), ((70, 110, 150), 0.4),
                                      ((140, 120, 200), 0.25)]),
}


def ribbon(xx, yy, y0, amp, freq, phase, width, tilt):
    """egy hullámzó szalag erőssége (0–1): a középvonaltól való távolság Gauss-görbéje"""
    center = y0 + tilt * (xx - 0.5) + amp * np.sin(2 * np.pi * (freq * xx + phase)) \
        + 0.35 * amp * np.sin(2 * np.pi * (2.3 * freq * xx + phase * 1.7))
    d = (yy - center) / width
    core = np.exp(-d * d)
    edge = np.exp(-(d - 0.9) ** 2 * 6) * 0.6           # fényes perem a szalag alsó szélén
    return np.clip(core * 0.75 + edge, 0, 1.2)


def render(top, bottom, bands, seed):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    yy /= H
    xx /= W
    t = yy[..., None]
    img = np.array(top, np.float32) * (1 - t) + np.array(bottom, np.float32) * t
    specs = [(0.58, 0.10, 0.55, 0.10, 0.075, -0.28), (0.66, 0.08, 0.75, 0.45, 0.055, -0.22),
             (0.50, 0.12, 0.45, 0.80, 0.045, -0.35), (0.74, 0.06, 1.05, 0.25, 0.035, -0.18)]
    for (col, k), (y0, amp, fq, ph, wd, tilt) in zip(bands, specs):
        r = ribbon(xx, yy, y0, amp, fq, ph, wd, tilt)[..., None]
        glow = ribbon(xx, yy, y0, amp, fq, ph, wd * 3.2, tilt)[..., None] * 0.22
        img = img + (r * 0.55 + glow) * k * (np.array(col, np.float32) - img * 0.35)
    # vignetta + finom zaj
    vig = 1 - 0.35 * (((xx - 0.5) ** 2) * 1.2 + ((yy - 0.45) ** 2) * 1.6)
    img = img * vig[..., None] + rng.normal(0, 1.4, img.shape)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "desktop", "wallpapers")
    os.makedirs(out, exist_ok=True)
    for i, (name, (top, bottom, bands)) in enumerate(PALETTES.items()):
        p = os.path.join(out, f"{name}.jpg")
        render(top, bottom, bands, 88 + i).save(p, "JPEG", quality=86, optimize=True, progressive=True)
        print(p, os.path.getsize(p) // 1024, "kB")


if __name__ == "__main__":
    main()
