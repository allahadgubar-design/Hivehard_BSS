"""PyInstaller entry point for the frozen Windows build.

Running ``hivemind_next.app.bootstrap`` as a script would break relative imports;
this launcher imports the package properly.
"""
from __future__ import annotations

import sys

from hivemind_next.app.bootstrap import main

if __name__ == "__main__":
    sys.exit(main())
