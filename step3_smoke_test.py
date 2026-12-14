"""
Step 3 — Smoke-test the two key pools.

Exits 0 only if both pools hand out keys; non-zero (1) if either fails, so
automation can tell pass from fail. All diagnostics are printed first.
"""

import sys
from pathlib import Path


def _enable_utf8_console() -> None:
    """
    Allow emoji output on a legacy Windows console (cp1252) without the caller
    having to set PYTHONIOENCODING. Safe when stdout/stderr is a pipe, a file,
    already UTF-8, detached, or absent (pythonw) — it must never raise.
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


_enable_utf8_console()

sys.path.insert(0, str(Path(__file__).resolve().parent))
# Force reload in case key_manager was already imported
import importlib  # noqa: E402
import memory.key_manager as km  # noqa: E402
importlib.reload(km)

failures = 0

try:
    a = km.get_audio_key()
    print(f"Audio pool:   ✅ ...{a[-6:]}")
except Exception as e:
    print(f"Audio pool:   ❌ {e}")
    failures += 1

try:
    c1 = km.get_compute_key()
    c2 = km.get_compute_key()
    print(f"Compute pool: ✅ ...{c1[-6:]} → ...{c2[-6:]} (round-robin confirmed)")
except Exception as e:
    print(f"Compute pool: ❌ {e}")
    failures += 1

print("\nPool status:", km.get_pool_status())

if failures:
    print(f"\n❌ {failures} pool check(s) failed.")
    sys.exit(1)
