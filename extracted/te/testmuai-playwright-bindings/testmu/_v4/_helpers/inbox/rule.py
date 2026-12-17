"""The rule that selects an email again: header rule, the body rule on a tie, then newest."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class EmailRule:
    from_contains: str
    subject_contains: str
    body_contains: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"from_contains": self.from_contains, "subject_contains": self.subject_contains,
                "body_contains": self.body_contains}

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> EmailRule:
        return cls(from_contains=str(d.get("from_contains") or ""),
                   subject_contains=str(d.get("subject_contains") or ""),
                   body_contains=d.get("body_contains") or None)


def _contains(haystack: Any, needle: str) -> bool:
    return needle.lower() in str(haystack or "").lower()


def select(rule: EmailRule, candidates: list[dict[str, Any]]) -> list[str]:
    """The ids the rule selects, in input order (candidates come newest first).

    An email matches when its sender and subject contain the rule's parts (case-insensitive).
    When more than one matches and the rule has a body part, only those whose text contains
    it are kept.
    """
    matches = [c for c in candidates
               if _contains(c.get("from"), rule.from_contains)
               and _contains(c.get("subject"), rule.subject_contains)]
    if len(matches) > 1 and rule.body_contains:
        matches = [c for c in matches if _contains(c.get("text"), rule.body_contains)]
    return [str(c["id"]) for c in matches]


def describe(rule: EmailRule) -> str:
    """The rule as the miss message quotes it."""
    parts = [f'from contains "{rule.from_contains}"',
             f'subject contains "{rule.subject_contains}"']
    if rule.body_contains:
        parts.append(f'body contains "{rule.body_contains}"')
    return ", ".join(parts)
