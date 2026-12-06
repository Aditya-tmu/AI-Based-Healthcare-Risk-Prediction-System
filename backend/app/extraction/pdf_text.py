"""In-memory PDF text extraction and fallback page rendering."""

from __future__ import annotations

import io
from typing import TYPE_CHECKING

import pdfplumber

if TYPE_CHECKING:
    from PIL import Image


def extract_lines_from_pdf(pdf_bytes: bytes) -> tuple[list[str], list["Image.Image"]]:
    """Extract positioned text lines from a PDF using pdfplumber.

    If a page has fewer than 20 characters of text, render it as a PIL image for OCR.
    Returns (text_lines, fallback_images).
    """
    lines: list[str] = []
    fallback_images: list["Image.Image"] = []

    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages[:6]:  # Cap at 6 pages to keep processing fast and bounded
            words = page.extract_words(x_tolerance=3, y_tolerance=3, keep_blank_chars=False)
            page_text = " ".join(w.get("text", "") for w in words).strip()

            if len(page_text) >= 20:
                # Group words into visual lines by vertical 'top' coordinate
                sorted_words = sorted(words, key=lambda w: (round(w["top"] / 4.0), w["x0"]))
                current_top = None
                current_line: list[str] = []
                for w in sorted_words:
                    top = w["top"]
                    if current_top is None or abs(top - current_top) <= 4.5:
                        current_line.append(w["text"])
                        if current_top is None:
                            current_top = top
                    else:
                        lines.append(" ".join(current_line))
                        current_line = [w["text"]]
                        current_top = top
                if current_line:
                    lines.append(" ".join(current_line))
            else:
                rendered = page.to_image(resolution=200).original.convert("RGB")
                fallback_images.append(rendered)

    return lines, fallback_images
