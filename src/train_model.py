"""
train_model.py
Teaches the burst detector what a normal minute looks like, then tests it.

Steps:
  1. Make many fake minutes (normal days, days with some errors, and bursts)
     and save them to data/history.csv with the right answer (label).
  2. Train the model on NORMAL minutes only.
  3. Test it on minutes it has never seen, and print the score.
  4. Save the model to models/anomaly_model.joblib.

How to run (from the incident-detector folder):
    python src/train_model.py
"""

import random
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import IsolationForest

from anomaly import FEATURES, minute_features

ROOT = Path(__file__).resolve().parent.parent
HISTORY_FILE = ROOT / "data" / "history.csv"
MODEL_FILE = ROOT / "models" / "anomaly_model.joblib"

# Same chances as log_simulator.py
MODES = {
    #          INFO  WARNING ERROR
    "normal": (0.9,  0.1,    0.0),
    "error":  (0.8,  0.1,    0.1),
    "burst":  (0.3,  0.0,    0.7),
}


def fake_minute(mode, rng):
    """Make the log levels for one fake minute."""
    n_lines = rng.randint(10, 120)
    weights = MODES[mode]
    return rng.choices(["INFO", "WARNING", "ERROR"], weights=weights, k=n_lines)


def make_history(rng, minutes_per_mode=400):
    rows = []
    for mode in MODES:
        for _ in range(minutes_per_mode):
            row = minute_features(fake_minute(mode, rng))
            row["mode"] = mode
            row["label"] = "burst" if mode == "burst" else "normal"
            rows.append(row)
    data = pd.DataFrame(rows)
    return data.sample(frac=1, random_state=42).reset_index(drop=True)  # shuffle


def main():
    rng = random.Random(42)  # fixed seed = same results every time

    # 1. Make the history and save it
    history = make_history(rng)
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    history.to_csv(HISTORY_FILE, index=False)
    print(f"Saved {len(history)} labeled minutes to {HISTORY_FILE.relative_to(ROOT)}")

    # 2. Split: 70% to learn from, 30% kept hidden for the test
    cut = int(len(history) * 0.7)
    train, test = history.iloc[:cut], history.iloc[cut:]

    normal_train = train[train["label"] == "normal"]  # learn ONLY what normal looks like
    model = IsolationForest(n_estimators=100, contamination=0.01, random_state=42)
    model.fit(normal_train[FEATURES])

    # 3. Test on minutes the model has never seen
    predicted_burst = model.predict(test[FEATURES]) == -1
    actual_burst = test["label"] == "burst"

    correct = (predicted_burst == actual_burst).sum()
    false_alarms = (predicted_burst & ~actual_burst).sum()
    missed = (~predicted_burst & actual_burst).sum()
    n_normal = (~actual_burst).sum()
    n_burst = actual_burst.sum()

    print()
    print(f"Test minutes:          {len(test)}  ({n_normal} normal, {n_burst} bursts)")
    print(f"Accuracy:              {correct / len(test):.1%}")
    print(f"Bursts caught:         {n_burst - missed} of {n_burst}")
    print(f"False alarms:          {false_alarms} of {n_normal} normal minutes "
          f"({false_alarms / n_normal:.1%})")

    # 4. Save the model
    MODEL_FILE.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_FILE)
    print(f"\nSaved model to {MODEL_FILE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
