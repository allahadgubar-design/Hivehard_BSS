"""Debug-bundle builder.

Renders the bundle to a temp directory via :func:`collector.render_bundle` (so the
user can preview its contents), then packages it into a zip only after explicit
confirmation. No bundle is written or sent automatically.
"""
from __future__ import annotations

import logging
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Optional

from .collector import BundlePlan, render_bundle

logger = logging.getLogger("hivemind_next.diagnostics")


class DebugBundle:
    def __init__(self, app) -> None:
        self.app = app
        self._tmp: Optional[str] = None
        self.plan: Optional[BundlePlan] = None

    def prepare(self) -> BundlePlan:
        self._tmp = tempfile.mkdtemp(prefix="hmn_debug_")
        self.plan = render_bundle(self.app, self._tmp)
        return self.plan

    def export(self, dest_zip: str) -> str:
        if self._tmp is None or self.plan is None:
            raise RuntimeError("call prepare() before export()")
        dest = Path(dest_zip)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zf:
            for entry in self.plan.entries:
                src = Path(self._tmp) / entry["name"]
                if src.exists():
                    zf.write(src, entry["name"])
        logger.info("debug_bundle_exported", extra={"extra_fields": {"path": str(dest)}})
        return str(dest)

    def cleanup(self) -> None:
        if self._tmp and Path(self._tmp).exists():
            shutil.rmtree(self._tmp, ignore_errors=True)
            self._tmp = None
