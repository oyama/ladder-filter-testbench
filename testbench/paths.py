# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
"""Shared repository and build-path helpers for Python front-ends."""

from __future__ import annotations

import os
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
# A relative TESTBENCH_BUILD_DIR is anchored at the repository root (where the
# backends run), so every process agrees on one build directory, and with it on
# one set of result, key and lock paths, whatever its working directory.
BUILD_DIR = Path(os.path.abspath(ROOT_DIR / os.environ.get("TESTBENCH_BUILD_DIR", "build")))
