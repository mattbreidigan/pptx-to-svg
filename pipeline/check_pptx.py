import argparse
import json
import sys
from pathlib import Path

from pptx import Presentation

from pptx_to_svg import COMPONENT_LABELS, extract_shapes, normalize_to_grid, component_from_shapes


def analyze_pptx(filepath):
    path = Path(filepath)
    warnings = []
    errors = []
    slides = []

    if path.suffix.lower() != ".pptx":
        errors.append("File must use the .pptx extension.")
        return {"suitable": False, "errors": errors, "warnings": warnings, "slides": slides}

    try:
        presentation = Presentation(path)
    except Exception as exc:
        errors.append(f"Could not open this PowerPoint file: {exc}")
        return {"suitable": False, "errors": errors, "warnings": warnings, "slides": slides}

    if len(presentation.slides) == 0:
        errors.append("The PowerPoint file has no slides.")

    for index, slide in enumerate(presentation.slides, start=1):
        shapes = extract_shapes(slide)
        normalized = normalize_to_grid(shapes, presentation.slide_width, presentation.slide_height)
        component = component_from_shapes(normalized)
        text = " ".join(shape.get("text", "") for shape in shapes if shape.get("text"))
        slide_info = {
            "slide": index,
            "recognized": component is not None,
            "component": component,
            "label": COMPONENT_LABELS.get(component, "Unsupported"),
            "shapeCount": len(shapes),
            "text": text[:160],
        }
        slides.append(slide_info)
        if component is None:
            warnings.append(f"Slide {index} does not look like one of the supported demo components.")

    recognized = [slide for slide in slides if slide["recognized"]]
    if not recognized:
        errors.append(
            "No supported component slides were found. Supported labels include resistor, capacitor, LED, switch, transistor, AND, and NAND."
        )

    return {
        "suitable": not errors,
        "errors": errors,
        "warnings": warnings,
        "slides": slides,
        "recognizedCount": len(recognized),
        "totalSlides": len(slides),
    }


def main():
    parser = argparse.ArgumentParser(description="Check whether a PPTX can be converted by this demo pipeline.")
    parser.add_argument("filepath")
    args = parser.parse_args()
    result = analyze_pptx(args.filepath)
    print(json.dumps(result))
    return 0 if result["suitable"] else 1


if __name__ == "__main__":
    sys.exit(main())
