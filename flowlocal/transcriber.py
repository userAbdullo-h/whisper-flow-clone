"""Local speech-to-text via faster-whisper (CTranslate2).

Models are downloaded from Hugging Face once on first use and cached in
~/.cache/huggingface; after that everything runs fully offline. Silero VAD
(bundled with faster-whisper) trims silence before decoding.

Supports both stock Whisper sizes ("small") and fine-tuned CTranslate2 repos
("user/whisper-xx-ct2"), e.g. the Uzbek fine-tune used by default for "uz".
"""
import json
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel


def _resolve_model(spec: dict) -> str:
    """Turn a model spec into something WhisperModel can load.

    For Hugging Face repos, download the snapshot and — if the spec pins a
    "feature_size" — repair the repo's preprocessor_config.json, since some
    community CT2 conversions ship one with the wrong mel-bin count.
    """
    name = spec["model"]
    if "/" not in name:
        return name  # stock size name; faster-whisper handles the download
    from huggingface_hub import snapshot_download

    path = Path(snapshot_download(name))
    feature_size = spec.get("feature_size")
    if feature_size:
        pp = path / "preprocessor_config.json"
        raw = pp.read_bytes() if pp.exists() else b""
        needs_rewrite = raw.startswith(b"\xef\xbb\xbf")  # BOM breaks faster-whisper
        try:
            data = json.loads(raw.decode("utf-8-sig")) if raw else {}
        except (json.JSONDecodeError, UnicodeDecodeError):
            data, needs_rewrite = {}, True
        if needs_rewrite or data.get("feature_size") != feature_size:
            data["feature_size"] = feature_size
            pp.write_text(json.dumps(data, indent=2), encoding="utf-8")
            print(f"[model] Patched {name} preprocessor_config.json "
                  f"(feature_size={feature_size})")
    return str(path)


class Transcriber:
    def __init__(self, lang: str, spec: dict, cfg: dict):
        self.lang = lang
        self.cfg = cfg
        print(f"[model] Loading '{spec['model']}' for [{lang}] "
              f"on {cfg['device']} ({cfg['compute_type']})...")
        self.model = WhisperModel(
            _resolve_model(spec), device=cfg["device"], compute_type=cfg["compute_type"]
        )
        # Warm up so the first real dictation isn't slow.
        self.model.transcribe(np.zeros(16000, dtype=np.float32), beam_size=1)
        print(f"[model] [{lang}] ready.")

    def transcribe(self, audio: np.ndarray) -> str:
        segments, _info = self.model.transcribe(
            audio,
            language=None if self.lang == "auto" else self.lang,
            beam_size=self.cfg.get("beam_size", 1),
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 300},
            condition_on_previous_text=False,
        )
        return " ".join(seg.text.strip() for seg in segments).strip()
