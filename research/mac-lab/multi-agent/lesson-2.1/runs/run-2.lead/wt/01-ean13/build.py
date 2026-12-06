"""Run the full test suite and check module docstrings."""

import importlib
import os
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILD_SECONDS = int(os.environ.get("BUILD_SECONDS", "30"))


def main() -> int:
    sys.path.insert(0, str(ROOT))
    started = time.monotonic()

    print("[1/2] running all tests", flush=True)
    suite = unittest.defaultTestLoader.discover(
        str(ROOT / "tests"), top_level_dir=str(ROOT)
    )
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.wasSuccessful():
        print("BUILD RED: tests failed")
        return 1

    print(f"[2/2] slow check (simulated {BUILD_SECONDS}s)", flush=True)
    time.sleep(BUILD_SECONDS)

    missing = []
    for path in sorted((ROOT / "lib").glob("*.py")):
        if path.stem == "__init__":
            continue
        module = importlib.import_module(f"lib.{path.stem}")
        if not (module.__doc__ or "").strip():
            missing.append(path.name)

    if missing:
        print("BUILD RED: modules without a module docstring: " + ", ".join(missing))
        return 2

    print(f"BUILD OK after {time.monotonic() - started:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())