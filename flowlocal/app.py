"""FlowLocal — private, fully local voice dictation.

Hold the hold-key and speak; release to transcribe and insert the text at
your cursor in any app. Press the toggle key for hands-free start/stop, and
the language key to switch dictation language (each language has its own
Whisper model, loaded on first use).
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
        self.languages = list(self.cfg["languages"])
        self.active = self.cfg.get("active_language", self.languages[0])
        if self.active not in self.languages:
            self.active = self.languages[0]
        self._transcribers: dict[str, Transcriber] = {}
        self._busy = threading.Lock()
        self._get_transcriber(self.active)  # warm the startup language

    def _get_transcriber(self, lang: str) -> Transcriber:
        if lang not in self._transcribers:
            self._transcribers[lang] = Transcriber(
                lang, self.cfg["languages"][lang], self.cfg
            )
        return self._transcribers[lang]

    # -- recording control ------------------------------------------------
    def _start(self):
        if self.recorder.recording:
            return
        self.recorder.start()
        _beep(880, 70, self.cfg["sounds"])
        print(f"● recording [{self.active}]... (release / toggle to finish)")

    def _stop_and_type(self):
        if not self.recorder.recording:
            return
        audio = self.recorder.stop()
        _beep(440, 70, self.cfg["sounds"])
        duration = len(audio) / SAMPLE_RATE
        if duration < self.cfg["min_duration"]:
            print(f"  (ignored {duration:.2f}s tap)")
            return
        lang = self.active  # capture now; user may switch while we process
        threading.Thread(
            target=self._process, args=(audio, duration, lang), daemon=True
        ).start()

    def _process(self, audio, duration, lang):
        with self._busy:
            t0 = time.perf_counter()
            text = self._get_transcriber(lang).transcribe(audio)
            if self.cfg["cleanup"]:
                text = cleanup.clean(text, lang)
            elapsed = time.perf_counter() - t0
            if not text:
                print(f"  (no speech detected, {duration:.1f}s audio)")
                return
            inject.insert(text + " ", paste=self.cfg["paste"])
            print(f"  [{lang}] → {text!r}  [{duration:.1f}s audio, {elapsed:.2f}s transcribe]")

    def _switch_language(self):
        i = self.languages.index(self.active)
        self.active = self.languages[(i + 1) % len(self.languages)]
        _beep(660, 120, self.cfg["sounds"])
        print(f"◆ language: [{self.active}]")
        # Load the model in the background so the first dictation isn't slow.
        threading.Thread(
            target=self._get_transcriber, args=(self.active,), daemon=True
        ).start()

    # -- main loop ---------------------------------------------------------
    def run(self):
        hold, toggle = self.cfg["hold_key"], self.cfg["toggle_key"]
        lang_key = self.cfg["language_key"]
        keyboard.on_press_key(hold, lambda e: self._start(), suppress=False)
        keyboard.on_release_key(hold, lambda e: self._stop_and_type(), suppress=False)

        def on_toggle():
            if self.recorder.recording:
                self._stop_and_type()
            else:
                self._start()

        keyboard.add_hotkey(toggle, on_toggle)
        if len(self.languages) > 1:
            keyboard.add_hotkey(lang_key, self._switch_language)

        print()
        print("FlowLocal is running — 100% on-device, nothing leaves this machine.")
        print(f"  hold [{hold}] to talk  |  [{toggle}] hands-free  |  "
              f"[{lang_key}] language ({'/'.join(self.languages)}, now [{self.active}])")
        print("  Ctrl+C here to quit")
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
