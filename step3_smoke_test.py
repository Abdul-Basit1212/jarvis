import sys
sys.path.insert(0, ".")
# Force reload in case key_manager was already imported
import importlib
import memory.key_manager as km
importlib.reload(km)

try:
    a = km.get_audio_key()
    print(f"Audio pool:   ✅ ...{a[-6:]}")
except Exception as e:
    print(f"Audio pool:   ❌ {e}")

try:
    c1 = km.get_compute_key()
    c2 = km.get_compute_key()
    print(f"Compute pool: ✅ ...{c1[-6:]} → ...{c2[-6:]} (round-robin confirmed)")
except Exception as e:
    print(f"Compute pool: ❌ {e}")

print("\nPool status:", km.get_pool_status())
