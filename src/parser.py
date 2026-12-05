# cleans, validates, extracts fields
"""
parser.py
Checks each log line and splits it into pieces.

    "2026-12-05 14:32:10 ERROR Database connection timeout"
            |                  |              |
        timestamp            level         message
"""

import re
from datetime import datetime

# The shape a good line must have:
#   date and time, then a level word, then the message
LOG_PATTERN = re.compile(
    r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\s+"   # timestamp
    r"(DEBUG|INFO|WARNING|ERROR|CRITICAL)\s+"        # level
    r"(.+)$"                                          # message
)


def parse_line(line):
    """
    Returns (entry, error).
      Good line -> (dict with timestamp, level, message), None
      Bad line  -> None, "reason why it's bad"
    """
    line = line.strip()  # remove extra spaces at the start and end

    if not line:
        return None, "empty line"

    match = LOG_PATTERN.match(line)
    if not match:
        return None, "wrong format"

    time_text, level, message = match.groups()

    # The shape can look right but the date can still be fake (month 13, hour 99...)
    try:
        timestamp = datetime.strptime(time_text, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None, "bad date or time"

    return {
        "timestamp": timestamp,
        "level": level,
        "message": message.strip(),
    }, None