# the monitoring loop
"""
main.py
The monitoring loop. It connects all the parts:

    collector -> parser -> detector -> classifier -> explainer -> storage -> alert

How to run (from the incident-detector folder):
    python src/main.py          keep watching (press Ctrl + C to stop)
    python src/main.py --once   check one time, then stop
"""

import argparse
import json
import time
from datetime import datetime, timedelta
from pathlib import Path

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


def run_cycle(config, conn):
    """One check: read new lines, find problems, save them."""
    log_file = ROOT / config["log_file"]
    state_file = ROOT / config["state_file"]
    error_file = ROOT / config["parse_error_file"]
    window = timedelta(minutes=config["duplicate_window_minutes"])

    position = collector.load_position(state_file)
    lines, new_position = collector.read_new_lines(log_file, position)

    stats = {"lines": len(lines), "bad": 0, "new": 0, "repeats": 0, "alerts": 0}

    for line in lines:
        # 1. Check and split the line
        entry, error = parse_line(line)
        if error:
            record_parse_error(error_file, line, error)
            stats["bad"] += 1
            continue  # skip it and keep going (no crash)

        # 2. Is it a problem?
        incident = detect(entry, config["rules"])
        if incident is None:
            continue  # normal line

        # 3. Same problem already seen in the last few minutes? Just count it.
        since = entry["timestamp"] - window
        existing_id = storage.find_recent(conn, incident["type"], since)
        if existing_id is not None:
            storage.add_repeat(conn, existing_id, entry["timestamp"])
            stats["repeats"] += 1
            continue

        # 4. New problem: how bad? what does it mean?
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

        # 5. Save it, and shout if it's serious
        storage.add_incident(conn, record)
        stats["new"] += 1
        if severity == "High":
            send_alert(record)
            stats["alerts"] += 1

    # 6. Move the bookmark, so we don't read these lines again
    collector.save_position(state_file, new_position)

    now = datetime.now().strftime("%H:%M:%S")
    print(
        f"[{now}] lines: {stats['lines']} | bad: {stats['bad']} | "
        f"new incidents: {stats['new']} | repeats: {stats['repeats']} | alerts: {stats['alerts']}"
    )


def main():
    arg_parser = argparse.ArgumentParser(description="Watch the log file for incidents.")
    arg_parser.add_argument("--once", action="store_true", help="check one time, then stop")
    args = arg_parser.parse_args()

    config = load_config()
    conn = storage.connect(ROOT / config["database"])
    interval = config["monitoring_interval_seconds"]

    print(f"Watching {config['log_file']} (every {interval} seconds). Press Ctrl + C to stop.")
    try:
        while True:
            run_cycle(config, conn)
            if args.once:
                break
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
