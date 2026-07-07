"""FlowLocal — private, fully local voice dictation.

Hold the hold-key and speak; release to transcribe and insert the text at
your cursor in any app. Or press the toggle key for hands-free start/stop.
"""
import threading
import time

import keyboard

from . import cleanup, config, inject
from .audio import SAMPLE_RATE, NoMicrophoneError, Recorder
from .transcriber import Transcriber


def _beep(freq: int, ms: int, enabled: bool):
    if not enabled:
        return
    try:
        import winsound
        threading.Thread(target=winsound.Beep, args=(freq, ms), daemon=True).start()
    except Exception:
        pass


class App:
    def __init__(self):
        self.cfg = config.load()
        self.recorder = Recorder(self.cfg.get("input_device"))
        self.transcriber = Transcriber(self.cfg)
        self._busy = threading.Lock()

    # -- recording control ------------------------------------------------
    def _start(self):
        if self.recorder.recording:
            return
        self.recorder.start()
        _beep(880, 70, self.cfg["sounds"])
        print("● recording... (release / toggle to finish)")

    def _stop_and_type(self):
        if not self.recorder.recording:
            return
        audio = self.recorder.stop()
        _beep(440, 70, self.cfg["sounds"])
        duration = len(audio) / SAMPLE_RATE
        if duration < self.cfg["min_duration"]:
            print(f"  (ignored {duration:.2f}s tap)")
            return
        threading.Thread(target=self._process, args=(audio, duration), daemon=True).start()

    def _process(self, audio, duration):
        with self._busy:
            t0 = time.perf_counter()
            text = self.transcriber.transcribe(audio)
            if self.cfg["cleanup"]:
                text = cleanup.clean(text)
            elapsed = time.perf_counter() - t0
            if not text:
                print(f"  (no speech detected, {duration:.1f}s audio)")
                return
            inject.insert(text + " ", paste=self.cfg["paste"])
            print(f"  → {text!r}  [{duration:.1f}s audio, {elapsed:.2f}s transcribe]")

    # -- main loop ---------------------------------------------------------
    def run(self):
        hold, toggle = self.cfg["hold_key"], self.cfg["toggle_key"]
        keyboard.on_press_key(hold, lambda e: self._start(), suppress=False)
        keyboard.on_release_key(hold, lambda e: self._stop_and_type(), suppress=False)

        def on_toggle():
            if self.recorder.recording:
                self._stop_and_type()
            else:
                self._start()

        keyboard.add_hotkey(toggle, on_toggle)

        print()
        print("FlowLocal is running — 100% on-device, nothing leaves this machine.")
        print(f"  hold [{hold}] to talk   |   press [{toggle}] for hands-free   |   Ctrl+C here to quit")
        print()
        try:
            keyboard.wait()  # block forever
        except KeyboardInterrupt:
            pass
        finally:
            self.recorder.close()
            print("bye.")


def main():
    try:
        App().run()
    except NoMicrophoneError as e:
        print(f"\n[error] {e}")
        raise SystemExit(1)
