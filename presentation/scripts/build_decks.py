"""Build both 14-slide 16:9 PowerPoint decks for Sparkers Health inside /presentation.

Outputs:
  - presentation/Sparkers_Health_with_video.pptx  (Deck A: embedded 40s video on Slide 3)
  - presentation/Sparkers_Health_no_video.pptx    (Deck B: 4-frame filmstrip on Slide 3)

Decks are strictly identical on Slides 1, 2, and 4-14.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

PRES_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = PRES_DIR.parent
ASSETS_DIR = PRES_DIR / "assets"
VIDEO_PATH = ROOT_DIR / "promo-video" / "out" / "sparkers-health-1080p.mp4"

# Color palette (strictly from app UI)
PAPER = RGBColor(0xF4, 0xF1, 0xEA)
RAISED = RGBColor(0xFB, 0xF9, 0xF4)
INK = RGBColor(0x10, 0x1A, 0x28)
MUTED = RGBColor(0x56, 0x62, 0x72)
RULE = RGBColor(0xD9, 0xD3, 0xC4)
TEAL = RGBColor(0x0B, 0x72, 0x70)
AMBER = RGBColor(0x8A, 0x5A, 0x00)
RISK_LOW = RGBColor(0x2B, 0x67, 0xA8)
RISK_HIGH = RGBColor(0xB3, 0x26, 0x1E)

FONT_DISPLAY = "Fraunces"
FONT_SANS = "Instrument Sans"
FONT_MONO = "IBM Plex Mono"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
MARGIN_X = 0.75
CONTENT_W = 11.833


def load_model_cards() -> dict[str, dict[str, Any]]:
    keys = [
        "diabetes_lab",
        "diabetes_lifestyle",
        "heart",
        "kidney",
        "liver",
        "cancer_breast",
    ]
    cards = {}
    for k in keys:
        p = ROOT_DIR / "ml" / "artifacts" / k / "v1" / "model_card.json"
        cards[k] = json.loads(p.read_text(encoding="utf-8"))
    return cards


def apply_fade_transition(slide) -> None:
    """Insert a quick fade transition before <p:timing> if present, or at end of <p:sld>."""
    sld = slide._element
    existing = sld.find(qn("p:transition"))
    if existing is not None:
        sld.remove(existing)
    trans = etree.Element(qn("p:transition"), {"spd": "fast"})
    etree.SubElement(trans, qn("p:fade"))
    timing = sld.find(qn("p:timing"))
    if timing is not None:
        sld.insert(list(sld).index(timing), trans)
    else:
        sld.append(trans)


def set_notes(slide, text: str) -> None:
    notes_slide = slide.notes_slide
    notes_slide.notes_text_frame.text = text.strip()


def add_rect(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill_color: RGBColor | None = RAISED,
    line_color: RGBColor | None = RULE,
    line_pt: float = 1.0,
    rounded: bool = True,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.shadow.inherit = False
    if rounded:
        shp.adjustments[0] = 0.02
    if fill_color is not None:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill_color
    else:
        shp.fill.background()
    if line_color is not None:
        shp.line.color.rgb = line_color
        shp.line.width = Pt(line_pt)
    else:
        shp.line.fill.background()
    return shp


def add_line(slide, x1: float, y1: float, x2: float, y2: float, color: RGBColor = RULE, width_pt: float = 1.0):
    connector = slide.shapes.add_connector(1, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    connector.line.color.rgb = color
    connector.line.width = Pt(width_pt)
    connector.shadow.inherit = False
    return connector


def add_textbox(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    font_name: str = FONT_SANS,
    font_size: int = 18,
    color: RGBColor = INK,
    bold: bool = False,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    line_spacing: float = 1.15,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = valign
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = text
    run.font.name = font_name
    run.font.size = Pt(font_size)
    run.font.color.rgb = color
    run.font.bold = bold
    return tb


def add_title(slide, title_text: str, eyebrow: str | None = None, size_pt: int = 34) -> None:
    if eyebrow:
        add_textbox(
            slide,
            MARGIN_X,
            0.40,
            CONTENT_W,
            0.28,
            eyebrow.upper(),
            font_name=FONT_MONO,
            font_size=11,
            color=TEAL,
            bold=True,
        )
        top_y = 0.68
    else:
        top_y = 0.48
    add_textbox(
        slide,
        MARGIN_X,
        top_y,
        CONTENT_W,
        0.78,
        title_text,
        font_name=FONT_DISPLAY,
        font_size=size_pt,
        color=INK,
        bold=True,
        line_spacing=1.06,
    )


def add_picture_framed(slide, img_name: str, x: float, y: float, w: float, h: float, border_color: RGBColor = RULE):
    """Place an image inside a clean 1 pt bordered container preserving aspect ratio."""
    from PIL import Image

    img_path = ASSETS_DIR / img_name
    with Image.open(img_path) as im:
        iw, ih = im.size
    box_ratio = w / h
    img_ratio = iw / ih
    if img_ratio > box_ratio:
        draw_w = w
        draw_h = w / img_ratio
        draw_x = x
        draw_y = y + (h - draw_h) / 2
    else:
        draw_h = h
        draw_w = h * img_ratio
        draw_x = x + (w - draw_w) / 2
        draw_y = y

    pic = slide.shapes.add_picture(str(img_path), Inches(draw_x), Inches(draw_y), Inches(draw_w), Inches(draw_h))
    pic.line.color.rgb = border_color
    pic.line.width = Pt(1.0)
    return draw_x, draw_y, draw_w, draw_h


def draw_pulse_mark(slide, x: float, y: float, scale: float = 1.0, with_spark: bool = True) -> None:
    """Draw the signature continuous pulse-to-spark vector mark using native PowerPoint paths."""
    pts = [
        (0.00, 0.22),
        (0.28, 0.22),
        (0.38, 0.02),
        (0.50, 0.42),
        (0.61, 0.14),
        (0.70, 0.22),
        (0.95, 0.22),
    ]
    fb = slide.shapes.build_freeform(Inches(x + pts[0][0] * scale), Inches(y + pts[0][1] * scale))
    fb.add_line_segments([(Inches(x + px * scale), Inches(y + py * scale)) for px, py in pts[1:]], close=False)
    shp = fb.convert_to_shape()
    shp.fill.background()
    shp.line.color.rgb = TEAL
    shp.line.width = Pt(2.2)
    shp.shadow.inherit = False

    if with_spark:
        sx = x + 1.06 * scale
        sy = y + 0.22 * scale
        r = 0.12 * scale
        add_line(slide, sx - r, sy, sx + r, sy, color=TEAL, width_pt=2.0)
        add_line(slide, sx, sy - r, sx, sy + r, color=TEAL, width_pt=2.0)


def setup_slide_chrome(slide, slide_num: int, total_slides: int = 14) -> None:
    """Apply paper background, advancing pulse line, footer, slide number, and fade transition."""
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = PAPER

    rail_x0 = MARGIN_X
    rail_x1 = MARGIN_X + CONTENT_W
    rail_y = 6.92
    add_line(slide, rail_x0, rail_y, rail_x1, rail_y, color=RULE, width_pt=1.0)

    # Advancing teal pulse line
    progress = slide_num / float(total_slides)
    tip_x = rail_x0 + (rail_x1 - rail_x0) * progress
    end_x = tip_x - (0.14 if slide_num == total_slides else 0.0)
    pulse_start = max(rail_x0 + 0.1, end_x - 0.48)

    pts = [
        (rail_x0, rail_y),
        (pulse_start, rail_y),
        (pulse_start + 0.10, rail_y - 0.11),
        (pulse_start + 0.20, rail_y + 0.11),
        (pulse_start + 0.30, rail_y - 0.06),
        (pulse_start + 0.37, rail_y),
        (end_x, rail_y),
    ]
    fb = slide.shapes.build_freeform(Inches(pts[0][0]), Inches(pts[0][1]))
    fb.add_line_segments([(Inches(px), Inches(py)) for px, py in pts[1:]], close=False)
    pshp = fb.convert_to_shape()
    pshp.fill.background()
    pshp.line.color.rgb = TEAL
    pshp.line.width = Pt(1.75)
    pshp.shadow.inherit = False

    if slide_num == total_slides:
        sx = rail_x1 - 0.06
        r = 0.08
        add_line(slide, sx - r, rail_y, sx + r, rail_y, color=TEAL, width_pt=1.75)
        add_line(slide, sx, rail_y - r, sx, rail_y + r, color=TEAL, width_pt=1.75)

    add_textbox(
        slide,
        MARGIN_X,
        7.04,
        6.0,
        0.30,
        "Built by Aditya Kumar & Akshat Saxena",
        font_name=FONT_SANS,
        font_size=11,
        color=MUTED,
    )
    add_textbox(
        slide,
        11.2,
        7.04,
        1.383,
        0.30,
        f"{slide_num:02d}",
        font_name=FONT_MONO,
        font_size=11,
        color=MUTED,
        align=PP_ALIGN.RIGHT,
    )
    apply_fade_transition(slide)


def draw_sample_report_fragment(slide, x: float, y: float, w: float, h: float, circle_indices: list[int] | None = None):
    """Draw a clean vector lab-report fragment matching the app's hero graphic."""
    add_rect(slide, x, y, w, h, fill_color=RAISED, line_color=RULE, line_pt=1.25)
    add_textbox(slide, x + 0.32, y + 0.24, w * 0.65, 0.3, "SAMPLE LAB SHEET", font_name=FONT_MONO, font_size=11, color=MUTED, bold=True)
    badge = add_rect(slide, x + w - 1.15, y + 0.22, 0.85, 0.28, fill_color=PAPER, line_color=RULE, line_pt=1.0)
    add_textbox(slide, x + w - 1.15, y + 0.22, 0.85, 0.28, "SAMPLE", font_name=FONT_MONO, font_size=10, color=MUTED, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_line(slide, x + 0.30, y + 0.62, x + w - 0.30, y + 0.62, color=RULE, width_pt=1.0)

    rows = [
        ("Fasting Glucose", "156 mg/dL", "70–99"),
        ("Serum Creatinine", "1.4 mg/dL", "0.7–1.3"),
        ("Hemoglobin", "11.8 g/dL", "13.5–17.5"),
        ("SGPT (ALT)", "58 U/L", "10–55"),
    ]
    row_y = y + 0.80
    val_w = 1.48
    ref_w = 0.98
    name_w = w - 0.72 - val_w - ref_w
    for idx, (name, val, ref) in enumerate(rows):
        is_circled = circle_indices is not None and idx in circle_indices
        if is_circled:
            add_rect(slide, x + 0.24, row_y - 0.04, w - 0.48, 0.56, fill_color=PAPER, line_color=TEAL, line_pt=1.5)
        else:
            add_line(slide, x + 0.30, row_y + 0.52, x + w - 0.30, row_y + 0.52, color=RULE, width_pt=0.75)

        add_textbox(slide, x + 0.34, row_y + 0.04, name_w, 0.40, name, font_name=FONT_SANS, font_size=18, color=INK, bold=is_circled)
        add_textbox(slide, x + 0.34 + name_w, row_y + 0.04, val_w, 0.40, val, font_name=FONT_MONO, font_size=15, color=TEAL if is_circled else INK, bold=True, align=PP_ALIGN.RIGHT)
        add_textbox(slide, x + w - 0.36 - ref_w, row_y + 0.07, ref_w, 0.36, ref, font_name=FONT_MONO, font_size=11, color=MUTED, align=PP_ALIGN.RIGHT)
        row_y += 0.66

    # Mini screening marker bar at bottom of fragment
    bar_y = y + h - 0.72
    add_line(slide, x + 0.30, bar_y - 0.16, x + w - 0.30, bar_y - 0.16, color=RULE, width_pt=1.0)
    add_textbox(slide, x + 0.32, bar_y - 0.06, 2.6, 0.28, "Sample screening marker", font_name=FONT_SANS, font_size=13, color=MUTED)
    add_textbox(slide, x + w - 1.6, bar_y - 0.06, 1.3, 0.28, "64% · High", font_name=FONT_MONO, font_size=13, color=RISK_HIGH, bold=True, align=PP_ALIGN.RIGHT)
    add_rect(slide, x + 0.32, bar_y + 0.28, w - 0.64, 0.12, fill_color=PAPER, line_color=RULE, line_pt=0.75, rounded=False)
    add_rect(slide, x + 0.32, bar_y + 0.28, (w - 0.64) * 0.64, 0.12, fill_color=TEAL, line_color=None, rounded=False)


# ======================== INDIVIDUAL SLIDES ========================

def build_slide_01_cover(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    setup_slide_chrome(slide, 1)

    draw_pulse_mark(slide, MARGIN_X, 1.05, scale=0.95, with_spark=True)
    add_textbox(
        slide,
        MARGIN_X,
        1.70,
        6.8,
        0.34,
        "AI-BASED HEALTHCARE RISK PREDICTION SYSTEM",
        font_name=FONT_MONO,
        font_size=12,
        color=TEAL,
        bold=True,
    )
    add_textbox(
        slide,
        MARGIN_X,
        2.10,
        6.2,
        1.70,
        "Your lab report,\nread carefully.",
        font_name=FONT_DISPLAY,
        font_size=46,
        color=INK,
        bold=True,
        line_spacing=1.02,
    )
    add_textbox(
        slide,
        MARGIN_X,
        3.95,
        6.1,
        0.60,
        "Sparkers Health turns printed reports into calibrated screening estimates.",
        font_name=FONT_SANS,
        font_size=20,
        color=MUTED,
    )

    add_line(slide, MARGIN_X, 4.90, 6.8, 4.90, color=RULE, width_pt=1.0)
    add_textbox(
        slide,
        MARGIN_X,
        5.08,
        6.2,
        1.30,
        "Aditya Kumar (TCA2357004) & Akshat Saxena (TCA2357006)\nB.Tech CSE (IBM Collaboration Program)\nTeerthanker Mahaveer University, Moradabad",
        font_name=FONT_SANS,
        font_size=18,
        color=INK,
        line_spacing=1.28,
    )

    draw_sample_report_fragment(slide, 7.23, 1.25, 5.35, 4.75, circle_indices=[0])

    set_notes(
        slide,
        "Good morning. We are Aditya Kumar and Akshat Saxena, and this is Sparkers Health, "
        "our screening-support web application for reading medical lab reports. Most patients leave "
        "a clinic or diagnostic lab holding a dense sheet of numbers with little idea of how those "
        "values combine. Sparkers Health lets a user upload a report or enter values by hand, check "
        "every extracted number before anything runs, and receive a calibrated risk estimate with "
        "clear explanations for five conditions.",
    )


def build_slide_02_problem(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    setup_slide_chrome(slide, 2)
    add_title(slide, "A lab report gives you numbers, not context.", eyebrow="The Problem")

    add_textbox(
        slide,
        MARGIN_X,
        1.75,
        4.6,
        1.45,
        "Patients leave diagnostic labs with rows of values and unfamiliar units.",
        font_name=FONT_SANS,
        font_size=22,
        color=INK,
        line_spacing=1.25,
    )
    add_line(slide, MARGIN_X, 3.35, 5.1, 3.35, color=RULE, width_pt=1.0)
    add_textbox(
        slide,
        MARGIN_X,
        3.55,
        4.6,
        1.60,
        "Individual normal ranges rarely show how multiple borderline values combine into overall risk.",
        font_name=FONT_SANS,
        font_size=20,
        color=MUTED,
        line_spacing=1.28,
    )
    add_textbox(
        slide,
        MARGIN_X,
        5.35,
        4.6,
        0.70,
        "OCR tools exist, yet blindly feeding OCR output into a model invites silent errors.",
        font_name=FONT_SANS,
        font_size=18,
        color=TEAL,
        bold=True,
    )

    draw_sample_report_fragment(slide, 5.75, 1.55, 6.83, 4.85, circle_indices=[0, 1, 3])

    set_notes(
        slide,
        "When a patient receives a blood panel, each line lists a number, a unit, and a printed "
        "reference range. On its own, a slightly elevated glucose or liver enzyme looks isolated, "
        "and units often vary between labs—millimoles per liter versus milligrams per deciliter. "
        "At the same time, running machine learning directly on unverified OCR output is unsafe, "
        "because a single misplaced decimal point completely changes the prediction. That is the gap "
        "Sparkers Health addresses.",
    )


def build_slide_03_video(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    setup_slide_chrome(slide, 3)
    add_title(slide, "See it in 40 seconds.", eyebrow="Product Walkthrough")

    # 16:9 video frame centered inside safe margins
    vx, vy, vw, vh = 1.66, 1.42, 10.0, 5.30
    add_rect(slide, vx - 0.03, vy - 0.03, vw + 0.06, vh + 0.06, fill_color=RAISED, line_color=RULE, line_pt=1.25, rounded=False)
    movie = slide.shapes.add_movie(
        str(VIDEO_PATH),
        Inches(vx),
        Inches(vy),
        Inches(vw),
        Inches(vh),
        poster_frame_image=str(ASSETS_DIR / "video_poster.jpg"),
        mime_type="video/mp4",
    )
    # Remove any auto-play if present and keep click-to-play
    apply_fade_transition(slide)

    set_notes(
        slide,
        "Before breaking down each part of the system, here is a 40-second walkthrough recorded "
        "from the running application. Notice the full loop: uploading a lab report, confirming the "
        "extracted values side by side against the source image, reviewing the calibrated estimate "
        "and factor bars, and testing what-if changes live.",
    )


def build_slide_03_filmstrip(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    setup_slide_chrome(slide, 3)
    add_title(slide, "The app in four screens.", eyebrow="Product Walkthrough")

    frames = [
        ("screen_landing.jpg", "01  Upload or enter values"),
        ("screen_confirm.jpg", "02  Check extracted numbers"),
        ("screen_result.jpg", "03  Read risk and reasons"),
        ("screen_whatif.jpg", "04  Explore What-If sliders"),
    ]
    col_w = 2.78
    gap = 0.237
    top_y = 1.62
    img_h = 3.80

    for idx, (fname, caption) in enumerate(frames):
        cx = MARGIN_X + idx * (col_w + gap)
        add_rect(slide, cx, top_y, col_w, img_h + 0.72, fill_color=RAISED, line_color=RULE, line_pt=1.0)
        add_picture_framed(slide, fname, cx + 0.10, top_y + 0.10, col_w - 0.20, img_h - 0.15)
        add_textbox(
            slide,
            cx + 0.10,
            top_y + img_h + 0.08,
            col_w - 0.20,
            0.52,
            caption,
            font_name=FONT_MONO,
            font_size=14,
            color=INK,
            bold=True,
        )

    set_notes(
        slide,
        "Here is the entire user journey in four real screens from the app. First, the user lands "
        "on a calm paper-notebook interface and picks a condition. Second, after uploading a PDF or "
        "photo, they verify every extracted value next to the original report. Third, they get an "
        "explained risk estimate with factor bars. Fourth, they can move What-If sliders to see how "
        "changing a value shifts the estimate without saving anything.",
    )


def build_slide_04_conditions(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    setup_slide_chrome(slide, 4)
    add_title(slide, "Five conditions, each with its own dataset and limits.", eyebrow="Coverage")

    rows = [
        ("Diabetes", "reads: glucose · BMI · age · BP", "Lab mode covers women 21+ (2-hr OGTT); lifestyle mode uses survey history."),
        ("Heart", "reads: age · chest pain · BP · ECG", "Small 303-row cohort; stress ECG and imaging fields are optional."),
        ("Kidney", "reads: creatinine · urea · Hb · urine", "Benchmark separates sharply; real-world screening performance will vary."),
        ("Liver", "reads: bilirubin · ALP · SGPT · albumin", "Modest accuracy; lower performance observed for female patients."),
        ("Cancer", "reads: FNA cell-nucleus measurements", "Uses breast-tumour (FNA) measurements and always needs a pathologist."),
    ]

    y = 1.48
    row_h = 0.98
    add_line(slide, MARGIN_X, y, MARGIN_X + CONTENT_W, y, color=RULE, width_pt=1.0)
    for name, reads, limit in rows:
        add_textbox(slide, MARGIN_X, y + 0.16, 2.0, 0.56, name, font_name=FONT_DISPLAY, font_size=26, color=INK, bold=True)
        add_textbox(slide, MARGIN_X + 2.15, y + 0.22, 3.85, 0.50, reads, font_name=FONT_MONO, font_size=14, color=TEAL)
        add_textbox(slide, MARGIN_X + 6.15, y + 0.14, 5.68, 0.68, limit, font_name=FONT_SANS, font_size=18, color=MUTED, line_spacing=1.18)
        y += row_h
        add_line(slide, MARGIN_X, y, MARGIN_X + CONTENT_W, y, color=RULE, width_pt=1.0)

    set_notes(
        slide,
        "One model cannot predict five different diseases, so each condition has its own module "
        "trained on a separate public dataset. Diabetes offers both a lab mode and a lifestyle "
        "survey mode. Heart, kidney, and liver modules read routine clinical and blood measurements. "
        "Importantly, the cancer module is honest about its scope: it classifies breast-tumour "
        "fine-needle aspirate cytology measurements, not blood tests, and always requires a "
        "pathologist's confirmation.",
    )


def build_slide_05_how_it_works(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    setup_slide_chrome(slide, 5)
    add_title(slide, "Four steps turn a report into an explained estimate.", eyebrow="Workflow")

    steps = [
        ("01", "Add the report", "screen_step1.jpg", "Pick condition; upload PDF, photo, or manual entry."),
        ("02", "We read the numbers", "screen_step2.jpg", "In-memory text layer or English OCR normalizes units."),
        ("03", "You check them", "screen_confirm.jpg", "Edit every number beside its original report line."),
        ("04", "Get an estimate", "screen_result.jpg", "Calibrated risk, reliability note, and factor bars."),
    ]

    col_w = 2.75
    gap = 0.277
    top_y = 1.48
    for idx, (num, label, img, sub) in enumerate(steps):
        cx = MARGIN_X + idx * (col_w + gap)
        add_textbox(slide, cx, top_y, col_w, 0.26, num, font_name=FONT_MONO, font_size=14, color=TEAL, bold=True)
        add_textbox(slide, cx, top_y + 0.26, col_w, 0.38, label, font_name=FONT_SANS, font_size=19, color=INK, bold=True)
        add_picture_framed(slide, img, cx, top_y + 0.72, col_w, 2.68)
        add_textbox(slide, cx, top_y + 3.54, col_w, 1.15, sub, font_name=FONT_SANS, font_size=18, color=MUTED, line_spacing=1.2)
        if idx < 3:
            add_line(slide, cx + col_w + 0.05, top_y + 2.06, cx + col_w + gap - 0.05, top_y + 2.06, color=TEAL, width_pt=1.5)

    set_notes(
        slide,
        "Using Sparkers Health takes four clear steps. First, pick one of the five conditions and "
        "upload a lab PDF or phone photo compressed in the browser, or choose manual entry. Second, "
        "the backend reads text PDFs directly or runs lightweight English Tesseract OCR and converts "
        "units in memory. Third, nothing is predicted until the user reviews every value on the "
        "confirm screen. Fourth, the system returns the calibrated risk estimate and its drivers.",
    )


def build_slide_06_confirm(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    setup_slide_chrome(slide, 6)
    add_title(slide, "We never trust the reading blindly.", eyebrow="Safety Step")

    # Large annotated screenshot on the left
    add_picture_framed(slide, "screen_confirm.jpg", MARGIN_X, 1.50, 7.60, 4.90)

    # Three callouts with leader lines on the right
    callouts = [
        (1.85, "01  Side-by-side preview", "Original report stays visible next to every extracted field.", TEAL),
        (3.45, "02  Match status chips", "Every value shows Matched, Check (amber), or Not found.", AMBER),
        (5.05, "03  Unit conversion", "Converts mmol/L, umol/L, and g/L before prediction runs.", TEAL),
    ]
    for cy, head, desc, accent in callouts:
        add_line(slide, 8.20, cy + 0.25, 8.65, cy + 0.25, color=accent, width_pt=1.75)
        add_rect(slide, 8.65, cy - 0.10, 3.93, 1.25, fill_color=RAISED, line_color=RULE, line_pt=1.0)
        add_textbox(slide, 8.83, cy + 0.02, 3.60, 0.36, head, font_name=FONT_MONO, font_size=14, color=accent, bold=True)
        add_textbox(slide, 8.83, cy + 0.40, 3.60, 0.70, desc, font_name=FONT_SANS, font_size=18, color=INK, line_spacing=1.18)

    set_notes(
        slide,
        "The Confirm Values screen is our most important safety control. On desktop, the uploaded "
        "report sits on the left while editable fields sit on the right. Focusing any input highlights "
        "the exact line it came from. Each field carries a shape-and-text status chip: Matched, "
        "Check in amber when a score is low or outside bounds, or Not found. Common units are "
        "normalized automatically before the model sees any number.",
    )


def build_slide_07_result(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    setup_slide_chrome(slide, 7)
    add_title(slide, "The estimate comes with its reasons.", eyebrow="Explainability")

    add_picture_framed(slide, "screen_result.jpg", MARGIN_X, 1.45, 6.20, 5.05)
    add_picture_framed(slide, "screen_whatif.jpg", 7.25, 1.45, 5.33, 2.22)

    notes_items = [
        ("Estimated risk scale", "Low, Medium, or High via colour and shape."),
        ("Reliability note", "Flags blank optional fields and cohort gaps."),
        ("Factor & range bars", "Top drivers plus adult reference markers."),
        ("Live What-If sliders", "Tests value changes without saving data."),
    ]
    ny = 3.84
    for idx, (k, v) in enumerate(notes_items):
        col = idx % 2
        row = idx // 2
        bx = 7.25 + col * 2.70
        by = ny + row * 1.38
        add_textbox(slide, bx, by, 2.60, 0.32, k, font_name=FONT_MONO, font_size=13, color=TEAL, bold=True)
        add_textbox(slide, bx, by + 0.30, 2.60, 0.96, v, font_name=FONT_SANS, font_size=18, color=INK, line_spacing=1.15)

    set_notes(
        slide,
        "Every result leads with a calibrated estimated risk percentage alongside a "
        "three-zone scale that pairs color with distinct shapes for color-blind accessibility and "
        "black-and-white printing. Right below it, a plain-language reliability note explains if "
        "optional fields were blank, diverging bars show which numbers pushed risk up or down, "
        "range bars flag abnormal labs, and live What-If sliders let the user explore changes safely.",
    )


def build_slide_08_history(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    setup_slide_chrome(slide, 8)
    add_title(slide, "Your history stays with you.", eyebrow="Continuity & Access")

    # Left: Native vector longitudinal trend chart panel
    lx, ly, lw, lh = MARGIN_X, 1.44, 4.80, 5.05
    add_rect(slide, lx, ly, lw, lh, fill_color=RAISED, line_color=RULE, line_pt=1.0)
    add_textbox(slide, lx + 0.28, ly + 0.22, lw - 0.56, 0.38, "Longitudinal risk & lab trends", font_name=FONT_SANS, font_size=20, color=INK, bold=True)
    add_textbox(slide, lx + 0.28, ly + 0.62, lw - 0.56, 0.32, "Sample trajectory across saved checks", font_name=FONT_MONO, font_size=12, color=MUTED)

    # Chart grid inside left panel
    gx0, gy0, gw, gh = lx + 0.65, ly + 1.25, lw - 1.00, 2.15
    for tick, frac in [("100%", 0.0), ("50%", 0.5), ("0%", 1.0)]:
        ty = gy0 + gh * frac
        add_line(slide, gx0, ty, gx0 + gw, ty, color=RULE, width_pt=0.75)
        add_textbox(slide, lx + 0.14, ty - 0.14, 0.48, 0.28, tick, font_name=FONT_MONO, font_size=10, color=MUTED, align=PP_ALIGN.RIGHT)

    pts = [(gx0 + 0.25, gy0 + gh * 0.42), (gx0 + gw * 0.5, gy0 + gh * 0.52), (gx0 + gw - 0.25, gy0 + gh * 0.64)]
    fb = slide.shapes.build_freeform(Inches(pts[0][0]), Inches(pts[0][1]))
    fb.add_line_segments([(Inches(px), Inches(py)) for px, py in pts[1:]], close=False)
    line_shp = fb.convert_to_shape()
    line_shp.fill.background()
    line_shp.line.color.rgb = TEAL
    line_shp.line.width = Pt(2.25)
    line_shp.shadow.inherit = False

    for lbl, (px, py) in zip(["Check 1", "Check 2", "Check 3"], pts):
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(px - 0.08), Inches(py - 0.08), Inches(0.16), Inches(0.16))
        dot.fill.solid()
        dot.fill.fore_color.rgb = TEAL
        dot.line.color.rgb = RAISED
        dot.line.width = Pt(1.5)
        add_textbox(slide, px - 0.45, gy0 + gh + 0.10, 0.90, 0.28, lbl, font_name=FONT_MONO, font_size=11, color=MUTED, align=PP_ALIGN.CENTER)

    add_line(slide, lx + 0.28, ly + 3.98, lx + lw - 0.28, ly + 3.98, color=RULE, width_pt=1.0)
    add_textbox(slide, lx + 0.28, ly + 4.14, lw - 0.56, 0.72, "Select any two saved checks to compare values side by side.", font_name=FONT_SANS, font_size=18, color=INK)

    # Right top & bottom: Hindi UI + Print-as-PDF
    add_picture_framed(slide, "screen_hindi.jpg", 5.85, 1.44, 6.73, 2.16)
    add_textbox(slide, 5.85, 3.66, 6.73, 0.32, "English | हिन्दी interface — Devanagari font loads on demand", font_name=FONT_MONO, font_size=13, color=TEAL, bold=True)

    add_picture_framed(slide, "screen_print.jpg", 5.85, 4.12, 6.73, 2.02)
    add_textbox(slide, 5.85, 6.20, 6.73, 0.32, "Print-ready summary saved as PDF in the browser", font_name=FONT_MONO, font_size=13, color=TEAL, bold=True)

    set_notes(
        slide,
        "Saved assessments stay linked to the user's account so they can track risk and lab "
        "values over time and compare any two reports side by side. The interface supports both "
        "English and Hindi, loading the Devanagari font only when Hindi is selected. Users can also "
        "save a clean one-to-two-page summary as a PDF straight from the browser print stylesheet "
        "to bring to a doctor's appointment.",
    )


def build_slide_09_privacy(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    setup_slide_chrome(slide, 9)
    add_title(slide, "What we keep, and what we don't.", eyebrow="Privacy & Low Storage")

    # Left ledger
    add_textbox(slide, MARGIN_X, 1.60, 5.45, 0.40, "KEPT IN YOUR ACCOUNT", font_name=FONT_MONO, font_size=14, color=TEAL, bold=True)
    add_line(slide, MARGIN_X, 2.05, 6.20, 2.05, color=TEAL, width_pt=1.5)
    kept = [
        "Confirmed input values",
        "Estimated risk, reliability, and date",
        "Optional Accept / Modify / Reject feedback",
    ]
    ky = 2.32
    for item in kept:
        add_textbox(slide, MARGIN_X, ky, 5.45, 0.50, item, font_name=FONT_SANS, font_size=20, color=INK)
        ky += 0.86
        add_line(slide, MARGIN_X, ky - 0.18, 6.20, ky - 0.18, color=RULE, width_pt=0.75)

    # Vertical hairline divider
    add_line(slide, 6.66, 1.60, 6.66, 4.95, color=RULE, width_pt=1.0)

    # Right ledger
    rx = 7.12
    add_textbox(slide, rx, 1.60, 5.46, 0.40, "NOT KEPT UNLESS TICKED", font_name=FONT_MONO, font_size=14, color=INK, bold=True)
    add_line(slide, rx, 2.05, 12.58, 2.05, color=INK, width_pt=1.5)
    not_kept = [
        "Uploaded files stay in memory only",
        "Opt-in copies: 2 MB cap, 30-day expiry",
        "Export JSON or erase all data anytime",
    ]
    ny = 2.32
    for item in not_kept:
        add_textbox(slide, rx, ny, 5.46, 0.50, item, font_name=FONT_SANS, font_size=20, color=INK)
        ny += 0.86
        add_line(slide, rx, ny - 0.18, 12.58, ny - 0.18, color=RULE, width_pt=0.75)

    # Low storage note bar
    add_rect(slide, MARGIN_X, 5.38, CONTENT_W, 0.92, fill_color=RAISED, line_color=RULE, line_pt=1.0)
    add_textbox(
        slide,
        MARGIN_X + 0.30,
        5.55,
        CONTENT_W - 0.60,
        0.58,
        "Low-storage design: one JSONB row per result (~1–2 KB), browser image compression, and no server PDFs.",
        font_name=FONT_SANS,
        font_size=19,
        color=TEAL,
        bold=True,
        valign=MSO_ANCHOR.MIDDLE,
    )

    set_notes(
        slide,
        "Privacy and low storage are built into the defaults. By default, uploaded reports are "
        "processed strictly in memory and discarded immediately; only the confirmed numbers, "
        "estimated risk, and date are saved. If a user opts in to keep a copy, the browser "
        "compresses photos first, enforces a 2 megabyte cap, and expires files after 30 days. "
        "Storing each result as one JSONB row keeps database records around 1 to 2 kilobytes, and "
        "users can export or erase all data in Settings.",
    )


def build_slide_10_models(prs: Presentation, cards: dict[str, dict[str, Any]]) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    setup_slide_chrome(slide, 10)
    add_title(slide, "Small models, trained on public data.", eyebrow="Model Cards")

    order = [
        ("diabetes_lab", "Diabetes (Lab)"),
        ("diabetes_lifestyle", "Diabetes (Survey)"),
        ("heart", "Heart"),
        ("kidney", "Kidney"),
        ("liver", "Liver"),
        ("cancer_breast", "Cancer (FNA)"),
    ]

    rows = len(order) + 1
    cols = 5
    tbl_shape = slide.shapes.add_table(rows, cols, Inches(MARGIN_X), Inches(1.42), Inches(CONTENT_W), Inches(3.85))
    table = tbl_shape.table
    col_widths = [2.15, 4.65, 1.38, 2.35, 1.30]
    for i, cw in enumerate(col_widths):
        table.columns[i].width = Inches(cw)

    table.rows[0].height = Inches(0.45)
    headers = ["Module", "Public dataset", "Rows", "CV ROC-AUC", "Recall"]
    for c_idx, h_text in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = PAPER
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_top = Inches(0.04)
        cell.margin_bottom = Inches(0.04)
        cell.margin_left = Inches(0.06)
        cell.margin_right = Inches(0.06)
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.RIGHT if c_idx >= 2 else PP_ALIGN.LEFT
        run = p.add_run()
        run.text = h_text
        run.font.name = FONT_MONO
        run.font.size = Pt(13)
        run.font.bold = True
        run.font.color.rgb = TEAL

    for r_idx, (key, label) in enumerate(order, start=1):
        table.rows[r_idx].height = Inches(0.56)
        c = cards[key]
        roc_m = c["cv_metrics"]["roc_auc"]["mean"]
        roc_s = c["cv_metrics"]["roc_auc"]["std"]
        rec = c["test_metrics"]["at_low_cutoff"]["recall"]
        vals = [
            label,
            c["dataset_name"],
            f"{c['n_rows']:,}",
            f"{roc_m:.3f} ± {roc_s:.3f}",
            f"{rec:.3f}",
        ]
        bg = RAISED if r_idx % 2 == 1 else PAPER
        for c_idx, val in enumerate(vals):
            cell = table.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.06)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.RIGHT if c_idx >= 2 else PP_ALIGN.LEFT
            run = p.add_run()
            run.text = val
            run.font.name = FONT_MONO if c_idx >= 2 else FONT_SANS
            run.font.size = Pt(18)
            run.font.color.rgb = INK
            if c_idx == 0:
                run.font.bold = True

    add_textbox(
        slide,
        MARGIN_X,
        5.62,
        CONTENT_W,
        0.38,
        "Method: Calibrated logistic regression or LightGBM; Recall shown at low screening cutoff.",
        font_name=FONT_SANS,
        font_size=18,
        color=INK,
    )
    add_textbox(
        slide,
        MARGIN_X,
        6.04,
        CONTENT_W,
        0.38,
        "Limits: Small public cohorts and specific populations mean real-world accuracy will differ.",
        font_name=FONT_SANS,
        font_size=18,
        color=MUTED,
    )

    set_notes(
        slide,
        "Every number on this table comes straight from our exported model cards. We trained "
        "calibrated logistic regression and small LightGBM models using repeated 5-fold cross-"
        "validation and evaluated once on a held-out 20 percent test split. Five modules shipped "
        "with logistic regression and the 253,680-row CDC lifestyle survey shipped with LightGBM. "
        "All six artifacts sit under 650 kilobytes and pass their screening recall gates, while "
        "honestly reporting limitations on small cohorts.",
    )


def build_slide_11_stack(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    setup_slide_chrome(slide, 11)
    add_title(slide, "Under the hood, in three boxes.", eyebrow="Architecture")

    boxes = [
        ("01  FRONTEND", "React + Vite", "React, Vite, Tailwind CSS, browser compression", False),
        ("02  BACKEND", "Python FastAPI", "Python FastAPI with local models loaded", True),
        ("03  SUPABASE", "Auth & Storage", "Accounts, database, optional file storage", False),
    ]
    bw = 3.55
    gap = 0.59
    by = 2.15
    bh = 3.25
    for idx, (tag, head, desc, accent) in enumerate(boxes):
        bx = MARGIN_X + idx * (bw + gap)
        add_rect(
            slide,
            bx,
            by,
            bw,
            bh,
            fill_color=RAISED,
            line_color=TEAL if accent else RULE,
            line_pt=1.75 if accent else 1.0,
        )
        add_textbox(slide, bx + 0.30, by + 0.34, bw - 0.60, 0.32, tag, font_name=FONT_MONO, font_size=13, color=TEAL, bold=True)
        add_textbox(slide, bx + 0.30, by + 0.80, bw - 0.60, 0.56, head, font_name=FONT_DISPLAY, font_size=28, color=INK, bold=True)
        add_line(slide, bx + 0.30, by + 1.50, bx + bw - 0.30, by + 1.50, color=RULE, width_pt=1.0)
        add_textbox(slide, bx + 0.30, by + 1.72, bw - 0.60, 1.25, desc, font_name=FONT_SANS, font_size=20, color=INK, line_spacing=1.25)

        if idx < 2:
            ax1 = bx + bw + 0.08
            ax2 = bx + bw + gap - 0.08
            ay = by + bh / 2
            add_line(slide, ax1, ay, ax2, ay, color=TEAL, width_pt=2.0)
            add_textbox(slide, ax2 - 0.16, ay - 0.22, 0.24, 0.40, "›", font_name=FONT_SANS, font_size=24, color=TEAL, bold=True)

    set_notes(
        slide,
        "The architecture separates three concerns cleanly. The frontend runs on React, Vite, and "
        "Tailwind, generating forms dynamically from model metadata and compressing photos before "
        "upload. The Python FastAPI backend loads all six model artifacts directly into memory and "
        "runs PDF text extraction and Tesseract OCR with zero hosted model API keys. Supabase "
        "handles user accounts, row-level-secured PostgreSQL history, and optional auto-expiring "
        "file storage.",
    )


def build_slide_12_limits(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    setup_slide_chrome(slide, 12)
    add_title(slide, "What we will not claim.", eyebrow="Responsible AI")

    items = [
        ("01  Not a diagnosis", "Outputs are screening estimates; consult a doctor for medical decisions."),
        ("02  Population limits", "Estimates are less reliable for people unlike the training cohorts."),
        ("03  Feedback is opinion", "Accept or Reject clicks are never treated as clinical ground truth."),
        ("04  FNA, not blood", "Breast-tumour module needs pathology cytology, not routine blood tests."),
    ]

    # Open 2x2 hairline grid (no boxed cards)
    mid_x = MARGIN_X + CONTENT_W / 2
    mid_y = 4.05
    add_line(slide, mid_x, 1.65, mid_x, 6.25, color=RULE, width_pt=1.0)
    add_line(slide, MARGIN_X, mid_y, MARGIN_X + CONTENT_W, mid_y, color=RULE, width_pt=1.0)

    for idx, (head, body) in enumerate(items):
        col = idx % 2
        row = idx // 2
        ix = MARGIN_X + col * (CONTENT_W / 2 + 0.42)
        iy = 1.75 + row * 2.55
        add_textbox(slide, ix, iy, 5.2, 0.42, head, font_name=FONT_MONO, font_size=16, color=TEAL, bold=True)
        add_textbox(slide, ix, iy + 0.50, 5.2, 1.40, body, font_name=FONT_SANS, font_size=22, color=INK, line_spacing=1.25)

    set_notes(
        slide,
        "Being clear about what the system cannot do is just as important as what it predicts. "
        "First, every result and printout states that this is a screening estimate, never a diagnosis. "
        "Second, when a user's sex or age falls outside a dataset—such as a male user in the Pima "
        "women-only diabetes model—the app lowers reliability and warns them. Third, user feedback "
        "is never treated as ground truth without clinician verification. Fourth, our cancer module "
        "requires FNA pathology measurements, not blood tests.",
    )


def build_slide_13_learnings(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    setup_slide_chrome(slide, 13)
    add_title(slide, "What we learned, what comes next.", eyebrow="Reflection & Roadmap")

    # Left column: 3 learnings
    add_textbox(slide, MARGIN_X, 1.60, 5.4, 0.40, "WHAT WE LEARNED", font_name=FONT_MONO, font_size=14, color=INK, bold=True)
    add_line(slide, MARGIN_X, 2.04, 6.20, 2.04, color=INK, width_pt=1.5)
    learnings = [
        ("01", "Data cleaning mattered more than model complexity."),
        ("02", "A confirm screen catches OCR and unit errors early."),
        ("03", "Subgroup checks expose gaps hidden by overall AUC."),
    ]
    ly = 2.25
    for num, txt in learnings:
        add_textbox(slide, MARGIN_X, ly, 0.55, 0.45, num, font_name=FONT_MONO, font_size=16, color=TEAL, bold=True)
        add_textbox(slide, MARGIN_X + 0.62, ly - 0.02, 4.95, 0.90, txt, font_name=FONT_SANS, font_size=20, color=INK, line_spacing=1.22)
        ly += 1.32

    # Right column: 3 next steps
    rx = 7.05
    add_textbox(slide, rx, 1.60, 5.4, 0.40, "WHAT COMES NEXT", font_name=FONT_MONO, font_size=14, color=TEAL, bold=True)
    add_line(slide, rx, 2.04, 12.58, 2.04, color=TEAL, width_pt=1.5)
    next_steps = [
        ("01", "Cervical risk-factor module (UCI #383)."),
        ("02", "Clinician-reviewed feedback loop with consent."),
        ("03", "Family profiles and re-test reminders."),
    ]
    ry = 2.25
    for num, txt in next_steps:
        add_textbox(slide, rx, ry, 0.55, 0.45, num, font_name=FONT_MONO, font_size=16, color=TEAL, bold=True)
        add_textbox(slide, rx + 0.62, ry - 0.02, 4.95, 0.90, txt, font_name=FONT_SANS, font_size=20, color=INK, line_spacing=1.22)
        ry += 1.32

    set_notes(
        slide,
        "Building this system end to end taught us three practical lessons: careful data cleaning "
        "and leak-free preprocessing mattered far more than swapping algorithms; putting a confirm "
        "screen between OCR and inference prevented silent errors; and subgroup evaluation exposed "
        "differences like the female-patient AUC gap on the liver dataset. Next, we plan to add the "
        "optional cervical questionnaire module, a clinician-reviewed feedback workflow with explicit "
        "consent, and family profiles with re-test reminders.",
    )


def build_slide_14_closing(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    setup_slide_chrome(slide, 14)

    draw_pulse_mark(slide, MARGIN_X, 1.65, scale=1.15, with_spark=True)
    add_textbox(
        slide,
        MARGIN_X,
        2.55,
        9.0,
        1.25,
        "Questions?",
        font_name=FONT_DISPLAY,
        font_size=68,
        color=INK,
        bold=True,
    )
    add_textbox(
        slide,
        MARGIN_X,
        3.95,
        8.0,
        0.55,
        "Screening support, not a diagnosis.",
        font_name=FONT_SANS,
        font_size=26,
        color=TEAL,
    )
    add_line(slide, MARGIN_X, 4.78, 6.20, 4.78, color=RULE, width_pt=1.0)
    add_textbox(
        slide,
        MARGIN_X,
        5.00,
        8.0,
        0.50,
        "Aditya Kumar & Akshat Saxena",
        font_name=FONT_SANS,
        font_size=22,
        color=INK,
        bold=True,
    )

    set_notes(
        slide,
        "To close, Sparkers Health brings together careful report extraction, transparent local "
        "models, and privacy-first defaults as a calm screening aid, not a diagnosis. We appreciate "
        "your time and are ready for your questions.",
    )


def build_deck(include_video: bool, out_path: Path, cards: dict[str, dict[str, Any]]) -> None:
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    build_slide_01_cover(prs)
    build_slide_02_problem(prs)
    if include_video:
        build_slide_03_video(prs)
    else:
        build_slide_03_filmstrip(prs)
    build_slide_04_conditions(prs)
    build_slide_05_how_it_works(prs)
    build_slide_06_confirm(prs)
    build_slide_07_result(prs)
    build_slide_08_history(prs)
    build_slide_09_privacy(prs)
    build_slide_10_models(prs, cards)
    build_slide_11_stack(prs)
    build_slide_12_limits(prs)
    build_slide_13_learnings(prs)
    build_slide_14_closing(prs)

    prs.save(str(out_path))
    print(f"Saved {out_path.name} ({out_path.stat().st_size:,} bytes)")


def main() -> int:
    cards = load_model_cards()
    build_deck(True, PRES_DIR / "Sparkers_Health_with_video.pptx", cards)
    build_deck(False, PRES_DIR / "Sparkers_Health_no_video.pptx", cards)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
