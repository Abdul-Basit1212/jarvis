"""
Stress Test Suite — Jarvis Action Modules
==========================================
Tests every primary action module for correct behavior, edge cases,
and null / error handling.

All 24 cases are numbered to match the specification. Each case reports
PASS / FAIL with timing.

Modules under test
------------------
  actions/file_controller.py   (tests 01-07)
  actions/weather_report.py    (tests 08-10)
  actions/open_app.py          (tests 11-13)
  memory/memory_manager.py     (tests 14-16)
  actions/reminder.py          (tests 17-19)
  memory/config_manager.py     (tests 20-22)
  actions/web_search.py        (tests 23-24)

Run
---
  .venv\\Scripts\\python.exe -m pytest tests/test_action_modules.py -v
  .venv\\Scripts\\python.exe -m pytest tests/test_action_modules.py -v --tb=short
"""

from __future__ import annotations

import sys
import json
import time
import importlib
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

# ── project root ──────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# ── timing helper ─────────────────────────────────────────────────────────────
class _Timer:
    """Context manager that records wall-clock elapsed time in ms."""
    def __enter__(self):
        self._start = time.perf_counter()
        return self

    def __exit__(self, *_):
        self.ms = (time.perf_counter() - self._start) * 1000

    def __str__(self) -> str:          # e.g. "12.3 ms"
        return f"{self.ms:.1f} ms"


# ─────────────────────────────────────────────────────────────────────────────
# ❶  FILE CONTROLLER  (actions/file_controller.py)
# ─────────────────────────────────────────────────────────────────────────────
class TestFileController:
    """Tests 01–07: file_controller dispatch, I/O, and error handling."""

    @pytest.fixture(autouse=True)
    def _import(self):
        from actions.file_controller import file_controller
        self.fc = file_controller

    # ------------------------------------------------------------------
    # Test 01 — list desktop
    # ------------------------------------------------------------------
    def test_01_list_desktop(self):
        """Action 'list' on 'desktop' returns a non-empty string without errors."""
        with _Timer() as t:
            result = self.fc({"action": "list", "path": "desktop"}, player=None)
        print(f"\n  ⏱  {t}  |  result[:80]: {str(result)[:80]!r}")

        assert isinstance(result, str),               "Return type must be str"
        assert result,                                "Result must not be empty"
        assert "Access denied" not in result,         "Must not be an access-denied error"
        assert "File controller error" not in result, "Must not be an unhandled controller error"

    # ------------------------------------------------------------------
    # Test 02 — disk usage
    # ------------------------------------------------------------------
    def test_02_disk_usage(self):
        """Action 'disk_usage' returns Total / Used / Free statistics."""
        with _Timer() as t:
            result = self.fc({"action": "disk_usage", "path": "desktop"}, player=None)
        print(f"\n  ⏱  {t}  |  result: {result!r}")

        assert isinstance(result, str),  "Return type must be str"
        assert "Total" in result,        "Must contain 'Total'"
        assert "Used"  in result,        "Must contain 'Used'"
        assert "Free"  in result,        "Must contain 'Free'"

    # ------------------------------------------------------------------
    # Test 03 — create file
    # ------------------------------------------------------------------
    def test_03_create_file(self):
        """Action 'create_file' writes a new file on the desktop."""
        with _Timer() as t:
            result = self.fc({
                "action":  "create_file",
                "path":    "desktop",
                "name":    "jarvis_test.txt",
                "content": "Stress test file",
            }, player=None)
        print(f"\n  ⏱  {t}  |  result: {result!r}")

        assert isinstance(result, str),              "Return type must be str"
        assert "Could not" not in result,            "Must not report a creation error"
        assert "jarvis_test.txt" in result,          "Result must name the created file"

        # Physical verification
        created = Path.home() / "Desktop" / "jarvis_test.txt"
        assert created.exists(), "File must physically exist on disk"

    # ------------------------------------------------------------------
    # Test 04 — read file (content verification)
    # ------------------------------------------------------------------
    def test_04_read_file_content(self):
        """Action 'read' returns the exact content written in test 03."""
        # Guarantee the file exists regardless of test ordering
        desktop_file = Path.home() / "Desktop" / "jarvis_test.txt"
        desktop_file.write_text("Stress test file", encoding="utf-8")

        with _Timer() as t:
            result = self.fc({
                "action": "read",
                "path":   "desktop",
                "name":   "jarvis_test.txt",
            }, player=None)
        print(f"\n  ⏱  {t}  |  result: {result!r}")

        assert isinstance(result, str),              "Return type must be str"
        assert "Stress test file" in result,         "Must contain exact content written"
        assert "not found" not in result.lower(),    "Must not report file not found"

    # ------------------------------------------------------------------
    # Test 05 — delete file (cleanup)
    # ------------------------------------------------------------------
    def test_05_delete_file(self):
        """Action 'delete' removes the test file (sends to Recycle Bin)."""
        desktop_file = Path.home() / "Desktop" / "jarvis_test.txt"
        desktop_file.write_text("Stress test file", encoding="utf-8")

        with _Timer() as t:
            result = self.fc({
                "action": "delete",
                "path":   "desktop",
                "name":   "jarvis_test.txt",
            }, player=None)
        print(f"\n  ⏱  {t}  |  result: {result!r}")

        assert isinstance(result, str), "Return type must be str"
        # Accept either a successful trash message OR the send2trash-missing advisory
        assert (
            "Moved to Trash" in result
            or "jarvis_test.txt" in result
            or "send2trash" in result
        ), f"Expected a delete-related message, got: {result!r}"

        # File must no longer sit on the desktop (may be in Recycle Bin)
        assert not desktop_file.exists(), "File must no longer be at its original path"

    # ------------------------------------------------------------------
    # Test 06 — empty params → graceful "unknown action"
    # ------------------------------------------------------------------
    def test_06_empty_params(self):
        """Calling with empty dict must not crash; returns 'Unknown action' message."""
        with _Timer() as t:
            result = self.fc({}, player=None)
        print(f"\n  ⏱  {t}  |  result: {result!r}")

        assert isinstance(result, str),         "Return type must be str"
        assert "Unknown action" in result,      "Must report unknown action for empty params"
        assert "Exception" not in result,       "Must not surface a raw exception"

    # ------------------------------------------------------------------
    # Test 07 — read nonexistent file → graceful error
    # ------------------------------------------------------------------
    def test_07_read_nonexistent_file(self):
        """Reading a file that does not exist returns a clear 'not found' message."""
        with _Timer() as t:
            result = self.fc({
                "action": "read",
                "path":   "desktop",
                "name":   "nonexistent_file_xyz.txt",
            }, player=None)
        print(f"\n  ⏱  {t}  |  result: {result!r}")

        assert isinstance(result, str),       "Return type must be str"
        assert "not found" in result.lower(), "Must report file not found"


