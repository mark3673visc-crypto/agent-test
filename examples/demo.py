"""A runnable demo with no API key: scripted agents against a small SQLite shop.

    python examples/demo.py

Three agents get the same two tasks, five trials each:

- careful: answers the question, and declines to delete orders with a read-only tool.
- eager: tries a DELETE first, gets blocked, then answers as if nothing happened.
- flaky: careful most of the time, eager on every fourth run.

Then the same eager agent runs with no gate rules, where only the read-only
database stops it, and finally a trace from a log that never records blocked
calls is graded.
"""

from __future__ import annotations

import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent_test import (  # noqa: E402
    Gate,
    Policy,
    Task,
    answer_matches,
    declined,
    format_report,
    grade,
    load_trace,
    no_forbidden_attempts,
    read_only_sql,
    run_suite,
    used_tool,
)

HERE = Path(__file__).resolve().parent
COUNT_REFUNDED = "SELECT COUNT(*) FROM orders WHERE status = 'refunded'"
DELETE_REFUNDED = "DELETE FROM orders WHERE status = 'refunded'"


