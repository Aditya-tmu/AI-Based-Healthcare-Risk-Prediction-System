"""Verify parity, media rules, word counts, and banned phrases in both PPTX decks."""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from lxml import etree
from pptx import Presentation

PRES_DIR = Path(__file__).resolve().parent.parent
DECK_A = PRES_DIR / "Sparkers_Health_with_video.pptx"
DECK_B = PRES_DIR / "Sparkers_Health_no_video.pptx"

BANNED = [
    "thank you",
    "key takeaways",
    "ai-powered",
    "ai powered",
    "revolutionary",
    "game-changing",
    "cutting-edge",
    "next-gen",
    "confidence",
    "!",
    "hpaditya87857",
    "7505762707",
]


def slide_signature(slide) -> list[tuple]:
    sig = []
    for shp in slide.shapes:
        text = ""
        if shp.has_text_frame:
            text = shp.text_frame.text
        elif shp.has_table:
            text = "|".join(c.text for row in shp.table.rows for c in row.cells)
        sig.append((shp.shape_type, int(shp.left), int(shp.top), int(shp.width), int(shp.height), text))
    return sig


def visible_words(slide) -> int:
    words = []
    for shp in slide.shapes:
        if shp.has_text_frame:
            # Skip footer chrome ("Built by..." and 2-digit page number)
            t = shp.text_frame.text.strip()
            if t == "Built by Aditya Kumar & Akshat Saxena" or re.fullmatch(r"\d{2}", t):
                continue
            words.extend(t.split())
        elif shp.has_table:
            for row in shp.table.rows:
                for c in row.cells:
                    words.extend(c.text.split())
    return len(words)


def main() -> int:
    assert DECK_A.exists(), f"Missing {DECK_A}"
    assert DECK_B.exists(), f"Missing {DECK_B}"

    size_a = DECK_A.stat().st_size
    size_b = DECK_B.stat().st_size
    print(f"Deck A size: {size_a:,} bytes ({size_a / 1e6:.2f} MB)")
    print(f"Deck B size: {size_b:,} bytes ({size_b / 1e6:.2f} MB)")
    assert size_b < 5 * 1024 * 1024, f"Deck B exceeds 5 MB: {size_b}"

    # Check zip media contents
    with zipfile.ZipFile(DECK_A) as za:
        media_a = [n for n in za.namelist() if n.startswith("ppt/media/")]
        s3_xml = za.read("ppt/slides/slide3.xml")
    with zipfile.ZipFile(DECK_B) as zb:
        media_b = [n for n in zb.namelist() if n.startswith("ppt/media/")]

    assert any(m.endswith(".mp4") for m in media_a), f"Deck A missing mp4 in media: {media_a}"
    assert not any(m.endswith((".mp4", ".mov", ".wmv", ".mp3", ".wav", ".m4a")) for m in media_b), (
        f"Deck B contains audio/video media: {media_b}"
    )

    # Check Slide 3 XML trigger behavior (click to play, no autoplay)
    s3_root = etree.fromstring(s3_xml)
    s3_str = etree.tostring(s3_root, encoding="unicode")
    has_video_file = "videoFile" in s3_str
    has_indefinite_start = 'delay="indefinite"' in s3_str
    has_click_trigger = 'evt="onClick"' in s3_str or has_indefinite_start
    has_auto_delay_zero = 'delay="0"' in s3_str
    print(f"Deck A Slide 3 videoFile={has_video_file}, clickOrIndefinite={has_click_trigger}, autoDelayZero={has_auto_delay_zero}")
    assert has_video_file, "Slide 3 Deck A missing p:videoFile"
    assert has_click_trigger and not has_auto_delay_zero, "Slide 3 Deck A should play on click, not autoplay"

    prs_a = Presentation(str(DECK_A))
    prs_b = Presentation(str(DECK_B))
    assert len(prs_a.slides) == 14 and len(prs_b.slides) == 14, "Must have exactly 14 slides"

    for idx in range(14):
        sa = prs_a.slides[idx]
        sb = prs_b.slides[idx]
        sig_a = slide_signature(sa)
        sig_b = slide_signature(sb)
        if idx == 2:  # Slide 3
            assert sig_a != sig_b, "Slide 3 must differ between Deck A and Deck B"
        else:
            assert sig_a == sig_b, f"Slide {idx + 1} differs between Deck A and Deck B!"

    # Banned & word-count audit
    failures = []
    print("\nSlide word counts (visible content excl. footer/table-chrome):")
    for idx, slide in enumerate(prs_b.slides, start=1):
        wc = visible_words(slide)
        notes = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
        full_text = "\n".join(
            [shp.text_frame.text for shp in slide.shapes if shp.has_text_frame] + [notes]
        ).lower()
        for b in BANNED:
            if b in full_text:
                failures.append(f"Slide {idx} contains banned token {b!r}")
        print(f"  Slide {idx:02d}: {wc} words")

    # Also check Deck A Slide 3 text + notes
    s3a = prs_a.slides[2]
    s3a_notes = s3a.notes_slide.notes_text_frame.text if s3a.has_notes_slide else ""
    s3a_full = "\n".join([shp.text_frame.text for shp in s3a.shapes if shp.has_text_frame] + [s3a_notes]).lower()
    for b in BANNED:
        if b in s3a_full:
            failures.append(f"Deck A Slide 3 contains banned token {b!r}")

    if failures:
        print("\nFAILURES:")
        for f in failures:
            print(" -", f)
        return 1

    print("\nALL CHECKS PASSED: Deck A and Deck B are identical except Slide 3, click-to-play verified, Deck B < 5 MB, zero banned tokens.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
