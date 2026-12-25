# Local workflow

1. Preserve the camera file and any reference under inputs. A reference guides human review only. Confirm the TIFF profile, orientation, dimensions and sample depth.
2. For another source use `.venv\Scripts\python -m processors.led_strip.run inputs/alternate.tiff config/led_strip.yaml`. Inspect outputs/verified/quick.png and segmentation.png. Red marks emission, green shows sidewall and edge response, blue shows the footprint.
3. Run the Photoshop and validation commands in the README. The manifest contains a local source path. Keep the entire output folder private. Only run scripts and manifests you trust.
4. Open the PSD and save hand edits under a different filename. The script regenerates LED-strip-v3.psd. For a new surface hide Premium, insert the replacement inside BACKGROUND and retune Surface Light Spill. The proofs use 85%, 32% and 0% spill opacity for black, grey and white.
5. Before publication run tests, inspect the staged diff and file list, commit reviewed source and synthetic examples, and push normally. Verify the remote commit. Never force-add client assets.
