"""Local speech-to-text via faster-whisper (CTranslate2).

The model is downloaded from Hugging Face once on first use and cached in
~/.cache/huggingface; after that everything runs fully offline. Silero VAD
(bundled with faster-whisper) trims silence before decoding.
"""
import numpy as np
from faster_whisper import WhisperModel


class Transcriber:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        print(f"[model] Loading whisper '{cfg['model']}' on {cfg['device']} ({cfg['compute_type']})...")
        self.model = WhisperModel(
            cfg["model"], device=cfg["device"], compute_type=cfg["compute_type"]
        )
        # Warm up so the first real dictation isn't slow.
        self.model.transcribe(np.zeros(16000, dtype=np.float32), beam_size=1)
        print("[model] Ready.")

    def transcribe(self, audio: np.ndarray) -> str:
        segments, _info = self.model.transcribe(
            audio,
            language=self.cfg.get("language") or None,
            beam_size=self.cfg.get("beam_size", 1),
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 300},
            condition_on_previous_text=False,
        )
        return " ".join(seg.text.strip() for seg in segments).strip()
