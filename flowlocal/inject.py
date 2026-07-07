"""Deliver text at the cursor of whatever app has focus.

Default method: put text on the clipboard, send Ctrl+V, then restore the
previous clipboard contents. This is what Wispr Flow does — it's fast and
handles unicode/newlines everywhere. Fallback: character-by-character typing.
"""
import time

import keyboard
import pyperclip


def insert(text: str, paste: bool = True):
    if not text:
        return
    if paste:
        try:
            previous = pyperclip.paste()
        except pyperclip.PyperclipException:
            previous = None
        pyperclip.copy(text)
        time.sleep(0.05)  # let the clipboard settle before pasting
        keyboard.send("ctrl+v")
        if previous is not None:
            # Restore the user's clipboard after the target app has read ours.
            time.sleep(0.3)
            pyperclip.copy(previous)
    else:
        keyboard.write(text, delay=0.005)