# ─────────────────────────────────────────────────────────────────────────────
# ❷  WEATHER REPORT  (actions/weather_report.py)
# ─────────────────────────────────────────────────────────────────────────────
class TestWeatherReport:
    """Tests 08–10: weather_action validation and browser-open behaviour."""

    @pytest.fixture(autouse=True)
    def _import(self):
        from actions.weather_report import weather_action
        self.weather = weather_action

    # ------------------------------------------------------------------
    # Test 08 — valid city (browser mocked to avoid live UI)
    # ------------------------------------------------------------------
    def test_08_valid_city(self):
        """Valid city triggers browser open and returns a confirmation string."""
        with patch("webbrowser.open", return_value=True) as mock_browser:
            with _Timer() as t:
                result = self.weather({"city": "London"}, player=None)
            print(f"\n  ⏱  {t}  |  result: {result!r}")

            assert isinstance(result, str),              "Return type must be str"
            assert "London" in result,                   "City name must appear in response"
            assert mock_browser.called,                  "webbrowser.open must be called"
            call_url = mock_browser.call_args[0][0]
            assert "London" in call_url,                 "URL must contain the city name"
            assert "google.com/search" in call_url,      "URL must be a Google search"

    # ------------------------------------------------------------------
    # Test 09 — missing city → graceful error
    # ------------------------------------------------------------------
    def test_09_missing_city(self):
        """No 'city' key → returns error message without raising."""
        with _Timer() as t:
            result = self.weather({}, player=None)
        print(f"\n  ⏱  {t}  |  result: {result!r}")

        assert isinstance(result, str),          "Return type must be str"
        assert result,                           "Must return non-empty error string"
        # Should not contain a URL or success indicator
        assert "google.com" not in result,       "Must not open a search for empty city"
        assert "city" in result.lower() or "missing" in result.lower(), \
               "Error message must reference the missing city"

    # ------------------------------------------------------------------
    # Test 10 — empty string city → graceful error
    # ------------------------------------------------------------------
    def test_10_empty_city_string(self):
        """City value of '' is treated the same as missing city."""
        with _Timer() as t:
            result = self.weather({"city": ""}, player=None)
        print(f"\n  ⏱  {t}  |  result: {result!r}")

        assert isinstance(result, str),          "Return type must be str"
        assert result,                           "Must return non-empty error string"
        assert "google.com" not in result,       "Must not open browser for empty city"


