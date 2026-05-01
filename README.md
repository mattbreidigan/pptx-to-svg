# PPTX To Electronic Component SVG

This project is a local web app for uploading PowerPoint files and converting supported electronic component slides into structured SVG files.

The app is upload-first: there is no default SVG library. The left sidebar starts empty, and SVG files are generated only from uploaded `.pptx` files.

## What It Does

1. Accepts a user-uploaded `.pptx` file.
2. Checks whether the file contains supported component slides.
3. Saves suitable uploads under `server/uploads/{job-id}/input.pptx`.
4. Converts recognized slides into SVG files under `server/jobs/{job-id}/components/`.
5. Shows conversion progress in the browser.
6. Displays generated SVG files in the left sidebar.
7. Lets users inspect SVG metadata, source, pins, layers, and live CSS variable styling.
8. Lets users clear generated SVG files.

## Supported Components

The current converter recognizes these component families from slide text:

- Resistor
- Ceramic capacitor
- Electrolytic capacitor
- LED
- SPST switch
- NPN transistor
- AND gate
- NAND gate

Unsupported slides are skipped. A PPTX is considered suitable if at least one slide is recognized.

## Requirements

- macOS, Linux, or Windows with a shell
- Python 3
- Node.js
- Python packages from `requirements.txt`

Install Python dependencies:

```bash
python3 -m venv venv
source venv/bin/activate
python3 -m pip install -r requirements.txt
```

## Run The App

Start the server:

```bash
node demo/serve.js
```

Open:

```text
http://localhost:8000
```

By default the server binds to all interfaces:

```text
HOST=0.0.0.0
PORT=8000
```

To make it localhost-only:

```bash
HOST=127.0.0.1 PORT=8000 node demo/serve.js
```

To share it on your LAN, start the server normally and open:

```text
http://YOUR_IP_ADDRESS:8000
```

## Test With The Included PPTX

A small upload fixture is included:

```text
test-fixtures/upload-test-small.pptx
```

It contains two slides:

- Resistor
- LED

Use the browser upload control to test it, or check it from the command line:

```bash
python3 pipeline/check_pptx.py test-fixtures/upload-test-small.pptx
```

Expected result:

```text
"suitable": true
"recognizedCount": 2
```

## Browser Workflow

1. Open `http://localhost:8000`
2. In the left sidebar, choose a `.pptx` file.
3. Click `Convert`.
4. Watch the progress messages.
5. Click a generated SVG card in the left sidebar.
6. Inspect the SVG in the center and right panels.

Available viewer tools:

- `Show Pins`: highlights SVG pin anchors.
- `Show Layers`: outlines the `pins`, `body`, `labels`, and `overlay` groups.
- `Reset View`: resets visual controls.
- Theme controls: edit stroke, fill, pin color, label color, and stroke width.
- Copy: copies SVG source.
- Download: downloads the selected SVG.
- Clear SVGs: removes generated SVG files from upload jobs and clears the current UI list.

## Project Structure

```text
.
├── README.md
├── requirements.txt
├── components/
│   └── empty by default; optional CLI output folder
├── demo/
│   ├── index.html       # Browser UI
│   └── serve.js         # Local Node server and upload API
├── pipeline/
│   ├── check_pptx.py        # Suitability checker
│   ├── export_slide_images.py
│   ├── generate_pptx.py     # Optional sample generator
│   ├── pptx_to_svg.py       # PPTX to SVG converter
│   └── validate_svgs.py     # SVG spec validator
├── source/
│   └── pptx-slides-as-images/
├── test-fixtures/
│   └── upload-test-small.pptx
└── server/
    ├── uploads/         # Runtime uploads, ignored by git
    └── jobs/            # Runtime SVG outputs, ignored by git
```

`server/` is generated at runtime and is ignored by git.

## Server API

The Node server exposes these endpoints:

```text
POST   /api/upload
GET    /api/jobs/{job-id}
GET    /jobs/{job-id}/components/{filename}.svg
DELETE /api/svg-files
```

Upload field name:

```text
pptx
```

Example upload with `curl`:

```bash
curl -F pptx=@test-fixtures/upload-test-small.pptx http://localhost:8000/api/upload
```

## Command Line Pipeline

Check a PPTX:

```bash
python3 pipeline/check_pptx.py path/to/file.pptx
```

Convert a PPTX:

```bash
python3 pipeline/pptx_to_svg.py \
  --input path/to/file.pptx \
  --output-dir path/to/output
```

Validate generated SVG files:

```bash
python3 pipeline/validate_svgs.py --components-dir path/to/output
```

Validate an upload job:

```bash
python3 pipeline/validate_svgs.py \
  --components-dir server/jobs/{job-id}/components
```

## SVG Output Contract

Each generated SVG follows this structure:

- `viewBox="0 0 100 100"`
- Root metadata:
  - `data-component`
  - `data-pins`
  - `data-standard`
  - `data-version`
- Four SVG groups in this order:
  - `pins`
  - `body`
  - `labels`
  - `overlay`
- Pin anchors as `<circle r="1.5">` on grid edges.
- CSS custom properties for styling:
  - `--stroke`
  - `--fill`
  - `--pin-color`
  - `--label-color`
  - `--stroke-width`

## How Recognition Works

Recognition is currently text-based. The converter inspects slide text and maps known keywords to component types.

The main recognition function is:

```text
pipeline/pptx_to_svg.py -> component_from_shapes()
```

For example:

- Text containing `resistor` or `1k` maps to `resistor`.
- Text containing `led` maps to `led`.
- Text containing `nand` maps to `gate-nand`.

## Add A New Component Type

Update `pipeline/pptx_to_svg.py`:

1. Add a recognition rule in `component_from_shapes()`.
2. Add the component to `COMPONENT_TYPES`.
3. Add the component to `COMPONENT_LABELS`.
4. Add pin names to `PIN_NAMES`.
5. Add symbol geometry in `build_svg_body()`.
6. Add labels in `build_svg_labels()`.
7. Upload a PPTX containing the new component.
8. Validate the generated job folder.

## Notes And Limitations

- This is not a general-purpose PowerPoint renderer.
- The converter is deterministic and component-aware.
- Recognition depends on slide text/labels.
- Unsupported slides are skipped.
- `components/` should remain empty for normal browser use.
- Generated SVGs live under `server/jobs/{job-id}/components/`.
- If another device cannot access the app by IP, check the OS firewall and confirm both devices are on the same network.
