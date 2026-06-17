# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Shared repository and build-path helpers for Python front-ends."""

from __future__ import annotations

import os
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
BUILD_DIR = Path(os.environ.get("TESTBENCH_BUILD_DIR", str(ROOT_DIR / "build")))
