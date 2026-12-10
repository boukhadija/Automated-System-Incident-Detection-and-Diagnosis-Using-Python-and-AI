"""
anomaly.py
The burst detector (machine learning).

Idea: don't look at one line. Look at one MINUTE at a time.
  A normal minute:  mostly INFO, a few warnings, almost no errors.
  A burst minute:   lots of ERROR lines.

We give the model many normal minutes. It learns what "normal" looks like.
Then, for a new minute, it says: "normal" or "weird".

The model is an Isolation Forest. It tries to separate each point from
the others with random cuts. Weird points are easy to cut off (few cuts).
Normal points sit in a crowd and need many cuts.
"""

from pathlib import Path

import joblib
import pandas as pd

# The 2 numbers we measure for each minute.
# We use ratios (parts of the whole), not counts, so a busy minute
# with many lines doesn't look weird just because it's busy.
FEATURES = ["error_ratio", "warning_ratio"]


def minute_features(levels):
    """
    levels = list of log levels in one minute, like ["INFO", "ERROR", "INFO"]
    Returns the numbers the model looks at.
    """
    total = len(levels)
    errors = sum(1 for level in levels if level in ("ERROR", "CRITICAL"))
    warnings = sum(1 for level in levels if level == "WARNING")
    return {
        "total_lines": total,
        "error_count": errors,
        "warning_count": warnings,
        "error_ratio": errors / total if total else 0.0,
        "warning_ratio": warnings / total if total else 0.0,
    }


def load_model(model_path):
    """Load the trained model. If it isn't there yet, return None (rules still work)."""
    model_path = Path(model_path)
    if not model_path.exists():
        return None
    return joblib.load(model_path)


def is_unusual(model, features):
    """Ask the model about one minute. True = weird minute."""
    row = pd.DataFrame([features])[FEATURES]
    return model.predict(row)[0] == -1   # Isolation Forest says -1 for "weird"
