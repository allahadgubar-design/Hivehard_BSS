"""Reproduce the Prototype 0.1 measured results.

Run from the repository root:

    python scripts/measure_prototype.py

Prints a Markdown table with panic-stop latency, anchor precision/recall,
backpack-fill error and the simulated gather-cycle success rate. All figures
use the deterministic synthetic frame set (no Roblox required).
"""
from __future__ import annotations

import logging
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from hivemind_next.safety.emergency_stop import EmergencyStop  # noqa: E402
from hivemind_next.vision.anchors import detect_anchors, measure_backpack_fill  # noqa: E402
from hivemind_next.vision.calibration import default_profile  # noqa: E402
from hivemind_next.vision.synthetic import frame_from_image, make_frame  # noqa: E402

# EmergencyStop logs CRITICAL on every trigger; silence it for the benchmark.
logging.getLogger("hivemind_next.safety").setLevel(logging.CRITICAL + 1)


def measure_panic(trials: int = 200) -> tuple[float, float, float]:
    lat = []
    for _ in range(trials):
        es = EmergencyStop()
        es.register_release_callback(lambda: None)
        start = time.perf_counter()
        es.trigger("f12")
        lat.append((time.perf_counter() - start) * 1000.0)
    lat.sort()
    return statistics.median(lat), lat[int(0.95 * len(lat)) - 1], lat[-1]


def measure_anchors(frames: int = 200) -> dict[str, tuple[int, int, int]]:
    random.seed(7)
    labels = [
        "backpack_bar", "honey_panel", "hive_marker",
        "field_marker", "warning_banner", "dialog_box",
    ]
    tp = {k: 0 for k in labels}
    fp = {k: 0 for k in labels}
    fn = {k: 0 for k in labels}
    profile = default_profile()
    for _ in range(frames):
        hive = random.random() < 0.5
        field = random.random() < 0.5
        warn = random.random() < 0.3
        dialog = random.random() < 0.3
        img = make_frame(
            backpack_fill=random.random(), honey=random.randint(0, 99999),
            hive=hive, field=field, warning=warn, dialog=dialog,
        )
        got = {d.label: d.confidence for d in detect_anchors(img, profile)}
        for label in labels:
            expected = {
                "hive_marker": hive, "field_marker": field,
                "warning_banner": warn, "dialog_box": dialog,
            }.get(label, True)
            detected = got.get(label, 0.0) > 0.5
            if expected and detected:
                tp[label] += 1
            elif expected and not detected:
                fn[label] += 1
            elif not expected and detected:
                fp[label] += 1
    return {k: (tp[k], fp[k], fn[k]) for k in labels}


def measure_fill_error() -> tuple[float, float]:
    profile = default_profile()
    errs = []
    for i in range(21):
        expected = i / 20.0
        got, _ = measure_backpack_fill(make_frame(backpack_fill=expected), profile)
        errs.append(abs(got - expected))
    return statistics.mean(errs), max(errs)


def measure_cycles(runs: int = 10) -> int:
    from hivemind_next.app.lifecycle import Application
    from hivemind_next.core.config import default_config

    successes = 0
    for run in range(runs):
        cfg = default_config()
        cfg.database.path = f"/tmp/hmn_measure_{run}.db"
        cfg.gather.default_field = "sunflower"
        cfg.vision.ocr_backend = "template"
        app = Application(cfg, backend="headless", record_replay=False)
        frames = []
        frames += [make_frame(backpack_fill=0.05, honey=1200, field=True)] * 3
        frames += [make_frame(backpack_fill=0.40, honey=1800, field=True)] * 3
        frames += [make_frame(backpack_fill=0.98, honey=3400, field=True)] * 3
        frames += [make_frame(backpack_fill=0.98, honey=3400, hive=True)] * 2
        frames += [make_frame(backpack_fill=0.02, honey=3600, hive=True)] * 4
        app.start(mode="observe")
        states = []
        for img in frames:
            app.platform.capture.push_frame(frame_from_image(img))
            states.append(app.engine.step().get("state"))
        app.stop()
        app.close()
        if "CONVERT" in states and "VERIFY" in states:
            successes += 1
    return successes


def main() -> int:
    p50, p95, pmax = measure_panic()
    print("## Panic-stop latency (200 trials)\n")
    print("| p50 | p95 | max | requirement |")
    print("| --- | --- | --- | --- |")
    print(f"| {p50:.3f} ms | {p95:.3f} ms | {pmax:.3f} ms | <= 250 ms |\n")

    print("## Anchor detection (200 randomised synthetic frames)\n")
    print("| Anchor | Precision | Recall |")
    print("| --- | --- | --- |")
    for label, (tp, fp, fn) in measure_anchors().items():
        precision = tp / (tp + fp) if tp + fp else 1.0
        recall = tp / (tp + fn) if tp + fn else 1.0
        print(f"| {label} | {precision:.3f} | {recall:.3f} |")

    mean_err, max_err = measure_fill_error()
    print(f"\nBackpack fill absolute error: mean **{mean_err:.4f}**, max **{max_err:.4f}**.\n")

    cycles = measure_cycles()
    print(f"Simulated gather cycles reaching CONVERT + VERIFY: **{cycles}/10**.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
