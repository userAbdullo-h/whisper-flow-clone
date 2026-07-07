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
- Say **"new line"** or **"new paragraph"** while dictating to insert line breaks.
- Fillers ("um", "uh", ", you know,", ", like,") are stripped automatically.

## Configuration — `config.json` (created on first run)

| Key | Default | Notes |
|---|---|---|
| `hold_key` | `"right ctrl"` | push-to-talk key (single key name) |
| `toggle_key` | `"f9"` | hands-free toggle |
| `model` | `"small"` | `tiny`/`base` faster, `medium`/`large-v3` more accurate |
| `device` | `"cpu"` | `"cuda"` if you add an NVIDIA GPU |
| `compute_type` | `"int8"` | `"float16"` on GPU |
| `language` | `"en"` | `null` = auto-detect |
| `beam_size` | `1` | `5` = slightly more accurate, slower |
| `paste` | `true` | `false` = type character-by-character |
| `cleanup` | `true` | disable to get raw Whisper output |
| `sounds` | `true` | start/stop beeps |
| `input_device` | `null` | mic index or name substring (`python -m sounddevice` to list) |

## Privacy notes

- Audio never touches disk — it's held in RAM and discarded after transcription.
- Unlike Wispr Flow, there is no screen-context capture and nothing is uploaded.
- The clipboard is used briefly for text delivery and then restored.
