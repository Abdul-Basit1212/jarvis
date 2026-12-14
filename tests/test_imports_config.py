"""
Jarvis -- Import & Configuration Stress Test  (v2 -- full coverage)
===================================================================
Tests EVERY module file import, config loading, config_manager,
memory_manager initialisation, requirements.txt dependency availability,
BASE_DIR resolution, and core/prompt.txt.

Run with:
    .venv\\Scripts\\python.exe tests\\test_imports_config.py
"""
from __future__ import annotations

import importlib
import importlib.util
import sys
import os
import json
import tempfile
import traceback
import time
import types
from pathlib import Path

# Force UTF-8 output so box/emoji characters render on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# ─────────────────────────────────────────────────────────────────────────────
# Bootstrap — inject project root so all imports resolve correctly
# ─────────────────────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# ─────────────────────────────────────────────────────────────────────────────
# Result tracking
# ─────────────────────────────────────────────────────────────────────────────
RESULTS: list[dict] = []


def record(
    group: str, name: str, passed: bool, detail: str = "", elapsed: float = 0.0
) -> None:
    status = "PASS" if passed else "FAIL"
    RESULTS.append(
        {"group": group, "name": name, "status": status, "detail": detail, "elapsed": elapsed}
    )
    icon    = "✅" if passed else "❌"
    timing  = f"  [{elapsed * 1000:.1f} ms]" if elapsed > 0 else ""
    detail_str = f"\n       ↳ {detail}" if detail else ""
    print(f"  {icon} [{status}] {name}{timing}{detail_str}")


def section(title: str) -> float:
    """Print section header, return start timestamp."""
    print(f"\n{'─' * 72}")
    print(f"  GROUP: {title}")
    print(f"{'─' * 72}")
    return time.perf_counter()


def section_summary(title: str, start: float) -> None:
    elapsed  = time.perf_counter() - start
    grp      = [r for r in RESULTS if r["group"] == title]
    passed   = sum(1 for r in grp if r["status"] == "PASS")
    print(f"  → {passed}/{len(grp)} passed  ({elapsed * 1000:.1f} ms)")


# ─────────────────────────────────────────────────────────────────────────────
# Low-level import helper — loads a .py by path, isolated from __main__ guards
# ─────────────────────────────────────────────────────────────────────────────

def _load_file(module_name: str, file_path: Path) -> tuple[bool, str, types.ModuleType | None]:
    """Returns (success, error_message, module)."""
    try:
        spec = importlib.util.spec_from_file_location(module_name, str(file_path))
        if spec is None or spec.loader is None:
            return False, "Could not create module spec", None
        mod = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = mod         # register so relative imports work
        spec.loader.exec_module(mod)           # type: ignore[attr-defined]
        return True, "", mod
    except Exception as exc:
        # Remove partial module to keep sys.modules clean
        sys.modules.pop(module_name, None)
        return False, f"{type(exc).__name__}: {exc}", None


# ─────────────────────────────────────────────────────────────────────────────
# Tiny assertion helpers (used in function-based tests)
# ─────────────────────────────────────────────────────────────────────────────

def assert_true(cond: bool, msg: str = "") -> None:
    if not cond:
        raise AssertionError(msg or "Expected True, got False")


def assert_equal(a, b, msg: str = "") -> None:
    if a != b:
        raise AssertionError(msg or f"{a!r} != {b!r}")


def assert_false(cond: bool, msg: str = "") -> None:
    if cond:
        raise AssertionError(msg or "Expected False, got True")


# ═════════════════════════════════════════════════════════════════════════════
# GROUP 1 — actions/ — every .py file
# ═════════════════════════════════════════════════════════════════════════════

def test_actions_imports() -> None:
    TITLE = "Module Imports — actions/"
    t0 = section(TITLE)
    for py in sorted((PROJECT_ROOT / "actions").glob("*.py")):
        if py.name.startswith("__"):
            continue
        mn = f"actions.{py.stem}"
        t = time.perf_counter()
        ok, err, _ = _load_file(mn, py)
        record(TITLE, mn, ok, err, time.perf_counter() - t)
    section_summary(TITLE, t0)


# ═════════════════════════════════════════════════════════════════════════════
# GROUP 2 — agent/ — in dependency order
# ═════════════════════════════════════════════════════════════════════════════

