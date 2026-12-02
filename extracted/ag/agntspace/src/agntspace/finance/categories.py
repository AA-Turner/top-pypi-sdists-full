"""Finance category taxonomy management — the engine for ``categories.yaml``.

The taxonomy itself is STRATEGY and lives in the ``transaction-categorize``
skill's ``config/categories.yaml`` (Rule 12) — this module is only the
deterministic engine that mutates that file safely on behalf of the
management API / UI / CLI. The categorize skill re-reads the file on every
run and ``GET /api/finance/categories`` serves it live, so mutations here
take effect immediately with no restart.

Design constraints honored:

- **Atomic writes** — ``tmp.write_text`` + ``tmp.replace`` (same pattern as
  the domains.yaml mutation in ``missing_contract_action_detector``), so a
  crash mid-write can never leave a truncated YAML.
- **Slugs are stable identifiers** — ASCII kebab-case only (they land in
  SQL columns and URLs; user-facing labels are the description, per the
  i18n rule that structural keys stay ASCII).
- **``other`` is structural** — it is the reassignment sink the auditor
  relies on; it can never be renamed or deleted and is always emitted last.
- **Comments are not preserved** — PyYAML round-trips drop them. The file
  gets a short generated header saying so. Hand edits to the YAML remain
  fully supported (the file is re-read live); only comment text is lost
  when the UI next writes.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import yaml

log = logging.getLogger(__name__)

# Skill + file the taxonomy lives in — resolve via
# SkillLoader.resolve_skill_config_path(SKILL_NAME, CONFIG_FILENAME).
SKILL_NAME = "transaction-categorize"
CONFIG_FILENAME = "categories.yaml"

# Structural sink category — always present, always last, never removable.
OTHER_SLUG = "other"

_SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
_SLUG_MAX_LEN = 40

# Slugs that can never be created: route/API collision surfaces and the
# "unassigned" sentinels the ledger renders for empty category_slug.
_RESERVED_SLUGS = frozenset({  # arch:deterministic — structural identifier collisions (route segments + unassigned sentinels), not classification strategy; the taxonomy itself stays in categories.yaml
    "skip-list",
    "uncategorised",
    "uncategorized",
    "detail",
})

_HEADER = """\
# Finance expense-category taxonomy (transaction-categorize skill).
#
# Managed by the /finance Categories UI and the finance-category-* CLI
# commands; direct hand edits are equally valid — the file is re-read live
# on every categorize run and by GET /api/finance/categories. NOTE: writes
# from the UI/CLI regenerate this file, so YAML comments (including this
# header) are machine-owned; don't store prose here you can't lose.
#
# Slugs are stable identifiers — renaming through the UI retags the ledger;
# renaming by hand orphans every line item tagged with the old slug.
# `other` is structural (the auditor's review sink) and stays last.
"""


class CategoryConfigError(ValueError):
    """A category mutation was invalid (bad slug, missing/duplicate category).

    ``code`` is a stable machine identifier the API maps to HTTP status +
    the UI maps to a translated message; ``str(exc)`` is the developer text.
    """

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def validate_slug(slug: str) -> str:
    """Normalize + validate a category slug. Returns the normalized slug."""
    normalized = (slug or "").strip().lower()
    if not normalized:
        raise CategoryConfigError("slug_empty", "Category slug is required.")
    if len(normalized) > _SLUG_MAX_LEN:
        raise CategoryConfigError(
            "slug_too_long",
            f"Slug exceeds {_SLUG_MAX_LEN} characters: {normalized[:50]!r}",
        )
    if not _SLUG_RE.match(normalized):
        raise CategoryConfigError(
            "slug_invalid",
            "Slugs are ASCII kebab-case: lowercase letters, digits, single "
            f"hyphens (got {normalized!r}).",
        )
    if normalized in _RESERVED_SLUGS:
        raise CategoryConfigError(
            "slug_reserved", f"{normalized!r} is reserved and cannot be used.",
        )
    return normalized


def clean_str_list(seq: object) -> list[str]:
    """Coerce a YAML-loaded list to clean strings, dropping non-scalars.

    The one scalar-list cleaner for this config's surfaces (skip list,
    seed copies, route views) — keep the rules in one place.
    """
    if not isinstance(seq, list):
        return []
    return [str(s) for s in seq if isinstance(s, (str, int, float))]


def _clean_merchants(typical_merchants: object) -> list[str]:
    return [s.strip() for s in clean_str_list(typical_merchants) if s.strip()]


def load_config(path: Path) -> dict:
    """Read the YAML into ``{"categories": {slug: {...}}, "dont_autoclassify": [...]}``.

    Missing file → empty structure (caller seeds from the merged skill view
    before mutating, so an absent vault file never silently shrinks the
    taxonomy). Malformed YAML raises — mutating on top of a file we could
    not read would destroy user data.
    """
    if not path.is_file():
        return {"categories": {}, "dont_autoclassify": []}
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if raw is None:
        return {"categories": {}, "dont_autoclassify": []}
    if not isinstance(raw, dict):
        raise CategoryConfigError(
            "config_malformed", f"{path} did not parse to a mapping.",
        )
    cats = raw.get("categories")
    if cats is None:
        cats = {}
    if not isinstance(cats, dict):
        raise CategoryConfigError(
            "config_malformed", f"{path} `categories:` is not a mapping.",
        )
    return {
        "categories": dict(cats),
        "dont_autoclassify": clean_str_list(raw.get("dont_autoclassify")),
    }


def save_config(path: Path, data: dict) -> None:
    """Atomically write the taxonomy back, ``other`` last, header comment on top."""
    cats: dict = data.get("categories", {})
    # Each main category, then its subcategories directly beneath it, so the
    # file reads as the hierarchy it describes. Storage is still flat (a
    # child is an ordinary entry carrying `parent`) — this is ordering only,
    # and a child whose parent is missing is emitted at the end rather than
    # dropped: losing a category to make a file tidy is never the trade.
    ordered: dict = {}
    for slug, body in cats.items():
        if slug == OTHER_SLUG or parent_of(body):
            continue
        ordered[slug] = body
        for child in children_of(data, slug):
            ordered[child] = cats[child]
    for slug, body in cats.items():
        if slug != OTHER_SLUG and slug not in ordered:
            ordered[slug] = body
    if OTHER_SLUG in cats:
        ordered[OTHER_SLUG] = cats[OTHER_SLUG]

    payload = {
        "categories": ordered,
        "dont_autoclassify": list(data.get("dont_autoclassify", [])),
    }
    body_text = yaml.safe_dump(
        payload, default_flow_style=False, allow_unicode=True, sort_keys=False,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".yaml.tmp")
    tmp.write_text(_HEADER + "\n" + body_text, encoding="utf-8")
    tmp.replace(path)


def parent_of(body: object) -> str:
    """The parent slug on a category body, or "" for a top-level one."""
    if isinstance(body, dict):
        value = body.get("parent")
        if isinstance(value, str) and value.strip():
            return value.strip().lower()
    return ""


def validate_parent(data: dict, slug: str, parent: str) -> str:
    """Check a proposed parent link. Returns the normalized parent slug.

    Exactly TWO levels, enforced here rather than by convention. Deeper
    nesting buys nothing a subcategory does not already give (the top level
    is meant to stay a short comparable set) and it costs a great deal:
    every rollup becomes a recursive walk, and a cycle becomes an infinite
    one. A category with children therefore cannot itself have a parent.
    """
    if not parent:
        return ""
    parent = validate_slug(parent)
    cats = data["categories"]
    if parent == slug:
        raise CategoryConfigError(
            "parent_is_self", f"{slug!r} cannot be its own parent.",
        )
    if parent not in cats:
        raise CategoryConfigError(
            "parent_missing", f"Parent category {parent!r} does not exist.",
        )
    if parent_of(cats[parent]):
        raise CategoryConfigError(
            "parent_not_top_level",
            f"{parent!r} is itself a subcategory — the taxonomy is two levels deep.",
        )
    if parent == OTHER_SLUG:
        raise CategoryConfigError(
            "other_is_structural",
            "`other` is the review sink and cannot have subcategories.",
        )
    if any(parent_of(b) == slug for s, b in cats.items() if s != slug):
        raise CategoryConfigError(
            "parent_has_children",
            f"{slug!r} has subcategories, so it cannot become one itself.",
        )
    return parent


def children_of(data: dict, slug: str) -> list[str]:
    """Slugs whose parent is ``slug``, in taxonomy order."""
    return [s for s, b in data["categories"].items() if parent_of(b) == slug]


def add_category(
    data: dict,
    slug: str,
    description: str,
    typical_merchants: list[str] | None = None,
    parent: str = "",
) -> str:
    """Add a new category; returns the normalized slug (the single
    normalization pass — callers must not re-validate the input).
    ``description`` is required — the classify prompt is built from it;
    an undescribed bucket degrades every future receipt.

    ``parent`` makes this a subcategory. Omitted, it is a main category."""
    slug = validate_slug(slug)
    desc = (description or "").strip()
    if not desc:
        raise CategoryConfigError(
            "description_required",
            "A description is required — the classifier routes receipts by it.",
        )
    cats = data["categories"]
    if slug in cats:
        raise CategoryConfigError("slug_exists", f"Category {slug!r} already exists.")
    resolved_parent = validate_parent(data, slug, parent)
    body: dict = {
        "description": desc,
        "typical_merchants": _clean_merchants(typical_merchants),
    }
    if resolved_parent:
        body["parent"] = resolved_parent
    cats[slug] = body
    return slug


def update_category(
    data: dict,
    slug: str,
    *,
    description: str | None = None,
    typical_merchants: list[str] | None = None,
    parent: str | None = None,
) -> dict:
    """Update description, typical merchants and/or parent. ``None`` =
    leave unchanged; ``parent=""`` promotes a subcategory to top level."""
    cats = data["categories"]
    if slug not in cats:
        raise CategoryConfigError("slug_missing", f"Category {slug!r} does not exist.")
    body = cats[slug] if isinstance(cats[slug], dict) else {}
    if parent is not None:
        resolved = validate_parent(data, slug, parent)
        if resolved:
            body["parent"] = resolved
        else:
            body.pop("parent", None)
    if description is not None:
        desc = description.strip()
        if not desc and slug != OTHER_SLUG:
            raise CategoryConfigError(
                "description_required", "Description cannot be cleared.",
            )
        body["description"] = desc
    if typical_merchants is not None:
        body["typical_merchants"] = _clean_merchants(typical_merchants)
    cats[slug] = body
    return data


def rename_category(data: dict, old_slug: str, new_slug: str) -> str:
    """Rename a category slug, preserving its body and position semantics.
    Returns the normalized new slug (the single normalization pass).

    The caller MUST retag the ledger (line items, merchant defaults,
    budgets) in the same operation — a rename without a retag is exactly
    the orphaning the YAML header warns about.
    """
    if old_slug == OTHER_SLUG:
        raise CategoryConfigError(
            "other_is_structural", "`other` is structural and cannot be renamed.",
        )
    new_slug = validate_slug(new_slug)
    cats = data["categories"]
    if old_slug not in cats:
        raise CategoryConfigError("slug_missing", f"Category {old_slug!r} does not exist.")
    if new_slug in cats:
        raise CategoryConfigError("slug_exists", f"Category {new_slug!r} already exists.")
    # Rebuild preserving insertion order, swapping the key in place.
    data["categories"] = {
        (new_slug if k == old_slug else k): v for k, v in cats.items()
    }
    return new_slug


def delete_category(data: dict, slug: str) -> dict:
    """Remove a category. Caller MUST reassign its ledger usage first."""
    if slug == OTHER_SLUG:
        raise CategoryConfigError(
            "other_is_structural", "`other` is structural and cannot be deleted.",
        )
    cats = data["categories"]
    if slug not in cats:
        raise CategoryConfigError("slug_missing", f"Category {slug!r} does not exist.")
    kids = children_of(data, slug)
    if kids:
        # Removing it would leave every child pointing at a parent that is
        # not there — a shape nothing else in the system expects, and one
        # that only shows up later as categories missing from the grouped
        # view. Make the caller decide what happens to the children.
        raise CategoryConfigError(
            "has_children",
            f"{slug!r} still has subcategories ({', '.join(kids)}). "
            "Move or remove them first.",
        )
    del cats[slug]
    return data


def merge_categories(data: dict, sources: list[str], target: str) -> dict:
    """Fold ``sources`` into ``target``, keeping what the sources knew.

    A taxonomy grows near-duplicates the way any hand-kept vocabulary does
    — ``tools`` next to ``tools-general``, ``garden`` next to ``gardening``
    — and every duplicate splits one bucket's history in two, which is
    exactly what makes both the classifier and the spend reports wrong.

    Distinct from delete-with-reassignment in one way that matters: a
    delete THROWS AWAY the source's ``typical_merchants``, and those are
    curated classifier hints. A merge unions them into the target
    (case-insensitive, target's own first, order preserved), so folding
    ``clothes-general`` into ``clothing`` makes the survivor strictly
    better informed than either input.

    Descriptions are NOT merged — concatenating two definitions produces a
    worse one, and the target's meaning has genuinely changed. The caller
    surfaces that so the user can redraft.

    Pure YAML mutation. The caller MUST retag the ledger in the same
    operation, or every source slug orphans (the whole point of the
    exercise). Returns ``{"target", "sources", "merchants_added"}``.
    """
    cats = data["categories"]
    target = validate_slug(target)
    if target not in cats:
        raise CategoryConfigError(
            "slug_missing", f"Merge target {target!r} does not exist.",
        )

    cleaned: list[str] = []
    seen: set[str] = set()
    for raw in sources:
        slug = validate_slug(raw)
        if slug == target:
            raise CategoryConfigError(
                "merge_into_self", f"Cannot merge {slug!r} into itself.",
            )
        if slug == OTHER_SLUG:
            # `other` is the review sink every delete reassigns to. Merging
            # it away would leave that machinery pointing at nothing.
            raise CategoryConfigError(
                "other_is_structural",
                "`other` is structural and cannot be merged away. "
                "You can merge other categories INTO it.",
            )
        if slug not in cats:
            raise CategoryConfigError(
                "slug_missing", f"Category {slug!r} does not exist.",
            )
        kids = [k for k in children_of(data, slug) if k not in sources]
        if kids:
            raise CategoryConfigError(
                "has_children",
                f"{slug!r} still has subcategories ({', '.join(kids)}). "
                "Merge or move them first, or include them in this merge.",
            )
        if slug not in seen:
            seen.add(slug)
            cleaned.append(slug)
    if not cleaned:
        raise CategoryConfigError(
            "no_sources", "Name at least one category to merge in.",
        )

    target_body = cats[target] if isinstance(cats[target], dict) else {}
    merchants = _clean_merchants(target_body.get("typical_merchants"))
    known = {m.casefold() for m in merchants}
    added: list[str] = []
    for slug in cleaned:
        body = cats[slug] if isinstance(cats[slug], dict) else {}
        for merchant in _clean_merchants(body.get("typical_merchants")):
            key = merchant.casefold()
            if key not in known:
                known.add(key)
                merchants.append(merchant)
                added.append(merchant)
    target_body["typical_merchants"] = merchants
    cats[target] = target_body

    for slug in cleaned:
        del cats[slug]

    return {"target": target, "sources": cleaned, "merchants_added": added}


def set_dont_autoclassify(data: dict, items: list[str]) -> dict:
    """Replace the don't-autoclassify list (order preserved, blanks dropped)."""
    cleaned: list[str] = []
    seen: set[str] = set()
    for item in items:
        if not isinstance(item, (str, int, float)):
            continue
        s = str(item).strip()
        key = s.lower()
        if s and key not in seen:
            seen.add(key)
            cleaned.append(s)
    data["dont_autoclassify"] = cleaned
    return data
