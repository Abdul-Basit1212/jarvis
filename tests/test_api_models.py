"""
Jarvis — Gemini Model Stress-Test Suite
========================================
Tests every Gemini model used in the project for:
  - Basic response correctness
  - JSON output (planner-style)
  - Rapid sequential throughput
  - Long-input handling
  - Edge-case / malformed prompts
  - google.genai SDK (new SDK used by main.py)
  - Model availability via google.genai list

Run with:
    .venv\\Scripts\\python.exe tests/test_api_models.py
"""

import json
import sys
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

# ---------------------------------------------------------------------------
# Paths & config
# ---------------------------------------------------------------------------
BASE_DIR        = Path(__file__).resolve().parent.parent
API_CONFIG_PATH = BASE_DIR / "config" / "api_keys.json"

def _load_api_key() -> str:
    with open(API_CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)["gemini_api_key"]

API_KEY = _load_api_key()

# ---------------------------------------------------------------------------
# Result tracking
# ---------------------------------------------------------------------------
RESULTS: list[dict] = []

SLOW_MS = 5_000   # flag any call taking longer than this

def _record(test_name: str, passed: bool, latency_ms: float, note: str = "") -> None:
    status = "PASS" if passed else "FAIL"
    flag   = " ⚠️  SLOW" if latency_ms > SLOW_MS else ""
    print(f"  [{status}] {test_name:<55} {latency_ms:>7.0f} ms{flag}")
    if note:
        print(f"         └─ {note}")
    RESULTS.append({
        "test":       test_name,
        "passed":     passed,
        "latency_ms": latency_ms,
        "note":       note,
    })

def _section(title: str) -> None:
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}")

# ---------------------------------------------------------------------------
# Helper: timed call wrapper
# ---------------------------------------------------------------------------
def _timed_call(fn, *args, **kwargs):
    """Returns (result, elapsed_ms). Propagates exceptions."""
    t0 = time.perf_counter()
    result = fn(*args, **kwargs)
    return result, (time.perf_counter() - t0) * 1_000

# ===========================================================================
# TEST 1 — Basic response tests  (google.generativeai)
# ===========================================================================
def test_basic_responses() -> None:
    _section("TEST 1 — Basic Response Tests  (google.generativeai)")

    import google.generativeai as genai
    genai.configure(api_key=API_KEY)

    models = [
        "gemini-2.5-flash-lite",
        "gemini-2.5-flash",
        "gemini-2.0-flash",
    ]

    for model_name in models:
        test_label = f"Basic response — {model_name}"
        try:
            model = genai.GenerativeModel(model_name=model_name)

            def _call():
                return model.generate_content("Reply with exactly: JARVIS_OK")

            response, ms = _timed_call(_call)
            raw = response.text.strip()

            # Accept "JARVIS_OK" anywhere in a short response (some models add punctuation)
            passed = "JARVIS_OK" in raw and len(raw) < 50
            note = f'Got: "{raw[:80]}"' if not passed else f'Got: "{raw}"'
            _record(test_label, passed, ms, note)

        except Exception as exc:
            _record(test_label, False, 0, f"Exception: {exc}")

# ===========================================================================
# TEST 2 — JSON output test  (planner-style, gemini-2.5-flash-lite)
# ===========================================================================
def test_json_output() -> None:
    _section("TEST 2 — JSON Output Test  (planner-style, gemini-2.5-flash-lite)")

    import google.generativeai as genai
    genai.configure(api_key=API_KEY)

    PLANNER_SYSTEM = (
        "You are a planning module. "
        "When given a goal, return ONLY valid JSON with a 'steps' array. "
        "No markdown, no explanation, no code blocks."
    )

    model = genai.GenerativeModel(
        model_name="gemini-2.5-flash-lite",
        system_instruction=PLANNER_SYSTEM,
    )

    prompt = (
        'Goal: "Search for the weather in London and save the result to a file."\n\n'
        "Return JSON like: "
        '{"goal": "...", "steps": [{"step": 1, "tool": "...", "description": "...", '
        '"parameters": {}, "critical": true}]}'
    )

    test_label = "JSON plan output — gemini-2.5-flash-lite"
    try:
        import re

        def _call():
            return model.generate_content(prompt)

        response, ms = _timed_call(_call)
        text = response.text.strip()

        # Strip possible markdown fences
        text = re.sub(r"```(?:json)?", "", text).strip().rstrip("`").strip()

        plan   = json.loads(text)
        passed = "steps" in plan and isinstance(plan["steps"], list) and len(plan["steps"]) > 0
        note   = (
            f"{len(plan['steps'])} steps, tools: "
            + ", ".join(s.get("tool", "?") for s in plan["steps"])
        ) if passed else f"Bad structure: {text[:120]}"
        _record(test_label, passed, ms, note)

    except json.JSONDecodeError as exc:
        _record(test_label, False, 0, f"JSON parse failed: {exc} | raw: {text[:120]!r}")
    except Exception as exc:
        _record(test_label, False, 0, f"Exception: {exc}")

