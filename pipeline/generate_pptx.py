from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "source"
OUTPUT_FILE = SOURCE_DIR / "components-source.pptx"


def add_title(slide, title):
    box = slide.shapes.add_textbox(Inches(0.45), Inches(0.25), Inches(9.1), Inches(0.45))
    frame = box.text_frame
    frame.clear()
    run = frame.paragraphs[0].add_run()
    run.text = title
    run.font.size = Pt(20)
    run.font.bold = True


def add_label(slide, text, x, y, w=1.0, h=0.35, size=16):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    paragraph = frame.paragraphs[0]
    paragraph.alignment = 1
    run = paragraph.add_run()
    run.text = text
    run.font.size = Pt(size)
    return box


def add_line(slide, x1, y1, x2, y2, width=2):
    line = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        Inches(x1),
        Inches(y1),
        Inches(x2),
        Inches(y2),
    )
    line.line.width = Pt(width)
    return line


def add_shape(slide, shape_type, x, y, w, h, fill=False, width=2):
    shape = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.line.width = Pt(width)
    if fill:
        shape.fill.solid()
    else:
        shape.fill.background()
    return shape


def resistor(slide):
    add_line(slide, 3.0, 3.75, 3.8, 3.75)
    add_shape(slide, MSO_SHAPE.RECTANGLE, 3.8, 3.35, 2.4, 0.8)
    add_line(slide, 6.2, 3.75, 7.0, 3.75)
    add_label(slide, "R", 4.75, 2.8, 0.5)
    add_label(slide, "1kΩ", 4.45, 4.35, 1.1)


def capacitor_ceramic(slide):
    add_line(slide, 3.0, 3.75, 4.55, 3.75)
    add_line(slide, 4.8, 3.0, 4.8, 4.5)
    add_line(slide, 5.2, 3.0, 5.2, 4.5)
    add_line(slide, 5.45, 3.75, 7.0, 3.75)
    add_label(slide, "C", 4.75, 2.45, 0.5)
    add_label(slide, "100nF", 4.3, 4.75, 1.4)


def capacitor_electrolytic(slide):
    add_line(slide, 3.0, 3.75, 4.55, 3.75)
    add_line(slide, 4.8, 3.0, 4.8, 4.5)
    add_shape(slide, MSO_SHAPE.ARC, 5.05, 3.0, 0.55, 1.5)
    add_line(slide, 5.45, 3.75, 7.0, 3.75)
    add_label(slide, "+", 4.55, 2.65, 0.4, size=18)
    add_label(slide, "C", 4.75, 2.25, 0.5)
    add_label(slide, "10µF", 4.45, 4.75, 1.1)


def led(slide):
    add_line(slide, 3.0, 3.75, 4.2, 3.75)
    add_shape(slide, MSO_SHAPE.RIGHT_TRIANGLE, 4.2, 3.0, 1.3, 1.5)
    add_line(slide, 5.65, 3.0, 5.65, 4.5)
    add_line(slide, 5.65, 3.75, 7.0, 3.75)
    add_line(slide, 5.15, 2.85, 5.75, 2.25)
    add_line(slide, 5.55, 3.05, 6.15, 2.45)
    add_label(slide, "LED", 4.45, 2.15, 1.1)
    add_label(slide, "Red", 4.55, 4.75, 1.0)


def switch_spst(slide):
    add_line(slide, 3.0, 3.75, 4.15, 3.75)
    add_shape(slide, MSO_SHAPE.OVAL, 4.05, 3.65, 0.2, 0.2, fill=False)
    add_line(slide, 4.22, 3.68, 5.85, 3.05)
    add_shape(slide, MSO_SHAPE.OVAL, 5.85, 3.0, 0.2, 0.2, fill=False)
    add_line(slide, 6.05, 3.75, 7.0, 3.75)
    add_label(slide, "SW", 4.65, 2.45, 0.8)


def transistor_npn(slide):
    add_shape(slide, MSO_SHAPE.OVAL, 3.65, 2.55, 2.7, 2.7)
    add_line(slide, 4.35, 3.0, 4.35, 4.7)
    add_line(slide, 3.0, 3.85, 4.35, 3.85)
    add_line(slide, 4.35, 3.35, 6.0, 2.55)
    add_line(slide, 4.35, 4.3, 6.0, 5.05)
    add_line(slide, 5.48, 4.78, 5.95, 5.02)
    add_label(slide, "B", 2.7, 3.45, 0.35, size=14)
    add_label(slide, "C", 6.05, 2.35, 0.35, size=14)
    add_label(slide, "E", 6.05, 4.95, 0.35, size=14)


def gate_and(slide, nand=False):
    add_line(slide, 3.0, 3.35, 4.1, 3.35)
    add_line(slide, 3.0, 4.15, 4.1, 4.15)
    add_shape(slide, MSO_SHAPE.FLOWCHART_DELAY, 4.05, 2.9, 1.9, 1.7)
    if nand:
        add_shape(slide, MSO_SHAPE.OVAL, 5.95, 3.55, 0.28, 0.28)
        add_line(slide, 6.23, 3.69, 7.0, 3.69)
        add_label(slide, "NAND", 4.35, 3.55, 1.1, size=13)
    else:
        add_line(slide, 5.95, 3.75, 7.0, 3.75)
        add_label(slide, "AND", 4.45, 3.55, 0.9, size=14)


def build_pptx():
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    slides = [
        ("Resistor", resistor),
        ("Ceramic Capacitor", capacitor_ceramic),
        ("Electrolytic Capacitor", capacitor_electrolytic),
        ("LED", led),
        ("SPST Switch", switch_spst),
        ("NPN Transistor", transistor_npn),
        ("AND Gate", lambda slide: gate_and(slide, False)),
        ("NAND Gate", lambda slide: gate_and(slide, True)),
    ]

    for title, drawer in slides:
        slide = prs.slides.add_slide(blank_layout)
        add_title(slide, title)
        drawer(slide)

    prs.save(OUTPUT_FILE)
    print(f"Saved {OUTPUT_FILE}")


if __name__ == "__main__":
    build_pptx()