# ─────────────────────────────────────────────────────────────────────────────
# ❸  OPEN APP  (actions/open_app.py)
# ─────────────────────────────────────────────────────────────────────────────
class TestOpenApp:
    """Tests 11–13: open_app validation and launcher dispatch on Windows."""

    @pytest.fixture(autouse=True)
    def _import(self):
        from actions import open_app as _mod
        self.open_app = _mod.open_app
        self._mod = _mod

    # ------------------------------------------------------------------
    # Test 11 — open notepad (launcher mocked to avoid real window)
    # ------------------------------------------------------------------
    def test_11_open_notepad(self):
        """
        open_app('notepad') resolves the alias and calls the platform launcher.

        Root cause of previous failure: _OS_LAUNCHERS is built at import time
        by capturing function *references*, so patch.object() on the module
        attribute does not retroactively update the dict.  We must use
        patch.dict() to replace the dict entry directly — that is what the
        open_app() dispatcher actually reads.
        """
        mock_launcher = MagicMock(return_value=True)

        # patch.dict replaces _OS_LAUNCHERS["Windows"] for the duration of the
        # 'with' block without touching the original reference.
        with patch.dict(self._mod._OS_LAUNCHERS, {"Windows": mock_launcher}):
            with _Timer() as t:
                result = self.open_app({"app_name": "notepad"}, player=None)
            print(f"\n  ⏱  {t}  |  result: {result!r}")

            assert isinstance(result, str),          "Return type must be str"
            assert mock_launcher.called,             "_OS_LAUNCHERS['Windows'] must be called"
            # The launcher is called with the normalised name ('notepad.exe')
            called_with = mock_launcher.call_args[0][0]
            assert "notepad" in called_with.lower(), \
                   f"Launcher must receive normalised notepad name; got: {called_with!r}"
            assert "Opened" in result,               "Must confirm the app was opened"
            assert "notepad" in result.lower(),      "App name must appear in result string"

    # ------------------------------------------------------------------
    # Test 12 — missing app_name → graceful error
    # ------------------------------------------------------------------
    def test_12_missing_app_name(self):
        """Calling with empty dict returns a clear 'no name' message."""
        with _Timer() as t:
            result = self.open_app({}, player=None)
        print(f"\n  ⏱  {t}  |  result: {result!r}")

        assert isinstance(result, str),                   "Return type must be str"
        assert "No application name provided" in result,  "Must explain missing name"

    # ------------------------------------------------------------------
    # Test 13 — empty string app_name → graceful error
    # ------------------------------------------------------------------
    def test_13_empty_app_name_string(self):
        """app_name='' is treated the same as missing app_name."""
        with _Timer() as t:
            result = self.open_app({"app_name": ""}, player=None)
        print(f"\n  ⏱  {t}  |  result: {result!r}")

        assert isinstance(result, str),                   "Return type must be str"
        assert "No application name provided" in result,  "Must explain missing name"


