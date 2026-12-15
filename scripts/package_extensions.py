"""Package HACS integration zip (revera.zip) and Revera companion extension zips into dist/."""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
EXT_DIR = ROOT / "revera_extensions"
COMP_DIR = ROOT / "custom_components" / "revera"


def build_packages(out_dir: Path = DIST) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    artifacts: list[Path] = []

    # 1. HACS integration zip (revera.zip)
    integ_zip = out_dir / "revera.zip"
    with zipfile.ZipFile(integ_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(COMP_DIR.rglob("*")):
            if file_path.is_file() and "__pycache__" not in file_path.parts:
                zf.write(file_path, arcname=file_path.relative_to(COMP_DIR).as_posix())
    artifacts.append(integ_zip)

    # 2. Companion Revera extension zips
    index_data = json.loads((EXT_DIR / "index.json").read_text(encoding="utf-8"))
    for folder in sorted(EXT_DIR.iterdir()):
        if not folder.is_dir() or not (folder / "manifest.json").is_file():
            continue
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        ext_id = str(manifest["id"])
        zip_path = out_dir / f"{ext_id}.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for item in sorted(folder.rglob("*")):
                if item.is_file():
                    zf.write(item, arcname=item.relative_to(folder).as_posix())
        sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()
        for entry in index_data.get("extensions") or []:
            if entry.get("id") == ext_id:
                entry["sha256"] = sha
        artifacts.append(zip_path)

    out_index = out_dir / "index.json"
    out_index.write_text(json.dumps(index_data, indent=2) + "\n", encoding="utf-8")
    artifacts.append(out_index)
    return artifacts


if __name__ == "__main__":
    built = build_packages()
    for p in built:
        print(f"Built {p.name}")
