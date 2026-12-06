# Sparkers Health — Evaluation Presentations

Two 14-slide (`16:9`, `13.333 × 7.5 in`) evaluation decks for **Sparkers Health (AI-Based Healthcare Risk Prediction System)**, built directly from the repository documentation, exported model cards (`ml/artifacts/*/v1/model_card.json`), running app screens, and `promo-video/out/sparkers-health-1080p.mp4`.

## Deliverables

- `Sparkers_Health_with_video.pptx` — **Deck A**: embeds the 40-second H.264/AAC MP4 product walkthrough on **Slide 3** (`See it in 40 seconds.`), with the cover poster frame set and click-to-play trigger (no autoplay).
- `Sparkers_Health_no_video.pptx` — **Deck B**: identical on Slides 1, 2, and 4–14; **Slide 3** replaces the video with a four-frame real-screen walkthrough (`The app in four screens.`), keeping the file compact (`< 1 MB`) for email/LMS portals.
- `Sparkers_Health_with_video.pdf` & `Sparkers_Health_no_video.pdf` — PDF exports of both decks.
- `fonts/` — Open-source typefaces used across the slides:
  - `Fraunces.ttf` (`Fraunces` — display titles)
  - `InstrumentSans-400.ttf`, `InstrumentSans-500.ttf`, `InstrumentSans-600.ttf` (`Instrument Sans` — body copy)
  - `IBMPlexMono-400.ttf`, `IBMPlexMono-500.ttf` (`IBM Plex Mono` — numbers, metadata labels, slide numbers)

## Installing & Embedding Fonts

1. Open `presentation/fonts/` and double-click (or select all `.ttf` files -> right-click -> **Install** / **Install for all users**) on the machine before presenting.
2. Note on Windows: `Fraunces.ttf` registers on Windows GDI under `Fraunces 9pt`; both `Fraunces` and `Instrument Sans` / `IBM Plex Mono` are referenced by canonical family name in the `.pptx` XML.
3. To lock typography permanently inside the `.pptx` files on any machine using Microsoft PowerPoint:
   - Open the `.pptx` in PowerPoint -> **File -> Options -> Save**.
   - Check **Embed fonts in the file** -> select **Embed all characters** -> save the file.

## Playing the Embedded Video (Deck A)

- Go to **Slide 3** (`See it in 40 seconds.`) in **Slide Show** mode (`F5` / `Shift+F5`).
- The video displays the opening frame (`video_poster.jpg`) and does **not** autoplay.
- Hover over or click the video frame (or press `Space` / click the play control) to start playback with audio (`40s`, `1920×1080`, H.264/AAC).

## Rebuilding & Verifying

```powershell
# Capture real screenshots from a running local app (optional refresh)
pwsh -File presentation\scripts\run_deck_capture.ps1

# Rebuild both .pptx files from ml/artifacts model cards and assets
presentation\.venv\Scripts\python.exe presentation\scripts\build_decks.py

# Verify Slide 1-2 & 4-14 parity, click-to-play XML, Deck B < 5 MB, and banned phrases
presentation\.venv\Scripts\python.exe presentation\scripts\verify_decks.py

# Export both PDFs via Microsoft PowerPoint COM + pdftoppm
pwsh -File presentation\scripts\export_pdfs.ps1
```

## Credits

- **Team:** Aditya Kumar (`TCA2357004`) & Akshat Saxena (`TCA2357006`)
- **Program:** B.Tech CSE (IBM Collaboration Program), Teerthanker Mahaveer University, Moradabad
- **Datasets & License Citations:** All metrics and limitations match `ml/artifacts/<key>/v1/model_card.json` (Pima Indians Diabetes Database, CDC Diabetes Health Indicators UCI #891, Cleveland Heart Disease UCI #45, Chronic Kidney Disease UCI #336, Indian Liver Patient Dataset UCI #225, Breast Cancer Wisconsin Diagnostic UCI #17).
