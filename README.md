# Product Photography Retoucher

A Windows pilot for lighting a photographed flexible LED strip. Python separates the diffuser from the visible housing, builds warm emission and surface lighting, and hands independent passes to Photoshop. Photoshop saves an editable PSD with a hidden source, then reopens it to export proofs.

## LED Studio desktop prototype

After installation, launch **LED Studio.cmd** from the repository root with the Python virtual environment in `.venv`. The Windows Python installation needs Tcl/Tk. Choose **New TIFF** for a proposed trace or **Open project** to resume a local `project.json`.

1. Check the two outlines against the emitting surface. **Propose** replaces the current paths. If the trace fragments, use **Clear paths**, then **Draw** along the diffuser center. Finish within ten screen pixels of the start to close a loop with at least five sampled controls.
2. Drag controls in **Edit**. Adjust relative width, aspect and housing height without physical measurements. **Refinement** smooths short undulations. It cannot infer a new layout.
3. Paths render back to front. **On top** raises a path. For self-crossings, select a control away from the crossing and use **Split depth at point**. Later spans cover earlier spans. Toggle **Proof** for a simplified view, then save.
4. **Export PSD** runs the full renderer, Photoshop assembly and verification in a new timestamped subdirectory. Check the reopened previews and inspect crossings at full size. An empty path list uses the legacy automatic processor.

To reproduce a saved job from PowerShell, first copy its project JSON to a fresh output folder. Run these commands from the repository root with the virtual environment active.

```powershell
python -m scripts.studio_render outputs/replay
python scripts/photoshop.py outputs/replay
python -m src.validation.check outputs/replay
```

Guided projects use a width-normalized cubic spline, variable offsets and a projected housing wall. Drawing the full span before occlusion keeps the strip continuous behind a crossing. The housing is reconstructed and can omit real features. Verify fittings, depth order and spacing manually. The bright neutral surface detector can fragment stacked coils. Project files contain private source locations and belong under ignored outputs.

## Synthetic example

The upper panel is a generated calibration arc. The lower panel shows the Python composite. Both are generated locally by `scripts/demo.py`. Client photography and production files stay outside Git.

![Synthetic unlit arc above its warm illuminated render](examples/led_strip/comparison.png)

## Quick start

Use 64-bit Windows, Python 3.11 and Git. Photoshop with registered COM automation is needed for PSD assembly and proofing. The tested host had 64 GB RAM and Photoshop 24.2. Processing runs on CPU. Allow several GB of working storage and Photoshop scratch space.

```powershell
git clone https://github.com/vedworkscode/product-photography-retoucher.git
Set-Location product-photography-retoucher
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m unittest discover -s tests -v
.venv\Scripts\python -m scripts.demo
```

Open `outputs/demo/comparison.png` to check the synthetic run. For a compatible photograph, place a single RGB TIFF under `inputs/original_led_strip.tif`. Close the input and target in Photoshop. Archive prior edits before regenerating the fixed output paths.

```powershell
.venv\Scripts\python -m processors.led_strip.run
.venv\Scripts\python scripts/photoshop.py
.venv\Scripts\python -m src.validation.check
```

Inspect `outputs/final/LED-strip-final.psd`, `premium-preview.png`, the three background tests, `isolated.png`, `qa.png` and `masks.png` in the same output directory. Check the segmentation before accepting any result.

## Separate jobs

Use a fresh directory inside outputs for each photograph. Pass the same directory through all three steps. Stop if a command fails. Existing files at the specified destination can be replaced.

```powershell
.venv\Scripts\python -m processors.led_strip.run inputs/another.tif config/led_strip.yaml outputs/another
.venv\Scripts\python scripts/photoshop.py outputs/another
.venv\Scripts\python -m src.validation.check outputs/another
```

Inspect the selected mode in `edges.json`. For complex shapes, `qa.png` includes accepted underpasses, inferred junctions and contour samples. The PSD shares one editable emission pass across all visible segments.

## Controls

Edit [the preset](config/led_strip.yaml) and rerun all three commands. RGB values use 0–255. Radii scale with image width and are expressed in pixels at 1000 pixels wide.

| Setting | Effect |
| --- | --- |
| emission, intensity | Smooth core colour and relative energy |
| softness, inner_glow | Diffuser edge transition and local warmth |
| tight_bloom, wide_bloom | Separate optical halos |
| spill, spill_radius | Surface light strength and spread |
| contact, ambient_softness | Shadow density and outer penumbra |
| background | Colour of the matte surface near its brightest point |

Photoshop keeps the original hidden in group 00. Replace the background in 01, adjust shadows in 02, inspect housing in 03, tune emission in 04, bloom in 05 and spill in 06. When an underpass is detected, group 06 also contains Overlap Contact for adjusting the shadow below the crossing. Group 07 contains global Levels and Hue/Saturation adjustments. The effect layers use raster transparency and editable white masks. Recompute the passes to change their geometry.

## Scope and roadmap

The app expects a cool pale backdrop and bright neutral strip faces. It selects between the open rail fitter and a region-based method for closed loops, coils, multiple visible runs and different crop exits. Crossings are inferred from visible surfaces. Dense touching coils, shadows, plugs and unusual camera angles need manual inspection. Advertising references are visual guidance only. The app does not generate rooms, water or text. It estimates the lower wall from perspective. Camera movement, different surface colours or a new product can invalidate that estimate. Inspect fine seams and edges at full size. The TIFF reader supports 8 and 16 bits per channel. The working effects and proof PNGs are 8-bit.

Next steps include fitting the lower edge to measured gradients, high precision effect interchange and a collection of independently labelled test frames. Further product processors can reuse the file and Photoshop interfaces after the LED workflow is validated on more photographs.

[Installation](docs/installation.md) · [Architecture](docs/architecture.md) · [Workflow](docs/workflow.md) · [Validation](docs/validation.md) · [Rights](LICENSE)