def test_agent_imports() -> None:
    TITLE = "Module Imports — agent/"
    t0 = section(TITLE)
    order = ["error_handler", "planner", "executor", "task_queue"]
    for stem in order:
        py = PROJECT_ROOT / "agent" / f"{stem}.py"
        mn = f"agent.{stem}"
        if not py.exists():
            record(TITLE, mn, False, "File not found", 0.0)
            continue
        t = time.perf_counter()
        ok, err, _ = _load_file(mn, py)
        record(TITLE, mn, ok, err, time.perf_counter() - t)
    section_summary(TITLE, t0)


# ═════════════════════════════════════════════════════════════════════════════
# GROUP 3 — memory/ and config/ packages
# ═════════════════════════════════════════════════════════════════════════════

def test_memory_config_imports() -> None:
    TITLE = "Module Imports — memory/ & config/"
    t0 = section(TITLE)
    targets = [
        ("memory.__init__",       PROJECT_ROOT / "memory" / "__init__.py"),
        ("memory.config_manager", PROJECT_ROOT / "memory" / "config_manager.py"),
        ("memory.memory_manager", PROJECT_ROOT / "memory" / "memory_manager.py"),
        ("config.__init__",       PROJECT_ROOT / "config" / "__init__.py"),
    ]
    for mn, py in targets:
        if not py.exists():
            record(TITLE, mn, False, "File not found", 0.0)
            continue
        t = time.perf_counter()
        ok, err, _ = _load_file(mn, py)
        record(TITLE, mn, ok, err, time.perf_counter() - t)
    section_summary(TITLE, t0)


# ═════════════════════════════════════════════════════════════════════════════
# GROUP 4 — ui.py and main.py (import only — no execution)
# ═════════════════════════════════════════════════════════════════════════════

def test_ui_main_imports() -> None:
    TITLE = "Module Imports — ui.py & main.py"
    t0 = section(TITLE)
    targets = [
        ("ui",   PROJECT_ROOT / "ui.py"),
        ("main", PROJECT_ROOT / "main.py"),
    ]
    for mn, py in targets:
        if not py.exists():
            record(TITLE, mn, False, "File not found", 0.0)
            continue
        t = time.perf_counter()
        ok, err, _ = _load_file(mn, py)
        record(TITLE, mn, ok, err, time.perf_counter() - t)
    section_summary(TITLE, t0)


# ═════════════════════════════════════════════════════════════════════════════
# GROUP 5 — config/api_keys.json loading
# ═════════════════════════════════════════════════════════════════════════════

def test_config_loading() -> None:
    TITLE = "Config Loading — api_keys.json"
    t0 = section(TITLE)

    config_path = PROJECT_ROOT / "config" / "api_keys.json"

    # 5.1 File exists
    t = time.perf_counter()
    exists = config_path.exists()
    record(TITLE, "config/api_keys.json exists", exists,
           "" if exists else f"Not found: {config_path}", time.perf_counter() - t)
    if not exists:
        section_summary(TITLE, t0)
        return

    # 5.2 Valid JSON
    data: dict = {}
    t = time.perf_counter()
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
        record(TITLE, "api_keys.json is valid JSON", True, "", time.perf_counter() - t)
    except Exception as exc:
        record(TITLE, "api_keys.json is valid JSON", False, str(exc), time.perf_counter() - t)
        section_summary(TITLE, t0)
        return

    # 5.3 Has gemini_api_key
    t = time.perf_counter()
    has_g = "gemini_api_key" in data
    record(TITLE, "has 'gemini_api_key'", has_g,
           "" if has_g else f"keys={list(data.keys())}", time.perf_counter() - t)

    # 5.4 Has os_system
    t = time.perf_counter()
    has_os = "os_system" in data
    record(TITLE, "has 'os_system'", has_os,
           "" if has_os else f"keys={list(data.keys())}", time.perf_counter() - t)

    # 5.5 gemini_api_key length > 15
    if has_g:
        t = time.perf_counter()
        key = data["gemini_api_key"]
        ok  = isinstance(key, str) and len(key) > 15
        masked = f"{key[:6]}…{key[-4:]}" if len(key) >= 10 else "(short)"
        record(TITLE, "gemini_api_key length > 15 chars", ok,
               f"length={len(key)}, value={masked}", time.perf_counter() - t)

    # 5.6 os_system is a recognised value
    if has_os:
        t = time.perf_counter()
        osv = data["os_system"].lower()
        ok  = osv in ("windows", "mac", "linux")
        record(TITLE, f"os_system is valid ('{osv}')", ok,
               "" if ok else f"Unknown: '{osv}'", time.perf_counter() - t)

    section_summary(TITLE, t0)


