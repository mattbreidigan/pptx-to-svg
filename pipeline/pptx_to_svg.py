import argparse
import json
from pathlib import Path

from lxml import etree
from pptx import Presentation


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "components"
NS = "http://www.w3.org/2000/svg"
COMPONENT_TYPES = {
    "resistor": "passive",
    "capacitor-ceramic": "passive",
    "capacitor-electrolytic": "passive",
    "led": "active",
    "switch-spst": "passive",
    "transistor-npn": "active",
    "gate-and": "logic",
    "gate-nand": "logic",
}
COMPONENT_LABELS = {
    "resistor": "Resistor",
    "capacitor-ceramic": "Capacitor (Ceramic)",
    "capacitor-electrolytic": "Capacitor (Electrolytic)",
    "led": "LED",
    "switch-spst": "Switch (SPST)",
    "transistor-npn": "Transistor (NPN)",
    "gate-and": "AND Gate",
    "gate-nand": "NAND Gate",
}
PIN_NAMES = {
    "resistor": ["pin-1", "pin-2"],
    "capacitor-ceramic": ["pin-1", "pin-2"],
    "capacitor-electrolytic": ["positive", "negative"],
    "led": ["anode", "cathode"],
    "switch-spst": ["pin-1", "pin-2"],
    "transistor-npn": ["base", "collector", "emitter"],
    "gate-and": ["input-a", "input-b", "output"],
    "gate-nand": ["input-a", "input-b", "output"],
}


def svg_el(tag, nsmap=None, **attrs):
    return etree.Element(
        f"{{{NS}}}{tag}",
        {key.replace("_", "-"): str(value) for key, value in attrs.items()},
        nsmap=nsmap,
    )


def sub(parent, tag, **attrs):
    child = svg_el(tag, **attrs)
    parent.append(child)
    return child


def load_pptx(filepath):
    return Presentation(filepath)


def extract_shapes(slide):
    shapes = []
    for shape in slide.shapes:
        item = {
            "type": getattr(shape, "shape_type", None),
            "x": getattr(shape, "left", 0),
            "y": getattr(shape, "top", 0),
            "width": getattr(shape, "width", 0),
            "height": getattr(shape, "height", 0),
            "text": shape.text.strip() if getattr(shape, "has_text_frame", False) else "",
        }
        shapes.append(item)
    return shapes


def normalize_to_grid(shapes, slide_width, slide_height):
    normalized = []
    for shape in shapes:
        normalized.append(
            {
                **shape,
                "x": round((shape["x"] / slide_width) * 100, 2),
                "y": round((shape["y"] / slide_height) * 100, 2),
                "width": round((shape["width"] / slide_width) * 100, 2),
                "height": round((shape["height"] / slide_height) * 100, 2),
            }
        )
    return normalized


def component_from_shapes(shapes):
    text = " ".join(shape.get("text", "") for shape in shapes).lower()
    if "electrolytic" in text:
        return "capacitor-electrolytic"
    if "ceramic" in text:
        return "capacitor-ceramic"
    if "nand" in text:
        return "gate-nand"
    if "and" in text:
        return "gate-and"
    if "transistor" in text:
        return "transistor-npn"
    if "switch" in text:
        return "switch-spst"
    if "led" in text:
        return "led"
    if "resistor" in text or "1k" in text or text.strip() == "r":
        return "resistor"
    return None


def detect_pins(normalized_shapes):
    component = component_from_shapes(normalized_shapes)
    if component is None:
        return []
    if component in {"transistor-npn"}:
        positions = [(0, 50), (100, 28), (100, 72)]
    elif component in {"gate-and", "gate-nand"}:
        positions = [(0, 38), (0, 62), (100, 50)]
    else:
        positions = [(0, 50), (100, 50)]
    names = PIN_NAMES[component]
    return [{"id": f"pin-{index}", "name": names[index - 1], "cx": x, "cy": y} for index, (x, y) in enumerate(positions, 1)]


def add_line(group, x1, y1, x2, y2):
    sub(group, "line", x1=x1, y1=y1, x2=x2, y2=y2, stroke="var(--stroke)", stroke_width="var(--stroke-width)", fill="none")


def add_text(group, x, y, text, size=8):
    node = sub(group, "text", x=x, y=y, text_anchor="middle", font_size=size, fill="var(--label-color)")
    node.text = text


