"""
Step 1 — Validate your Gemini API keys.

Before running this script:
  1. Copy keys_to_validate.txt.example → keys_to_validate.txt
  2. Replace the placeholder lines with your real Gemini API keys (one per line).
  3. Run:  python step1_validate_keys.py

keys_to_validate.txt is gitignored — your keys will never be committed.
"""

import concurrent.futures
import json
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

from google import genai  # noqa: E402  (imported after console setup on purpose)

SCRIPT_DIR = Path(__file__).resolve().parent
KEYS_FILE = SCRIPT_DIR / "keys_to_validate.txt"
RESULTS_FILE = SCRIPT_DIR / "validation_results.json"
MODEL = "gemini-3.1-flash-lite"

if not KEYS_FILE.exists():
    print("❌ keys_to_validate.txt not found.")
    print("   Copy keys_to_validate.txt.example → keys_to_validate.txt,")
    print("   then paste your Gemini API keys (one per line) and re-run.")
    sys.exit(1)

keys = [
    line.strip()
    for line in KEYS_FILE.read_text(encoding="utf-8").splitlines()
    if line.strip() and not line.strip().startswith("#")
]

if not keys:
    print("❌ No keys found in keys_to_validate.txt. Add one key per line.")
    sys.exit(1)

print(f"🔑 Found {len(keys)} key(s) to validate.\n")

def test_key(idx_key):
    idx, key = idx_key
    try:
        # One client per key: google-genai is per-client, so parallel threads
        # never clobber each other's credentials.
        client = genai.Client(api_key=key)
        r = client.models.generate_content(
            model=MODEL,
            contents="Reply with OK only.",
        )
        text = (r.text or "").strip()[:20]
        return idx, key, "PASS", text
    except Exception as e:
        return idx, key, "FAIL", str(e)[:80]

results = {}
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
    for idx, key, status, detail in ex.map(test_key, enumerate(keys)):
        results[idx] = (key, status, detail)
        icon = "✅" if status == "PASS" else "❌"
        print(f"  Key {idx+1} [...{key[-6:]}]: {icon} {status} — {detail}")

passing = [results[i][0] for i in sorted(results) if results[i][1] == "PASS"]
failing = [results[i][0] for i in sorted(results) if results[i][1] == "FAIL"]
total = len(keys)
print(f"\nPassing: {len(passing)}/{total}")
print(f"Failing: {len(failing)}/{total}")

# Store results for Step 2
with open(RESULTS_FILE, "w", encoding="utf-8") as f:
    json.dump({"passing": passing, "failing": failing}, f)