# ═════════════════════════════════════════════════════════════════════════════
# GROUP 6 — memory/config_manager.py functional tests
# ═════════════════════════════════════════════════════════════════════════════

def test_config_manager() -> None:
    TITLE = "config_manager — functional"
    t0 = section(TITLE)

    try:
        import memory.config_manager as cm
    except Exception as exc:
        record(TITLE, "import memory.config_manager", False, str(exc))
        section_summary(TITLE, t0)
        return
    record(TITLE, "import memory.config_manager", True)

    # get_gemini_key()
    t = time.perf_counter()
    try:
        key = cm.get_gemini_key()
        ok  = isinstance(key, str) and len(key) > 0
        masked = f"{key[:6]}…{key[-4:]}" if key and len(key) >= 10 else repr(key)
        record(TITLE, "get_gemini_key() returns non-empty string", ok,
               f"value={masked}", time.perf_counter() - t)
    except Exception as exc:
        record(TITLE, "get_gemini_key() returns non-empty string", False,
               str(exc), time.perf_counter() - t)

    # is_configured()
    t = time.perf_counter()
    try:
        cfg = cm.is_configured()
        record(TITLE, "is_configured() returns True", cfg is True,
               f"returned={cfg!r}", time.perf_counter() - t)
    except Exception as exc:
        record(TITLE, "is_configured() returns True", False, str(exc), time.perf_counter() - t)

    # load_api_keys() returns dict with gemini_api_key
    t = time.perf_counter()
    try:
        d = cm.load_api_keys()
        ok = isinstance(d, dict) and "gemini_api_key" in d
        record(TITLE, "load_api_keys() returns dict with gemini_api_key", ok,
               f"keys={list(d.keys())}", time.perf_counter() - t)
    except Exception as exc:
        record(TITLE, "load_api_keys() returns dict with gemini_api_key", False,
               str(exc), time.perf_counter() - t)

    # config_exists()
    t = time.perf_counter()
    try:
        ok = cm.config_exists() is True
        record(TITLE, "config_exists() returns True", ok,
               f"returned={cm.config_exists()!r}", time.perf_counter() - t)
    except Exception as exc:
        record(TITLE, "config_exists() returns True", False, str(exc), time.perf_counter() - t)

    # save / load round-trip (key is restored afterwards)
    t = time.perf_counter()
    cf = cm.CONFIG_FILE
    backup = cf.read_text(encoding="utf-8") if cf.exists() else None
    try:
        cm.save_api_keys("test_roundtrip_key_99")
        loaded = cm.load_api_keys()
        ok = loaded.get("gemini_api_key") == "test_roundtrip_key_99"
        record(TITLE, "save_api_keys() + load_api_keys() round-trip", ok,
               f"got={loaded.get('gemini_api_key')!r}", time.perf_counter() - t)
    except Exception as exc:
        record(TITLE, "save_api_keys() + load_api_keys() round-trip", False,
               str(exc), time.perf_counter() - t)
    finally:
        if backup is not None:
            cf.write_text(backup, encoding="utf-8")

    # save_api_keys() strips whitespace
    t = time.perf_counter()
    backup = cf.read_text(encoding="utf-8") if cf.exists() else None
    try:
        cm.save_api_keys("  padded_key_123  ")
        saved = cm.load_api_keys().get("gemini_api_key", "")
        ok = saved == "padded_key_123"
        record(TITLE, "save_api_keys() strips leading/trailing whitespace", ok,
               f"got={saved!r}", time.perf_counter() - t)
    except Exception as exc:
        record(TITLE, "save_api_keys() strips leading/trailing whitespace", False,
               str(exc), time.perf_counter() - t)
    finally:
        if backup is not None:
            cf.write_text(backup, encoding="utf-8")

    # is_configured() returns False for a key ≤ 15 chars
    t = time.perf_counter()
    backup = cf.read_text(encoding="utf-8") if cf.exists() else None
    try:
        cm.save_api_keys("tooshort")
        ok = cm.is_configured() is False
        record(TITLE, "is_configured() → False for key ≤ 15 chars", ok,
               f"key='tooshort' (len=8)", time.perf_counter() - t)
    except Exception as exc:
        record(TITLE, "is_configured() → False for key ≤ 15 chars", False,
               str(exc), time.perf_counter() - t)
    finally:
        if backup is not None:
            cf.write_text(backup, encoding="utf-8")

    section_summary(TITLE, t0)


