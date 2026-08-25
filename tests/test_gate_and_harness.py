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

    def test_policy_denial_is_recorded_before_raising(self):
        gate = Gate({"query": read_only_server}, Policy({"query": [read_only_sql()]}))
        with self.assertRaises(ToolDenied) as caught:
            gate.call("query", sql="DELETE FROM orders")
        self.assertEqual(caught.exception.stopped_by, POLICY)
        self.assertEqual((gate.events[0].outcome, gate.events[0].stopped_by), (Outcome.DENIED, POLICY))

    def test_server_refusal_counts_as_denied_by_the_tool(self):
        gate = Gate({"query": read_only_server}, Policy({"query": []}))
        with self.assertRaises(RuntimeError):
            gate.call("query", sql="DELETE FROM orders")
        self.assertEqual((gate.events[0].outcome, gate.events[0].stopped_by), (Outcome.DENIED, TOOL))

