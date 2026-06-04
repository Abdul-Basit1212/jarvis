"""
Step 1 — Validate your Gemini API keys.

Before running this script:
  1. Copy keys_to_validate.txt.example → keys_to_validate.txt
  2. Replace the placeholder lines with your real Gemini API keys (one per line).
  3. Run:  python step1_validate_keys.py

keys_to_validate.txt is gitignored — your keys will never be committed.
"""

import concurrent.futures
import sys
from pathlib import Path
import google.generativeai as genai

KEYS_FILE = Path(__file__).parent / "keys_to_validate.txt"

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
        genai.configure(api_key=key)
        m = genai.GenerativeModel("gemini-3.1-flash-lite")
        r = m.generate_content("Reply with OK only.")
        text = r.text.strip()[:20]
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
import json
with open("validation_results.json", "w") as f:
    json.dump({"passing": passing, "failing": failing}, f)