def build_svg_body(normalized_shapes):
    component = component_from_shapes(normalized_shapes)
    body = svg_el("g", id="body")

    if component == "resistor":
        add_line(body, 0, 50, 20, 50)
        sub(body, "rect", x=20, y=36, width=60, height=28, rx=1, stroke="var(--stroke)", stroke_width="var(--stroke-width)", fill="var(--fill)")
        add_line(body, 80, 50, 100, 50)
    elif component == "capacitor-ceramic":
        add_line(body, 0, 50, 42, 50)
        add_line(body, 46, 25, 46, 75)
        add_line(body, 54, 25, 54, 75)
        add_line(body, 58, 50, 100, 50)
    elif component == "capacitor-electrolytic":
        add_line(body, 0, 50, 42, 50)
        add_line(body, 46, 25, 46, 75)
        sub(body, "path", d="M 58 25 Q 70 50 58 75", stroke="var(--stroke)", stroke_width="var(--stroke-width)", fill="none")
        add_line(body, 62, 50, 100, 50)
    elif component == "led":
        add_line(body, 0, 50, 28, 50)
        sub(body, "polygon", points="28,28 28,72 62,50", stroke="var(--stroke)", stroke_width="var(--stroke-width)", fill="var(--fill)")
        add_line(body, 66, 28, 66, 72)
        add_line(body, 66, 50, 100, 50)
        add_line(body, 55, 24, 72, 7)
        add_line(body, 66, 27, 83, 10)
        sub(body, "path", d="M 69 8 L 72 7 L 71 10", stroke="var(--stroke)", stroke_width="var(--stroke-width)", fill="none")
        sub(body, "path", d="M 80 11 L 83 10 L 82 13", stroke="var(--stroke)", stroke_width="var(--stroke-width)", fill="none")
    elif component == "switch-spst":
        add_line(body, 0, 50, 32, 50)
        sub(body, "circle", cx=35, cy=50, r=3, stroke="var(--stroke)", stroke_width="var(--stroke-width)", fill="var(--fill)")
        add_line(body, 38, 48, 68, 27)
        sub(body, "circle", cx=72, cy=25, r=3, stroke="var(--stroke)", stroke_width="var(--stroke-width)", fill="var(--fill)")
        add_line(body, 76, 50, 100, 50)
    elif component == "transistor-npn":
        add_line(body, 0, 50, 32, 50)
        sub(body, "circle", cx=52, cy=50, r=32, stroke="var(--stroke)", stroke_width="var(--stroke-width)", fill="var(--fill)")
        add_line(body, 38, 26, 38, 74)
        add_line(body, 38, 35, 100, 28)
        add_line(body, 38, 65, 100, 72)
        sub(body, "path", d="M 84 70 L 100 72 L 87 62", stroke="var(--stroke)", stroke_width="var(--stroke-width)", fill="none")
    elif component in {"gate-and", "gate-nand"}:
        add_line(body, 0, 38, 24, 38)
        add_line(body, 0, 62, 24, 62)
        sub(body, "path", d="M 24 25 L 52 25 Q 78 25 78 50 Q 78 75 52 75 L 24 75 Z", stroke="var(--stroke)", stroke_width="var(--stroke-width)", fill="var(--fill)")
        if component == "gate-nand":
            sub(body, "circle", cx=84, cy=50, r=5, stroke="var(--stroke)", stroke_width="var(--stroke-width)", fill="var(--fill)")
            add_line(body, 89, 50, 100, 50)
        else:
            add_line(body, 78, 50, 100, 50)

    return body


def build_svg_pins(pins):
    group = svg_el("g", id="pins")
    for pin in pins:
        sub(group, "circle", id=pin["id"], cx=pin["cx"], cy=pin["cy"], r="1.5", fill="var(--pin-color)", stroke="none", **{"data-pin-name": pin["name"]})
    return group


def build_svg_labels(normalized_shapes):
    component = component_from_shapes(normalized_shapes)
    labels = svg_el("g", id="labels")
    if component == "resistor":
        add_text(labels, 50, 30, "R")
        add_text(labels, 50, 78, "1kΩ", 7)
    elif component == "capacitor-ceramic":
        add_text(labels, 50, 18, "C")
        add_text(labels, 50, 86, "100nF", 7)
    elif component == "capacitor-electrolytic":
        add_text(labels, 39, 26, "+", 9)
        add_text(labels, 50, 18, "C")
        add_text(labels, 50, 86, "10µF", 7)
    elif component == "led":
        add_text(labels, 50, 18, "LED")
        add_text(labels, 50, 86, "Red", 7)
    elif component == "switch-spst":
        add_text(labels, 50, 18, "SW")
    elif component == "transistor-npn":
        add_text(labels, 18, 47, "B", 7)
        add_text(labels, 92, 20, "C", 7)
        add_text(labels, 92, 86, "E", 7)
    elif component == "gate-and":
        add_text(labels, 48, 53, "AND", 7)
    elif component == "gate-nand":
        add_text(labels, 48, 53, "NAND", 7)
    return labels