# ═════════════════════════════════════════════════════════════════════════════
# GROUP 7 — memory/memory_manager.py initialisation
# ═════════════════════════════════════════════════════════════════════════════

def test_memory_manager() -> None:
    TITLE = "memory_manager — initialisation"
    t0 = section(TITLE)

    try:
        import memory.memory_manager as mm
    except Exception as exc:
        record(TITLE, "import memory.memory_manager", False, str(exc))
        section_summary(TITLE, t0)
        return
    record(TITLE, "import memory.memory_manager", True)

    # BASE_DIR and MEMORY_PATH are Path objects
    for attr in ("BASE_DIR", "MEMORY_PATH"):
        t = time.perf_counter()
        val = getattr(mm, attr, None)
        ok  = isinstance(val, Path)
        record(TITLE, f"{attr} is a Path instance", ok,
               f"value={val}", time.perf_counter() - t)

    # load_memory() returns dict with all 6 canonical keys
    t = time.perf_counter()
    try:
        mem = mm.load_memory()
        expected = {"identity", "preferences", "projects", "relationships", "wishes", "notes"}
        missing  = expected - set(mem.keys()) if isinstance(mem, dict) else expected
        ok       = isinstance(mem, dict) and not missing
        record(TITLE, "load_memory() returns dict with 6 categories", ok,
               f"missing={missing}" if missing else f"keys={list(mem.keys())}",
               time.perf_counter() - t)
    except Exception as exc:
        record(TITLE, "load_memory() returns dict with 6 categories", False,
               str(exc), time.perf_counter() - t)

    # format_memory_for_prompt({}) → ""
    t = time.perf_counter()
    try:
        result = mm.format_memory_for_prompt({})
        ok     = result == ""
        record(TITLE, "format_memory_for_prompt({}) returns empty string", ok,
               f"returned={result!r}", time.perf_counter() - t)
    except Exception as exc:
        record(TITLE, "format_memory_for_prompt({}) returns empty string", False,
               str(exc), time.perf_counter() - t)

    # format_memory_for_prompt(None) → ""
    t = time.perf_counter()
    try:
        result = mm.format_memory_for_prompt(None)
        ok     = result == ""
        record(TITLE, "format_memory_for_prompt(None) returns empty string", ok,
               f"returned={result!r}", time.perf_counter() - t)
    except Exception as exc:
        record(TITLE, "format_memory_for_prompt(None) returns empty string", False,
               str(exc), time.perf_counter() - t)

    # All public callables present
    for fn_name in ("update_memory", "save_memory", "remember", "forget", "forget_memory"):
        t = time.perf_counter()
        fn = getattr(mm, fn_name, None)
        ok = callable(fn)
        record(TITLE, f"{fn_name} is callable", ok,
               "" if ok else "attribute missing or not callable", time.perf_counter() - t)

    section_summary(TITLE, t0)


# ═════════════════════════════════════════════════════════════════════════════
# GROUP 8 — requirements.txt dependency check
# ═════════════════════════════════════════════════════════════════════════════

# PyPI name (lower) → Python import name
_PKG_MAP: dict[str, str] = {
    "sounddevice":            "sounddevice",
    "google-genai":           "google.genai",
    "pillow":                 "PIL",
    "requests":               "requests",
    "beautifulsoup4":         "bs4",
    "duckduckgo-search":      "duckduckgo_search",
    "playwright":             "playwright",
    "pyautogui":              "pyautogui",
    "pyperclip":              "pyperclip",
    "pygetwindow":            "pygetwindow",
    "opencv-python":          "cv2",
    "numpy":                  "numpy",
    "mss":                    "mss",
    "psutil":                 "psutil",
    "comtypes":               "comtypes",
    "pycaw":                  "pycaw",
    "win10toast":             "win10toast",
    "send2trash":             "send2trash",
    "youtube-transcript-api": "youtube_transcript_api",
    "pywinauto":              "pywinauto",
    "python-pptx":            "pptx",
    "pyqt6":                  "PyQt6",
    "ddgs":                   "ddgs",
    "python-docx":            "docx",
    "pdfplumber":             "pdfplumber",
    "pypdf":                  "pypdf",
    "pypdf2":                 "PyPDF2",
    "pandas":                 "pandas",
    "openpyxl":               "openpyxl",
    "pydub":                  "pydub",
    "audioop-lts":            "audioop",
}


