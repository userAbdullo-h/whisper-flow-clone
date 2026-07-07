# FlowLocal

A private, fully local Wispr Flow clone for Windows. Hold a key, speak, release —
cleaned-up text appears at your cursor in **any** app. No cloud, no account, no
telemetry: audio is captured, transcribed, cleaned, and typed entirely on this machine.

## How it works (same 5-stage pipeline as Wispr Flow, minus the cloud)

| Stage | Wispr Flow | FlowLocal |
|---|---|---|
| Capture | mic behind global hotkey | `sounddevice`, persistent 16 kHz stream (`audio.py`) |
| Voice activity detection | Silero VAD | Silero VAD via faster-whisper (`transcriber.py`) |
| Transcription | cloud ASR | **local** Whisper via faster-whisper/CTranslate2, int8 (`transcriber.py`) |
| Cleanup | cloud LLM rewrite | local rule-based: fillers, stutters, spoken commands (`cleanup.py`) |
| Delivery | paste at cursor | clipboard paste + restore, or char typing (`inject.py`) |

## Setup

```
pip install -r requirements.txt
python -m flowlocal        # or double-click run.bat
```

First run downloads the Whisper model (~465 MB for `small`) from Hugging Face into
`~/.cache/huggingface` — that's the only network access, ever. After that it runs
fully offline. A microphone must be connected/enabled
(Windows Settings > Privacy & security > Microphone).

## Usage

- **Hold `right ctrl`** and speak; release to transcribe and insert at your cursor.
- **Press `F9`** for hands-free: toggles recording on/off.
- **Press `F10`** to switch dictation language (English ⇄ Uzbek by default).
- Voice commands: **"new line"** / **"new paragraph"** (en), **"yangi qator"** /
  **"yangi xatboshi"** (uz) insert line breaks.
- Fillers are stripped automatically: "um", "uh", ", you know," (en);
  "anaqa", "haligi" (uz).

## Languages

Each language gets its own Whisper model (loaded lazily on first use):

- **English** — stock Whisper `small`.
- **Uzbek** — [`aslon1213/whisper-small-uz-with-uzbekvoice-ct2`](https://huggingface.co/aslon1213/whisper-small-uz-with-uzbekvoice-ct2),
  a fine-tune trained on UzbekVoice — dramatically better than stock Whisper for
  Uzbek at the same size/speed. (That repo ships a wrong `preprocessor_config.json`;
  FlowLocal patches it automatically after download.)

Add more languages by adding entries to `"languages"` in `config.json` — any stock
size name or CTranslate2-converted Hugging Face repo works.

## Configuration — `config.json` (created on first run)

| Key | Default | Notes |
|---|---|---|
| `hold_key` | `"right ctrl"` | push-to-talk key (single key name) |
| `toggle_key` | `"f9"` | hands-free toggle |
| `language_key` | `"f10"` | cycles through `languages` |
| `active_language` | `"en"` | language active at startup |
| `languages` | en + uz | per-language `model` (size name or HF repo) and optional `feature_size` (80 for tiny..medium, 128 for large-v3/turbo) |
| `device` | `"cpu"` | `"cuda"` if you add an NVIDIA GPU |
| `compute_type` | `"int8"` | `"float16"` on GPU |
| `beam_size` | `1` | `5` = slightly more accurate, slower |
| `paste` | `true` | `false` = type character-by-character |
| `cleanup` | `true` | disable to get raw Whisper output |
| `sounds` | `true` | start/stop beeps |
| `input_device` | `null` | mic index or name substring (`python -m sounddevice` to list) |

## Privacy notes

- Audio never touches disk — it's held in RAM and discarded after transcription.
- Unlike Wispr Flow, there is no screen-context capture and nothing is uploaded.
- The clipboard is used briefly for text delivery and then restored.
