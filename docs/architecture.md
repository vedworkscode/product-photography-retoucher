# Architecture and design choices

## Source and geometry

The processor reads page one using tifffile, normalizes unsigned RGB samples in float32 and reads the embedded ICC profile. Untagged data is treated as sRGB for the Python preview. Pillow LittleCMS converts the housing to sRGB after quantization. The original file goes directly to Photoshop. Use a single upright, flattened RGB photograph with a valid profile.

OpenCV thresholds red brightness and the blue minus red difference in camera file values. The cool backdrop and neutral rail separate better in this combination than in luminance alone. A lower rear threshold accommodates the dim end. Closing, largest-component selection and filling remove seam interruptions. The foreground uses a single crossing assumption to seal an open channel. The two open rails are parameterized by arc length. Linear extensions preserve the tangent at each frame exit. Two Gaussian scales cancel the leading shrinkage term on curves. Fourfold supersampling and a narrow optical transition suppress stair steps. Both rails are aligned to local brightness drops or chroma changes along the contour normals. The same fit extrapolates shallow crossings at either frame edge using the interior trajectory.

A SAM-family model would still need separate labels for the narrow diffuser and the sidewall. No model download was needed. Classical edge-aware matting could refine the outer rail but the pale shadow and housing have overlapping colours. The pilot instead sweeps the measured top through a depth-dependent displacement estimated from wall heights. The union estimates coverage and the difference estimates visible wall. This can miss local deviations. The channel diagnostic is an edge band. The hidden original retains the photographed seam.

## Material and lighting

The wall retains photographed shading under a warm correction. A morphological close suppresses thin dark fibres inside the wall. Normalized convolution samples the wall interior at three scales to extend its tone into corrected boundaries without mixing in backdrop pixels. The correction covers the product underneath the emission layer. Hide the correction to compare the inset original housing. The diffuser uses a relative linear energy field with edge attenuation and approximate gamma encoding. The illuminated face uses geometry alone so manufacturing seams and surface blemishes do not modulate its brightness. Two optical Screen layers spread intensity over short and long distances. These are artistic approximations. Final blending takes place in the document space.

The projected footprint drives separate contact and ambient Multiply layers. A wider field models grazing light with near-contact occlusion. This keeps the surface dark close to the housing even when bloom is bright. The premium surface uses seeded grain to reduce banding.

## Photoshop boundary

Python writes full-canvas sRGB RGBA passes and a local manifest. ExtendScript via Windows COM duplicates the photograph, converts passes into the document profile, groups layers and creates masks and adjustment layers. No linked assets are needed. Native reopening exercises Photoshop's own composite engine. A Python PSD writer would need a separate Photoshop verification step. UXP is a possible future integration for interactive editing. JSX was sufficient for the installed host and avoids plugin deployment.

Product-specific orchestration lives in processors/led_strip. Additional processors can supply their own segmentation, material treatment and pass names. The current JSX proof loop expects the named LED groups and variant layers and would need adaptation for different layouts.