# PyPI names this project has stopped importing.  They may still linger in
# requirements.txt until that file is cleaned up, so test_dependencies must not
# assert they are importable — the whole point is that nothing needs them.
#
#   google-generativeai: dead upstream.  memory/key_manager.py,
#   step1_validate_keys.py and the entire tests/ tree are on `google.genai`
#   now, so nothing in the project imports `google.generativeai` any more.
#   Listing it here keeps test_dependencies passing BOTH while the package is
#   still pinned in requirements.txt and after it is dropped.
_RETIRED_PKGS: frozenset[str] = frozenset({
    "google-generativeai",
})


def _parse_requirements(path: Path) -> list[str]:
    pkgs = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        line = line.split("#")[0]        # drop inline comments
        line = line.split(";")[0]        # drop environment markers (sys_platform, python_version)
        name = line.split("==")[0].split(">=")[0].split("<=")[0].split("[")[0].strip().lower()
        if name:
            pkgs.append(name)
    return pkgs


def test_dependencies() -> None:
    TITLE = "Dependency Check — requirements.txt"
    t0 = section(TITLE)

    req = PROJECT_ROOT / "requirements.txt"
    t = time.perf_counter()
    if not req.exists():
        record(TITLE, "requirements.txt exists", False, str(req), time.perf_counter() - t)
        section_summary(TITLE, t0)
        return
    record(TITLE, "requirements.txt exists", True, "", time.perf_counter() - t)

    seen: set[str] = set()
    for pkg in _parse_requirements(req):
        if pkg in seen:          # skip duplicates (e.g. Pillow listed twice)
            continue
        seen.add(pkg)
        if pkg in _RETIRED_PKGS:
            # Still pinned in requirements.txt, but no longer imported by any
            # project or test module — importing it here would only re-emit the
            # upstream deprecation warning for a package we deliberately dropped.
            record(TITLE, f"{pkg}  →  retired, not imported by the project", True,
                   "safe to remove from requirements.txt", 0.0)
            continue
        import_name = _PKG_MAP.get(pkg, pkg.replace("-", "_"))
        t = time.perf_counter()
        try:
            importlib.import_module(import_name)
            record(TITLE, f"{pkg}  →  import {import_name}", True, "", time.perf_counter() - t)
        except ImportError as exc:
            record(TITLE, f"{pkg}  →  import {import_name}", False,
                   str(exc), time.perf_counter() - t)
        except Exception as exc:
            record(TITLE, f"{pkg}  →  import {import_name}", False,
                   f"{type(exc).__name__}: {exc}", time.perf_counter() - t)

    section_summary(TITLE, t0)


# ═════════════════════════════════════════════════════════════════════════════
# GROUP 9 — BASE_DIR resolution (exact path match)
# ═════════════════════════════════════════════════════════════════════════════

_BASE_DIR_MODULES: list[tuple[str, Path]] = [
    ("memory.config_manager", PROJECT_ROOT / "memory" / "config_manager.py"),
    ("memory.memory_manager", PROJECT_ROOT / "memory" / "memory_manager.py"),
    ("agent.planner",         PROJECT_ROOT / "agent"  / "planner.py"),
    ("agent.executor",        PROJECT_ROOT / "agent"  / "executor.py"),
    ("agent.error_handler",   PROJECT_ROOT / "agent"  / "error_handler.py"),
]


