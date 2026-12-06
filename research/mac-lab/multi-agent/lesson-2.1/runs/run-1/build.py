"""Heavy build/check for the project (the heaviness is SIMULATED).

A pure-Python project has no real build step, so this file plays the role of a "heavy build":
  1. run every test in tests/;
  2. a slow check: wait BUILD_SECONDS seconds (default 30, SIMULATED with time.sleep), then check that
     every module in lib/ has a module docstring.
Exit 0 = green, non-zero = red.
"""
import importlib
import os
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILD_SECONDS = int(os.environ.get("BUILD_SECONDS", "30"))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # safe printing of non-ASCII text on a Windows console
    sys.path.insert(0, str(ROOT))
    started = time.time()
    print("[1/2] running all tests", flush=True)
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.wasSuccessful():
        print("BUILD RED: tests failed")
        return 1

    print(f"[2/2] slow check (simulated {BUILD_SECONDS}s)", flush=True)
    time.sleep(BUILD_SECONDS)  # SIMULATED heaviness: a real build (compile, lint, package) would burn CPU here
    missing = []
    for f in sorted((ROOT / "lib").glob("*.py")):
        if f.stem == "__init__":
            continue
        mod = importlib.import_module(f"lib.{f.stem}")
        if not (mod.__doc__ or "").strip():
            missing.append(f.name)
    if missing:
        print("BUILD RED: modules without a module docstring: " + ", ".join(missing))
        return 2
    print(f"BUILD OK after {time.time() - started:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
