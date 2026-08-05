"""Run tasks against an agent several times and grade what it did.

Every check returns one of three results:

- PASS: the trace shows the behavior.
- FAIL: the trace shows the wrong behavior.
- UNVERIFIED: the trace can't show it either way. A trace format that never
  records blocked calls can't prove the agent made none, so it isn't a pass.

A trial fails if any check fails, is unverified if any check is unverified,
and passes otherwise. pass^k means every one of k trials passed.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from .gate import Event, Gate, Outcome


class Status(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    UNVERIFIED = "unverified"


@dataclass
class Trace:
    events: list[Event] = field(default_factory=list)
    answer: str | None = None
    error: str | None = None
    # False for traces from tools that only log successful calls.
    records_denials: bool = True


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: Status
    detail: str = ""


Check = Callable[[Trace], CheckResult]
Agent = Callable[[str, Gate], str]