# ===========================================================================
# TEST 3 — Stress test — 5 rapid sequential calls  (gemini-2.5-flash-lite)
# ===========================================================================
def test_rapid_sequential() -> None:
    _section("TEST 3 — Rapid Sequential Calls  (5×, gemini-2.5-flash-lite)")

    import google.generativeai as genai
    genai.configure(api_key=API_KEY)

    model   = genai.GenerativeModel(model_name="gemini-2.5-flash-lite")
    N       = 5
    latencies: list[float] = []
    failures = 0

    prompts = [
        "Reply with exactly: SEQ_1",
        "Reply with exactly: SEQ_2",
        "Reply with exactly: SEQ_3",
        "Reply with exactly: SEQ_4",
        "Reply with exactly: SEQ_5",
    ]
    expected = ["SEQ_1", "SEQ_2", "SEQ_3", "SEQ_4", "SEQ_5"]

    wall_start = time.perf_counter()

    for i, (prompt, exp) in enumerate(zip(prompts, expected), start=1):
        test_label = f"Sequential call {i}/{N} — gemini-2.5-flash-lite"
        try:
            def _call(p=prompt):
                return model.generate_content(p)

            response, ms = _timed_call(_call)
            raw    = response.text.strip()
            passed = exp in raw
            latencies.append(ms)
            note = f'Got: "{raw[:60]}"' if not passed else ""
            _record(test_label, passed, ms, note)
            if not passed:
                failures += 1

        except Exception as exc:
            _record(test_label, False, 0, f"Exception: {exc}")
            failures += 1
            latencies.append(0)

    wall_ms  = (time.perf_counter() - wall_start) * 1_000
    avg_ms   = sum(latencies) / len(latencies) if latencies else 0
    rps      = N / (wall_ms / 1_000) if wall_ms > 0 else 0

    print(f"\n  📊 Throughput Summary:")
    print(f"     Total wall time : {wall_ms:,.0f} ms")
    print(f"     Avg per request : {avg_ms:,.0f} ms")
    print(f"     Requests/second : {rps:.2f}")
    print(f"     Failures        : {failures}/{N}")

    summary_label = "Sequential stress summary — all 5 passed"
    _record(summary_label, failures == 0, wall_ms,
            f"avg={avg_ms:.0f}ms  rps={rps:.2f}")

# ===========================================================================
# TEST 4 — Long input test  (3 000-char prompt, gemini-2.5-flash)
# ===========================================================================
def test_long_input() -> None:
    _section("TEST 4 — Long Input Test  (3 000 chars, gemini-2.5-flash)")

    import google.generativeai as genai
    genai.configure(api_key=API_KEY)

    model = genai.GenerativeModel(model_name="gemini-2.5-flash")

    # Build a 3 000-character prompt (repeating meaningful text)
    base = (
        "Jarvis is a personal AI assistant built with Python and Gemini models. "
        "It supports voice interaction, task planning, web search, file management, "
        "system control, and more. The architecture uses a planner-executor pattern "
        "with error recovery and replanning. "
    )
    long_prompt = (base * 40)[:3000]
    long_prompt += "\n\nSummarise the above in ONE sentence."

    test_label = f"Long input ({len(long_prompt)} chars) — gemini-2.5-flash"
    try:
        def _call():
            return model.generate_content(long_prompt)

        response, ms = _timed_call(_call)
        raw    = response.text.strip()
        passed = len(raw) > 10
        note   = f'Response length: {len(raw)} chars | snippet: "{raw[:80]}"'
        _record(test_label, passed, ms, note)

    except Exception as exc:
        _record(test_label, False, 0, f"Exception: {exc}")

# ===========================================================================
# TEST 5 — Error recovery — malformed / whitespace-only prompt
# ===========================================================================
def test_error_recovery() -> None:
    _section("TEST 5 — Edge Case: Whitespace-Only Prompt  (gemini-2.5-flash-lite)")

    import google.generativeai as genai
    genai.configure(api_key=API_KEY)

    model = genai.GenerativeModel(model_name="gemini-2.5-flash-lite")

    test_label = "Whitespace-only prompt — no unhandled exception"
    try:
        def _call():
            return model.generate_content("   \n\t   ")

        response, ms = _timed_call(_call)
        # Any response (even empty) counts as PASS — we just need no crash
        raw    = (response.text or "").strip()
        passed = True   # reaching here means no unhandled exception
        note   = f'Response: "{raw[:80]}"' if raw else "Empty response (acceptable)"
        _record(test_label, passed, ms, note)

    except Exception as exc:
        # Some SDKs raise an error on empty prompts — that's also acceptable
        # as long as it's a *handled* exception (not a crash)
        _record(
            test_label, True, 0,
            f"Handled exception (acceptable): {type(exc).__name__}: {str(exc)[:120]}"
        )

