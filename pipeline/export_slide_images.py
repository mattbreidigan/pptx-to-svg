import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
PPTX_FILE = ROOT / "source" / "components-source.pptx"
OUTPUT_DIR = ROOT / "source" / "pptx-slides-as-images"
SLIDE_FILES = [
    ("slide-01-resistor.png", "Resistor"),
    ("slide-02-capacitor-ceramic.png", "Ceramic Capacitor"),
    ("slide-03-capacitor-electrolytic.png", "Electrolytic Capacitor"),
    ("slide-04-led.png", "LED"),
    ("slide-05-switch-spst.png", "SPST Switch"),
    ("slide-06-transistor-npn.png", "NPN Transistor"),
    ("slide-07-gate-and.png", "AND Gate"),
    ("slide-08-gate-nand.png", "NAND Gate"),
]


def render_with_libreoffice():
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        return False

    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        subprocess.run(
            [
                soffice,
                "--headless",
                "--convert-to",
                "png",
                "--outdir",
                str(tmpdir),
                str(PPTX_FILE),
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        rendered = sorted(tmpdir.glob("*.png"))
        if len(rendered) < len(SLIDE_FILES):
            return False
        for src, (filename, _) in zip(rendered, SLIDE_FILES):
            dest = OUTPUT_DIR / filename
            Image.open(src).convert("RGB").save(dest, dpi=(150, 150))
            print(f"Saved {dest}")
    return True


def draw_placeholder(filename, title, number):
    width, height = 1500, 1125
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    try:
        title_font = ImageFont.truetype("Arial.ttf", 72)
        body_font = ImageFont.truetype("Arial.ttf", 34)
    except OSError:
        title_font = ImageFont.load_default()
        body_font = ImageFont.load_default()

    draw.rectangle((180, 210, 1320, 915), outline="#d0d0d0", width=4)
    draw.text((220, 250), f"Slide {number:02d}", fill="#555555", font=body_font)
    draw.text((220, 345), title, fill="#1a1a1a", font=title_font)
    draw.text(
        (220, 470),
        "PPTX preview placeholder\nReplace with rendered slide image if needed.",
        fill="#666666",
        font=body_font,
        spacing=16,
    )
    dest = OUTPUT_DIR / filename
    image.save(dest, "PNG", dpi=(150, 150))
    print(f"Saved {dest}")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if not PPTX_FILE.exists():
        raise SystemExit(f"Input file not found: {PPTX_FILE}")
    try:
        if render_with_libreoffice():
            return
        print("LibreOffice rendering did not produce all slides; using placeholders.")
    except Exception as exc:
        print(f"LibreOffice rendering failed: {exc}")
        print("Using placeholder PNG images so the pipeline can continue.")

    for index, (filename, title) in enumerate(SLIDE_FILES, start=1):
        draw_placeholder(filename, title, index)


if __name__ == "__main__":
    main()
