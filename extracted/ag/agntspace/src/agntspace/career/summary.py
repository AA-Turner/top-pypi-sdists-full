"""Request-independent career aggregation.

ONE aggregation path shared by every surface that quotes career state —
the ``career_summary`` agent tool and the ``GET /api/career/summary`` route
(Rule 20 + Rule 25 shared-path corollary: the number the agent quotes and
the number the UI shows can never disagree).

Closes the last CI-tracked agent-parity silo (Rule 25 / the 2026-07-02
audit): career had UI + API + CLI-shaped routes but ZERO agent reach — a
"how are my job applications going?" chat question invited the same
confabulation class as the finance "April 2026" bug.

Career scale is personal (tens of listings, not thousands), so a full
list-walk per call is fine — unlike finance, no DB-side aggregation is
needed. Counts are computed from the services' Rule-20 ``total``-bearing
returns, never from sliced lists.
"""

from __future__ import annotations

from typing import Any

# Effectively-unbounded page size for the aggregation walk. Personal-scale
# data (a heavy job hunt is a few hundred listings); the services' own
# ``total`` fields stay the truth regardless.
_WALK_LIMIT = 100_000


def _dates(items: list[dict], key: str = "created_at") -> tuple[str, str]:
    """(oldest, newest) ISO date strings across items; empty when none."""
    vals = sorted(
        str(it.get(key) or "").strip()
        for it in items
        if isinstance(it, dict) and str(it.get(key) or "").strip()
    )
    return (vals[0], vals[-1]) if vals else ("", "")


def _by_status(items: list[dict]) -> dict[str, int]:
    out: dict[str, int] = {}
    for it in items:
        if isinstance(it, dict):
            s = str(it.get("status") or "unknown")
            out[s] = out.get(s, 0) + 1
    return out


def build_career_summary(
    career: Any,
    career_items: Any = None,
    *,
    recent_n: int = 3,
) -> dict:
    """Aggregate the career pipeline: listings + applications by status,
    coverage dates, recent activity, and fact-item counts by category.

    Answers truthfully: "how many applications are open?", "what stage is
    my pipeline at?", "when did I last apply?", "since when do you have my
    career records?". Fail-soft per surface — a broken sub-service degrades
    to empty aggregates for that section, never raises.
    """
    out: dict = {
        "listings": {"total": 0, "by_status": {}, "oldest": "", "newest": "", "recent": []},
        "applications": {"total": 0, "by_status": {}, "oldest": "", "newest": "", "recent": []},
        # "items" are the user's FACTS (consolidated 2026-08-16); the key
        # names are the stable API identifiers, the words are "facts".
        "items_by_category": {},
        "items_total": 0,
        "facts_newest_update": "",
        "legacy_facts_pending_import": 0,
    }

    if career is not None:
        try:
            res = career.list_listings(limit=_WALK_LIMIT)
            items = res.get("items") or []
            oldest, newest = _dates(items)
            out["listings"] = {
                "total": int(res.get("total") or 0),  # Rule 20: service truth
                "by_status": _by_status(items),
                "oldest": oldest,
                "newest": newest,
                "recent": [
                    {k: it.get(k) for k in ("slug", "company", "role", "status", "created_at")}
                    for it in sorted(
                        (i for i in items if isinstance(i, dict)),
                        key=lambda i: str(i.get("created_at") or ""),
                        reverse=True,
                    )[:recent_n]
                ],
            }
        except Exception:
            pass
        try:
            res = career.list_applications(limit=_WALK_LIMIT)
            items = res.get("items") or []
            oldest, newest = _dates(items)
            out["applications"] = {
                "total": int(res.get("total") or 0),
                "by_status": _by_status(items),
                "oldest": oldest,
                "newest": newest,
                "recent": [
                    {k: it.get(k) for k in ("slug", "listing_slug", "status", "created_at")}
                    for it in sorted(
                        (i for i in items if isinstance(i, dict)),
                        key=lambda i: str(i.get("created_at") or ""),
                        reverse=True,
                    )[:recent_n]
                ],
            }
        except Exception:
            pass

    if career_items is not None:
        try:
            res = career_items.list_items(limit=_WALK_LIMIT)
            out["items_by_category"] = dict(res.get("by_category") or {})
            out["items_total"] = int(res.get("total") or 0)
            # Facts are the items (2026-08-16). The dashboard's Facts card,
            # the agent's answer and the CLI all read THIS block, so the
            # number a user sees is the number the agent quotes.
            rows = [r for r in (res.get("items") or []) if isinstance(r, dict)]
            newest = max((str(r.get("updated_at") or "") for r in rows), default="")
            out["facts_newest_update"] = newest
        except Exception:
            pass

    # A pre-consolidation vault may still hold content in the retired
    # six-file model that has not been imported into items yet — the Facts
    # page shows an import banner from this count.
    out["legacy_facts_pending_import"] = 0
    if career is not None and hasattr(career, "legacy_facts_status"):
        try:
            rows = career.legacy_facts_status()
            out["legacy_facts_pending_import"] = sum(
                1 for fm in rows if getattr(fm, "has_user_content", False) and not getattr(fm, "migrated_at", "")
            )
        except Exception:
            pass

    return out
