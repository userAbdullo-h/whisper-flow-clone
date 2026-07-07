"""Transcript cleanup — the local stand-in for Wispr Flow's cloud LLM stage.

Rule-based and instant: strips filler words, collapses stutters, applies
spoken commands ("new line", "new paragraph"), and tidies whitespace and
capitalization. Deliberately conservative so it never rewrites your meaning.
"""
import re

_FILLERS = re.compile(
    r"\b(um+|uh+|erm+|hmm+|mhm+)\b[,.]?\s*",
    re.IGNORECASE,
)

# "I think we should, like, do it" -> "I think we should do it"
_COMMA_LIKE = re.compile(r",\s*(like|you know|I mean)\s*,\s*", re.IGNORECASE)

# Immediate word repetitions: "the the" -> "the"
_STUTTER = re.compile(r"\b(\w+)(\s+\1\b)+", re.IGNORECASE)

_COMMANDS = [
    (re.compile(r"\s*[,]?\s*\bnew paragraph\b[,.]?\s*", re.IGNORECASE), "\n\n"),
    (re.compile(r"\s*[,]?\s*\bnew line\b[,.]?\s*", re.IGNORECASE), "\n"),
]


def clean(text: str) -> str:
    text = _FILLERS.sub("", text)
    text = _COMMA_LIKE.sub(" ", text)
    text = _STUTTER.sub(r"\1", text)
    for pattern, repl in _COMMANDS:
        text = pattern.sub(repl, text)
    # Tidy whitespace (but keep the newlines commands produce).
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    text = text.strip()
    if text:
        text = text[0].upper() + text[1:]
    return text
