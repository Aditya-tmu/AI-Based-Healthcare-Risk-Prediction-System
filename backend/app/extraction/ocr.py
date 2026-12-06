"""Lightweight Pillow preprocessing + Tesseract OCR for images and scanned PDFs."""

from __future__ import annotations

import io
from typing import Optional

import numpy as np
import pytesseract
from PIL import Image, ImageOps

from app.config import get_settings


def preprocess_for_ocr(image: Image.Image, target_long_side: int = 1600) -> Image.Image:
    """Resize longest side to ~1,600 px, convert to grayscale, and apply adaptive thresholding."""
    img = ImageOps.exif_transpose(image)
    w, h = img.size
    long_side = max(w, h)
    if long_side > 0 and long_side != target_long_side:
        scale = target_long_side / float(long_side)
        new_size = (max(1, int(round(w * scale))), max(1, int(round(h * scale))))
        resample = Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS
        img = img.resize(new_size, resample)

    gray = img.convert("L")
    arr = np.asarray(gray, dtype=np.float32)

    # Check if image has uneven lighting/shadows (high std of local illumination)
    # Apply lightweight integral-image adaptive threshold when contrast varies
    if arr.std() < 45 or arr.mean() < 140:
        arr_norm = _adaptive_threshold(arr, window=35, offset=8.0)
        return Image.fromarray(arr_norm, mode="L")
    return ImageOps.autocontrast(gray, cutoff=1)


def _adaptive_threshold(arr: np.ndarray, window: int = 35, offset: float = 8.0) -> np.ndarray:
    """Fast box-mean adaptive threshold using numpy integral images (no OpenCV required)."""
    h, w = arr.shape
    r = window // 2
    padded = np.pad(arr, ((r + 1, r), (r + 1, r)), mode="edge")
    integral = padded.cumsum(axis=0).cumsum(axis=1)
    y1 = np.arange(h)[:, None]
    y2 = y1 + window
    x1 = np.arange(w)[None, :]
    x2 = x1 + window
    local_sum = integral[y2, x2] - integral[y1, x2] - integral[y2, x1] + integral[y1, x1]
    local_mean = local_sum / float(window * window)
    binary = np.where(arr < (local_mean - offset), 0, 255).astype(np.uint8)
    return binary


def run_ocr_on_image(image: Image.Image, tesseract_cmd: Optional[str] = None) -> list[str]:
    """Run English Tesseract OCR in table-friendly mode (--psm 6) and return non-empty lines."""
    cmd = tesseract_cmd or get_settings().tesseract_cmd
    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd

    processed = preprocess_for_ocr(image)
    text = pytesseract.image_to_string(processed, lang="eng", config="--psm 6")
    return [line.strip() for line in text.splitlines() if line.strip()]


def run_ocr_on_bytes(image_bytes: bytes, tesseract_cmd: Optional[str] = None) -> list[str]:
    """Load an image from in-memory bytes and run OCR."""
    with Image.open(io.BytesIO(image_bytes)) as img:
        return run_ocr_on_image(img, tesseract_cmd=tesseract_cmd)
