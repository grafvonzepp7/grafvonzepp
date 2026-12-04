#!/usr/bin/env python3
"""Creates the 1000x1500 Pinterest images in assets/pins/ for every post that
does not have one yet. The jewelry photo is used as-is (only cropped to fit).
Run from the repository root: python3 build/make_pins.py   (needs Pillow)
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
import build  # noqa: E402

ROOT = build.ROOT
F = os.path.join(ROOT, "build", "fonts")
BLACK, IVORY, GOLD, CHAMP = (13, 12, 11), (245, 239, 230), (181, 154, 101), (223, 204, 175)
# where to centre the square crop (0 = top, 1 = bottom) for tall photos
FOCUS = {"necklaces-layered-cross.jpg": 1.0, "anklets-charms.jpg": 0.6}


def wrap(draw, text, font, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def make(p, force=False):
    out = os.path.join(ROOT, "assets", "pins", p["slug"] + ".jpg")
    if os.path.exists(out) and not force:
        return False
    W, H, PAD = 1000, 1500, 60
    pin = Image.new("RGB", (W, H), BLACK)
    ph = Image.open(os.path.join(ROOT, "assets", "img", p["image"])).convert("RGB")
    side = min(ph.size)
    fy = FOCUS.get(p["image"], 0.5)
    top = int((ph.height - side) * fy)
    left = (ph.width - side) // 2
    ph = ph.crop((left, top, left + side, top + side)).resize((W - 2 * PAD, W - 2 * PAD), Image.LANCZOS)
    pin.paste(ph, (PAD, PAD))
    d = ImageDraw.Draw(pin)
    d.rectangle((PAD - 18, PAD - 18, W - PAD + 17, W - PAD + 17), outline=(70, 60, 45), width=1)
    small = ImageFont.truetype(os.path.join(F, "jost-400.ttf"), 26)
    title_f = ImageFont.truetype(os.path.join(F, "cg-500.ttf"), 74)
    dek_f = ImageFont.truetype(os.path.join(F, "cg-400i.ttf"), 38)
    y = W + 20
    eyebrow = "THE STYLE EDIT"
    d.text((W / 2, y), "  ".join(eyebrow), font=small, fill=GOLD, anchor="mt")
    y += 62
    for line in wrap(d, p["title"], title_f, W - 2 * PAD)[:3]:
        d.text((W / 2, y), line, font=title_f, fill=IVORY, anchor="mt")
        y += 80
    y += 10
    for line in wrap(d, p["dek"], dek_f, W - 2 * PAD - 40)[:2]:
        d.text((W / 2, y), line, font=dek_f, fill=CHAMP, anchor="mt")
        y += 48
    d.line((W / 2 - 60, H - 92, W / 2 + 60, H - 92), fill=GOLD, width=1)
    d.text((W / 2, H - 70), "  ".join("GRAFVONZEPP.COM"), font=small, fill=GOLD, anchor="mt")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    pin.save(out, quality=82, optimize=True, progressive=True)
    return True


if __name__ == "__main__":
    force = "--force" in sys.argv
    made = sum(make(p, force) for p in build.load_posts())
    print(f"Created {made} pin image(s).")
