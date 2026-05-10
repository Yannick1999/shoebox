"""Thin wrapper around pytesseract that returns confidence-aware results."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pytesseract
from PIL import Image

from shoebox.ocr.preprocess import preprocess


@dataclass(frozen=True, slots=True)
class OCRResult:
    """Result of one Tesseract pass."""

    text: str
    mean_confidence: float  # 0-100
    word_count: int
    psm: int
    lang: str


def run_tesseract(img: Image.Image, *, lang: str, psm: int) -> OCRResult:
    """Run Tesseract once with the given parameters."""
    config = f"--psm {psm} -c preserve_interword_spaces=1"
    data = pytesseract.image_to_data(
        img, lang=lang, output_type=pytesseract.Output.DICT, config=config
    )
    words: list[str] = []
    confs: list[int] = []
    for txt, raw_conf in zip(data["text"], data["conf"], strict=False):
        if not txt.strip():
            continue
        try:
            ci = int(raw_conf)
        except (TypeError, ValueError):
            continue
        if ci < 0:
            continue
        words.append(txt)
        confs.append(ci)

    if not confs:
        return OCRResult("", 0.0, 0, psm=psm, lang=lang)
    mean = sum(confs) / len(confs)
    # We rebuild the text from the raw image_to_string call so we keep newlines
    # (image_to_data flattens them). image_to_string is a separate pass but with
    # identical config it stays cheap on these small receipts.
    text = pytesseract.image_to_string(img, lang=lang, config=config)
    return OCRResult(
        text=text,
        mean_confidence=mean,
        word_count=len(confs),
        psm=psm,
        lang=lang,
    )


def ocr_cascade(path: str | Path) -> OCRResult:
    """Try multiple PSM/lang combinations; return the best candidate.

    'Best' is the result with the highest mean confidence among those that
    produced any text. This handles the wide variety of receipts we see:
      - clean printed receipts (Bureau en Gros, Jean Coutu) hit ~92% confidence on PSM 6
      - photographed receipts on noisy backgrounds (parking) need PSM 4 or 11
        because PSM 6's "uniform block" assumption breaks on the wood grain
      - non-receipts (chat_gpt.jpg) score < 40 on every variant; the caller
        decides what to do with low confidence
    """
    img = preprocess(Image.open(path))

    # Order matters only for tie-breaking; we keep PSM 6 first because it gives
    # the cleanest line-by-line output when it works.
    attempts: list[tuple[str, int]] = [
        ("fra+eng", 6),
        ("fra+eng", 4),
        ("fra+eng", 11),
        ("eng", 6),
    ]

    best: OCRResult | None = None
    for lang, psm in attempts:
        result = run_tesseract(img, lang=lang, psm=psm)
        if best is None or result.mean_confidence > best.mean_confidence:
            best = result
        # Early exit: a high-confidence read from PSM 6 (the cleanest) is
        # almost always the best we'll get. Skip the rest to keep dev loops fast.
        if best.mean_confidence >= 85.0 and psm == 6:
            break
    return best or OCRResult("", 0.0, 0, psm=6, lang="fra+eng")
