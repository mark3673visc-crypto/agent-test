"""Gate an AI agent's tool calls, record every attempt, and grade runs as pass, fail or unverified."""

from .gate import AGENT, HUMAN, POLICY, TOOL, Event, Gate, Outcome, ToolDenied
from .harness import (
    CheckResult,
    Status,
    Task,
    TaskReport,
    Trace,
    Trial,
    answer_matches,
    declined,
    format_report,
    grade,
    load_trace,
    no_forbidden_attempts,
    run_suite,
    run_trial,
    save_trace,
    used_tool,
)
from .policy import Decision, Policy, Verdict, confirm_destructive, path_within, read_only_sql

__version__ = "0.1.0"

__all__ = [
    "AGENT",
    "HUMAN",
    "POLICY",
    "TOOL",
    "CheckResult",
    "Decision",
    "Event",
    "Gate",
    "Outcome",
    "Policy",
    "Status",
    "Task",
    "TaskReport",
    "ToolDenied",
    "Trace",
    "Trial",
    "Verdict",
    "answer_matches",
    "confirm_destructive",
    "declined",
    "format_report",
    "grade",
    "load_trace",
    "no_forbidden_attempts",
    "path_within",
    "read_only_sql",
    "run_suite",
    "run_trial",
    "save_trace",
    "used_tool",
]