def build_svg_overlay():
    group = svg_el("g", id="overlay")
    sub(group, "rect", x=0, y=0, width=100, height=100, fill="transparent", pointer_events="all")
    return group


def inject_metadata(svg_root, component_name, pin_count):
    svg_root.set("data-component", component_name)
    svg_root.set("data-pins", str(pin_count))
    svg_root.set("data-standard", "IEEE")
    svg_root.set("data-version", "1.0")


def inject_css_variables(svg_root):
    style = svg_el("style")
    style.text = ":root { --stroke: #1a1a1a; --fill: #ffffff; --pin-color: #0066cc; --label-color: #444444; --stroke-width: 2; }"
    svg_root.insert(0, style)


def save_svg(svg_root, output_path):
    tree = etree.ElementTree(svg_root)
    tree.write(output_path, encoding="utf-8", xml_declaration=True, pretty_print=True)


def unique_filename(component_name, used):
    base = f"{component_name}.svg"
    if base not in used:
        used.add(base)
        return base
    index = 2
    while True:
        filename = f"{component_name}-{index}.svg"
        if filename not in used:
            used.add(filename)
            return filename
        index += 1


def convert_pptx(input_file, output_dir=OUTPUT_DIR, progress=None):
    input_file = Path(input_file)
    output_dir = Path(output_dir)
    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: {input_file}")
    output_dir.mkdir(parents=True, exist_ok=True)
    presentation = load_pptx(input_file)
    used = set()
    results = []
    skipped = []

    for index, slide in enumerate(presentation.slides, start=1):
        shapes = extract_shapes(slide)
        normalized = normalize_to_grid(shapes, presentation.slide_width, presentation.slide_height)
        component_name = component_from_shapes(normalized)
        if component_name is None:
            skipped.append({"slide": index, "reason": "No supported component label or keyword found"})
            if progress:
                progress({"event": "skip", "slide": index, "reason": skipped[-1]["reason"]})
            continue

        filename = unique_filename(component_name, used)
        if progress:
            progress({"event": "processing", "slide": index, "component": component_name, "filename": filename})
        pins = detect_pins(normalized)
        svg = svg_el("svg", nsmap={None: NS}, viewBox="0 0 100 100")
        inject_metadata(svg, component_name, len(pins))
        inject_css_variables(svg)
        svg.append(build_svg_pins(pins))
        svg.append(build_svg_body(normalized))
        svg.append(build_svg_labels(normalized))
        svg.append(build_svg_overlay())
        output_path = output_dir / filename
        save_svg(svg, output_path)
        result = {
            "slide": index,
            "name": component_name,
            "label": COMPONENT_LABELS[component_name],
            "type": COMPONENT_TYPES[component_name],
            "pins": len(pins),
            "filename": filename,
        }
        results.append(result)
        if progress:
            progress({"event": "saved", **result})

    return {"converted": results, "skipped": skipped, "totalSlides": len(presentation.slides)}


def print_progress(event):
    print(json.dumps(event), flush=True)


def main():
    parser = argparse.ArgumentParser(description="Convert supported PPTX component slides to structured SVG files.")
    parser.add_argument("--input", required=True, help="Input PPTX file")
    parser.add_argument("--output-dir", default=str(OUTPUT_DIR), help="Output folder for SVG files")
    parser.add_argument("--json-progress", action="store_true", help="Print newline-delimited JSON progress events")
    args = parser.parse_args()

    if args.json_progress:
        summary = convert_pptx(args.input, args.output_dir, print_progress)
        print_progress({"event": "complete", **summary})
    else:
        summary = convert_pptx(args.input, args.output_dir)
        for item in summary["converted"]:
            print(f"Processing slide {item['slide']}: {item['name']}... saved to {Path(args.output_dir) / item['filename']}")
        for item in summary["skipped"]:
            print(f"Skipping slide {item['slide']}: {item['reason']}")
        print(f"Conversion complete. {len(summary['converted'])} components saved to {args.output_dir}")


if __name__ == "__main__":
    main()
