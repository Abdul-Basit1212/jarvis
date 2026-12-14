"""
Bootstrap script for a fresh Jarvis checkout (NOT a packaging setup.py).

Run it with the project virtualenv interpreter:
    .venv\\Scripts\\python.exe setup.py
"""

import os
import subprocess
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

SCRIPT_DIR = Path(__file__).resolve().parent
REQUIREMENTS = SCRIPT_DIR / "requirements.txt"


def in_virtualenv() -> bool:
    """True if the running interpreter is a venv/virtualenv/conda env."""
    if sys.prefix != getattr(sys, "base_prefix", sys.prefix):
        return True
    if hasattr(sys, "real_prefix"):  # legacy virtualenv
        return True
    return bool(os.environ.get("VIRTUAL_ENV") or os.environ.get("CONDA_PREFIX"))


if not in_virtualenv():
    print("⚠️  WARNING: this interpreter is NOT inside a virtual environment.")
    print(f"   Interpreter: {sys.executable}")
    print("   Installing now would add Jarvis's dependencies to your GLOBAL site-packages.")
    print("   Recommended instead:")
    print("     python -m venv .venv")
    print("     .venv\\Scripts\\python.exe setup.py")
    try:
        answer = input("   Continue anyway and install globally? [y/N]: ").strip().lower()
    except EOFError:
        answer = ""
    if answer not in ("y", "yes"):
        print("Aborted — nothing was installed.")
        sys.exit(1)

if not REQUIREMENTS.exists():
    print(f"❌ requirements.txt not found at {REQUIREMENTS}")
    sys.exit(1)

print("Installing requirements...")
subprocess.run(
    [sys.executable, "-m", "pip", "install", "-r", str(REQUIREMENTS)],
    check=True,
)

print("Installing Playwright browsers...")
subprocess.run([sys.executable, "-m", "playwright", "install"], check=True)

print("\n✅ Setup complete! Run 'python main.py' to start Jarvis.")
