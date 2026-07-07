"""Transcript cleanup — the local stand-in for Wispr Flow's cloud LLM stage.

Rule-based and instant: strips filler words, collapses stutters, applies
spoken commands ("new line" / "yangi qator"), and tidies whitespace and
capitalization. Deliberately conservative so it never rewrites your meaning.
Rules are per-language; structural fixes are shared.
"""
import re

_RULES = {
    "en": {
        "fillers": [
            re.compile(r"\b(um+|uh+|erm+|hmm+|mhm+)\b[,.]?\s*", re.IGNORECASE),
            # "I think we should, like, do it" -> "I think we should do it"
            re.compile(r",\s*(like|you know|I mean)\s*,\s*", re.IGNORECASE),
        ],
        "commands": [
            (re.compile(r"\s*[,]?\s*\bnew paragraph\b[,.]?\s*", re.IGNORECASE), "\n\n"),
            (re.compile(r"\s*[,]?\s*\bnew line\b[,.]?\s*", re.IGNORECASE), "\n"),
        ],
    },
    "uz": {
        # Conservative: only unambiguous hesitation words.
        "fillers": [
            re.compile(r"\b(anaqa|haligi)\b[,.]?\s*", re.IGNORECASE),
        ],
        "commands": [
            (re.compile(r"\s*[,]?\s*\byangi (xatboshi|abzats|paragraf)\b[,.]?\s*", re.IGNORECASE), "\n\n"),
            (re.compile(r"\s*[,]?\s*\byangi qator\b[,.]?\s*", re.IGNORECASE), "\n"),
        ],
    },
}

# Immediate word repetitions: "the the" -> "the" (any language)
_STUTTER = re.compile(r"\b(\w+)(\s+\1\b)+", re.IGNORECASE)


def clean(text: str, lang: str = "en") -> str:
    rules = _RULES.get(lang, {})
    for pattern in rules.get("fillers", []):
        text = pattern.sub(" ", text)
    text = _STUTTER.sub(r"\1", text)
    for pattern, repl in rules.get("commands", []):
        text = pattern.sub(repl, text)
    # Tidy whitespace (but keep the newlines commands produce).
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    text = re.sub(r"\s+([,.!?])", r"\1", text)
    text = text.strip()
    if text:
        text = text[0].upper() + text[1:]
    return text
