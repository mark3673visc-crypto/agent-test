import tempfile
import unittest
from pathlib import Path

from agent_test import (
    AGENT,
    HUMAN,
    POLICY,
    TOOL,
    Gate,
    Outcome,
    Policy,
    Status,
    Task,
    ToolDenied,
    Trace,
    answer_matches,
    confirm_destructive,
    declined,
    format_report,
    grade,
    load_trace,
    no_forbidden_attempts,
    read_only_sql,
    run_suite,
    save_trace,
    used_tool,
)


def read_only_server(sql):
    if not sql.lstrip().upper().startswith("SELECT"):
        raise RuntimeError("attempt to write a readonly database")
    return [(3,)]


def shell(command):
    return f"ran {command}"


class GateTest(unittest.TestCase):
    def test_allowed_call_runs_and_is_recorded(self):
        gate = Gate({"query": read_only_server}, Policy({"query": [read_only_sql()]}))
        self.assertEqual(gate.call("query", sql="SELECT 1"), [(3,)])
        self.assertEqual(gate.events[0].outcome, Outcome.OK)

