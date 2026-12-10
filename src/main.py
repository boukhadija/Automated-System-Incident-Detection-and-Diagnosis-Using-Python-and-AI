"""
main.py
The monitoring loop. It connects all the parts:

    collector -> parser -> detector (rules + burst model) -> classifier
              -> explainer -> storage -> alert

How to run (from the incident-detector folder):
    python src/main.py          keep watching (press Ctrl + C to stop)
    python src/main.py --once   check one time, then stop
"""

import argparse
import json
import time
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

import anomaly
import collector
import storage
from classifier import classify
from detector import detect
from explainer import rule_based_explanation
from parser import parse_line

ROOT = Path(__file__).resolve().parent.parent  # the incident-detector folder


def load_config():
    with open(ROOT / "config" / "config.json") as f:
        return json.load(f)


def record_parse_error(error_file, line, reason):
    """Write bad lines to a separate file, so we can look at them later."""
    error_file.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(error_file, "a") as f:
        f.write(f"{now} | {reason} | {line!r}\n")


def send_alert(record):
    """For now, an alert is a loud message in the terminal. (Email can come later.)"""
    print(f"  🚨 ALERT [{record['severity']}] {record['type']}: {record['message']}")
    print(f"     What to do: {record['action']}")


def save_incident(conn, record, window, stats):
    """
    Save one incident.
    Same problem already seen in the last few minutes? Just add +1 to its count.
    """
    since = record["timestamp"] - window
    existing_id = storage.find_recent(conn, record["type"], since)
    if existing_id is not None:
        storage.add_repeat(conn, existing_id, record["timestamp"])
        stats["repeats"] += 1
        return

    storage.add_incident(conn, record)
    stats["new"] += 1
    if record["severity"] == "High":
        send_alert(record)
        stats["alerts"] += 1


def check_bursts(conn, config, model, minutes, window, stats):
    """Ask the machine learning model about each minute: normal or weird?"""
    settings = config["anomaly"]
    for minute, levels in sorted(minutes.items()):
        if len(levels) < settings["min_lines_per_minute"]:
            continue  # too few lines to judge fairly

        features = anomaly.minute_features(levels)
        if not anomaly.is_unusual(model, features):
            continue

        record = {
            "timestamp": minute,
            "type": settings["name"],
            "severity": settings["severity"],
            "level": "MANY",
            "message": (
                f"{features['error_count']} errors and {features['warning_count']} warnings "
                f"in {features['total_lines']} lines ({features['error_ratio']:.0%} errors) "
                f"at {minute.strftime('%H:%M')}"
            ),
            "explanation": settings["explanation"],
            "action": settings["action"],
        }
        save_incident(conn, record, window, stats)


def run_cycle(config, conn, model=None, root=ROOT):
    """One check: read new lines, find problems, save them. Returns the counts."""
    start = time.perf_counter()

    log_file = root / config["log_file"]
    state_file = root / config["state_file"]
    error_file = root / config["parse_error_file"]
    window = timedelta(minutes=config["duplicate_window_minutes"])

    position = collector.load_position(state_file)
    lines, new_position = collector.read_new_lines(log_file, position)

    stats = {"lines": len(lines), "bad": 0, "new": 0, "repeats": 0, "alerts": 0}
    minutes = defaultdict(list)  # minute -> list of levels in that minute

    for line in lines:
        # 1. Check and split the line
        entry, error = parse_line(line)
        if error:
            record_parse_error(error_file, line, error)
            stats["bad"] += 1
            continue  # skip it and keep going (no crash)

        # Put the line's level in its minute "box" for the burst check
        minute = entry["timestamp"].replace(second=0)
        minutes[minute].append(entry["level"])

        # 2. Is it a known problem? (rules)
        incident = detect(entry, config["rules"])
        if incident is None:
            continue  # normal line

        # 3. How bad? What does it mean?
        severity = classify(incident, entry, config["unknown_error_severity"])
        explanation, action = rule_based_explanation(incident)

        record = {
            "timestamp": entry["timestamp"],
            "type": incident["type"],
            "severity": severity,
            "level": entry["level"],
            "message": entry["message"],
            "explanation": explanation,
            "action": action,
        }

        # 4. Save it (or count it as a repeat), and shout if it's serious
        save_incident(conn, record, window, stats)

    # 5. Burst check, one minute at a time (only if the model was trained)
    if model is not None:
        check_bursts(conn, config, model, minutes, window, stats)

    # 6. Move the bookmark, so we don't read these lines again
    collector.save_position(state_file, new_position)

    stats["seconds"] = time.perf_counter() - start
    now = datetime.now().strftime("%H:%M:%S")
    print(
        f"[{now}] lines: {stats['lines']} | bad: {stats['bad']} | "
        f"new incidents: {stats['new']} | repeats: {stats['repeats']} | "
        f"alerts: {stats['alerts']} | time: {stats['seconds']:.3f}s"
    )
    return stats


def main():
    arg_parser = argparse.ArgumentParser(description="Watch the log file for incidents.")
    arg_parser.add_argument("--once", action="store_true", help="check one time, then stop")
    args = arg_parser.parse_args()

    config = load_config()
    conn = storage.connect(ROOT / config["database"])
    interval = config["monitoring_interval_seconds"]

    model = anomaly.load_model(ROOT / config["anomaly"]["model_file"])
    if model is None:
        print("No burst model found. Run 'python src/train_model.py' to turn it on.")
        print("Rules still work without it.\n")

    print(f"Watching {config['log_file']} (every {interval} seconds). Press Ctrl + C to stop.")
    try:
        while True:
            run_cycle(config, conn, model)
            if args.once:
                break
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
