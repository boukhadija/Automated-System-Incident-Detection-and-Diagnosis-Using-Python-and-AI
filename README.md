# Automated System Incident Detection and Diagnosis Using Python and AI


A Python project that watches app logs, finds problems, and explains them in plain English.

**Author:** Khadija Boudalaa
**Status:** 🚧 In progress

## Setup

```bash
git clone https://github.com/boukhadija/Automated-System-Incident-Detection-and-Diagnosis-Using-Python-and-AI.git
cd Automated-System-Incident-Detection-and-Diagnosis-Using-Python-and-AI
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 1. Make test logs

A fake app that writes test logs to `data/logs/app.log`.

```bash
python src/log_simulator.py --mode normal --count 50
```

| Mode | What it does |
|---|---|
| `normal` | Mostly normal lines, a few warnings |
| `error` | Some known errors mixed in |
| `burst` | Lots of errors (about 70%) |
| `broken` | Some bad lines, to test error handling |

Options: `--count` (how many lines), `--delay` (seconds between lines)

Example line:

```
2026-12-05 14:32:10 ERROR Database connection timeout
```

## 2. Run the monitor

```bash
python src/main.py --once    # check one time
python src/main.py           # keep watching every 30 seconds (Ctrl + C to stop)
```

What it does with each new line:

1. Checks the line is valid (bad lines go to `data/logs/parse_errors.log`)
2. Looks for known problems (rules in `config/config.json`)
3. Gives a severity: Low, Medium, or High
4. Groups repeats of the same problem within 5 minutes
5. Saves incidents to `data/incidents.db`
6. Shows an alert for High severity

## 3. See saved incidents

```bash
sqlite3 -header -column data/incidents.db "SELECT id, incident_type, severity, count, last_seen FROM incidents;"
```

## Progress

- [x] Project setup
- [x] Log simulator
- [x] Collector and parser
- [x] Detection and severity
- [x] Database
- [x] Monitoring loop
- [ ] Machine learning
- [ ] AI explanations
- [ ] Dashboard
- [ ] Tests