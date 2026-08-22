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


