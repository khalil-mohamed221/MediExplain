#!/usr/bin/env python3
"""
Degrade the clean documents into a 'bad photo' set.

These approximate a phone photo taken badly: off-angle, shadowed, out of focus,
then compressed by the messaging app. Real printed-and-photographed documents
are still better evidence - do those when you have a printer. These let you
measure the drop tonight.

Output: documents/bad_photos/<DOC>_<kind>.jpg
"""
import pathlib
import random

from PIL import Image, ImageEnhance, ImageFilter

SRC = pathlib.Path(__file__).resolve().parent.parent / "test_set" / "documents"
OUT = SRC / "bad_photos"
OUT.mkdir(exist_ok=True)
random.seed(7)  # same set every run, so metrics are comparable


def perspective(img, strength=0.06):
    """Tilt the page as if photographed from an angle."""
    w, h = img.size
    dx, dy = w * strength, h * strength * 0.5
    # source quad (corners of the output) -> where they come from in the input
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    dst = [(dx, dy * 0.6), (w - dx * 0.3, 0), (w, h - dy * 0.4), (dx * 0.5, h)]
    coeffs = _find_coeffs(src, dst)
    return img.transform((w, h), Image.PERSPECTIVE, coeffs,
                         Image.BICUBIC, fillcolor=(235, 235, 232))


def _find_coeffs(pa, pb):
    import numpy as np
    matrix = []
    for p1, p2 in zip(pa, pb):
        matrix.append([p2[0], p2[1], 1, 0, 0, 0, -p1[0] * p2[0], -p1[0] * p2[1]])
        matrix.append([0, 0, 0, p2[0], p2[1], 1, -p1[1] * p2[0], -p1[1] * p2[1]])
    A = np.matrix(matrix, dtype=float)
    B = np.array(pa).reshape(8)
    res = np.dot(np.linalg.inv(A.T * A) * A.T, B)
    return list(np.array(res).reshape(8))


def shadow(img, side="left"):
    """A soft gradient, like a hand or head blocking the light."""
    w, h = img.size
    grad = Image.new("L", (w, h), 255)
    px = grad.load()
    for x in range(w):
        t = x / w if side == "left" else 1 - x / w
        v = int(255 * (0.45 + 0.55 * min(1.0, t * 1.6)))
        for y in range(h):
            px[x, y] = v
    grad = grad.filter(ImageFilter.GaussianBlur(60))
    dark = Image.composite(img, Image.new("RGB", (w, h), (0, 0, 0)), grad)
    return Image.blend(img, dark, 0.75)


def phone(img, quality=58, width=1280):
    """Downscale and JPEG-compress, the way a messaging app would."""
    w, h = img.size
    img = img.resize((width, int(h * width / w)), Image.LANCZOS)
    return img, quality


def save(img, name, quality):
    path = OUT / f"{name}.jpg"
    img.convert("RGB").save(path, "JPEG", quality=quality)
    print("wrote", path.name)


for doc in ["RX-001", "RX-002", "LAB-001"]:
    base = Image.open(SRC / f"{doc}.png").convert("RGB")

    # 1. angle: tilted + mild blur + compression
    im = perspective(base).rotate(-2.4, resample=Image.BICUBIC,
                                  fillcolor=(235, 235, 232))
    im = im.filter(ImageFilter.GaussianBlur(1.1))
    im, q = phone(im)
    save(im, f"{doc}_angle", q)

    # 2. shadow: uneven lighting, slightly dim
    im = shadow(base.rotate(1.3, resample=Image.BICUBIC,
                            fillcolor=(235, 235, 232)))
    im = ImageEnhance.Brightness(im).enhance(0.88)
    im, q = phone(im)
    save(im, f"{doc}_shadow", q)

    # 3. blur: genuinely out of focus, low light, heavy compression
    im = base.filter(ImageFilter.GaussianBlur(3.4))
    im = ImageEnhance.Brightness(im).enhance(0.8)
    im = ImageEnhance.Contrast(im).enhance(0.85)
    im, _ = phone(im, width=1000)
    save(im, f"{doc}_blur", 42)

print("\nGround truth is UNCHANGED: reuse ground_truth/<DOC>.json for these.")
print("The correct answer does not change because the photo got worse.")
