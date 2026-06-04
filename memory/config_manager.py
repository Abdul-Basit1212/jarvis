import json
import sys
from pathlib import Path

def get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent

BASE_DIR    = get_base_dir()
CONFIG_DIR  = BASE_DIR / "config"
CONFIG_FILE = CONFIG_DIR / "api_keys.json"

def ensure_config_dir() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

def config_exists() -> bool:
    return CONFIG_FILE.exists()

def save_api_keys(gemini_api_key: str) -> None:
    ensure_config_dir()

    data: dict = {}
    if CONFIG_FILE.exists():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            data = {}

    data["gemini_api_key"] = gemini_api_key.strip()

    CONFIG_FILE.write_text(
        json.dumps(data, indent=2),
        encoding="utf-8"
    )

def load_api_keys() -> dict:
    if not CONFIG_FILE.exists():
        return {}
    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"❌ Failed to load api_keys.json: {e}")
        return {}

def get_gemini_key() -> str | None:
    return load_api_keys().get("gemini_api_key")

def is_configured() -> bool:
    key = get_gemini_key()
    return bool(key and len(key) > 15)


def save_pool_keys(
    audio_keys: list[str] | None = None,
    audio_reserve: list[str] | None = None,
    compute_keys: list[str] | None = None,
    compute_reserve: list[str] | None = None,
) -> None:
    """Update pool key arrays in config. Pass None to leave a field unchanged."""
    ensure_config_dir()
    data = load_api_keys()
    if audio_keys      is not None:
        data["audio_keys"]            = [k.strip() for k in audio_keys      if k.strip()]
    if audio_reserve   is not None:
        data["audio_keys_reserve"]    = [k.strip() for k in audio_reserve   if k.strip()]
    if compute_keys    is not None:
        data["compute_keys"]          = [k.strip() for k in compute_keys    if k.strip()]
    if compute_reserve is not None:
        data["compute_keys_reserve"]  = [k.strip() for k in compute_reserve if k.strip()]
    CONFIG_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def get_pool_keys() -> dict:
    """Return pool key config (without exposing full key values — just counts)."""
    data = load_api_keys()
    return {
        "audio_keys":            data.get("audio_keys", []),
        "audio_keys_reserve":    data.get("audio_keys_reserve", []),
        "compute_keys":          data.get("compute_keys", []),
        "compute_keys_reserve":  data.get("compute_keys_reserve", []),
    }