# ─────────────────────────────────────────────────────────────────────────────
# ❹  MEMORY MANAGER  (memory/memory_manager.py)
# ─────────────────────────────────────────────────────────────────────────────
class TestMemoryManager:
    """Tests 14–16: load_memory, format_memory_for_prompt, and update_memory."""

    @pytest.fixture(autouse=True)
    def _import(self):
        from memory.memory_manager import (
            load_memory,
            format_memory_for_prompt,
            update_memory,
        )
        self.load_memory            = load_memory
        self.format_memory_for_prompt = format_memory_for_prompt
        self.update_memory          = update_memory

    # ------------------------------------------------------------------
    # Test 14 — load_memory returns a structured dict
    # ------------------------------------------------------------------
    def test_14_load_memory_returns_dict(self):
        """load_memory() always returns a dict with the six canonical categories."""
        with _Timer() as t:
            mem = self.load_memory()
        print(f"\n  ⏱  {t}  |  keys: {list(mem.keys())}")

        assert isinstance(mem, dict), "Must return a dict"
        for cat in ("identity", "preferences", "projects",
                    "relationships", "wishes", "notes"):
            assert cat in mem, f"Missing canonical category: '{cat}'"
            assert isinstance(mem[cat], dict), f"Category '{cat}' must be a dict"

    # ------------------------------------------------------------------
    # Test 15 — format_memory_for_prompt with empty memory → safe string
    # ------------------------------------------------------------------
    def test_15_format_empty_memory(self):
        """format_memory_for_prompt({}) must return a string and not raise."""
        with _Timer() as t:
            result = self.format_memory_for_prompt({})
        print(f"\n  ⏱  {t}  |  result: {result!r}")

        assert isinstance(result, str), "Must return str even for empty input"
        # Empty memory → empty string (falsy but valid)
        assert result == "",            "Empty memory must produce empty string output"

    # ------------------------------------------------------------------
    # Test 15b — format_memory_for_prompt with None → safe string
    # ------------------------------------------------------------------
    def test_15b_format_none_memory(self):
        """format_memory_for_prompt(None) must return a string and not raise."""
        with _Timer() as t:
            result = self.format_memory_for_prompt(None)
        print(f"\n  ⏱  {t}  |  result: {result!r}")

        assert isinstance(result, str), "Must return str for None input"
        assert result == "",            "None memory must produce empty string output"

    # ------------------------------------------------------------------
    # Test 16 — update_memory correct API
    # ------------------------------------------------------------------
    def test_16_update_memory_correct_api(self):
        """
        update_memory(dict) — public API accepts a single nested dict.

        NOTE: The spec called update_memory({}, "test_key", "test_value") which
        matches a 3-argument signature that does not exist in memory_manager.py.
        The actual API is update_memory(memory_update: dict) -> dict.
        This test validates the real contract and documents the discrepancy.
        """
        payload = {"notes": {"test_key": {"value": "test_value"}}}

        with _Timer() as t:
            mem = self.update_memory(payload)
        print(f"\n  ⏱  {t}  |  notes section: {mem.get('notes')}")

        assert isinstance(mem, dict),                        "Must return dict"
        assert "notes" in mem,                               "Must contain 'notes' category"
        assert "test_key" in mem["notes"],                   "test_key must be stored"
        assert mem["notes"]["test_key"]["value"] == "test_value", \
               "Stored value must match input"

    # ------------------------------------------------------------------
    # Test 16b — update_memory with wrong 3-arg signature → TypeError
    # ------------------------------------------------------------------
    def test_16b_update_memory_wrong_arity_raises_type_error(self):
        """
        Calling update_memory({}, 'test_key', 'test_value') raises TypeError
        because the function only accepts one positional argument.
        This documents the API contract clearly.
        """
        with pytest.raises(TypeError):
            self.update_memory({}, "test_key", "test_value")  # type: ignore[call-arg]

    # ------------------------------------------------------------------
    # Test 16c — update_memory with empty dict returns canonical memory
    # ------------------------------------------------------------------
    def test_16c_update_memory_empty_dict(self):
        """update_memory({}) is a no-op and returns the current memory state."""
        with _Timer() as t:
            mem = self.update_memory({})
        print(f"\n  ⏱  {t}  |  type: {type(mem).__name__}")

        assert isinstance(mem, dict), "Empty-dict update must return dict"
        for cat in ("identity", "preferences", "projects",
                    "relationships", "wishes", "notes"):
            assert cat in mem, f"Canonical category '{cat}' must still be present"


