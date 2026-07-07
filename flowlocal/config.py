"""Configuration: loads config.json next to the package, creating it with defaults on first run."""
import json
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"

DEFAULTS = {
    # Key to hold while speaking. Must be a single key name understood by the
    # `keyboard` library, e.g. "right ctrl", "f8", "scroll lock".
    "hold_key": "right ctrl",
    # Key that toggles hands-free mode on/off (press once to start, again to stop).
    "toggle_key": "f9",
    # Whisper model: tiny | base | small | medium | large-v3. Bigger = more accurate, slower.
    "model": "small",
    # "cpu" or "cuda" (needs an NVIDIA GPU + CUDA libs).
    "device": "cpu",
    # int8 is the fast CPU path; use "float16" on GPU.
    "compute_type": "int8",
    # Force a language code like "en", or null for auto-detect.
    "language": "en",
    # 1 = greedy (fastest). 5 = Whisper default (slightly more accurate).
    "beam_size": 1,
    # Deliver text via clipboard paste (fast, reliable). If false, types char-by-char.
    "paste": True,
    # Strip filler words (um, uh, ...) and apply spoken commands like "new line".
    "cleanup": True,
    # Play short beeps when recording starts/stops.
    "sounds": True,
    # Ignore recordings shorter than this (accidental taps), in seconds.
    "min_duration": 0.3,
    # Microphone: null = system default (with auto-fallback), or a device
    # index / name substring. List devices with: python -m sounddevice
    "input_device": None,
}


def load() -> dict:
    cfg = dict(DEFAULTS)
    if CONFIG_PATH.exists():
        try:
            cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError) as e:
            print(f"[config] Could not read {CONFIG_PATH.name} ({e}); using defaults.")
    else:
        CONFIG_PATH.write_text(json.dumps(DEFAULTS, indent=2), encoding="utf-8")
        print(f"[config] Created default config at {CONFIG_PATH}")
    return cfg
