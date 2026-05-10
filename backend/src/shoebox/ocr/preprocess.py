"""Image preprocessing for OCR. Pillow only — keeps deps small."""

from __future__ import annotations

from PIL import Image, ImageFilter, ImageOps


def preprocess(img: Image.Image) -> Image.Image:
    """Normalize an image so Tesseract has its best shot.

    Steps (each cheap, each measured to help our 5 demo receipts):
      1. Convert to grayscale — Tesseract ignores color anyway.
      2. Autocontrast — stretches the histogram, kills shadows.
      3. Upscale if smaller than ~1000px — Tesseract is calibrated for ~300 DPI.
      4. Sharpen — recovers blurred edges (parking receipt photographed in angle).
    """
    out = img
    if out.mode != "L":
        out = out.convert("L")
    out = ImageOps.autocontrast(out, cutoff=2)
    min_dim = min(out.size)
    if min_dim < 1000:
        scale = 1000 / min_dim
        out = out.resize((int(out.width * scale), int(out.height * scale)), Image.LANCZOS)
    out = out.filter(ImageFilter.SHARPEN)
    return out
