"""
tests/test_cases.py
The 6 test cases from the proposal, checked by the computer.

How to run (from the incident-detector folder):
    pytest -v

Each test makes its own tiny, private project folder (tmp_path),
writes a few log lines, runs ONE monitoring cycle, and checks the result.
Your real log file and database are never touched.
"""

import json
from pathlib import Path

import pytest

import anomaly
import storage
from main import run_cycle

ROOT = Path(__file__).resolve().parent.parent
REAL_CONFIG = json.loads((ROOT / "config" / "config.json").read_text())
MODEL = anomaly.load_model(ROOT / REAL_CONFIG["anomaly"]["model_file"])


# ---------- helpers ----------

@pytest.fixture
def project(tmp_path):
    """A fresh, empty project folder for one test."""
    conn = storage.connect(tmp_path / REAL_CONFIG["database"])
    yield tmp_path, conn
    conn.close()


def write_log(folder, lines):
    log_file = folder / REAL_CONFIG["log_file"]
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with open(log_file, "a") as f:
        for line in lines:
            f.write(line + "\n")


def run(folder, conn, model=None):
    return run_cycle(REAL_CONFIG, conn, model, root=folder)


def incidents(conn):
    rows = conn.execute("SELECT incident_type, severity, count, explanation, action FROM incidents")
    return [
        {"type": r[0], "severity": r[1], "count": r[2], "explanation": r[3], "action": r[4]}
        for r in rows
    ]


# ---------- the 6 test cases ----------

def test_1_normal_activity_makes_no_alert(project):
    folder, conn = project
    write_log(folder, [f"2026-12-14 10:00:{i:02d} INFO User login successful" for i in range(50)])

    stats = run(folder, conn, MODEL)

    assert stats["alerts"] == 0
    assert incidents(conn) == []


def test_2_known_error_is_found_with_right_severity(project):
    folder, conn = project
    write_log(folder, ["2026-12-14 10:00:00 ERROR Database connection timeout"])

    run(folder, conn)

    found = incidents(conn)
    assert len(found) == 1
    assert found[0]["type"] == "Database Connection Timeout"
    assert found[0]["severity"] == "High"


@pytest.mark.skipif(MODEL is None, reason="run 'python src/train_model.py' first")
def test_3_error_burst_is_flagged_by_the_model(project):
    folder, conn = project
    # One minute: 30 normal lines + 70 error lines that match NO rule,
    # so only the machine learning model can catch them as a group.
    lines = [f"2026-12-14 10:05:{i % 60:02d} INFO Order created" for i in range(30)]
    lines += [f"2026-12-14 10:05:{i % 60:02d} ERROR Worker {i} crashed" for i in range(70)]
    write_log(folder, lines)

    run(folder, conn, MODEL)

    types = [i["type"] for i in incidents(conn)]
    assert "Unusual Activity Burst" in types


def test_4_bad_lines_are_skipped_without_crashing(project):
    folder, conn = project
    write_log(folder, [
        "this line has no timestamp",
        "2026-13-45 99:99:99 ERROR bad date",
        "",
        "2026-12-14 10:00:00 ERROR Disk space low",   # one good line at the end
    ])

    stats = run(folder, conn)

    assert stats["bad"] == 3
    assert [i["type"] for i in incidents(conn)] == ["Disk Space Low"]  # good line still processed
    assert (folder / REAL_CONFIG["parse_error_file"]).exists()       # bad lines were recorded


def test_5_every_incident_has_an_explanation_without_ai(project):
    folder, conn = project
    write_log(folder, [
        "2026-12-14 10:00:00 ERROR Payment service unavailable",
        "2026-12-14 10:00:01 ERROR Something nobody has seen before",
    ])

    run(folder, conn)

    for incident in incidents(conn):
        assert incident["explanation"]  # not empty
        assert incident["action"]


def test_6_repeated_errors_are_grouped_into_one_alert(project):
    folder, conn = project
    write_log(folder, [f"2026-12-14 10:00:{i:02d} ERROR Database connection timeout" for i in range(10)])

    stats = run(folder, conn)

    found = incidents(conn)
    assert len(found) == 1          # one row, not ten
    assert found[0]["count"] == 10  # but it remembers it happened 10 times
    assert stats["alerts"] == 1     # and only one alarm


# ---------- extra check ----------

def test_bookmark_reads_only_new_lines(project):
    folder, conn = project
    write_log(folder, ["2026-12-14 10:00:00 INFO Health check OK"])
    assert run(folder, conn)["lines"] == 1
    assert run(folder, conn)["lines"] == 0   # nothing new the second time
    write_log(folder, ["2026-12-14 10:00:05 INFO Health check OK"])
    assert run(folder, conn)["lines"] == 1   # only the new one