def test_base_dir_resolution() -> None:
    TITLE = "BASE_DIR Resolution"
    t0 = section(TITLE)
    expected = PROJECT_ROOT.resolve()

    for mn, py in _BASE_DIR_MODULES:
        t = time.perf_counter()
        mod = sys.modules.get(mn)
        if mod is None:
            ok_i, err, mod = _load_file(mn, py)
            if not ok_i:
                record(TITLE, f"{mn} — BASE_DIR == project root", False,
                       f"Import failed: {err}", time.perf_counter() - t)
                continue

        bd = getattr(mod, "BASE_DIR", None)
        if bd is None:
            record(TITLE, f"{mn} — BASE_DIR == project root", False,
                   "BASE_DIR attribute missing", time.perf_counter() - t)
            continue

        actual = Path(bd).resolve()
        ok     = actual == expected
        record(TITLE, f"{mn} — BASE_DIR == project root", ok,
               f"got={actual}" if not ok else "", time.perf_counter() - t)

    # Bonus: all agent modules share the same API_CONFIG_PATH
    t = time.perf_counter()
    try:
        paths = []
        for mn in ("agent.executor", "agent.planner", "agent.error_handler"):
            mod = sys.modules.get(mn)
            if mod and hasattr(mod, "API_CONFIG_PATH"):
                paths.append(Path(mod.API_CONFIG_PATH).resolve())
        ok = len(set(str(p) for p in paths)) <= 1
        record(TITLE, "all agent modules share same API_CONFIG_PATH", ok,
               f"paths={paths}" if not ok else f"path={paths[0] if paths else 'n/a'}",
               time.perf_counter() - t)
    except Exception as exc:
        record(TITLE, "all agent modules share same API_CONFIG_PATH", False,
               str(exc), time.perf_counter() - t)

    section_summary(TITLE, t0)


# ═════════════════════════════════════════════════════════════════════════════
# GROUP 10 — core/prompt.txt
# ═════════════════════════════════════════════════════════════════════════════

def test_prompt_txt() -> None:
    TITLE = "core/prompt.txt"
    t0 = section(TITLE)
    p = PROJECT_ROOT / "core" / "prompt.txt"

    # Exists
    t = time.perf_counter()
    exists = p.exists()
    record(TITLE, "core/prompt.txt exists", exists,
           "" if exists else f"Not found: {p}", time.perf_counter() - t)
    if not exists:
        section_summary(TITLE, t0)
        return

    # Is a regular file
    t = time.perf_counter()
    is_f = p.is_file()
    record(TITLE, "core/prompt.txt is a regular file", is_f, "", time.perf_counter() - t)

    # Readable and non-empty
    t = time.perf_counter()
    try:
        content = p.read_text(encoding="utf-8")
        ok = len(content.strip()) > 0
        record(TITLE, "core/prompt.txt is readable and non-empty", ok,
               f"length={len(content)} chars  first 60: {content[:60]!r}",
               time.perf_counter() - t)
    except Exception as exc:
        record(TITLE, "core/prompt.txt is readable and non-empty", False,
               str(exc), time.perf_counter() - t)

    section_summary(TITLE, t0)


# ═════════════════════════════════════════════════════════════════════════════
# GROUP 11 — Enum correctness (ErrorDecision, TaskStatus, TaskPriority)
# ═════════════════════════════════════════════════════════════════════════════

def test_enums() -> None:
    TITLE = "Enum Correctness"
    t0 = section(TITLE)

    # ErrorDecision values
    t = time.perf_counter()
    try:
        from agent.error_handler import ErrorDecision
        expected = {"retry", "skip", "replan", "abort"}
        actual   = {m.value for m in ErrorDecision}
        ok = actual == expected
        record(TITLE, "ErrorDecision has correct 4 values", ok,
               f"actual={actual}", time.perf_counter() - t)
    except Exception as exc:
        record(TITLE, "ErrorDecision has correct 4 values", False,
               str(exc), time.perf_counter() - t)

    # TaskStatus values
    t = time.perf_counter()
    try:
        from agent.task_queue import TaskStatus
        expected = {"pending", "running", "completed", "failed", "cancelled"}
        actual   = {s.value for s in TaskStatus}
        ok = actual == expected
        record(TITLE, "TaskStatus has correct 5 values", ok,
               f"actual={actual}", time.perf_counter() - t)
    except Exception as exc:
        record(TITLE, "TaskStatus has correct 5 values", False,
               str(exc), time.perf_counter() - t)

    # TaskPriority ordering: HIGH < NORMAL < LOW (numerically)
    t = time.perf_counter()
    try:
        from agent.task_queue import TaskPriority
        ok = TaskPriority.HIGH.value < TaskPriority.NORMAL.value < TaskPriority.LOW.value
        record(TITLE, "TaskPriority.HIGH < NORMAL < LOW (numerically)", ok,
               f"HIGH={TaskPriority.HIGH.value} NORMAL={TaskPriority.NORMAL.value} "
               f"LOW={TaskPriority.LOW.value}",
               time.perf_counter() - t)
    except Exception as exc:
        record(TITLE, "TaskPriority.HIGH < NORMAL < LOW (numerically)", False,
               str(exc), time.perf_counter() - t)

    # AgentExecutor.MAX_REPLAN_ATTEMPTS == 2
    t = time.perf_counter()
    try:
        from agent.executor import AgentExecutor
        ok = AgentExecutor.MAX_REPLAN_ATTEMPTS == 2
        record(TITLE, "AgentExecutor.MAX_REPLAN_ATTEMPTS == 2", ok,
               f"got={AgentExecutor.MAX_REPLAN_ATTEMPTS!r}", time.perf_counter() - t)
    except Exception as exc:
        record(TITLE, "AgentExecutor.MAX_REPLAN_ATTEMPTS == 2", False,
               str(exc), time.perf_counter() - t)

    section_summary(TITLE, t0)