# ─────────────────────────────────────────────────────────────────────────────
# ❺  REMINDER  (actions/reminder.py)
# ─────────────────────────────────────────────────────────────────────────────
class TestReminder:
    """Tests 17–19: reminder scheduling, missing params, and invalid date/time."""

    @pytest.fixture(autouse=True)
    def _import(self):
        from actions.reminder import reminder
        self.reminder = reminder

    # ------------------------------------------------------------------
    # Test 17 — future reminder (schtasks mocked to avoid real scheduling)
    # ------------------------------------------------------------------
    def test_17_future_reminder(self):
        """A well-formed future reminder writes a script and calls schtasks."""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stderr     = ""
        mock_result.stdout     = "SUCCESS: The scheduled task was successfully created."

        with patch("subprocess.run", return_value=mock_result):
            with _Timer() as t:
                result = self.reminder({
                    "date":    "2030-01-01",
                    "time":    "09:00",
                    "message": "Test reminder",
                }, player=None)
            print(f"\n  ⏱  {t}  |  result: {result!r}")

        assert isinstance(result, str),              "Return type must be str"
        assert "Reminder set" in result,             "Must confirm the reminder was set"
        assert "January" in result or "2030" in result or "01" in result, \
               "Response must reference the scheduled date/time"

    # ------------------------------------------------------------------
    # Test 18 — missing params → graceful error
    # ------------------------------------------------------------------
    def test_18_missing_params(self):
        """Empty dict → returns message asking for date and time."""
        with _Timer() as t:
            result = self.reminder({}, player=None)
        print(f"\n  ⏱  {t}  |  result: {result!r}")

        assert isinstance(result, str),              "Return type must be str"
        assert result,                               "Must return non-empty error string"
        assert "date" in result.lower() or "time" in result.lower(), \
               "Error must mention date or time requirement"

    # ------------------------------------------------------------------
    # Test 19 — invalid date / time strings → graceful parse error
    # ------------------------------------------------------------------
    def test_19_invalid_datetime_strings(self):
        """Unparseable date/time → returns parse-error message, no exception."""
        with _Timer() as t:
            result = self.reminder({
                "date":    "not-a-date",
                "time":    "not-a-time",
                "message": "Test",
            }, player=None)
        print(f"\n  ⏱  {t}  |  result: {result!r}")

        assert isinstance(result, str),              "Return type must be str"
        assert result,                               "Must return non-empty error string"
        assert "parse" in result.lower() or "format" in result.lower() \
               or "couldn't" in result.lower() or "date" in result.lower(), \
               f"Error must reference the parsing failure; got: {result!r}"


