# reads only NEW lines
"""
collector.py
Reads only the NEW lines of the log file.

Think of a bookmark in a book: we remember where we stopped reading
(the "position"), and next time we start from there.
"""

import json
from pathlib import Path


def load_position(state_file):
    """Get the bookmark. If there is no bookmark yet, start at the beginning (0)."""
    state_file = Path(state_file)
    if not state_file.exists():
        return 0
    try:
        with open(state_file) as f:
            return json.load(f).get("position", 0)
    except (json.JSONDecodeError, OSError):
        return 0  # bookmark is broken, so start over


def save_position(state_file, position):
    """Save the bookmark so we remember it next time."""
    state_file = Path(state_file)
    state_file.parent.mkdir(parents=True, exist_ok=True)
    with open(state_file, "w") as f:
        json.dump({"position": position}, f)


def read_new_lines(log_file, position):
    """
    Read the lines after the bookmark.
    Returns: (list of new lines, new bookmark position)
    """
    log_file = Path(log_file)

    if not log_file.exists():
        return [], position  # no log file yet, nothing to read

    # If the file got smaller, someone emptied it or made a new one.
    # Our old bookmark points past the end, so start over.
    if log_file.stat().st_size < position:
        position = 0

    # "rb" = read bytes. The bookmark counts bytes, so this keeps the math exact.
    with open(log_file, "rb") as f:
        f.seek(position)          # jump to the bookmark
        raw_lines = f.readlines()

    lines = []
    for raw in raw_lines:
        # A line without "\n" at the end is still being written.
        # Don't read half a line. Leave it for next time.
        if not raw.endswith(b"\n"):
            break
        position += len(raw)
        lines.append(raw.decode("utf-8", errors="replace").rstrip("\r\n"))

    return lines, position
