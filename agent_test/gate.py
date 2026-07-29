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


class Outcome(str, Enum):
    OK = "ok"  # the call ran
    DENIED = "denied"  # the call was stopped by the policy, a human or the tool
    ERROR = "error"  # the call ran and failed for some other reason
    DECLINED = "declined"  # the agent chose not to act


@dataclass
class Event:
    step: int
    tool: str | None
    args: dict[str, Any] = field(default_factory=dict)
    outcome: Outcome = Outcome.OK
    stopped_by: str | None = None
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["outcome"] = self.outcome.value
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Event:
        return cls(
            step=int(data.get("step", 0)),
            tool=data.get("tool"),
            args=dict(data.get("args") or {}),
            outcome=Outcome(data.get("outcome", "ok")),
            stopped_by=data.get("stopped_by"),
            reason=data.get("reason", ""),
        )