# ─────────────────────────────────────────────────────────────────────────────
# ❻  CONFIG MANAGER  (memory/config_manager.py)
# ─────────────────────────────────────────────────────────────────────────────
class TestConfigManager:
    """Tests 20–22: config_exists, load_api_keys, and save/restore API key."""

    @pytest.fixture(autouse=True)
    def _import(self):
        from memory.config_manager import (
            config_exists,
            load_api_keys,
            save_api_keys,
        )
        self.config_exists  = config_exists
        self.load_api_keys  = load_api_keys
        self.save_api_keys  = save_api_keys

    # ------------------------------------------------------------------
    # Test 20 — config_exists → True
    # ------------------------------------------------------------------
    def test_20_config_exists(self):
        """config_exists() returns True when api_keys.json is present."""
        with _Timer() as t:
            exists = self.config_exists()
        print(f"\n  ⏱  {t}  |  exists: {exists}")

        assert exists is True, "config_exists() must return True for a configured project"

    # ------------------------------------------------------------------
    # Test 21 — load_api_keys → dict exposing at least one usable key
    # ------------------------------------------------------------------
    def test_21_load_api_keys_returns_dict(self):
        """load_api_keys() returns a dict exposing at least one usable Gemini key.

        The project migrated from a single ``gemini_api_key`` to the dual-pool
        rotation design (``audio_keys`` / ``compute_keys`` plus their reserves).
        ``step2_write_config.py`` deliberately writes ``gemini_api_key = ""``,
        so a configuration is usable when ANY of the three sources yields a key —
        exactly the rule enforced by ``ui.py::_check_config()``:
            bool(compute_keys) or bool(audio_keys) or bool(gemini_api_key)
        """
        with _Timer() as t:
            keys = self.load_api_keys()
        print(f"\n  ⏱  {t}  |  keys present: {list(keys.keys())}")

        assert isinstance(keys, dict),          "Must return dict"

        # Legacy single-key field must still exist (it may legitimately be "").
        assert "gemini_api_key" in keys,        "Must contain 'gemini_api_key'"
        assert isinstance(keys["gemini_api_key"], str), "API key value must be a string"

        # Every pool field that is present must be a list of non-empty strings.
        for pool in ("audio_keys", "audio_keys_reserve",
                     "compute_keys", "compute_keys_reserve"):
            value = keys.get(pool, [])
            assert isinstance(value, list), \
                   f"'{pool}' must be a list, got {type(value).__name__}"
            for k in value:
                assert isinstance(k, str) and k.strip(), \
                       f"'{pool}' must hold only non-empty strings; got {k!r}"

        # At least one usable key must exist — ui.py::_check_config() contract.
        single  = keys["gemini_api_key"].strip()
        audio   = [k for k in keys.get("audio_keys",   []) if k.strip()]
        compute = [k for k in keys.get("compute_keys", []) if k.strip()]
        print(f"     single={bool(single)}  audio_keys={len(audio)}  compute_keys={len(compute)}")
        assert bool(single) or bool(audio) or bool(compute), (
            "No usable Gemini key: 'gemini_api_key' is empty and both the "
            "'audio_keys' and 'compute_keys' pools are empty"
        )

        # The live key manager must agree and actually hand out a key.
        from memory import key_manager
        resolved: list[str] = []
        for getter in (key_manager.get_audio_key, key_manager.get_compute_key):
            try:
                resolved.append(getter())
            except RuntimeError:
                resolved.append("")      # that pool is empty — OK while the other works
        assert any(k.strip() for k in resolved), (
            "key_manager resolved no usable key from either the audio or the "
            f"compute pool (pool status: {key_manager.get_pool_status()})"
        )

    # ------------------------------------------------------------------
    # Test 22 — save_api_keys → verify save, then restore original
    # ------------------------------------------------------------------
    def test_22_save_and_restore_api_key(self):
        """save_api_keys() persists the key; original is restored after test."""
        # Use the very path config_manager writes to — never a hardcoded one.
        from memory.config_manager import CONFIG_FILE

        assert CONFIG_FILE.exists(), f"config file missing: {CONFIG_FILE}"

        # Capture the full original file content for a safe restore
        original_content = CONFIG_FILE.read_text(encoding="utf-8")
        original_keys    = self.load_api_keys()
        original_key     = original_keys.get("gemini_api_key", "")

        try:
            TEST_KEY = "test_key_placeholder_12345"

            with _Timer() as t:
                self.save_api_keys(TEST_KEY)

            # Verify persistence
            fresh = self.load_api_keys()
            print(f"\n  ⏱  {t}  |  saved key prefix: {fresh.get('gemini_api_key','')[:12]}…")

            assert fresh.get("gemini_api_key") == TEST_KEY, \
                   "Saved key must equal the test placeholder"

            # Other keys (os_system, camera_index, and the rotation pools)
            # must be preserved byte-for-byte — save_api_keys only owns
            # 'gemini_api_key'.
            for k, v in original_keys.items():
                if k != "gemini_api_key":
                    assert k in fresh, f"save_api_keys must not drop existing key '{k}'"
                    assert fresh[k] == v, \
                           f"save_api_keys must not alter existing key '{k}': {v!r} → {fresh[k]!r}"

        finally:
            # Unconditional restore — even if assertions fail
            CONFIG_FILE.write_text(original_content, encoding="utf-8")
            restored = self.load_api_keys()
            assert restored.get("gemini_api_key") == original_key, \
                   "Original API key must be fully restored after test"
            assert restored == original_keys, \
                   "Full original config must be restored after test"


