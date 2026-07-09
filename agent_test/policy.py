"""Rules that decide whether an agent's tool call may run.

A policy maps each allowed tool to a list of rules. A rule looks at the call's
arguments and returns a Verdict to deny it or ask a human, or None to let it
through. Tools that aren't in the policy are denied.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class Decision(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    CONFIRM = "confirm"


@dataclass(frozen=True)
class Verdict:
    decision: Decision
    reason: str = ""


Rule = Callable[[Mapping[str, Any]], "Verdict | None"]


@dataclass