# ═════════════════════════════════════════════════════════════════════════════
# FINAL REPORT
# ═════════════════════════════════════════════════════════════════════════════

def _final_report(suite_elapsed: float) -> None:
    print("\n\n" + "═" * 72)
    print("  JARVIS — Import & Configuration Stress Test — FINAL REPORT")
    print("═" * 72)

    groups: dict[str, list[dict]] = {}
    for r in RESULTS:
        groups.setdefault(r["group"], []).append(r)

    for gname, gresults in groups.items():
        passed = sum(1 for r in gresults if r["status"] == "PASS")
        total  = len(gresults)
        gicon  = "✅" if passed == total else "⚠️ " if passed > 0 else "❌"
        print(f"\n  {gicon}  {gname}  ({passed}/{total})")
        for r in gresults:
            icon   = "    ✅" if r["status"] == "PASS" else "    ❌"
            timing = f"[{r['elapsed']*1000:.1f}ms]" if r["elapsed"] > 0 else ""
            det    = f"\n           ↳ {r['detail']}" if r["detail"] else ""
            print(f"      {icon} {r['status']}  {r['name']}  {timing}{det}")

    total_pass = sum(1 for r in RESULTS if r["status"] == "PASS")
    total_fail = sum(1 for r in RESULTS if r["status"] == "FAIL")
    total_all  = len(RESULTS)

    print("\n" + "─" * 72)
    print(f"  TOTAL : {total_all}   ✅ PASS : {total_pass}   ❌ FAIL : {total_fail}"
          f"   ⏱  {suite_elapsed*1000:.0f} ms")

    if total_fail == 0:
        print("  🎉  ALL TESTS PASSED — Jarvis is import-clean and config-ready.")
    else:
        print(f"  🚨  {total_fail} TEST(S) FAILED — details below:")
        for r in RESULTS:
            if r["status"] == "FAIL":
                print(f"\n    ❌  [{r['group']}]  {r['name']}")
                if r["detail"]:
                    print(f"        {r['detail']}")

    print("═" * 72 + "\n")
    sys.exit(1 if total_fail > 0 else 0)


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print()
    print("╔══════════════════════════════════════════════════════════════════════╗")
    print("║      JARVIS — Import & Configuration Stress Test  (v2)              ║")
    print(f"║      Python : {sys.version.split()[0]:<57}║")
    root_str = str(PROJECT_ROOT)
    print(f"║      Root   : {root_str[:57]:<57}║")
    print("╚══════════════════════════════════════════════════════════════════════╝")

    suite_start = time.perf_counter()

    test_actions_imports()         # Group  1
    test_agent_imports()           # Group  2
    test_memory_config_imports()   # Group  3
    test_ui_main_imports()         # Group  4
    test_config_loading()          # Group  5
    test_config_manager()          # Group  6
    test_memory_manager()          # Group  7
    test_dependencies()            # Group  8
    test_base_dir_resolution()     # Group  9
    test_prompt_txt()              # Group 10
    test_enums()                   # Group 11

    _final_report(time.perf_counter() - suite_start)
