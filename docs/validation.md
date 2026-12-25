# Validation protocol

Run the unit tests and the synthetic demonstration from the README. Unit tests cover RGB precision, ICC reading, a broken rail, empty-frame rejection and warm emission. The arc provides a public smoke test independent of client material.

For a full run inspect outputs/final/photoshop.log from the last start marker. The script checks dimensions, eight group names, hidden source group and raster layer types. It toggles individual effect layers, exercises adjustment opacity, and exports variants from the reopened file. The final PASS refers to scripting checks only.

The Python checker requires one connected product and diffuser with both exits present, transparent and opaque pixels in the isolated render and a pre-save versus reopened maximum difference of one code value or less. It reports the independent Python composite difference separately because colour transforms and blend spaces differ.

Inspect the enlarged crops in qa.png and masks.png, which use locations calibrated to this composition. Check thin rails, contact transitions, width, dust and spill. Compare with a locally authorized reference at equivalent viewing sizes. Connectivity alone cannot establish silhouette accuracy. Keep acceptance notes and private proofs locally.

In rail mode the processor writes outputs/final/edges.json before rendering. It compares the diffuser half-coverage boundary to local photographic transitions along both rails. Seven suspect samples in a nine-sample window stop rendering and block assembly. Weak contrast or offsets above 0.08% of image width (rounded, minimum two pixels) count as suspect. Inspect the reported coordinates and rerun after correcting segmentation. The fit and audit share an edge detector, so inspect ambiguous transitions and the separately projected housing visually.

In surface mode the report records connected components, holes in the bright face, candidate junction coordinates and the fraction of each face supported by neutral, sufficiently bright pixels. This is a colour consistency check. It does not measure edge accuracy or guarantee crossing order. The QA sheet samples the detected junctions and perimeter. Inspect interruptions at underpasses, lost accessories, light leaking onto walls and drop shadows at raised sections.

Synthetic tests use concentric rings, a spiral and an occluded crossing in four orientations. The tests measure face overlap, hole preservation and the separation between visible sections. They do not establish performance on arbitrary studio backdrops.

The underpasses list contains candidate tip locations that passed the local continuation checks. Review both rails at each crop and follow the wall through the crossing. A shallow angle can expose a long wedge of the lower face. Inspect any apparent tip against the direction of the upper wall. Tests cover normal-offset width at three scales, curved continuation at a foreground wall, visible backdrop gaps and adjacent bands. These tests do not certify depth order for an unseen photograph.
