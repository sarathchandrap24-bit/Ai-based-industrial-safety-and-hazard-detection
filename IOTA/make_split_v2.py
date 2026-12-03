"""
Build a leak-free dataset (dataset_v2) from the existing train/valid/test folders.

Roboflow exports augmented copies named  <original>.rf.<hash>.jpg
Copies of the same original image end up in different splits, which inflates
validation/test scores. This script groups every file by its original name and
assigns whole groups to a single split.

Original folders are only READ. Output goes to IOTA/dataset_v2.
Usage:
    python make_split_v2.py --dry-run     (print counts only)
    python make_split_v2.py               (copy files)
"""
import argparse
import random
import shutil
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\Users\USER\Documents\IOTA")
SRC_SPLITS = ["train", "valid", "test"]
OUT = ROOT / "dataset_v2"
NAMES = ["helmet", "no-helmet", "vest", "no-vest"]
RARE_CLASS = "3"          # no-vest: keep it spread across splits
RATIOS = {"train": 0.8, "valid": 0.1, "test": 0.1}
SEED = 42


def group_key(stem: str) -> str:
    return stem.split(".rf.")[0]


def collect():
    groups = defaultdict(list)   # key -> list of (image_path, label_path)
    for split in SRC_SPLITS:
        for img in (ROOT / split / "images").iterdir():
            if img.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                continue
            lbl = ROOT / split / "labels" / (img.stem + ".txt")
            groups[group_key(img.stem)].append((img, lbl if lbl.exists() else None))
    return groups


def label_classes(lbl_path):
    if lbl_path is None:
        return set()
    return {line.split()[0] for line in lbl_path.read_text().splitlines() if line.strip()}


def split_groups(groups):
    rng = random.Random(SEED)
    rare, other = [], []
    for key, files in groups.items():
        classes = set()
        for _, lbl in files:
            classes |= label_classes(lbl)
        (rare if RARE_CLASS in classes else other).append(key)

    assignment = {}
    for pool in (rare, other):
        rng.shuffle(pool)
        n = len(pool)
        cut_train = int(n * RATIOS["train"])
        cut_valid = cut_train + int(n * RATIOS["valid"])
        for i, key in enumerate(pool):
            if i < cut_train:
                assignment[key] = "train"
            elif i < cut_valid:
                assignment[key] = "valid"
            else:
                assignment[key] = "test"
    return assignment


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    groups = collect()
    assignment = split_groups(groups)

    # Verify no group crosses splits (by construction, but check the output plan)
    counts = {s: Counter() for s in ["train", "valid", "test"]}
    images = Counter()
    for key, files in groups.items():
        split = assignment[key]
        for img, lbl in files:
            images[split] += 1
            if lbl is not None:
                for line in lbl.read_text().splitlines():
                    if line.strip():
                        counts[split][line.split()[0]] += 1

    print(f"Original groups: {len(groups)}")
    for s in ["train", "valid", "test"]:
        print(f"\n{s}: {images[s]} images")
        for c in ["0", "1", "2", "3"]:
            print(f"  {c} {NAMES[int(c)]:<10} {counts[s][c]} boxes")

    if args.dry_run:
        print("\nDry run: nothing copied.")
        return

    for s in ["train", "valid", "test"]:
        (OUT / s / "images").mkdir(parents=True, exist_ok=True)
        (OUT / s / "labels").mkdir(parents=True, exist_ok=True)

    for key, files in groups.items():
        split = assignment[key]
        for img, lbl in files:
            shutil.copy2(img, OUT / split / "images" / img.name)
            if lbl is not None:
                shutil.copy2(lbl, OUT / split / "labels" / lbl.name)

    yaml_text = (
        f"path: {OUT.as_posix()}\n"
        "train: train/images\n"
        "val: valid/images\n"
        "test: test/images\n"
        f"nc: {len(NAMES)}\n"
        f"names: {NAMES}\n"
    )
    (OUT / "data_v2.yaml").write_text(yaml_text)
    print(f"\nCopied to {OUT}. Config: {OUT / 'data_v2.yaml'}")


if __name__ == "__main__":
    main()
