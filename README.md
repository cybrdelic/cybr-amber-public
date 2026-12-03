# CYBR AMBER
Optics and geometry studies for amber. The repo contains scene inputs, analysis, and recorded Aether evidence; it is not a new renderer or a fork of Aether.

## Solid amber mechanisms
![Solid amber Geneva cut from actual CAD, lit with the eclipse setup](media/CYBR-GEO-Amber-Geneva-Eclipse-Aether.jpg)

- [Geneva: cool edge](media/CYBR-GEO-Amber-Geneva-Cool-Edge-Aether.jpg) · [Vise: cool edge](media/CYBR-GEO-Amber-Vise-Cool-Edge-Aether.jpg) · [Vise: eclipse](media/CYBR-GEO-Amber-Vise-Eclipse-Aether.jpg)
- Nine original CAD parts per scene are amber solids. There is no enclosing amber shell or replacement geometry. The grounded and floorless seamless scenes share the same original solid buffers. Clearance and contact needed for physical operation are outside the render checks.
- [Scene inputs and reproduction notes](fixtures/cad/README.txt) · [Exact lighting, camera and exposure manifest](fixtures/cad/relight-manifest.json)

## Fossil and sigil
- [Fossil wing comparison, opaque cards vs. thin sheets vs. closed veined geometry](media/Fossil-Wings-Native-Three-Way.jpg). The latest tested closed-wing candidate restored part of the left wing's contrast but not the right wing. The images in the board are rendered evidence, not a conformity claim.
- [Earlier editable fossil geometry and recipe](fixtures/fossil/README.md). This archived geometry is not the latest closed-wing input; the latter's sources and stage are retained in the separate local overnight checkpoint. The fossil is inferred, not a scan or species identification.
- [Amber sigil hero render](media/CYBR-ELEMENTS-Sigil-02-Amber-Hero.png). The supplied still is a visual reference, not proof of the later relief experiment or its optics.

## Video
[Watch the comparison reel](media/amber-render-comparison.mp4). This is a montage of real render evidence, not a simulation or a recorded moving camera.

The four CAD scene files and all referenced buffers are included. To regenerate the HDR recipe rather than use the included verified HDRs, the archived `build_relight.py` also needs the original `CYBR-GEO-Solid-Amber-Aether-Scene-Kit.zip` and `Amber-Cinematic-Inputs.zip`; neither duplicate input archive is bundled.

## Verification
`python3 tools/check_fixtures.py` checks local glTF buffers and buffer views against their declared bounds and verifies linked media hashes. This requires no external assets or GPU. Re-rendering is separate: use an Aether build supporting authored HDR and adjacent dielectric media. Generic viewers may ignore the CYBR interface metadata. No calibration of a manufactured material is claimed.
