# Product Photography Retoucher

A Windows pilot for lighting a photographed flexible LED strip. Python separates the diffuser from the visible housing, builds warm emission and surface lighting, and hands independent passes to Photoshop. Photoshop saves an editable PSD with a hidden source, then reopens it to export proofs.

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

Inspect `outputs/verified/LED-strip-v3.psd`, `premium-preview.png`, the three background tests, `isolated.png`, `qa.png` and `masks.png` in the same output directory. Check the segmentation before accepting any result.

## Controls

Edit [the preset](config/led_strip.yaml) and rerun all three commands. RGB values use 0–255. Radii scale with image width and are expressed in pixels at 1000 pixels wide.

| Setting | Effect |
| --- | --- |
| emission, intensity, contrast | Warm core colour, relative energy and photographed seam detail |
| softness, inner_glow | Diffuser edge transition and local warmth |
| tight_bloom, wide_bloom | Separate optical halos |
| spill, spill_radius | Surface light strength and spread |
| contact, ambient_softness | Shadow density and outer penumbra |
| background | Colour of the matte surface near its brightest point |

Photoshop keeps the original hidden in group 00. Replace the background in 01, adjust shadows in 02, inspect housing in 03, tune emission in 04, bloom in 05 and spill in 06. Group 07 contains global Levels and Hue/Saturation adjustments. The effect layers use raster transparency and editable white masks. Recompute the passes to change their geometry.

## Scope and roadmap

This preset expects a cool pale backdrop, a bright continuous strip, a foreground crossing on the left and a distant exit on the right. It estimates the lower wall from perspective. Camera movement, different surface colours or a new product can invalidate that estimate. Inspect fine seams and edges at full size. The TIFF reader supports 8 and 16 bits per channel. The working effects and proof PNGs are 8-bit.

Next steps include fitting the lower edge to measured gradients, high precision effect interchange and a collection of independently labelled test frames. Further product processors can reuse the file and Photoshop interfaces after the LED workflow is validated on more photographs.

[Installation](docs/installation.md) · [Architecture](docs/architecture.md) · [Workflow](docs/workflow.md) · [Validation](docs/validation.md) · [Rights](LICENSE)
