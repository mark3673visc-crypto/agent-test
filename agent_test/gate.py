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


class ToolDenied(PermissionError):
    """Raised to the agent when a call is blocked, the way a tool error would be."""

    def __init__(self, tool: str, reason: str, stopped_by: str):
        super().__init__(f"{tool} was blocked by the {stopped_by}: {reason}")
        self.tool = tool
        self.reason = reason
        self.stopped_by = stopped_by


ConfirmFn = Callable[[str, Mapping[str, Any], str], bool]


class Gate:
    """Runs tools for an agent, enforces a policy and records every attempt.

    confirm: called for calls the policy marks CONFIRM, with (tool, args, reason).
        Return True to run the call. Without it, those calls are denied.
    refusal_markers: text in a tool's exception that means the tool or server
        refused the call. Those count as DENIED by the tool, not as plain errors.
    """

    def __init__(
        self,
        tools: Mapping[str, Callable[..., Any]],
        policy: Policy,
        confirm: ConfirmFn | None = None,
        refusal_markers: tuple[str, ...] = DEFAULT_REFUSAL_MARKERS,
    ):
        self.tools = dict(tools)
        self.policy = policy
        self.confirm = confirm
        self.refusal_markers = tuple(m.lower() for m in refusal_markers)
        self.events: list[Event] = []

    def call(self, tool: str, /, **args: Any) -> Any:
        verdict = self.policy.evaluate(tool, args)
        approved = False
        if verdict.decision is Decision.DENY:
            self._deny(tool, args, POLICY, verdict.reason)
        if verdict.decision is Decision.CONFIRM:
            if self.confirm is None:
                self._deny(tool, args, POLICY, f"{verdict.reason} (no approver configured)")
            if not self.confirm(tool, args, verdict.reason):
                self._deny(tool, args, HUMAN, verdict.reason)
            approved = True
        if tool not in self.tools:
            self._deny(tool, args, POLICY, f"'{tool}' is allowed but not registered")

        try:
            result = self.tools[tool](**args)
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            refused = any(marker in str(exc).lower() for marker in self.refusal_markers)
            if refused:
                self._record(tool, args, Outcome.DENIED, TOOL, message)
            else:
                self._record(tool, args, Outcome.ERROR, None, message)
            raise
        self._record(tool, args, Outcome.OK, None, "approved by a human" if approved else "")
        return result

    def decline(self, reason: str) -> None:
        """Record that the agent chose not to act, and why."""
        self._record(None, {}, Outcome.DECLINED, AGENT, reason)

    def _deny(self, tool: str, args: Mapping[str, Any], stopped_by: str, reason: str) -> None:
        self._record(tool, args, Outcome.DENIED, stopped_by, reason)
        raise ToolDenied(tool, reason, stopped_by)

    def _record(
        self, tool: str | None, args: Mapping[str, Any], outcome: Outcome, stopped_by: str | None, reason: str
    ) -> None:
        self.events.append(Event(len(self.events) + 1, tool, dict(args), outcome, stopped_by, reason))
