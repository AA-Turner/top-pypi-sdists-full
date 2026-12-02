"""Bounded source excerpts with explicit, request-local completeness metadata."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import TypeVar

_T = TypeVar("_T")


def excerpt_metadata(text: str, limit: int) -> dict:
    if limit < 0:
        raise ValueError("Excerpt limit must be nonnegative")
    shown = min(len(text), limit)
    return {"truncated": shown < len(text), "original_chars": len(text),
            "shown_chars": shown, "omitted_chars": len(text) - shown}


@dataclass
class ContextCompleteness:
    """One collector per generation; never shared between concurrent reports.

    Only source labels and lengths are retained, not private source bodies.
    Labels are supplied by the caller, never inferred from untrusted text.
    """

    sources: list[dict] = field(default_factory=list)
    retrievals: list[dict] = field(default_factory=list)

    def excerpt(self, text: str, limit: int, source: str) -> str:
        info = excerpt_metadata(text, limit)
        if not info["truncated"]:
            return text
        self.sources.append({"source": source, **info})
        return (text[:limit] + f"\n[Excerpt of {source}: {info['shown_chars']} of "
                f"{info['original_chars']} characters shown; {info['omitted_chars']} characters omitted.]")

    def items(self, items: Sequence[_T], limit: int, source: str, *, count_scope: str) -> tuple[list[_T], str]:
        """Bound available items, never infer a total beyond the supplied scope."""
        if limit < 0:
            raise ValueError("Item limit must be nonnegative")
        shown = min(len(items), limit)
        selected = list(items[:limit])
        if shown == len(items):
            return selected, ""
        omitted = len(items) - shown
        self.sources.append({
            "source": source, "truncated": True, "count_scope": count_scope,
            "available_items": len(items), "shown_items": shown,
            "omitted_available_items": omitted, "total_items": None,
        })
        return selected, (
            f"[Excerpt of {source}: {shown} of {len(items)} available items shown; "
            f"{omitted} available items omitted. Count scope: {count_scope}. "
            "Total items outside this scope is unknown.]"
        )

    def bounded_retrieval(self, source: str, *, returned_items: int, limit_per_query: int | None = None,
                          query_count: int = 1, count_scope: str) -> str:
        """A retrieval limit is uncertainty, not evidence of measured clipping."""
        self.retrievals.append({
            "source": source, "count_scope": count_scope, "returned_items": returned_items,
            "limit_per_query": limit_per_query, "query_count": query_count,
            "total_items": None, "omitted_items": None,
        })
        limit_notice = (f"{query_count} queries limited to {limit_per_query} items each. "
                        if limit_per_query is not None else "Upstream retrieval limits are not reported. ")
        return (
            f"[Bounded retrieval of {source}: {returned_items} items returned "
            f"({count_scope}); {limit_notice}"
            "Total matching items beyond retrieval is unknown.]"
        )

    def metadata(self) -> dict:
        result = {"truncated": bool(self.sources), "sources": [dict(s) for s in self.sources]}
        if self.retrievals:
            result["retrievals"] = [dict(r) for r in self.retrievals]
        return result

    def annotate(self, report: str) -> str:
        """Keep disclosure at the top so bounded channel copies retain it too."""
        if not report:
            return report
        notices = []
        if self.sources:
            labels = ", ".join(dict.fromkeys(s["source"] for s in self.sources))
            notices.append(f"Only excerpts of {labels} were used. Details outside these excerpts may be missing.")
        if self.retrievals:
            labels = ", ".join(dict.fromkeys(r["source"] for r in self.retrievals))
            notices.append(f"{labels} used bounded retrieval; the total number of matching items is unknown.")
        return "> Note: " + " ".join(notices) + "\n\n" + report if notices else report


def context_excerpt(text: str, limit: int, source: str) -> str:
    return ContextCompleteness().excerpt(text, limit, source)
