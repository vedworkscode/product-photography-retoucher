# Validation protocol

Run the unit tests and the synthetic demonstration from the README. Unit tests cover RGB precision, ICC reading, a broken rail, empty-frame rejection and warm emission. The arc provides a public smoke test independent of client material.

For a full run inspect outputs/verified/photoshop.log from the last start marker. The script checks dimensions, eight group names, hidden source group and raster layer types. It toggles individual effect layers, exercises adjustment opacity, and exports variants from the reopened file. The final PASS refers to scripting checks only.

The Python checker requires one connected product and diffuser with both exits present, transparent and opaque pixels in the isolated render and a pre-save versus reopened maximum difference of one code value or less. It reports the independent Python composite difference separately because colour transforms and blend spaces differ.

Inspect the enlarged crops in qa.png and masks.png, which use locations calibrated to this composition. Check thin rails, contact transitions, width, dust and spill. Compare with a locally authorized reference at equivalent viewing sizes. Connectivity alone cannot establish silhouette accuracy. Keep acceptance notes and private proofs locally.

The processor writes outputs/verified/edges.json before rendering. It compares the diffuser half-coverage boundary to local photographic transitions along both rails. Seven suspect samples in a nine-sample window stop rendering and block assembly. Weak contrast or offsets above 0.08% of image width (rounded, minimum two pixels) count as suspect. Inspect the reported coordinates and rerun after correcting segmentation. The fit and audit share an edge detector, so inspect ambiguous transitions and the separately projected housing visually.
