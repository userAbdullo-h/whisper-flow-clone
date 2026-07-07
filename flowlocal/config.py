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
    # Key that cycles the active dictation language.
    "language_key": "f10",
    # Which entry of "languages" is active at startup.
    "active_language": "en",
    # One Whisper model per language. "model" is a size name (tiny/base/small/
    # medium/large-v3) or a Hugging Face repo of a CTranslate2-converted model.
    # "feature_size" force-fixes the mel-bin count for repos with a broken
    # preprocessor_config.json (80 for tiny..medium, 128 for large-v3/turbo).
    "languages": {
        "en": {"model": "small"},
        "uz": {
            "model": "aslon1213/whisper-small-uz-with-uzbekvoice-ct2",
            "feature_size": 80,
        },
    },
    # "cpu" or "cuda" (needs an NVIDIA GPU + CUDA libs).
    "device": "cpu",
    # int8 is the fast CPU path; use "float16" on GPU.
    "compute_type": "int8",
    # 1 = greedy (fastest). 5 = Whisper default (slightly more accurate).
    "beam_size": 1,
    # Deliver text via clipboard paste (fast, reliable). If false, types char-by-char.
    "paste": True,
    # Strip filler words and apply spoken commands ("new line" / "yangi qator").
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
    cfg = json.loads(json.dumps(DEFAULTS))  # deep copy
    file_data = {}
    if CONFIG_PATH.exists():
        try:
            file_data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as e:
            print(f"[config] Could not read {CONFIG_PATH.name} ({e}); using defaults.")
    if file_data:
        migrated = _migrate(file_data)
        cfg.update(file_data)
        if migrated:
            CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
            print(f"[config] Migrated {CONFIG_PATH.name} to the multi-language format.")
    else:
        CONFIG_PATH.write_text(json.dumps(DEFAULTS, indent=2), encoding="utf-8")
        print(f"[config] Created default config at {CONFIG_PATH}")
    return cfg


def _migrate(file_data: dict) -> bool:
    """Upgrade a pre-multi-language config in place. Returns True if changed."""
    if "languages" in file_data:
        return False
    old_model = file_data.pop("model", None)
    file_data.pop("language", None)
    if old_model:
        langs = json.loads(json.dumps(DEFAULTS["languages"]))
        langs["en"]["model"] = old_model
        file_data["languages"] = langs
    return True
