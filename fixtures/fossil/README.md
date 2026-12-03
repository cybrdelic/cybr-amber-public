# CYBR GEO / Amber inclusion revision
The source glTF was authored with flat 2-triangle wings. This build replaces them with finite-thickness polynomial membranes, each with 11 individually swept surface-following veins, and constructs a segmented abdomen, thorax, head, compound-eye volumes, six curled articulated legs and antennae. The original node IDs and transforms are unchanged; the same primitive material IDs are retained, and new geometric details use existing body material index 2. The original optical materials are neither recolored nor retuned. The shell remains one closed piece, with asymmetrically warped flowing crown/shoulder/skirt; the 80 cavity boundaries are closed air interfaces with less uniform shapes and original winding.

- Main geometry: CYBR GEO Python Graph + BezierPatch + sweep + loft + sculpt; not manually exported Blender geometry. Fine annular antennal sockets use compiled OpenCascade operations dispatched through CYBR GEO Solid.
- Bubble clearance is checked using conservative bounding spheres against an inscribed bound and fully triangulated fly nearest surfaces; min fly distance is capped at 0.09. Radial face orientation and manifold validity were checked separately. This does not prove no overlap among anatomically jointed fly components; attachment overlap is intended. This is an artistic fossil reconstruction, not species-specific morphology or a scan.
- Rebuild with Python, NumPy, SciPy, CYBR GEO core from the user repository snapshot, CadQuery/OCP for optional compiled shape generation, and the original fixture:
```
CYBR_MESH_ONLY=1 python amber-geo-build.py original.gltf fly.gltf
python amber-geo-sculpt.py fly.gltf amber-full-geo.gltf
python amber-geo-compiled.py > amber-geo-compiled.json
python amber-geo-finish.py amber-full-geo.gltf amber-geo-compiled.json amber-cybr-geo.gltf
```