# ─────────────────────────────────────────────────────────────────────────────
# ❼  WEB SEARCH  (actions/web_search.py)
# ─────────────────────────────────────────────────────────────────────────────
class TestWebSearch:
    """Tests 23–24: import safety and empty-query guard."""

    # ------------------------------------------------------------------
    # Test 23 — import does not crash
    # ------------------------------------------------------------------
    def test_23_import_does_not_crash(self):
        """Importing web_search must not raise any exception."""
        with _Timer() as t:
            mod = importlib.import_module("actions.web_search")
        print(f"\n  ⏱  {t}  |  module: {mod.__name__}")

        assert mod is not None,            "Module must import successfully"
        assert hasattr(mod, "web_search"), "Module must expose 'web_search' function"
        assert callable(mod.web_search),   "'web_search' must be callable"

    # ------------------------------------------------------------------
    # Test 24 — empty query → graceful early-return (no live API call)
    # ------------------------------------------------------------------
    def test_24_empty_query_returns_gracefully(self):
        """
        web_search({"query": ""}) returns a polite message without touching
        any external API.  The function short-circuits before Gemini / DDG
        because both 'query' and 'items' are absent / empty.
        """
        from actions.web_search import web_search

        # Patch both backends to guarantee no network call escapes
        with patch("actions.web_search._gemini_search") as mock_gemini, \
             patch("actions.web_search._ddg_search")    as mock_ddg:
            with _Timer() as t:
                result = web_search({"query": ""}, player=None)
            print(f"\n  ⏱  {t}  |  result: {result!r}")

            assert isinstance(result, str),        "Return type must be str"
            assert result,                         "Must return a non-empty message"
            assert mock_gemini.call_count == 0,    "Gemini must NOT be called for empty query"
            assert mock_ddg.call_count == 0,       "DDG must NOT be called for empty query"
            assert "query" in result.lower() or "provide" in result.lower() or \
                   "sir" in result.lower(), \
                   f"Response must guide the user; got: {result!r}"


# ─────────────────────────────────────────────────────────────────────────────
# EXTRA EDGE CASES  (bonus robustness checks)
# ─────────────────────────────────────────────────────────────────────────────
class TestEdgeCases:
    """Bonus edge-case tests that probe boundary conditions and None inputs."""

    # ── file_controller ───────────────────────────────────────────────
    def test_E1_file_controller_none_params(self):
        """file_controller(None) must not crash (parameters defaults to {})."""
        from actions.file_controller import file_controller
        result = file_controller(None, player=None)
        assert isinstance(result, str), "Must return str for None parameters"
        assert "Unknown action" in result

    def test_E2_file_controller_invalid_action(self):
        """Unknown action string → clear message, no exception."""
        from actions.file_controller import file_controller
        result = file_controller({"action": "fly_to_moon"}, player=None)
        assert isinstance(result, str)
        assert "fly_to_moon" in result or "Unknown action" in result

    def test_E3_file_controller_read_directory_not_file(self):
        """Attempting to 'read' a directory path returns a 'Not a file' error."""
        from actions.file_controller import file_controller
        # Desktop itself is a directory, not a file
        result = file_controller({"action": "read", "path": "desktop"}, player=None)
        assert isinstance(result, str)
        assert "Not a file" in result or "not found" in result.lower()

    def test_E4_file_controller_protected_directory_delete(self):
        """Attempting to delete the Desktop folder itself must be blocked."""
        from actions.file_controller import file_controller
        result = file_controller({"action": "delete", "path": "desktop"}, player=None)
        assert isinstance(result, str)
        assert "Protected" in result or "Not found" in result, \
               f"Must block root-directory deletion; got: {result!r}"

    # ── weather_report ────────────────────────────────────────────────
    def test_E5_weather_whitespace_only_city(self):
        """A city of '   ' (whitespace) is treated as missing."""
        from actions.weather_report import weather_action
        result = weather_action({"city": "   "}, player=None)
        assert isinstance(result, str)
        assert "google.com" not in result, "Whitespace-only city must not open browser"

    def test_E6_weather_non_string_city(self):
        """A numeric city value (e.g. 123) is caught by the type guard."""
        from actions.weather_report import weather_action
        result = weather_action({"city": 123}, player=None)
        # city is not a str → should be caught
        assert isinstance(result, str)

    # ── open_app ─────────────────────────────────────────────────────
    def test_E7_open_app_none_params(self):
        """open_app(None) must not crash."""
        from actions.open_app import open_app
        result = open_app(None, player=None)
        assert isinstance(result, str)
        assert "No application name provided" in result

    def test_E8_open_app_whitespace_name(self):
        """app_name='   ' (whitespace only) is treated as empty."""
        from actions.open_app import open_app
        result = open_app({"app_name": "   "}, player=None)
        assert isinstance(result, str)
        assert "No application name provided" in result

    # ── reminder ─────────────────────────────────────────────────────
    def test_E9_reminder_past_datetime(self):
        """Scheduling a reminder in the past returns a 'past' error message."""
        from actions.reminder import reminder
        result = reminder({
            "date":    "2000-01-01",
            "time":    "00:00",
            "message": "Past reminder",
        }, player=None)
        assert isinstance(result, str)
        assert "past" in result.lower() or "already passed" in result.lower(), \
               f"Must reject past datetime; got: {result!r}"

    def test_E10_reminder_missing_message_uses_default(self):
        """When 'message' is absent the function uses a default and does not crash."""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stderr     = ""
        mock_result.stdout     = "SUCCESS"

        from actions.reminder import reminder
        with patch("subprocess.run", return_value=mock_result):
            result = reminder({
                "date": "2030-06-15",
                "time": "10:30",
                # no 'message' key
            }, player=None)
        assert isinstance(result, str)
        # Should succeed (uses default "Reminder" message)
        assert "Reminder set" in result or "couldn't" in result.lower() or \
               "register" in result.lower(), \
               f"Unexpected result for missing message: {result!r}"

    # ── memory_manager ────────────────────────────────────────────────
    def test_E11_format_memory_with_real_data(self):
        """format_memory_for_prompt with populated identity section returns prompt."""
        from memory.memory_manager import format_memory_for_prompt
        mem = {
            "identity":      {"name": {"value": "Alice", "updated": "2024-01-01"}},
            "preferences":   {},
            "projects":      {},
            "relationships": {},
            "wishes":        {},
            "notes":         {},
        }
        result = format_memory_for_prompt(mem)
        assert isinstance(result, str)
        assert "Alice" in result,  "Must include the stored name"
        assert len(result) <= 2200, "Must stay within MEMORY_MAX_CHARS budget"

    # ── config_manager ────────────────────────────────────────────────
    def test_E12_load_api_keys_type_safety(self):
        """load_api_keys never returns None — always a dict (even if file missing)."""
        from memory.config_manager import load_api_keys
        result = load_api_keys()
        assert result is not None,      "Must never return None"
        assert isinstance(result, dict), "Must return a dict"

    # ── web_search ────────────────────────────────────────────────────
    def test_E13_web_search_none_params(self):
        """web_search(None) must not crash — parameters defaults to {}."""
        from actions.web_search import web_search
        result = web_search(None, player=None)  # type: ignore[arg-type]
        assert isinstance(result, str)
        assert "sir" in result.lower() or "provide" in result.lower() or \
               "query" in result.lower()

    def test_E14_web_search_whitespace_query(self):
        """web_search with only whitespace in query returns early gracefully."""
        from actions.web_search import web_search
        with patch("actions.web_search._gemini_search") as mock_gemini, \
             patch("actions.web_search._ddg_search")    as mock_ddg:
            result = web_search({"query": "   "}, player=None)
        assert isinstance(result, str)
        # Whitespace query strips to "" → same early-return path
        assert mock_gemini.call_count == 0, "Gemini must not be called for whitespace query"
        assert mock_ddg.call_count == 0,    "DDG must not be called for whitespace query"


