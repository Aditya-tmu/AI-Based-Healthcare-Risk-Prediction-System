"""Download Fraunces, Instrument Sans, and IBM Plex Mono TTF files into presentation/fonts."""

from pathlib import Path
import re
import httpx

FONTS_DIR = Path(__file__).resolve().parent.parent / "fonts"

FAMILIES = {
    "Fraunces": "https://fonts.googleapis.com/css2?family=Fraunces:wght@400;600",
    "InstrumentSans": "https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;500;600",
    "IBMPlexMono": "https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500",
}

# Older desktop UA causes Google Fonts CSS2 to serve .ttf instead of .woff2
HEADERS = {"User-Agent": "Python-urllib/3.11"}


def main() -> int:
    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    with httpx.Client(headers=HEADERS, follow_redirects=True, timeout=30) as client:
        for name, css_url in FAMILIES.items():
            css = client.get(css_url).text
            blocks = re.findall(
                r"font-weight:\s*(\d+);[^}]*?src:\s*url\((https://[^)]+\.ttf)\)",
                css,
                flags=re.DOTALL,
            )
            if not blocks:
                raise RuntimeError(f"No TTF URLs found for {name}. CSS:\n{css[:400]}")
            for weight, ttf_url in blocks:
                out_path = FONTS_DIR / f"{name}-{weight}.ttf"
                out_path.write_bytes(client.get(ttf_url).content)
                print(f"Downloaded {out_path.name} ({out_path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
