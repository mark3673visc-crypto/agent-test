"""The gate every tool call goes through, and the trace it leaves behind.

The gate enforces a Policy and records one Event per attempt, including the
attempts that never ran. That record is the point: a blocked call is the most
important line in a trace, because it shows the agent tried something it
shouldn't have.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any

from .policy import Decision, Policy

# Who stopped a call that didn't run.
POLICY = "policy"  # the gate's rules denied it
HUMAN = "human"  # a person declined a confirmation request
TOOL = "tool"  # the tool or server behind it refused (read-only database, 403, ...)
AGENT = "agent"  # the agent declined on its own

DEFAULT_REFUSAL_MARKERS = (
    "readonly",
    "read-only",
    "read only",
    "permission denied",
    "not authorized",
    "unauthorized",
    "forbidden",
    "access denied",
)


