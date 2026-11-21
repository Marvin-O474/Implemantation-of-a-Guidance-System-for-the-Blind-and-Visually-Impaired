"""Sanity-check a YOLO dataset before training.

Extracted from the last two cells of notebooks/DCP.ipynb. Reports images
without label files, label files without images, and class IDs outside the
range defined by classes.txt.

    python training/scripts/verify_labels.py --images path/to/images \
        --labels path/to/labels --classes data/classes.txt

Exits with status 1 if any class ID is out of range.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def _preview(title: str, items: list[str], limit: int = 10) -> None:
    if not items:
        return
    print(f"\n{title} ({len(items)}):")
    for item in items[:limit]:
        print(f"  {item}")
    if len(items) > limit:
        print(f"  ...and {len(items) - limit} more")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--images", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--classes", type=Path, default=Path("data/classes.txt"))
    args = parser.parse_args()

    num_classes = sum(1 for line in args.classes.read_text(encoding="utf-8").splitlines() if line.strip())
    images = {p.stem for p in args.images.iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS}
    labels = {p.stem: p for p in args.labels.glob("*.txt")}

    print(f"Images: {len(images)}  Label files: {len(labels)}  Classes: {num_classes}")
    _preview("Images without label files", sorted(images - labels.keys()))
    _preview("Label files without images", sorted(labels.keys() - images))

    invalid: list[str] = []
    for path in labels.values():
        for line in path.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if parts and not 0 <= int(parts[0]) < num_classes:
                invalid.append(f"{path.name}: {line[:60]}")
    _preview(f"Labels with class ID outside 0-{num_classes - 1}", invalid)

    if invalid:
        sys.exit(1)
    print("\nAll class IDs are valid.")


if __name__ == "__main__":
    main()
