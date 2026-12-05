# Automated System Incident Detection and Diagnosis Using Python and AI

A Python project that watches app logs, finds problems, and explains them in plain English.
**Course:** Automation Engineering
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

## Log simulator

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

## Progress

- [x] Project setup
- [x] Log simulator
- [ ] Collector and parser
- [ ] Detection and severity
- [ ] Database
- [ ] Machine learning
- [ ] AI explanations
- [ ] Dashboard
- [ ] Tests