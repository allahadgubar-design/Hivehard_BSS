"""Bootstrap / entry point.

Launches the desktop GUI when PySide6 is available; otherwise runs a headless
demo so the automation stack is verifiable on any machine (CI, Linux, etc.).

Run with::

    python -m hivemind_next.app.bootstrap
"""
from __future__ import annotations

import logging
import os
import sys

from ..core.config import load_config
from ..diagnostics.logger import setup_logging
from .lifecycle import Application

logger = logging.getLogger("hivemind_next.bootstrap")


def _headless_demo() -> int:
    import time

    from ..vision.synthetic import frame_from_image, make_frame

    cfg = load_config()
    cfg.automation.mode = "observe"  # never drive input in the demo
    cfg.gather.default_field = "sunflower"
    app = Application(cfg, backend="headless", record_replay=True)

    # Push a short, scripted session: warm-up -> gather -> fill -> return -> convert.
    capture = app.platform.capture
    frames = []
    for _ in range(3):
        frames.append(make_frame(backpack_fill=0.05, honey=1200, field=True))
    for _ in range(3):
        frames.append(make_frame(backpack_fill=0.40, honey=1800, field=True))
    for _ in range(3):
        frames.append(make_frame(backpack_fill=0.98, honey=3400, field=True))
    for _ in range(2):
        frames.append(make_frame(backpack_fill=0.98, honey=3400, hive=True))
    for _ in range(4):
        frames.append(make_frame(backpack_fill=0.02, honey=3600, hive=True))

    app.start(mode="observe")
    for img in frames:
        capture.push_frame(frame_from_image(img))
        app.engine.step()
        time.sleep(0.01)
    app.stop()

    run_dir = app.recorder.save("replays")
    logger.info("headless_demo_complete", extra={"extra_fields": {"replay": str(run_dir)}})
    print(f"[Hivemind Next] headless demo complete. Replay saved to: {run_dir}")
    app.close()
    return 0


def main() -> int:
    setup_logging(level="INFO", redact=True)
    if os.environ.get("HMN_HEADLESS") == "1":
        return _headless_demo()
    try:
        from ..gui.app import run_gui  # type: ignore
    except Exception as exc:  # PySide6 unavailable (CI / headless)
        logger.warning("gui_unavailable", extra={"extra_fields": {"reason": str(exc)}})
        print("[Hivemind Next] GUI unavailable in this environment; running headless demo.")
        return _headless_demo()

    cfg = load_config()
    return run_gui(cfg)


if __name__ == "__main__":
    sys.exit(main())
