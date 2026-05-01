import argparse
import re
import sys
from pathlib import Path

from lxml import etree


ROOT = Path(__file__).resolve().parents[1]
COMPONENTS_DIR = ROOT / "components"
SVG_NS = "{http://www.w3.org/2000/svg}"
VARIABLES = ["--stroke", "--fill", "--pin-color", "--label-color", "--stroke-width"]


def local_name(element):
    return etree.QName(element).localname


def get_style_text(root):
    styles = [node for node in root if local_name(node) == "style"]
    return "\n".join(style.text or "" for style in styles)


def strip_style_blocks(text):
    return re.sub(r"<style\b[^>]*>.*?</style>", "", text, flags=re.IGNORECASE | re.DOTALL)


def check_file(path):
    failures = []
    raw = path.read_text(encoding="utf-8")
    if path.suffix != ".svg":
        failures.append("file extension is not .svg")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*\.svg", path.name):
        failures.append("filename must be lowercase with hyphens only")

    try:
        root = etree.fromstring(raw.encode("utf-8"))
    except etree.XMLSyntaxError as exc:
        return {"FILE": [f"malformed XML: {exc}"]}

    if root.get("viewBox") != "0 0 100 100":
        failures.append('viewBox must be exactly "0 0 100 100"')

    groups = [node for node in root if local_name(node) == "g"]
    group_ids = [group.get("id") for group in groups]
    layer_failures = []
    if group_ids != ["pins", "body", "labels", "overlay"]:
        layer_failures.append(f"group order must be pins, body, labels, overlay; found {group_ids}")

    pin_failures = []
    pins_group = next((group for group in groups if group.get("id") == "pins"), None)
    circles = [] if pins_group is None else [node for node in pins_group if local_name(node) == "circle"]
    if not circles:
        pin_failures.append("pins group must contain at least one circle")
    for circle in circles:
        if circle.get("r") != "1.5":
            pin_failures.append(f"{circle.get('id', '<missing id>')} must have r=\"1.5\"")
        if not (circle.get("id") or "").startswith("pin-"):
            pin_failures.append("pin circle id must start with pin-")
        if not circle.get("data-pin-name"):
            pin_failures.append(f"{circle.get('id', '<missing id>')} missing data-pin-name")
        cx = circle.get("cx")
        cy = circle.get("cy")
        if cx not in {"0", "100"} and cy not in {"0", "100"}:
            pin_failures.append(f"{circle.get('id', '<missing id>')} is not on a grid edge")

    css_failures = []
    style_text = get_style_text(root)
    if not style_text:
        css_failures.append("missing style block")
    for variable in VARIABLES:
        if variable not in style_text:
            css_failures.append(f"style block missing {variable}")
    non_style = strip_style_blocks(raw)
    if re.search(r"#[0-9a-fA-F]{3,8}", non_style):
        css_failures.append("hardcoded hex color found outside style block")

    metadata_failures = []
    for attr in ["data-component", "data-pins", "data-standard", "data-version"]:
        if not root.get(attr):
            metadata_failures.append(f"missing {attr}")
    if root.get("data-standard") not in {"IEEE", "IEC"}:
        metadata_failures.append("data-standard must be IEEE or IEC")

    return {
        "FILE": failures,
        "VIEWBOX": [] if root.get("viewBox") == "0 0 100 100" else ['viewBox must be exactly "0 0 100 100"'],
        "LAYER": layer_failures,
        "PIN": pin_failures,
        "CSS VARIABLE": css_failures,
        "METADATA": metadata_failures,
    }


def main():
    parser = argparse.ArgumentParser(description="Validate SVG component files against the project specification.")
    parser.add_argument("--components-dir", default=str(COMPONENTS_DIR), help="Folder containing SVG files to validate")
    parser.add_argument("--expected-count", type=int, default=None, help="Optional exact number of SVG files expected")
    args = parser.parse_args()

    components_dir = Path(args.components_dir)
    paths = sorted(components_dir.glob("*.svg"))
    passed_files = 0
    any_failed = False

    for path in paths:
        print(path.name)
        checks = check_file(path)
        file_passed = True
        for name, failures in checks.items():
            if failures:
                file_passed = False
                any_failed = True
                print(f"  {name}: FAIL")
                for failure in failures:
                    print(f"    - {failure}")
            else:
                print(f"  {name}: PASS")
        if file_passed:
            passed_files += 1

    if not paths:
        any_failed = True
        print(f"No SVG files found in {components_dir}")

    if args.expected_count is not None and len(paths) != args.expected_count:
        any_failed = True
        print(f"Expected {args.expected_count} SVG files, found {len(paths)}")

    print(f"Summary: {passed_files}/{len(paths)} files passed all checks")
    return 1 if any_failed else 0


if __name__ == "__main__":
    sys.exit(main())
