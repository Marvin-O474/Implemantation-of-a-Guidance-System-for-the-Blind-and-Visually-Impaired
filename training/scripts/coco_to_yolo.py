"""Convert a COCO segmentation export (labels.json) into YOLO segmentation labels.

Extracted from the "convert to YOLO format" cell of notebooks/DCP.ipynb.

    python training/scripts/coco_to_yolo.py --coco path/to/labels.json \
        --classes data/classes.txt --out path/to/labels_dir

Annotations whose category is not in classes.txt are skipped with a warning.
One .txt file is written per image that has at least one kept annotation.
Requires: pycocotools, opencv-python, tqdm.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import cv2
from pycocotools import mask as mask_utils
from tqdm import tqdm


def load_classes(path: Path) -> list[str]:
    with open(path, encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def rle_to_polygons(rle: dict) -> list[list[float]]:
    if isinstance(rle["counts"], list):  # uncompressed RLE
        rle = mask_utils.frPyObjects(rle, rle["size"][0], rle["size"][1])
    binary_mask = mask_utils.decode(rle)
    contours, _ = cv2.findContours(binary_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return [c.flatten().tolist() for c in contours if c.size >= 6]


def convert(coco_json: Path, classes_txt: Path, out_dir: Path) -> None:
    with open(coco_json, encoding="utf-8") as f:
        coco = json.load(f)

    class_names = load_classes(classes_txt)
    class_index = {name: i for i, name in enumerate(class_names)}
    category_names = {c["id"]: c["name"] for c in coco["categories"]}
    images = {img["id"]: img for img in coco["images"]}

    by_image: dict[int, list[dict]] = defaultdict(list)
    for ann in coco["annotations"]:
        by_image[ann["image_id"]].append(ann)

    out_dir.mkdir(parents=True, exist_ok=True)
    missing_classes: set[str] = set()

    for image_id, info in tqdm(images.items(), desc="Converting"):
        width, height = info["width"], info["height"]
        lines: list[str] = []
        for ann in by_image.get(image_id, []):
            name = category_names.get(ann["category_id"])
            if name not in class_index:
                missing_classes.add(str(name))
                continue
            seg = ann["segmentation"]
            polygons = seg if isinstance(seg, list) else rle_to_polygons(seg) if isinstance(seg, dict) else []
            for poly in polygons:
                coords = " ".join(f"{x / width:.5f} {y / height:.5f}"
                                  for x, y in zip(poly[::2], poly[1::2]))
                lines.append(f"{class_index[name]} {coords}")

        if lines:
            stem = Path(info["file_name"]).stem
            (out_dir / f"{stem}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    for name in sorted(missing_classes):
        print(f"Warning: class '{name}' not in {classes_txt}; its annotations were skipped")
    print(f"Done. YOLO labels written to {out_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--coco", type=Path, required=True, help="COCO labels.json")
    parser.add_argument("--classes", type=Path, default=Path("data/classes.txt"))
    parser.add_argument("--out", type=Path, required=True, help="Output folder for .txt labels")
    args = parser.parse_args()
    convert(args.coco, args.classes, args.out)


if __name__ == "__main__":
    main()