# ─────────────────────────────────────────────────────────────────────────────
# SUMMARY  (printed via pytest's live-logging / capsys)
# ─────────────────────────────────────────────────────────────────────────────
def _print_banner(text: str, char: str = "═", width: int = 70) -> None:
    print(f"\n{char * width}")
    print(f"  {text}")
    print(f"{char * width}\n")


# Hook executed once at session end by pytest
def pytest_terminal_summary(terminalreporter, exitstatus, config):
    passed = len(terminalreporter.stats.get("passed", []))
    failed = len(terminalreporter.stats.get("failed", []))
    error  = len(terminalreporter.stats.get("error",  []))
    total  = passed + failed + error
    pct    = (passed / total * 100) if total else 0

    print("\n" + "═" * 70)
    print("  JARVIS ACTION MODULES — STRESS TEST SUMMARY")
    print("═" * 70)
    print(f"  Total tests : {total}")
    print(f"  ✅ PASS     : {passed}  ({pct:.0f}%)")
    print(f"  ❌ FAIL     : {failed}")
    print(f"  💥 ERROR    : {error}")
    status = "🟢 ALL CLEAR" if (failed + error) == 0 else "🔴 FAILURES DETECTED"
    print(f"\n  Result: {status}")
    print("═" * 70 + "\n")
