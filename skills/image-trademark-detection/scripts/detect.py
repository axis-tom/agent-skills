#!/usr/bin/env python
"""Skill-local wrapper for the image trademark / copyright detector."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get("NOVACOMPLY_ROOT", Path(__file__).resolve().parents[3]))
if (ROOT / "src").is_dir():
    sys.path.insert(0, str(ROOT / "src"))

from novacomply.imagecheck.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
