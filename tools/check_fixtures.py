"""Checks that the fixtures resolve locally. Does not certify optical transport."""
import base64
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def check_gltf(path):
    data = json.loads(path.read_bytes())
    lengths = []
    for buffer in data["buffers"]:
        uri = buffer["uri"]
        if uri.startswith("data:"):
            raw = base64.b64decode(uri.split(",", 1)[1], validate=True)
        else:
            local = (path.parent / uri).resolve()
            if not local.is_relative_to(path.parent):
                raise ValueError(f"External buffer path: {uri}")
            raw = local.read_bytes()
        if len(raw) != buffer["byteLength"]:
            raise ValueError(f"Invalid buffer length: {path}")
        lengths.append(len(raw))
    for view in data["bufferViews"]:
        start = view.get("byteOffset", 0)
        size = view["byteLength"]
        if not (0 <= start < start + size <= lengths[view["buffer"]]):
            raise ValueError(f"Out-of-bounds buffer view: {path}")

def check_matched_cad(subject):
    folder = ROOT / "fixtures/cad"
    seamless = json.loads((folder / f"{subject}-solid-seamless.gltf").read_text())
    studio = json.loads((folder / f"{subject}-solid-studio.gltf").read_text())
    assert seamless["buffers"] == studio["buffers"], subject
    assert seamless["materials"] == studio["materials"], subject
    assert len(seamless["meshes"]) == 9, subject
    assert len(studio["meshes"]) == 10, subject
    assert seamless["meshes"] == studio["meshes"][:9], subject


def main():
    scenes = sorted((ROOT / "fixtures").rglob("*.gltf"))
    assert scenes
    for scene in scenes:
        check_gltf(scene)
    for subject in ("geneva", "vise"):
        check_matched_cad(subject)
    hashes = json.loads((ROOT / "media/SHA256.json").read_text())
    for name, expected in hashes.items():
        actual = hashlib.sha256((ROOT / "media" / name).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError(f"Invalid media hash: {name}")
    print(f"Verified {len(scenes)} glTF fixtures and {len(hashes)} media files.")

if __name__ == "__main__":
    main()
