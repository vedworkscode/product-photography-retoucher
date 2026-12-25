# Architecture and design choices

## Geometry selection

Every photograph first goes through a visible-surface pass. The processor selects the open rail fitter for a single contour crossing left to right with no internal holes or top/bottom exits. A failed rail audit still stops rendering. If the stricter threshold cannot form rails, the region method can process the surface candidates. Selection uses pixel geometry without checking filenames, camera metadata or stored control points.

### Loops and occlusions

Brightness and colour separate neutral bright faces from the cool matte. Area filtering suppresses unrelated small objects. Morphological cleanup closes narrow seams. The region method retains internal contours and disconnected bands. Skeleton endpoints supply local direction and width for short extensions into shadow, limited by the housing mask and projected coverage. A sweep below the face estimates wall thickness and the contact footprint. A padded periodic contour fit smooths the silhouette and preserves clipped ends.

### Occlusion and depth

A rounded segmentation endpoint near another band can be a shadowed underpass. The second pass traces the visible centerline back from each interior endpoint, skipping the cap. It fits a local quadratic in tangent coordinates, limits curvature and estimates the half-width from interior distances. Short samples use a straight continuation. The two edges are normal offsets of the fitted curve.

A possible continuation must intersect a different local surface projected to include the foreground wall. Material support in the source and housing mask is required along the approach. Background gaps and frame exits should remain open. The renderer clips the lower band against that wall and keeps only the connected approach. It blends signed distances to avoid double edges and shades the contact. The Photoshop layer Overlap Contact is an additional editable Multiply pass. Some near-contact attenuation is also baked into the diffuser.

For three-way junctions the method scores pairs of arms by direction, width consistency and projected orientation. A feathered brightness reduction separates the inferred underpass. These are local visual cues. The algorithm does not recover a hidden 3D path or provide separate physical layers for each loop. Weak contrast, small gaps and ambiguous crossings can produce merges or incorrect depth order. A disconnected accessory can be excluded.

### Open rail geometry

The processor reads page one using tifffile, normalizes unsigned RGB samples in float32 and reads the embedded ICC profile. Untagged data is treated as sRGB for the Python preview. Pillow LittleCMS converts the housing to sRGB after quantization. The original file goes directly to Photoshop. Use a single upright, flattened RGB photograph with a valid profile.

OpenCV thresholds red brightness and the blue minus red difference in camera file values. The cool backdrop and neutral rail separate better in this combination than in luminance alone. A lower rear threshold accommodates the dim end. Closing, largest-component selection and filling remove seam interruptions. The foreground uses a single crossing assumption to seal an open channel. The two open rails are parameterized by arc length. Linear extensions preserve the tangent at each frame exit. Two Gaussian scales cancel the leading shrinkage term on curves. Fourfold supersampling and a narrow optical transition suppress stair steps. Both rails are aligned to local brightness drops or chroma changes along the contour normals. The same fit extrapolates shallow crossings at either frame edge using the interior trajectory.

A SAM-family model would still need separate labels for the narrow diffuser and the sidewall. No model download was needed. Classical edge-aware matting could refine the outer rail but the pale shadow and housing have overlapping colours. The pilot instead sweeps the measured top through a depth-dependent displacement estimated from wall heights. The union estimates coverage and the difference estimates visible wall. This can miss local deviations. The channel diagnostic is an edge band. The hidden original retains the photographed seam.

## Material and lighting

The wall retains photographed shading under a warm correction. A morphological close suppresses thin dark fibres inside the wall. Normalized convolution samples the wall interior at three scales to extend its tone into corrected boundaries without mixing in backdrop pixels. The correction covers the product underneath the emission layer. Hide the correction to compare the inset original housing. The diffuser uses a relative linear energy field with edge attenuation and approximate gamma encoding. The illuminated face uses geometry alone so manufacturing seams and surface blemishes do not modulate its brightness. Two optical Screen layers spread intensity over short and long distances. These are artistic approximations. Final blending takes place in the document space.

The projected footprint drives separate contact and ambient Multiply layers. A wider field models grazing light with near-contact occlusion. This keeps the surface dark close to the housing even when bloom is bright. The premium surface uses seeded grain to reduce banding.

## Photoshop boundary

Python writes full-canvas sRGB RGBA passes and a local manifest. ExtendScript via Windows COM duplicates the photograph, converts passes into the document profile, groups layers and creates masks and adjustment layers. No linked assets are needed. Native reopening exercises Photoshop's own composite engine. A Python PSD writer would need a separate Photoshop verification step. UXP is a possible future integration for interactive editing. JSX was sufficient for the installed host and avoids plugin deployment.

Product-specific orchestration lives in processors/led_strip. Additional processors can supply their own segmentation, material treatment and pass names. The current JSX proof loop expects the named LED groups and variant layers and would need adaptation for different layouts.
