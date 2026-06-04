import json
from pathlib import Path

# Load passing keys from Step 1
with open("validation_results.json", "r") as f:
    data = json.load(f)
    passing = data["passing"]

config_path = Path("config/api_keys.json")
existing = json.loads(config_path.read_text(encoding="utf-8"))

# Clear old single key, populate pools
existing["gemini_api_key"] = ""  # cleared — pools are now primary
existing["audio_keys"] = [passing[0]] if len(passing) > 0 else []
existing["audio_keys_reserve"] = [passing[1]] if len(passing) > 1 else []
existing["compute_keys"] = [k for k in passing[2:4] if k]
existing["compute_keys_reserve"] = [k for k in passing[4:6] if k]

config_path.write_text(json.dumps(existing, indent=2), encoding="utf-8")
print("Config written.")
print(f"  audio_keys:           {len(existing['audio_keys'])} key(s)")
print(f"  audio_keys_reserve:   {len(existing['audio_keys_reserve'])} key(s)")
print(f"  compute_keys:         {len(existing['compute_keys'])} key(s)")
print(f"  compute_keys_reserve: {len(existing['compute_keys_reserve'])} key(s)")
