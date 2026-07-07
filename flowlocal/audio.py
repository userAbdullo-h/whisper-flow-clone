"""Microphone capture. Keeps a persistent input stream open and buffers
audio only while recording is armed, so start latency is near zero."""
import threading

import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16000  # what Whisper expects


class NoMicrophoneError(RuntimeError):
    pass


def _candidate_devices(preference):
    """Yield device indices to try, in order of preference.

    `preference` (from config "input_device") may be an index, a name
    substring, or None. With no preference: the system default first, then
    every input-capable device (WASAPI/MME/DirectSound before raw WDM-KS).
    """
    devices = sd.query_devices()
    if isinstance(preference, int):
        yield preference
        return
    if isinstance(preference, str) and preference.strip():
        matched = False
        for i, d in enumerate(devices):
            if d["max_input_channels"] > 0 and preference.lower() in d["name"].lower():
                matched = True
                yield i
        if not matched:
            raise NoMicrophoneError(f"No input device matching {preference!r} found.")
        return
    if sd.default.device[0] >= 0:
        yield None  # a real default exists, let PortAudio use it
    inputs = [(i, d) for i, d in enumerate(devices) if d["max_input_channels"] > 0]
    kernel_streaming = sd.query_hostapis()
    def is_wdmks(d):
        return "WDM-KS" in kernel_streaming[d["hostapi"]]["name"]
    for i, d in sorted(inputs, key=lambda x: is_wdmks(x[1])):
        yield i


class Recorder:
    def __init__(self, input_device=None):
        self._lock = threading.Lock()
        self._chunks: list[np.ndarray] = []
        self._recording = False
        self._stream = None
        errors = []
        for device in _candidate_devices(input_device):
            try:
                self._stream = sd.InputStream(
                    device=device,
                    samplerate=SAMPLE_RATE,
                    channels=1,
                    dtype="float32",
                    blocksize=int(SAMPLE_RATE * 0.05),  # 50 ms slices
                    callback=self._callback,
                )
                self._stream.start()
                name = "system default" if device is None else sd.query_devices(device)["name"]
                print(f"[audio] Recording from: {name}")
                break
            except sd.PortAudioError as e:
                errors.append(f"  device {device}: {e}")
                self._stream = None
        if self._stream is None:
            raise NoMicrophoneError(
                "Could not open any microphone:\n" + "\n".join(errors) + "\n"
                "Plug in / enable a mic (check Windows Settings > Privacy & security > "
                "Microphone), or set \"input_device\" in config.json to a device name or "
                "index; run `python -m sounddevice` to list devices."
            )

    def _callback(self, indata, frames, time_info, status):
        if self._recording:
            with self._lock:
                self._chunks.append(indata[:, 0].copy())

    def start(self):
        with self._lock:
            self._chunks = []
            self._recording = True

    def stop(self) -> np.ndarray:
        """Stop buffering and return the captured audio as float32 @ 16 kHz."""
        with self._lock:
            self._recording = False
            if not self._chunks:
                return np.zeros(0, dtype=np.float32)
            audio = np.concatenate(self._chunks)
            self._chunks = []
        return audio

    @property
    def recording(self) -> bool:
        return self._recording

    def close(self):
        self._stream.stop()
        self._stream.close()
