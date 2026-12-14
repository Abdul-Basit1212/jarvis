"""
Step 2 — Write the validated keys from Step 1 into config/api_keys.json.

Run after step1_validate_keys.py:  python step2_write_config.py
"""

import json
import sys
from pathlib import Path
from typing import NoReturn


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
RESULTS_FILE = SCRIPT_DIR / "validation_results.json"
CONFIG_PATH = SCRIPT_DIR / "config" / "api_keys.json"


def fail(*lines: str) -> NoReturn:
    """Print an actionable error and exit non-zero (no raw traceback)."""
    for line in lines:
        print(line)
    sys.exit(1)


# ── Load passing keys from Step 1 ─────────────────────────────────────────────
if not RESULTS_FILE.exists():
    fail(
        f"❌ {RESULTS_FILE.name} not found (expected at {RESULTS_FILE}).",
        "   Run:  python step1_validate_keys.py",
    )

try:
    # utf-8-sig tolerates a BOM (Notepad / PowerShell redirects add one).
    raw_results = RESULTS_FILE.read_text(encoding="utf-8-sig").strip()
except OSError as e:
    fail(f"❌ Could not read {RESULTS_FILE}: {e}")

if not raw_results:
    fail(
        f"❌ {RESULTS_FILE.name} is empty.",
        "   Re-run:  python step1_validate_keys.py",
    )

try:
    data = json.loads(raw_results)
except json.JSONDecodeError as e:
    fail(
        f"❌ {RESULTS_FILE.name} is not valid JSON ({e}).",
        "   Delete it and re-run:  python step1_validate_keys.py",
    )

if not isinstance(data, dict) or not isinstance(data.get("passing"), list):
    fail(
        f"❌ {RESULTS_FILE.name} is missing a 'passing' list.",
        "   Re-run:  python step1_validate_keys.py",
    )

passing = [k for k in data["passing"] if isinstance(k, str) and k.strip()]

if not passing:
    fail(
        "❌ No passing keys in validation_results.json — nothing to write.",
        "   Check your keys in keys_to_validate.txt and re-run Step 1.",
    )

# ── Load the existing config ──────────────────────────────────────────────────
if not CONFIG_PATH.exists():
    fail(
        f"❌ config/api_keys.json not found (expected at {CONFIG_PATH}).",
        "   Restore it from config/api_keys.json.bak or start Jarvis once to create it.",
    )

try:
    raw_config = CONFIG_PATH.read_text(encoding="utf-8-sig").strip()
except OSError as e:
    fail(f"❌ Could not read {CONFIG_PATH}: {e}")

if not raw_config:
    fail(
        "❌ config/api_keys.json is empty.",
        "   Restore it from config/api_keys.json.bak and re-run.",
    )

try:
    existing = json.loads(raw_config)
except json.JSONDecodeError as e:
    fail(
        f"❌ config/api_keys.json is corrupt — not valid JSON ({e}).",
        "   Restore it from config/api_keys.json.bak and re-run.",
    )

if not isinstance(existing, dict):
    fail(
        "❌ config/api_keys.json must contain a JSON object.",
        "   Restore it from config/api_keys.json.bak and re-run.",
    )

# ── Clear old single key, populate pools ──────────────────────────────────────
#
# Allocation (6 keys): audio gets TWO active keys because two independent Live
# sessions draw from that pool concurrently — main.py's voice session and
# actions/screen_processor.py's vision session. One active audio key put both on
# the same key at once. Compute keeps two active (unchanged); the only cost is
# one fewer compute reserve.
#
#   audio   active [0,1]   reserve [2]
#   compute active [3,4]   reserve [5]
existing["gemini_api_key"] = ""  # cleared — pools are now primary
existing["audio_keys"] = [k for k in passing[0:2] if k]
existing["audio_keys_reserve"] = [k for k in passing[2:3] if k]
existing["compute_keys"] = [k for k in passing[3:5] if k]
existing["compute_keys_reserve"] = [k for k in passing[5:6] if k]

try:
    CONFIG_PATH.write_text(json.dumps(existing, indent=2), encoding="utf-8")
except OSError as e:
    fail(f"❌ Could not write {CONFIG_PATH}: {e}")

print("Config written.")
print(f"  audio_keys:           {len(existing['audio_keys'])} key(s)")
print(f"  audio_keys_reserve:   {len(existing['audio_keys_reserve'])} key(s)")
print(f"  compute_keys:         {len(existing['compute_keys'])} key(s)")
print(f"  compute_keys_reserve: {len(existing['compute_keys_reserve'])} key(s)")
