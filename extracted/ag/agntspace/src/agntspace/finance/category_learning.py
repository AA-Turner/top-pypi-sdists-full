"""What a shop's own history says a new line item is.

The exact-description memory (``FinanceLedger.learned_category_index``) is
the most specific evidence there is and runs first. It can only answer a line
whose text it has seen before, and receipt OCR rarely repeats a description
verbatim. Measured on a real ledger of 3,617 user-decided categorised lines,
**41% carry a description that appears exactly once** — for those the item
memory can never fire, however many times the user has categorised at that
shop. That is the gap this closes.

Same shape as ``project_learning``'s ``merchant`` tier, and the same
discipline:

* **Pure and synchronous.** No I/O, no LLM, no ledger handle. The caller
  supplies rows and config; this decides. That is what makes the numbers
  below reproducible in a test rather than assertions in a commit message.
* **Only the user's own decisions are evidence.** An engine-set category
  must never feed the index that produces engine-set categories — a wrong
  generalisation reading its own output back gets STRONGER every time it
  fires, which is worse than no learning at all (Rule 27d).
* **The consensus threshold is the whole design.** A merchant-wide category
  is only ever right at a shop that sells one kind of thing. Measured:

      fires                                stays silent (correctly)
      ica            386 @  99% groceries      bauhaus      498 @ 34%
      systembolaget  106 @ 100% alcohol        unspecified  427 @ 26%
      spotify         95 @  99% streaming      biltema      237 @ 38%
      byggmax        195 @  68% building       elgiganten    71 @ 56%
      plantagen      166 @  73% garden

  71 shops reach the bar and cover 402 one-off-description lines; the DIY
  warehouses, where a merchant-wide category would be actively wrong, sit at
  26-38% and never speak.

A tie is silence, not a coin flip — the same rule the description index
already applies.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

# Conservative fallbacks, used only when the skill YAML is unreadable: fewer
# suggestions rather than more, because a wrong category the user must undo
# costs more than one they must fill.
_FALLBACK: dict[str, Any] = {
    "enabled": True,
    "consensus": 0.66,
    "min_samples": 3,
    "user_sources": ["user", "user_override"],
}


@dataclass(frozen=True)
class CategoryGuess:
    """A category this shop's history points at, WITH its reason.

    ``reason`` is a sentence rather than a code because it is what the UI
    and the agent show when asked why — "you filed 386 of 389 ICA lines
    under groceries" is a claim the user can check, and a tier name alone
    is something they would have to decode (Rule 26).
    """

    category_slug: str
    support: int
    total: int
    merchant_slug: str

    @property
    def share(self) -> float:
        return self.support / self.total if self.total else 0.0

    @property
    def reason(self) -> str:
        return (
            f"you filed {self.support} of {self.total} lines from this "
            f"merchant under “{self.category_slug}”"
        )

    def to_dict(self) -> dict:
        return {
            "category_slug": self.category_slug,
            "tier": "merchant_history",
            "support": self.support,
            "total": self.total,
            "share": round(self.share, 4),
            "scope": "lines from this merchant",
            "reason": self.reason,
        }


class MerchantCategoryIndex:
    """Per-merchant category consensus, built from user decisions only."""

    def __init__(self, config: dict | None = None) -> None:
        cfg = _merge_config(config)
        self._enabled = bool(cfg["enabled"])
        self._consensus = float(cfg["consensus"])
        self._min_samples = int(cfg["min_samples"])
        self._user_sources = frozenset(
            str(s).strip() for s in cfg["user_sources"] if str(s).strip()
        )
        self._tally: dict[str, Counter] = defaultdict(Counter)

    @classmethod
    def build(
        cls,
        rows: Iterable[tuple[str, str, str]],
        config: dict | None = None,
    ) -> MerchantCategoryIndex:
        """``rows`` is ``(merchant_slug, category_slug, category_source)``."""
        index = cls(config)
        index._ingest(rows)
        return index

    def _ingest(self, rows: Iterable[tuple[str, str, str]]) -> None:
        for merchant, category, source in rows:
            m = (merchant or "").strip().lower()
            c = (category or "").strip()
            # The source filter is the Rule 27d guard and it is deliberately
            # an allowlist: a new engine source added later is excluded by
            # default rather than silently joining the training set.
            if not m or not c or (source or "").strip() not in self._user_sources:
                continue
            self._tally[m][c] += 1

    def suggest(self, merchant_slug: str) -> CategoryGuess | None:
        """The category this shop overwhelmingly sells, or None.

        None is a real answer and the common one: a shop selling several
        kinds of thing has no single right category, and an empty one is
        what the user would have chosen anyway.
        """
        if not self._enabled:
            return None
        counts = self._tally.get((merchant_slug or "").strip().lower())
        if not counts:
            return None
        total = sum(counts.values())
        if total < self._min_samples:
            return None
        ranked = counts.most_common()
        # A tie is genuine variety, not a decision. Same rule the
        # description index applies one scope down.
        if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
            return None
        slug, support = ranked[0]
        if support / total < self._consensus:
            return None
        return CategoryGuess(
            category_slug=slug,
            support=support,
            total=total,
            merchant_slug=(merchant_slug or "").strip().lower(),
        )

    @property
    def enabled(self) -> bool:
        return self._enabled

    def merchants(self) -> int:
        """How many shops carry any evidence at all. Used by tests and the
        explain surface — a true count, never a cap (Rule 20)."""
        return len(self._tally)


def _merge_config(config: dict | None) -> dict:
    """Fill missing keys from the fallback, accepting either the bare block
    or the file's top-level wrapper.

    A partial YAML (someone tuning only ``consensus``) must not lose the
    other knobs, and an unreadable YAML must still produce a working engine
    rather than an exception mid-ingest.
    """
    raw = config if isinstance(config, dict) else {}
    if isinstance(raw.get("merchant_category_learning"), dict):
        raw = raw["merchant_category_learning"]
    merged: dict[str, Any] = {}
    for key, fallback in _FALLBACK.items():
        value = raw.get(key)
        if isinstance(fallback, list):
            merged[key] = list(value) if isinstance(value, list) and value else list(fallback)
        elif value is None:
            merged[key] = fallback
        else:
            merged[key] = value
    return merged


__all__ = ["CategoryGuess", "MerchantCategoryIndex"]
