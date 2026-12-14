"""
Jarvis — Gemini Model Stress-Test Suite
========================================
Tests every Gemini model used in the project for:
  - Basic response correctness
  - JSON output (planner-style)
  - Rapid sequential throughput
  - Long-input handling
  - Edge-case / malformed prompts
  - google.genai streaming + config surface (used by main.py / screen_processor)
  - Model availability via google.genai list

Every test here runs against the modern ``from google import genai`` SDK.
The legacy ``google.generativeai`` package is dead upstream and is no longer
imported anywhere in this project, tests included.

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

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

def _load_api_key() -> str:
    """Resolve a usable Gemini API key.

    The project migrated from a single ``gemini_api_key`` to dual key pools
    (``audio_keys`` / ``compute_keys`` + reserves).  ``step2_write_config.py``
    deliberately writes ``gemini_api_key = ""``, so the pools are primary now.
    Prefer the compute pool — that is the pool the agent pipeline and the
    action modules draw from — then the audio pool, then the legacy field.
    """
    try:
        from memory.key_manager import get_compute_key
        key = (get_compute_key() or "").strip()
        if key:
            return key
    except Exception:
        pass   # fall through to reading the config file directly

    raw = json.loads(API_CONFIG_PATH.read_text(encoding="utf-8"))
    candidates = [
        *raw.get("compute_keys", []),
        *raw.get("audio_keys", []),
        raw.get("gemini_api_key", ""),
    ]
    for candidate in candidates:
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()

    raise RuntimeError(
        f"No usable Gemini API key found in {API_CONFIG_PATH}: both key pools "
        "and the legacy 'gemini_api_key' field are empty."
    )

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
# TEST 1 — Basic response tests  (google.genai)
# ===========================================================================
def test_basic_responses() -> None:
    _section("TEST 1 — Basic Response Tests  (google.genai)")

    from google import genai

    client = genai.Client(api_key=API_KEY)

    # The text models this project actually calls (agent/planner.py,
    # agent/executor.py, actions/*).  The previous list (gemini-2.0-flash,
    # gemini-2.5-flash, gemini-2.5-flash-lite) is dead: 2.0-flash is gone from
    # models.list() entirely, and the 2.5-* ids now return
    # "404 … no longer available to new users" for this project's keys.
    models = [
        "gemini-3.1-flash-lite",
        "gemini-3.5-flash",
    ]

    failures: list[str] = []

    for model_name in models:
        test_label = f"Basic response — {model_name}"
        try:
            def _call(m=model_name):
                return client.models.generate_content(
                    model=m,
                    contents="Reply with exactly: JARVIS_OK",
                )

            response, ms = _timed_call(_call)
            raw = (response.text or "").strip()

            # Accept "JARVIS_OK" anywhere in a short response (some models add punctuation)
            passed = "JARVIS_OK" in raw and len(raw) < 50
            note = f'Got: "{raw[:80]}"' if not passed else f'Got: "{raw}"'
            _record(test_label, passed, ms, note)
            if not passed:
                failures.append(f"{test_label} — {note}")

        except Exception as exc:
            note = f"Exception: {type(exc).__name__}: {exc}"
            _record(test_label, False, 0, note)
            failures.append(f"{test_label} — {note}")

    assert not failures, (
        f"{len(failures)} basic-response check(s) failed:\n  - "
        + "\n  - ".join(failures)
    )

# ===========================================================================
# TEST 2 — JSON output test  (planner-style, gemini-3.1-flash-lite)
# ===========================================================================
def test_json_output() -> None:
    _section("TEST 2 — JSON Output Test  (planner-style, gemini-3.1-flash-lite)")

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=API_KEY)

    PLANNER_SYSTEM = (
        "You are a planning module. "
        "When given a goal, return ONLY valid JSON with a 'steps' array. "
        "No markdown, no explanation, no code blocks."
    )

    # The modern SDK carries the system prompt in `config`, not on the model.
    planner_config = types.GenerateContentConfig(system_instruction=PLANNER_SYSTEM)

    prompt = (
        'Goal: "Search for the weather in London and save the result to a file."\n\n'
        "Return JSON like: "
        '{"goal": "...", "steps": [{"step": 1, "tool": "...", "description": "...", '
        '"parameters": {}, "critical": true}]}'
    )

    test_label = "JSON plan output — gemini-3.1-flash-lite"
    failures: list[str] = []
    text = ""
    try:
        import re

        def _call():
            return client.models.generate_content(
                model="gemini-3.1-flash-lite",
                contents=prompt,
                config=planner_config,
            )

        response, ms = _timed_call(_call)
        text = (response.text or "").strip()

        # Strip possible markdown fences
        text = re.sub(r"```(?:json)?", "", text).strip().rstrip("`").strip()

        plan   = json.loads(text)
        passed = "steps" in plan and isinstance(plan["steps"], list) and len(plan["steps"]) > 0
        note   = (
            f"{len(plan['steps'])} steps, tools: "
            + ", ".join(s.get("tool", "?") for s in plan["steps"])
        ) if passed else f"Bad structure: {text[:120]}"
        _record(test_label, passed, ms, note)
        if not passed:
            failures.append(f"{test_label} — {note}")

    except json.JSONDecodeError as exc:
        note = f"JSON parse failed: {exc} | raw: {text[:120]!r}"
        _record(test_label, False, 0, note)
        failures.append(f"{test_label} — {note}")
    except Exception as exc:
        note = f"Exception: {type(exc).__name__}: {exc}"
        _record(test_label, False, 0, note)
        failures.append(f"{test_label} — {note}")

    assert not failures, (
        f"{len(failures)} JSON-output check(s) failed:\n  - "
        + "\n  - ".join(failures)
    )

# ===========================================================================
# TEST 3 — Stress test — 5 rapid sequential calls  (gemini-3.1-flash-lite)
# ===========================================================================
def test_rapid_sequential() -> None:
    _section("TEST 3 — Rapid Sequential Calls  (5×, gemini-3.1-flash-lite)")

    from google import genai

    client  = genai.Client(api_key=API_KEY)
    MODEL   = "gemini-3.1-flash-lite"
    N       = 5
    latencies: list[float] = []
    failures = 0
    failure_details: list[str] = []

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
        test_label = f"Sequential call {i}/{N} — {MODEL}"
        try:
            def _call(p=prompt):
                return client.models.generate_content(model=MODEL, contents=p)

            response, ms = _timed_call(_call)
            raw    = (response.text or "").strip()
            passed = exp in raw
            latencies.append(ms)
            note = f'Got: "{raw[:60]}"' if not passed else ""
            _record(test_label, passed, ms, note)
            if not passed:
                failures += 1
                failure_details.append(f'{test_label} — expected "{exp}", got "{raw[:60]}"')

        except Exception as exc:
            note = f"Exception: {type(exc).__name__}: {exc}"
            _record(test_label, False, 0, note)
            failures += 1
            failure_details.append(f"{test_label} — {note}")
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

    assert not failure_details, (
        f"{failures}/{N} sequential call(s) failed:\n  - "
        + "\n  - ".join(failure_details)
    )

# ===========================================================================
# TEST 4 — Long input test  (3 000-char prompt, gemini-3.5-flash)
# ===========================================================================
def test_long_input() -> None:
    _section("TEST 4 — Long Input Test  (3 000 chars, gemini-3.5-flash)")

    from google import genai

    client = genai.Client(api_key=API_KEY)
    MODEL  = "gemini-3.5-flash"

    # Build a 3 000-character prompt (repeating meaningful text)
    base = (
        "Jarvis is a personal AI assistant built with Python and Gemini models. "
        "It supports voice interaction, task planning, web search, file management, "
        "system control, and more. The architecture uses a planner-executor pattern "
        "with error recovery and replanning. "
    )
    long_prompt = (base * 40)[:3000]
    long_prompt += "\n\nSummarise the above in ONE sentence."

    test_label = f"Long input ({len(long_prompt)} chars) — {MODEL}"
    failures: list[str] = []
    try:
        def _call():
            return client.models.generate_content(model=MODEL, contents=long_prompt)

        response, ms = _timed_call(_call)
        raw    = (response.text or "").strip()
        passed = len(raw) > 10
        note   = f'Response length: {len(raw)} chars | snippet: "{raw[:80]}"'
        _record(test_label, passed, ms, note)
        if not passed:
            failures.append(f"{test_label} — {note}")

    except Exception as exc:
        note = f"Exception: {type(exc).__name__}: {exc}"
        _record(test_label, False, 0, note)
        failures.append(f"{test_label} — {note}")

    assert not failures, (
        f"{len(failures)} long-input check(s) failed:\n  - "
        + "\n  - ".join(failures)
    )

# ===========================================================================
# TEST 5 — Error recovery — malformed / whitespace-only prompt
# ===========================================================================
def test_error_recovery() -> None:
    _section("TEST 5 — Edge Case: Whitespace-Only Prompt  (gemini-3.1-flash-lite)")

    from google import genai
    from google.genai import errors as genai_errors

    client = genai.Client(api_key=API_KEY)
    MODEL  = "gemini-3.1-flash-lite"

    # What this test is actually for: a degenerate prompt must either come back
    # with a (possibly empty) response, or be rejected by the API in a way the
    # caller can catch and recover from.  BOTH of those are a PASS — the probe
    # deliberately provokes an error, so an API-level rejection is the expected
    # outcome, not a test failure.
    #
    # What is NOT acceptable is the SDK/test blowing up with a *programming*
    # error (wrong kwarg, missing attribute, bad import).  Those used to be
    # swallowed by the blanket `except Exception` below and reported as PASS,
    # which is exactly how a broken call signature could hide here.
    RECOVERABLE = (
        genai_errors.APIError,   # ClientError / ServerError / 4xx / 5xx
        ValueError,              # SDK-side rejection of empty contents
    )
    FATAL = (
        TypeError, AttributeError, NameError, ImportError, KeyError, IndexError,
    )

    test_label = "Whitespace-only prompt — handled, not a crash"
    failures: list[str] = []
    try:
        def _call():
            return client.models.generate_content(model=MODEL, contents="   \n\t   ")

        response, ms = _timed_call(_call)
        # Any response (even empty) counts as PASS — we just need no crash
        raw    = (response.text or "").strip()
        passed = True   # reaching here means no unhandled exception
        note   = f'Response: "{raw[:80]}"' if raw else "Empty response (acceptable)"
        _record(test_label, passed, ms, note)

    except FATAL as exc:
        # A bad call signature / missing attribute is OUR bug, not the API's.
        note = f"Programming error, not a recoverable API error: {type(exc).__name__}: {exc}"
        _record(test_label, False, 0, note)
        failures.append(f"{test_label} — {note}")

    except RECOVERABLE as exc:
        # The API rejected the degenerate prompt — that is the expected,
        # recoverable outcome this test exists to confirm.  PASS.
        _record(
            test_label, True, 0,
            f"Handled exception (acceptable): {type(exc).__name__}: {str(exc)[:120]}"
        )

    except Exception as exc:
        # Anything else is unclassified — surface it instead of hiding it.
        note = f"Unexpected exception type: {type(exc).__name__}: {str(exc)[:160]}"
        _record(test_label, False, 0, note)
        failures.append(f"{test_label} — {note}")

    assert not failures, (
        f"{len(failures)} error-recovery check(s) failed:\n  - "
        + "\n  - ".join(failures)
    )

# ===========================================================================
# TEST 6 — google.genai *streaming* + config surface
#          (the surfaces main.py / actions/screen_processor.py depend on)
# ===========================================================================
def test_genai_sdk() -> None:
    """Streaming + GenerateContentConfig surface of the modern SDK.

    TEST 1 already covers plain ``client.models.generate_content`` now that the
    whole file is on ``google.genai``, so this test no longer re-checks that.
    It covers the two surfaces TEST 1 does NOT touch and the project does use:
      * ``generate_content_stream`` — incremental chunk delivery
      * ``types.GenerateContentConfig(system_instruction=...)`` — the way the
        modern SDK carries system prompts (see memory/key_manager.py).
    Still exactly one live API call, same as before.
    """
    _section("TEST 6 — google.genai Streaming + Config Surface  (gemini-3.5-flash)")

    failures: list[str] = []

    try:
        from google import genai as new_genai
        from google.genai import types as genai_types
    except ImportError as exc:
        note = f"Import failed: {exc}"
        _record("google.genai SDK import", False, 0, note)
        raise AssertionError(
            f"google.genai SDK is required but failed to import: {exc}"
        ) from exc

    _record("google.genai SDK import", True, 0, "")

    test_label = "google.genai streaming — gemini-3.5-flash + system_instruction"
    try:
        client = new_genai.Client(api_key=API_KEY)

        def _call():
            chunks = list(
                client.models.generate_content_stream(
                    model="gemini-3.5-flash",
                    contents="Reply with exactly: GENAI_SDK_OK",
                    config=genai_types.GenerateContentConfig(
                        system_instruction=(
                            "You echo the requested token verbatim and add nothing else."
                        ),
                    ),
                )
            )
            return chunks

        chunks, ms = _timed_call(_call)

        # Chunk count check — proves we really went through the streaming path.
        chunk_label = "google.genai streaming — yielded at least one chunk"
        chunk_ok    = len(chunks) >= 1
        _record(chunk_label, chunk_ok, ms, f"{len(chunks)} chunk(s)")
        if not chunk_ok:
            failures.append(f"{chunk_label} — stream yielded 0 chunks")

        raw = "".join((c.text or "") for c in chunks).strip()

        passed = "GENAI_SDK_OK" in raw
        note   = f'Got: "{raw[:80]}"'
        _record(test_label, passed, ms, note)
        if not passed:
            failures.append(f"{test_label} — {note}")

    except Exception as exc:
        note = f"Exception: {type(exc).__name__}: {exc}"
        _record(test_label, False, 0, note)
        failures.append(f"{test_label} — {note}")

    assert not failures, (
        f"{len(failures)} google.genai streaming check(s) failed:\n  - "
        + "\n  - ".join(failures)
    )

# ===========================================================================
# TEST 7 — Model availability check via google.genai
# ===========================================================================
def test_model_availability() -> None:
    _section("TEST 7 — Model Availability Check  (google.genai)")

    # The models this project actually depends on (see main.py LIVE_MODEL,
    # actions/screen_processor.py, agent/planner.py, agent/executor.py).
    # "gemini-2.0-flash" used to be listed here but has been retired by Google
    # and no longer appears in models.list() at all.
    REQUIRED_MODELS = [
        "gemini-2.5-flash-native-audio-preview-12-2025",   # main.py live audio
        "gemini-3.5-flash",                                # planner / executor
        "gemini-3.1-flash-lite",                           # fast path + key_manager
    ]

    try:
        from google import genai as new_genai
    except ImportError as exc:
        for m in REQUIRED_MODELS:
            _record(f"Model listed — {m}", False, 0, f"SDK import failed: {exc}")
        raise AssertionError(f"google.genai SDK is required but failed to import: {exc}")

    missing: list[str] = []

    try:
        client = new_genai.Client(api_key=API_KEY)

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
            if not found:
                missing.append(required)

    except Exception as exc:
        for m in REQUIRED_MODELS:
            _record(f"Model listed — {m}", False, 0,
                    f"List call failed: {type(exc).__name__}: {str(exc)[:100]}")
        raise AssertionError(
            f"models.list() failed: {type(exc).__name__}: {exc}"
        ) from exc

    assert not missing, (
        "Models required by the project are not available from the API: "
        + ", ".join(missing)
    )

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
