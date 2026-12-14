"""
Two-pool Gemini API key manager.

Pool A (AUDIO)   → main.py live voice session + screen_processor.py vision
Pool B (COMPUTE) → agent pipeline + all action modules

Config schema in config/api_keys.json:
{
  "gemini_api_key": "...",          # legacy single key — used as fallback for both pools
  "audio_keys": ["key1"],           # active audio keys (round-robin)
  "audio_keys_reserve": ["key2"],   # promoted automatically on 429
  "compute_keys": ["key3", "key4"], # active compute keys (round-robin)
  "compute_keys_reserve": ["key5"], # promoted automatically on 429
  "os_system": "windows"
}

When audio_keys / compute_keys arrays are absent or empty,
both pools fall back to gemini_api_key for backward compatibility.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
import sys


def _get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


_BASE_DIR   = _get_base_dir()
_CONFIG     = _BASE_DIR / "config" / "api_keys.json"
_LOCK       = threading.Lock()


def _load_raw() -> dict:
    try:
        return json.loads(_CONFIG.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_raw(data: dict) -> None:
    _CONFIG.write_text(json.dumps(data, indent=2), encoding="utf-8")


# ── Internal state ────────────────────────────────────────────────────────────

class _KeyPool:
    """Round-robin key pool with reserve promotion."""

    def __init__(self, pool_name: str):
        self.name    = pool_name          # "audio" or "compute"
        self._index  = 0
        self._keys: list[str]    = []
        self._reserve: list[str] = []

    def _active_key(self, config_key: str, reserve_key: str) -> None:
        """Reload from config (called under lock)."""
        raw = _load_raw()
        fallback = raw.get("gemini_api_key", "")
        self._keys    = [k for k in raw.get(config_key,  []) if k]
        self._reserve = [k for k in raw.get(reserve_key, []) if k]
        if not self._keys and fallback:
            self._keys = [fallback]

    def reload(self) -> None:
        if self.name == "audio":
            self._active_key("audio_keys", "audio_keys_reserve")
        else:
            self._active_key("compute_keys", "compute_keys_reserve")

    def get(self) -> str:
        with _LOCK:
            self.reload()
            if not self._keys:
                raise RuntimeError(
                    f"[KeyManager] No API keys available in the '{self.name}' pool. "
                    "Please add keys via the Jarvis UI or edit config/api_keys.json."
                )
            key = self._keys[self._index % len(self._keys)]
            self._index = (self._index + 1) % len(self._keys)
            return key

    def mark_exhausted(self, key: str) -> None:
        """Remove exhausted key; promote one reserve key if available."""
        with _LOCK:
            raw = _load_raw()
            config_key  = f"{self.name}_keys"
            reserve_key = f"{self.name}_keys_reserve"

            active  = raw.get(config_key,  [])
            reserve = raw.get(reserve_key, [])

            if key in active:
                active.remove(key)
                print(f"[KeyManager] ⚠️  '{self.name}' key exhausted: ...{key[-6:]}")

            if reserve:
                promoted = reserve.pop(0)
                active.append(promoted)
                print(f"[KeyManager] ✅ Promoted reserve key to '{self.name}' pool: ...{promoted[-6:]}")

            raw[config_key]  = active
            raw[reserve_key] = reserve
            _save_raw(raw)

            # Reset index if it's now out of bounds
            if active:
                self._index = self._index % len(active)
            else:
                self._index = 0
                # Hard fallback: use the single gemini_api_key if it exists
                fallback = raw.get("gemini_api_key", "")
                if fallback:
                    print(
                        f"[KeyManager] ⚠️  All '{self.name}' pool keys exhausted. "
                        "Falling back to gemini_api_key."
                    )


# ── Singletons ────────────────────────────────────────────────────────────────

_audio_pool   = _KeyPool("audio")
_compute_pool = _KeyPool("compute")


# ── Public API ────────────────────────────────────────────────────────────────

def get_audio_key() -> str:
    """Return the next active audio key (voice + screen/camera)."""
    return _audio_pool.get()


def get_compute_key() -> str:
    """Return the next active compute key (agent pipeline + action modules)."""
    return _compute_pool.get()


def mark_audio_exhausted(key: str) -> None:
    """Call when a 429/ResourceExhausted happens on an audio key."""
    _audio_pool.mark_exhausted(key)


def mark_compute_exhausted(key: str) -> None:
    """Call when a 429/ResourceExhausted happens on a compute key."""
    _compute_pool.mark_exhausted(key)


def get_pool_status() -> dict:
    """Return current pool status for UI display."""
    raw = _load_raw()
    fallback = raw.get("gemini_api_key", "")

    def _status(pool_name: str) -> dict:
        active  = raw.get(f"{pool_name}_keys",  [])
        reserve = raw.get(f"{pool_name}_keys_reserve", [])
        if not active and fallback:
            active = ["(using gemini_api_key)"]
        return {"active": len(active), "reserve": len(reserve)}

    return {
        "audio":   _status("audio"),
        "compute": _status("compute"),
    }


# ── Retry-aware generate helper ───────────────────────────────────────────────

def _is_rate_limit(exc: Exception) -> bool:
    """
    Return True if exception is a quota/rate-limit error.

    Works for both SDK generations:
      * google-generativeai (legacy): google.api_core.exceptions.ResourceExhausted
      * google-genai (modern):        google.genai.errors.ClientError(code=429)

    The modern SDK's APIError.__str__ renders as "429 RESOURCE_EXHAUSTED. {...}",
    so the substring scan below already covers it; the structured `.code` check is
    belt-and-braces in case that message format ever changes.
    """
    if getattr(exc, "code", None) == 429:
        return True
    msg = str(exc).lower()
    return any(x in msg for x in [
        "resource_exhausted", "resourceexhausted", "429",
        "quota", "rate limit", "rate_limit", "too many requests",
    ])


def _normalize_contents(prompt):
    """
    Back-compat shim for legacy google-generativeai inline-data parts.

    The legacy SDK accepted a bare {"mime_type": ..., "data": ...} dict as a part.
    The modern SDK rejects that shape with a pydantic ValidationError and wants it
    nested as {"inline_data": {"mime_type": ..., "data": ...}}.

    Only that exact legacy shape is rewritten; strings, PIL Images, types.Part
    objects and already-modern dicts pass through untouched.

    As of the file_processor.py audio fix there is no remaining in-repo caller
    that passes the legacy shape, so this is defensive only — keep it as a guard
    against a regression reintroducing the bare dict, not as load-bearing code.
    """
    def _fix(part):
        if isinstance(part, dict) and set(part) == {"mime_type", "data"}:
            return {"inline_data": {"mime_type": part["mime_type"], "data": part["data"]}}
        return part

    if isinstance(prompt, list):
        return [_fix(p) for p in prompt]
    return _fix(prompt)


def compute_generate(model_name: str, prompt, **kwargs):
    """
    Drop-in replacement for genai.GenerativeModel(model_name).generate_content(prompt).
    Automatically rotates to the next compute key on ResourceExhausted (429).

    Supports an optional `system_instruction` kwarg, forwarded via
    types.GenerateContentConfig, so the existing call sites that use system
    prompts continue to work unchanged.

    `prompt` may be a plain string or a list of parts (text, PIL Images, ...) —
    the modern SDK accepts both as `contents`.

    Thread-safety: each attempt builds its own Client, so the API key is never
    stored in process-global state. Two concurrent calls can no longer run under
    each other's credential, and a 429 is always attributed to the key that
    actually made the failing request.

    Usage:
        from memory.key_manager import compute_generate
        response = compute_generate("gemini-3.1-flash-lite", prompt)
        text = response.text
    """
    from google import genai as genai_new
    from google.genai import types as genai_types

    # Pop system_instruction — it belongs in `config`, not in the contents.
    system_instruction = kwargs.pop("system_instruction", None)

    config = kwargs.pop("config", None)
    if config is None and system_instruction:
        config = genai_types.GenerateContentConfig(system_instruction=system_instruction)

    contents = _normalize_contents(prompt)

    attempted: set[str] = set()
    last_err: Exception | None = None

    for _ in range(8):  # max 8 attempts — covers all active + reserve keys
        key = get_compute_key()
        if key in attempted:
            break  # cycled through all available keys
        attempted.add(key)

        try:
            client = genai_new.Client(api_key=key)
            return client.models.generate_content(
                model=model_name, contents=contents, config=config, **kwargs
            )
        except Exception as exc:
            if _is_rate_limit(exc):
                print(f"[KeyManager] 🔄 429 on compute key ...{key[-6:]}, rotating...")
                mark_compute_exhausted(key)
                last_err = exc
                continue
            raise  # non-quota errors bubble up immediately

    raise last_err or RuntimeError("[KeyManager] All compute pool keys exhausted.")


def audio_generate(client_or_model, prompt, **kwargs):
    """
    Thin wrapper for one-shot audio/vision calls (non-streaming).
    Rotates audio key on 429.

    Usage:
        from memory.key_manager import audio_generate
        response = audio_generate("gemini-3.5-flash", prompt)
    """
    from google import genai as genai_new

    attempted: set[str] = set()
    last_err: Exception | None = None

    for _ in range(4):
        key = get_audio_key()
        if key in attempted:
            break
        attempted.add(key)

        try:
            client = genai_new.Client(api_key=key)
            return client.models.generate_content(
                model=client_or_model, contents=prompt, **kwargs
            )
        except Exception as exc:
            if _is_rate_limit(exc):
                print(f"[KeyManager] 🔄 429 on audio key ...{key[-6:]}, rotating...")
                mark_audio_exhausted(key)
                last_err = exc
                continue
            raise

    raise last_err or RuntimeError("[KeyManager] All audio pool keys exhausted.")
