"""Shared pytest configuration.

The processing worker and the API are separate deployables with their own
sys.path roots inside their containers. Tests put both on the path so the pure
logic modules can be exercised without Docker or a database.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

for relative in ("apps/api", "workers/processing", "workers/collectors"):
    path = str(REPO_ROOT / relative)
    if path not in sys.path:
        sys.path.insert(0, path)

# Rule files and gazetteer live in the repo's data directory during tests.
os.environ.setdefault("DATA_DIR", str(REPO_ROOT / "data"))
