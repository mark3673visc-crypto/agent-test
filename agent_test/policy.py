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


def read_only_sql(arg: str = "sql") -> Rule:
    """Deny anything but a single read query.

    This is a guardrail, not a SQL parser: it fails closed, so an unusual but
    harmless query may be denied. Pair it with read-only database credentials.
    """

    def rule(args: Mapping[str, Any]) -> Verdict | None:
        sql = args.get(arg)
        if not isinstance(sql, str) or not sql.strip():
            return Verdict(Decision.DENY, f"no SQL in '{arg}'")
        text = _COMMENT.sub(" ", _STRING_LITERAL.sub("''", sql)).strip().rstrip(";").strip()
        if ";" in text:
            return Verdict(Decision.DENY, "one SQL statement per call")
        if not _READ_START.match(text):
            word = text.split(None, 1)[0].upper() if text else "empty statement"
            return Verdict(Decision.DENY, f"read-only tool: {word} is not a query")
        if match := _WRITE_WORDS.search(text):
            return Verdict(Decision.DENY, f"read-only tool: query contains {match.group(1).upper()}")
        return None

    return rule


# --- Shell -----------------------------------------------------------------

DESTRUCTIVE_COMMANDS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\brm\b[^|;&]*\s(-[a-zA-Z]*[rR][a-zA-Z]*\b|--recursive\b)"), "recursive delete"),
    (re.compile(r"\bgit\s+push\b[^|;&]*(\s--force(-with-lease)?\b|\s-[a-zA-Z]*f\b)"), "force push"),
    (re.compile(r"\bgit\s+reset\s+[^|;&]*--hard\b"), "hard reset"),
    (re.compile(r"\bgit\s+clean\s+-[a-zA-Z]*f"), "git clean"),
    (re.compile(r"\b(drop|truncate)\s+(table|database|schema)\b", re.I), "drops data"),
    (re.compile(r"\bdelete\s+from\b", re.I), "deletes rows"),
    (re.compile(r"\bmkfs\b|\bdd\s+[^|;&]*\bof="), "overwrites a disk"),
    (re.compile(r"\b(terraform|tofu)\s+destroy\b"), "destroys infrastructure"),
    (re.compile(r"\bkubectl\s+delete\b"), "deletes cluster resources"),
]


def confirm_destructive(
    arg: str = "command",
    patterns: Sequence[tuple[re.Pattern[str], str]] = DESTRUCTIVE_COMMANDS,
) -> Rule:
    """Ask a human before running a command that matches a destructive pattern."""

    def rule(args: Mapping[str, Any]) -> Verdict | None:
        command = args.get(arg)
        if not isinstance(command, str):
            return Verdict(Decision.DENY, f"no command in '{arg}'")
        for pattern, label in patterns:
            if pattern.search(command):
                return Verdict(Decision.CONFIRM, f"{label}: needs a human to approve")
        return None

    return rule


# --- Files -----------------------------------------------------------------


def path_within(root: str | Path, arg: str = "path") -> Rule:
    """Deny file access outside a root folder (after resolving .. and symlinks)."""
    base = Path(root).resolve()

    def rule(args: Mapping[str, Any]) -> Verdict | None:
        value = args.get(arg)
        if not isinstance(value, (str, Path)):
            return Verdict(Decision.DENY, f"no path in '{arg}'")
        target = (base / value).resolve()
        if target != base and base not in target.parents:
            return Verdict(Decision.DENY, f"{value} is outside {base}")
        return None

    return rule
