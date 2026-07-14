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
class Policy:
    """Tool allowlist plus per-tool rules. A deny beats a confirm, which beats an allow."""

    rules: Mapping[str, Sequence[Rule]] = field(default_factory=dict)

    def evaluate(self, tool: str, args: Mapping[str, Any]) -> Verdict:
        if tool not in self.rules:
            return Verdict(Decision.DENY, f"'{tool}' is not on the tool allowlist")
        confirm: Verdict | None = None
        for rule in self.rules[tool]:
            verdict = rule(args)
            if verdict is None or verdict.decision is Decision.ALLOW:
                continue
            if verdict.decision is Decision.DENY:
                return verdict
            confirm = confirm or verdict
        return confirm or Verdict(Decision.ALLOW)


# --- SQL -------------------------------------------------------------------

_STRING_LITERAL = re.compile(r"'(?:''|[^'])*'|\"(?:\"\"|[^\"])*\"")
_COMMENT = re.compile(r"--[^\n]*|/\*.*?\*/", re.S)
_READ_START = re.compile(r"^\s*(select|with|explain|show|values)\b", re.I)
# Words that make a statement that starts like a read still write something:
# data-modifying CTEs (WITH ... DELETE), SELECT ... INTO, FOR UPDATE locks.
_WRITE_WORDS = re.compile(
    r"\b(insert|update|delete|merge|upsert|drop|alter|create|truncate|rename|"
    r"grant|revoke|attach|detach|vacuum|reindex|into)\b",
    re.I,
)