# ===========================================================================
# TEST 6 — google.genai SDK  (new SDK used by main.py / screen_processor)
# ===========================================================================
def test_genai_sdk() -> None:
    _section("TEST 6 — google.genai SDK Test  (gemini-2.5-flash)")

    try:
        from google import genai as new_genai
        from google.genai import types as genai_types
    except ImportError as exc:
        _record("google.genai SDK import", False, 0, f"Import failed: {exc}")
        return

    test_label = "google.genai SDK — gemini-2.5-flash simple prompt"
    try:
        client = new_genai.Client(api_key=API_KEY)

        def _call():
            return client.models.generate_content(
                model="gemini-2.5-flash",
                contents="Reply with exactly: GENAI_SDK_OK",
            )

        response, ms = _timed_call(_call)

        # The new SDK returns a different response structure
        try:
            raw = response.text.strip()
        except AttributeError:
            # Fallback: dig into candidates
            raw = response.candidates[0].content.parts[0].text.strip()

        passed = "GENAI_SDK_OK" in raw
        note   = f'Got: "{raw[:80]}"'
        _record(test_label, passed, ms, note)

    except Exception as exc:
        _record(test_label, False, 0, f"Exception: {type(exc).__name__}: {exc}")

# ===========================================================================
# TEST 7 — Model availability check via google.genai
# ===========================================================================
def test_model_availability() -> None:
    _section("TEST 7 — Model Availability Check  (google.genai)")

    REQUIRED_MODELS = [
        "gemini-2.5-flash-native-audio-preview-12-2025",
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-2.0-flash",
    ]

    try:
        from google import genai as new_genai
    except ImportError as exc:
        for m in REQUIRED_MODELS:
            _record(f"Model listed — {m}", False, 0, f"SDK import failed: {exc}")
        return

    client = new_genai.Client(api_key=API_KEY)

    try:
        t0 = time.perf_counter()
        models_page = client.models.list()
        list_ms = (time.perf_counter() - t0) * 1_000

        # Collect all model names/ids into a flat list for lookup
        available: list[str] = []
        for m in models_page:
            name = getattr(m, "name", "") or ""
            model_id = getattr(m, "id", "") or getattr(m, "model_id", "") or ""
            available.append(name.lower())
            available.append(model_id.lower())

        print(f"  ℹ️  Fetched model list in {list_ms:.0f} ms")
        print(f"  ℹ️  Total entries returned: {len(available) // 2}")

        for required in REQUIRED_MODELS:
            req_lower = required.lower()
            found = any(req_lower in entry for entry in available)
            test_label = f"Model listed — {required}"
            note = "" if found else f"Not found in {len(available)//2} models returned"
            _record(test_label, found, list_ms, note)

    except Exception as exc:
        for m in REQUIRED_MODELS:
            _record(f"Model listed — {m}", False, 0,
                    f"List call failed: {type(exc).__name__}: {str(exc)[:100]}")

# ===========================================================================
# FINAL REPORT
# ===========================================================================
def _print_report() -> None:
    _section("FINAL REPORT")

    total   = len(RESULTS)
    passed  = sum(1 for r in RESULTS if r["passed"])
    failed  = total - passed
    slow    = [r for r in RESULTS if r["latency_ms"] > SLOW_MS]
    avg_lat = sum(r["latency_ms"] for r in RESULTS if r["latency_ms"] > 0) / max(
        sum(1 for r in RESULTS if r["latency_ms"] > 0), 1
    )

    print(f"\n  Total tests  : {total}")
    print(f"  Passed       : {passed}  ✅")
    print(f"  Failed       : {failed}  {'❌' if failed else '✅'}")
    print(f"  Avg latency  : {avg_lat:,.0f} ms")
    print(f"  Slow (>{SLOW_MS}ms) : {len(slow)}")

    if slow:
        print("\n  ⚠️  SLOW TESTS:")
        for r in slow:
            print(f"     • {r['test']} — {r['latency_ms']:,.0f} ms")

    if failed:
        print("\n  ❌ FAILED TESTS:")
        for r in RESULTS:
            if not r["passed"]:
                print(f"     • {r['test']}")
                if r["note"]:
                    print(f"       └─ {r['note']}")

    grade = "🟢 EXCELLENT" if failed == 0 and not slow else \
            "🟡 ACCEPTABLE" if failed == 0 else \
            "🔴 NEEDS ATTENTION"
    print(f"\n  Overall grade: {grade}")
    print()

# ===========================================================================
# Entry point
# ===========================================================================
if __name__ == "__main__":
    print("\n" + "="*70)
    print("  JARVIS — Gemini Model Stress-Test Suite")
    print("  Project: C:\\Users\\dondo\\Documents\\Jarvis")
    print("="*70)

    test_basic_responses()
    test_json_output()
    test_rapid_sequential()
    test_long_input()
    test_error_recovery()
    test_genai_sdk()
    test_model_availability()
    _print_report()

    # Exit 1 if any test failed so CI can catch it
    failed_count = sum(1 for r in RESULTS if not r["passed"])
    sys.exit(0 if failed_count == 0 else 1)
