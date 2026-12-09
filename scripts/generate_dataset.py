"""Generate the committed synthetic vision dataset + label manifest.

The dataset is intentionally **synthetic**: it proves the detectors and the
metrics pipeline without shipping anyone's game screenshots. Real frames must be
collected and labelled separately (see docs/developer-guide.md).

Run from the repository root:

    python scripts/generate_dataset.py
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import cv2  # noqa: E402

from hivemind_next.vision.synthetic import make_frame  # noqa: E402

OUT = ROOT / "assets" / "dataset"
WIDTH, HEIGHT = 960, 540
FRAMES = 24
ANCHORS = (
    "backpack_bar", "honey_panel", "hive_marker",
    "field_marker", "warning_banner", "dialog_box",
)


def main() -> int:
    random.seed(20261209)
    frames_dir = OUT / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old in frames_dir.glob("*.png"):
        old.unlink()

    manifest = {
        "dataset": "hivemind-next-synthetic-v1",
        "synthetic": True,
        "resolution": [WIDTH, HEIGHT],
        "generated_by": "scripts/generate_dataset.py",
        "anchors": list(ANCHORS),
        "frames": [],
    }

    for index in range(FRAMES):
        hive = random.random() < 0.5
        field = random.random() < 0.5
        warning = random.random() < 0.25
        dialog = random.random() < 0.25
        backpack_fill = round(random.random(), 3)
        honey = random.randint(0, 99999)
        tokens = []
        if random.random() < 0.4:
            classes = ["pollen_token", "boost_token", "star_token", "potion_token"]
            for _ in range(random.randint(1, 3)):
                tokens.append(
                    (round(random.uniform(0.25, 0.75), 3),
                     round(random.uniform(0.25, 0.65), 3),
                     random.choice(classes))
                )

        img = make_frame(
            WIDTH, HEIGHT,
            backpack_fill=backpack_fill, honey=honey,
            hive=hive, field=field, warning=warning, dialog=dialog,
            tokens=tokens,
        )
        name = f"frame_{index:03d}.png"
        cv2.imwrite(str(frames_dir / name), img)

        expected = {
            "backpack_bar": True,
            "honey_panel": True,
            "hive_marker": hive,
            "field_marker": field,
            "warning_banner": warning,
            "dialog_box": dialog,
        }
        manifest["frames"].append(
            {
                "file": f"frames/{name}",
                "backpack_fill": backpack_fill,
                "honey": honey,
                "tokens": [{"class_name": c, "x": x, "y": y} for (x, y, c) in tokens],
                "expected": expected,
            }
        )

    (OUT / "labels.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"wrote {FRAMES} frames + labels.json to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
