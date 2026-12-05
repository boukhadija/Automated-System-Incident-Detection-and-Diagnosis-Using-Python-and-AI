# fake app that writes logs

"""
log_simulator.py
A fake app that writes log lines, so the rest of the project has something to watch.

How to run (from the incident-detector folder):
    python src/log_simulator.py --mode normal --count 50
    python src/log_simulator.py --mode error  --count 50
    python src/log_simulator.py --mode burst  --count 50
    python src/log_simulator.py --mode broken --count 50
    python src/log_simulator.py --mode error  --count 100 --delay 1   (1 line per second)
"""

import argparse
import logging
import random
import time
from pathlib import Path

# ---------------------------------------------------------------
# 1. where the log file lives
#    __file__ = this file (src/log_simulator.py)
#    .parent.parent = go up two folders -> incident-detector/
# ---------------------------------------------------------------
LOG_FILE = Path(__file__).resolve().parent.parent / "data" / "logs" / "app.log"

# ---------------------------------------------------------------
# 2. WHAT the fake app can say
# ---------------------------------------------------------------
NORMAL_MESSAGES = [
    "User login successful",
    "Page loaded in 120 ms",
    "Order created",
    "Cache refreshed",
    "Health check OK",
]

WARNING_MESSAGES = [
    "Slow response time: 2300 ms",
    "Memory usage at 85%",
    "Retrying request to payment service",
]

ERROR_MESSAGES = [
    "Database connection timeout",
    "Disk space low",
    "Payment service unavailable",
    "Authentication failed for user admin",
]

# Bad lines on purpose, to test that the parser doesn't crash (Test Case 4)
BROKEN_LINES = [
    "this line has no timestamp",
    "2026-13-45 99:99:99 ERROR bad date",
    "",
    "2026-12-05 10:00:00",
]


# ---------------------------------------------------------------
# 3. the "pen" that writes nice log lines
#    Format: 2026-12-05 14:32:10 ERROR Database connection timeout
# ---------------------------------------------------------------
def make_logger():
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)  # make the folder if missing

    logger = logging.getLogger("sample_app")
    logger.setLevel(logging.INFO)

    handler = logging.FileHandler(LOG_FILE)  # "write to this file" (adds to the end)
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s %(levelname)s %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    logger.addHandler(handler)
    return logger


def write_broken_line():
    # The logger always writes a correct line, so for broken lines
    # we open the file ourselves and write junk.
    with open(LOG_FILE, "a") as f:
        f.write(random.choice(BROKEN_LINES) + "\n")


# ---------------------------------------------------------------
# 4. write ONE line, depending on the mode
#    random.random() gives a number from 0 to 1, like rolling dice
# ---------------------------------------------------------------
def write_one(logger, mode):
    roll = random.random()

    if mode == "normal":          # a calm day: 90% info, 10% warnings
        if roll < 0.9:
            logger.info(random.choice(NORMAL_MESSAGES))
        else:
            logger.warning(random.choice(WARNING_MESSAGES))

    elif mode == "error":         # a normal day with a few known errors
        if roll < 0.8:
            logger.info(random.choice(NORMAL_MESSAGES))
        elif roll < 0.9:
            logger.warning(random.choice(WARNING_MESSAGES))
        else:
            logger.error(random.choice(ERROR_MESSAGES))

    elif mode == "burst":         # something is very wrong: 70% errors
        if roll < 0.3:
            logger.info(random.choice(NORMAL_MESSAGES))
        else:
            logger.error(random.choice(ERROR_MESSAGES))

    elif mode == "broken":        # some lines are junk
        if roll < 0.7:
            logger.info(random.choice(NORMAL_MESSAGES))
        else:
            write_broken_line()


# ---------------------------------------------------------------
# 5. read the options you type, then write the lines
# ---------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Fake app that writes logs.")
    parser.add_argument("--mode", choices=["normal", "error", "burst", "broken"], default="normal")
    parser.add_argument("--count", type=int, default=100, help="how many lines to write")
    parser.add_argument("--delay", type=float, default=0.0, help="seconds to wait between lines")
    args = parser.parse_args()

    logger = make_logger()

    for _ in range(args.count):
        write_one(logger, args.mode)
        time.sleep(args.delay)

    print(f"Wrote {args.count} lines in '{args.mode}' mode to {LOG_FILE}")


if __name__ == "__main__":
    main()