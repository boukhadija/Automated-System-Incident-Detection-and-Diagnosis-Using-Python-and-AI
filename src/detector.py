# rules + anomaly model
"""
detector.py
Decides if a log line is a problem (an "incident").

Right now: rules (a list of known problems in config.json).
Later (Day 9-10): machine learning to spot unusual patterns.
"""


def match_rule(entry, rules):
    """Look for a known problem in the message. Return the rule, or None."""
    message = entry["message"].lower()  # lowercase so "Disk" and "disk" both match
    for rule in rules:
        if rule["pattern"] in message:
            return rule
    return None


def detect(entry, rules):
    """
    Returns an incident (dict) if this line is a problem, or None if it's fine.
    """
    rule = match_rule(entry, rules)

    if rule is not None:
        return {"type": rule["name"], "rule": rule}

    # Not a known problem, but the app still said ERROR. Don't ignore it.
    if entry["level"] in ("ERROR", "CRITICAL"):
        return {"type": "Unknown Error", "rule": None}

    return None  # normal line, nothing to do