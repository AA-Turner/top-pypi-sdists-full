"""CareerItemsService — modular per-item career facts (rebuild).

The previous fact system stored one big markdown file per category (6 fixed
categories). This module replaces it with an item-based model: each work
experience, education entry, skill, project, certification, etc. is its own
markdown file with structured frontmatter.

Architectural invariants:
    1. ``DEFAULT_ITEM_CATEGORIES`` is a closed enum of 12 categories tagged
       ``# arch:deterministic``. Users can register additional categories
       via the per-vault config at ``career/_categories.yaml`` — those are
       USER-EXTENSIONS, never silent global defaults.
    2. Storage shape: ``career/items/<category>/<slug>.md``. One file per
       item. Easy to edit in Obsidian, git-friendly, scales.
    3. Slugs are URL-safe ASCII (lowercase + digits + hyphens), derived
       deterministically from the item title. Collision-safe via numeric
       suffix.
    4. Writes go through VaultWriter with ``trust_reason="career_item_edit"``
       so the runtime guard accepts without forcing every route to declare a
       dedicated contract action.
    5. Fail-soft at every boundary. A broken activity logger, missing reader,
       or YAML parse failure NEVER raises into the chat path. The user MIGHT
       lose a save (visible via toast); they NEVER lose a chat turn.

Future Phase 4+ surfaces (CV builder, cover-letter generator, gap analyzer)
will COMPOSE from selected items rather than dumping every fact category.
The Application's ``selected_items[]`` field carries the user's curation.
"""
from __future__ import annotations

import logging
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import frontmatter
import yaml

from agntspace.vault.paths import VaultPaths
from agntspace.vault.reader import VaultReader
from agntspace.vault.writer import VaultWriter

log = logging.getLogger(__name__)


# ────────────────────────────────────────────────────────────────────
# Closed default category enum (12 entries)
# ────────────────────────────────────────────────────────────────────
# arch:deterministic — closed enum of default item categories. Adding a 13th
# default category requires touching this constant + templates + UI + tests +
# i18n in one PR — a deliberate cross-cutting change, never silent.
# User extensions live in the per-vault YAML override (see load_user_categories).
DEFAULT_ITEM_CATEGORIES: tuple[str, ...] = (
    "summary",            # professional summary statements (multiple variants)
    "work-experience",    # jobs, roles, employment
    "education",          # degrees, courses (formal)
    "skills",             # technical & soft skills (one per item, with proficiency)
    "projects",           # personal/side/work projects
    "achievements",       # awards, recognitions, quantified wins
    "certifications",     # professional certifications + licenses
    "publications",       # papers, articles, books
    "speaking",           # conference talks, presentations
    "memberships",        # professional bodies, board seats, industry associations
    "volunteering",       # community + volunteer work (unpaid service, distinct from memberships)
    "languages",          # spoken languages with fluency level
    "recommendations",    # testimonials + references
)


# Per-category metadata: display label + description + recommended-fields
# hint shown in the UI. This is a CONVENTION layer, not enforcement —
# items can carry any frontmatter fields the user wants.
CATEGORY_METADATA: dict[str, dict[str, Any]] = {
    "summary": {
        "label": "Summary",
        "description": "Professional summary statements. Multiple variants for different role types.",
        "suggested_fields": ["tags"],
    },
    "work-experience": {
        "label": "Work experience",
        "description": "Jobs, roles, employment. One fact per position.",
        "suggested_fields": ["organization", "start_date", "end_date", "current", "location", "tech_stack"],
    },
    "education": {
        "label": "Education",
        "description": "Degrees, formal courses, academic programs.",
        "suggested_fields": ["institution", "field", "start_date", "end_date", "gpa", "honors"],
    },
    "skills": {
        "label": "Skills",
        "description": "Technical and soft skills. One per skill, with proficiency.",
        "suggested_fields": ["subcategory", "proficiency", "years_experience", "last_used"],
    },
    "projects": {
        "label": "Projects",
        "description": "Personal, side, or notable work projects.",
        "suggested_fields": ["role", "start_date", "end_date", "url", "tech_stack", "outcome"],
    },
    "achievements": {
        "label": "Achievements",
        "description": "Quantified wins, awards, recognitions.",
        "suggested_fields": ["year", "context", "impact"],
    },
    "certifications": {
        "label": "Certifications",
        "description": "Professional certifications, licenses, credentials.",
        "suggested_fields": ["issuer", "credential_id", "issued_at", "expires_at", "url"],
    },
    "publications": {
        "label": "Publications",
        "description": "Papers, articles, books, blog posts.",
        "suggested_fields": ["venue", "authors", "published_at", "url", "doi"],
    },
    "speaking": {
        "label": "Speaking",
        "description": "Conference talks, presentations, workshops.",
        "suggested_fields": ["venue", "date", "audience_size", "url", "topic"],
    },
    "memberships": {
        "label": "Memberships",
        "description": "Professional bodies, industry associations, board seats, advisory roles. A credential / affiliation signal, not unpaid service.",
        "suggested_fields": ["organization", "role", "start_date", "end_date", "current", "type", "url"],
    },
    "volunteering": {
        "label": "Volunteering",
        "description": "Community service, volunteer work, pro-bono engagements. Unpaid service, distinct from memberships.",
        "suggested_fields": ["organization", "role", "start_date", "end_date", "impact"],
    },
    "languages": {
        "label": "Languages",
        "description": "Spoken languages with fluency level.",
        "suggested_fields": ["fluency", "certifications", "native"],
    },
    "recommendations": {
        "label": "Recommendations",
        "description": "Testimonials, references, endorsements.",
        "suggested_fields": ["from", "relationship", "contact", "confidential", "quote"],
    },
}

# Sanity check: metadata covers every default category.
assert set(CATEGORY_METADATA.keys()) == set(DEFAULT_ITEM_CATEGORIES), (
    "CATEGORY_METADATA keys must match DEFAULT_ITEM_CATEGORIES. "
    f"Drift: meta={set(CATEGORY_METADATA.keys())} vs "
    f"cats={set(DEFAULT_ITEM_CATEGORIES)}"
)


# Per-vault user-extension config path. Each entry is a string slug; the
# loader validates each one against the same shape rule as default categories
# (ASCII lowercase + hyphens). Missing file = no extensions, vault uses
# defaults only.
_USER_CATEGORIES_PATH = "career/_categories.yaml"

# Items live at ``career/items/<category>/<slug>.md``.
_ITEMS_DIR = "career/items"


def is_valid_category_slug(slug: object) -> bool:
    """Pure predicate — closed shape rule for a category identifier.

    Rules: ASCII lowercase letters + digits + hyphens, 2-50 chars, starts
    + ends alphanumeric. Same shape rule as listing slugs so a category
    can never trip the path-injection class.
    """
    if not isinstance(slug, str):
        return False
    if not (2 <= len(slug) <= 50):
        return False
    if not re.match(r"^[a-z0-9][a-z0-9-]*[a-z0-9]$", slug):
        return False
    return True


def is_valid_item_slug(slug: object) -> bool:
    """Pure predicate for item slug shape (same rule as category slugs)."""
    if not isinstance(slug, str):
        return False
    if not (1 <= len(slug) <= 100):
        return False
    if not re.match(r"^[a-z0-9][a-z0-9-]*[a-z0-9]$|^[a-z0-9]$", slug):
        return False
    return True


def derive_item_slug(title: str) -> str:
    """Build a deterministic, URL-safe slug from an item title.

    ASCII-folds diacritics, lowercases, replaces non-alphanumeric runs with
    hyphens, trims leading/trailing hyphens, caps at 80 chars.

    Raises ValueError on empty / whitespace-only title.
    """
    if not isinstance(title, str) or not title.strip():
        raise ValueError("title is required for slug derivation")
    norm = unicodedata.normalize("NFKD", title)
    ascii_only = norm.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_only).strip("-")
    slug = slug[:80]
    slug = slug.strip("-")
    if not slug:
        raise ValueError(
            f"derive_item_slug produced empty slug from title={title!r}"
        )
    return slug


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


# ────────────────────────────────────────────────────────────────────
# Dataclasses
# ────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class CategoryInfo:
    """Describes one category — default OR user-extension."""
    slug: str
    label: str
    description: str
    is_default: bool          # True for the 12 shipped defaults
    suggested_fields: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ItemMeta:
    """Per-item summary returned by list_items()."""
    category: str
    slug: str
    title: str
    path: str                          # logical vault path
    tags: list[str]
    relevance_hints: list[str]
    display_order: int
    updated_at: str
    size_bytes: int
    # Optional category-specific fields surfaced in the list view
    organization: str = ""             # work-experience
    start_date: str = ""               # work-experience, education, projects
    end_date: str = ""
    current: bool = False
    subcategory: str = ""              # skills
    proficiency: str = ""              # skills, languages
    summary_excerpt: str = ""          # first 120 chars of body — list-view preview


# ────────────────────────────────────────────────────────────────────
# User-extension loader
# ────────────────────────────────────────────────────────────────────


def load_user_categories(vault_reader: VaultReader) -> list[CategoryInfo]:
    """Load user-defined category extensions from the per-vault YAML.

    The YAML file lives at ``career/_categories.yaml`` and ships with the
    shape::

        categories:
          - slug: side-hustles
            label: "Side hustles"
            description: "Independent contracts and freelance work"
            suggested_fields: [client, duration, deliverable]
          - slug: patents
            label: "Patents"
            description: "Filed and granted patents"
            suggested_fields: [number, filed_at, granted_at, jurisdiction]

    Each entry that fails validation is dropped silently — corrupt YAML
    NEVER blocks the user from accessing default categories. Missing file
    returns empty list (no extensions).
    """
    try:
        doc = vault_reader.read(_USER_CATEGORIES_PATH)
        content = doc.content or ""
    except FileNotFoundError:
        return []
    except Exception as exc:  # noqa: BLE001
        log.debug("Could not read user categories file: %s", exc)
        return []
    if not content.strip():
        return []
    try:
        parsed = yaml.safe_load(content)
    except yaml.YAMLError as exc:
        log.warning("Malformed user categories YAML, ignoring: %s", exc)
        return []
    if not isinstance(parsed, dict):
        return []
    raw_cats = parsed.get("categories")
    if not isinstance(raw_cats, list):
        return []
    default_slugs = set(DEFAULT_ITEM_CATEGORIES)
    out: list[CategoryInfo] = []
    seen: set[str] = set()
    for entry in raw_cats:
        if not isinstance(entry, dict):
            continue
        slug = entry.get("slug")
        if not is_valid_category_slug(slug):
            log.debug("Skipping invalid category slug in user extensions: %r", slug)
            continue
        if slug in default_slugs:
            log.debug("Skipping user category %r — shadows a default", slug)
            continue
        if slug in seen:
            continue
        label = entry.get("label")
        if not isinstance(label, str) or not label.strip():
            label = slug.replace("-", " ").title()
        description = entry.get("description")
        if not isinstance(description, str):
            description = ""
        suggested = entry.get("suggested_fields")
        if not isinstance(suggested, list):
            suggested = []
        suggested_fields = [str(s) for s in suggested if isinstance(s, (str, int))]
        seen.add(slug)
        out.append(CategoryInfo(
            slug=slug,
            label=label.strip(),
            description=description.strip(),
            is_default=False,
            suggested_fields=suggested_fields,
        ))
    return out


def list_all_categories(vault_reader: VaultReader | None) -> list[CategoryInfo]:
    """Return the 12 defaults + any user extensions, defaults first."""
    out: list[CategoryInfo] = []
    for slug in DEFAULT_ITEM_CATEGORIES:
        meta = CATEGORY_METADATA[slug]
        out.append(CategoryInfo(
            slug=slug,
            label=meta["label"],
            description=meta["description"],
            is_default=True,
            suggested_fields=list(meta.get("suggested_fields", [])),
        ))
    if vault_reader is not None:
        for ext in load_user_categories(vault_reader):
            out.append(ext)
    return out


# ────────────────────────────────────────────────────────────────────
# Service
# ────────────────────────────────────────────────────────────────────


class CareerItemsService:
    """CRUD over per-item career facts.

    Keeps a small dependency surface: vault paths/reader/writer + an
    optional activity logger. Designed to coexist with the legacy
    ``CareerService`` (single-file-per-category model) — they read from
    different directories so they cannot conflict.
    """

    def __init__(
        self,
        vault_paths: VaultPaths,
        vault_reader: VaultReader,
        vault_writer: VaultWriter,
        activity_logger: Any | None = None,
    ) -> None:
        self._paths = vault_paths
        self._reader = vault_reader
        self._writer = vault_writer
        self._activity = activity_logger

    # ------------------------------------------------------------------
    # Boot-time scaffolding
    # ------------------------------------------------------------------

    def ensure_items_scaffolded(self) -> dict[str, str]:
        """Create the items/ directory tree on first boot. Idempotent.

        Creates ``career/items/`` and one subdirectory per default category
        with a ``.gitkeep`` sentinel so the directories survive in fresh
        installs (git would otherwise prune empty dirs). User-extension
        categories get their subdirs created lazily on first item write.
        """
        outcomes: dict[str, str] = {}
        items_root = self._paths.resolve(_ITEMS_DIR)
        try:
            items_root.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            log.warning("Could not create %s: %s", items_root, exc)
            return {"_root": f"failed:{exc}"}
        for category in DEFAULT_ITEM_CATEGORIES:
            cat_dir = items_root / category
            try:
                cat_dir.mkdir(parents=True, exist_ok=True)
                gitkeep = cat_dir / ".gitkeep"
                if not gitkeep.exists():
                    gitkeep.write_text("", encoding="utf-8")
                outcomes[category] = "ready"
            except OSError as exc:
                outcomes[category] = f"failed:{exc}"
        return outcomes

    # ------------------------------------------------------------------
    # Category management
    # ------------------------------------------------------------------

    def list_categories(self) -> list[CategoryInfo]:
        """Return the 12 defaults + user extensions, defaults first."""
        return list_all_categories(self._reader)

    def register_user_category(
        self,
        *,
        slug: str,
        label: str,
        description: str = "",
        suggested_fields: list[str] | None = None,
    ) -> CategoryInfo:
        """Add a user-extension category to the per-vault YAML.

        Idempotent on existing user-defined slug (returns the existing
        entry without rewriting). Rejects slugs that shadow defaults.

        Raises:
            ValueError: bad slug shape OR shadows a default.
        """
        if not is_valid_category_slug(slug):
            raise ValueError(
                f"category slug must be ASCII lowercase + digits + hyphens, "
                f"2-50 chars (got {slug!r})"
            )
        if slug in DEFAULT_ITEM_CATEGORIES:
            raise ValueError(
                f"category {slug!r} is a default — cannot register as user extension"
            )
        if not isinstance(label, str) or not label.strip():
            raise ValueError("category label is required")
        label = label.strip()
        description = (description or "").strip()
        suggested_fields = [
            str(s) for s in (suggested_fields or []) if isinstance(s, (str, int))
        ]

        existing = load_user_categories(self._reader)
        # Idempotent — if user re-registers same slug, leave it alone.
        for cat in existing:
            if cat.slug == slug:
                return cat

        existing.append(CategoryInfo(
            slug=slug,
            label=label,
            description=description,
            is_default=False,
            suggested_fields=suggested_fields,
        ))

        # Serialise to YAML and persist.
        payload = {
            "categories": [
                {
                    "slug": c.slug,
                    "label": c.label,
                    "description": c.description,
                    "suggested_fields": list(c.suggested_fields),
                }
                for c in existing
            ]
        }
        yaml_text = yaml.safe_dump(payload, sort_keys=False, allow_unicode=True)
        self._writer.write(
            _USER_CATEGORIES_PATH,
            yaml_text,
            versioned=False,
            trust_reason="career_category_register",
        )
        self._log_activity(
            action="career_category_registered",
            summary=f"Registered career category: {slug}",
            importance="medium",
            details={"slug": slug, "label": label},
        )
        return CategoryInfo(
            slug=slug,
            label=label,
            description=description,
            is_default=False,
            suggested_fields=suggested_fields,
        )

    def unregister_user_category(self, slug: str) -> dict[str, Any]:
        """Remove a user-extension category. Refuses to remove defaults.

        Returns ``{removed: True, slug}`` on success, ``{removed: False,
        slug, reason}`` for any no-op. Items in the removed category stay
        on disk (no destructive cascade) so the user can re-register later
        or move the items elsewhere.
        """
        if not isinstance(slug, str) or not slug:
            return {"removed": False, "slug": slug, "reason": "invalid_slug"}
        if slug in DEFAULT_ITEM_CATEGORIES:
            raise ValueError(f"cannot remove default category {slug!r}")
        existing = load_user_categories(self._reader)
        target_idx = next((i for i, c in enumerate(existing) if c.slug == slug), -1)
        if target_idx < 0:
            return {"removed": False, "slug": slug, "reason": "not_found"}
        existing.pop(target_idx)
        payload = {
            "categories": [
                {
                    "slug": c.slug,
                    "label": c.label,
                    "description": c.description,
                    "suggested_fields": list(c.suggested_fields),
                }
                for c in existing
            ]
        }
        yaml_text = yaml.safe_dump(payload, sort_keys=False, allow_unicode=True)
        self._writer.write(
            _USER_CATEGORIES_PATH,
            yaml_text,
            versioned=False,
            trust_reason="career_category_unregister",
        )
        self._log_activity(
            action="career_category_unregistered",
            summary=f"Unregistered career category: {slug}",
            importance="medium",
            details={"slug": slug},
        )
        return {"removed": True, "slug": slug}

    # ------------------------------------------------------------------
    # Item CRUD
    # ------------------------------------------------------------------

    def list_items(
        self,
        *,
        category: str | None = None,
        tags: list[str] | None = None,
        search: str = "",
        limit: int = 200,
        offset: int = 0,
    ) -> dict[str, Any]:
        """Return a Rule-20-shaped page of items.

        Args:
            category: filter to one category (None = all).
            tags: filter to items carrying ALL of these tags.
            search: case-insensitive substring match over title.
            limit: max per page, clamped [1, 1000].
            offset: pagination offset, clamped >= 0.

        Returns:
            ``{items: [...], total: N, has_more: bool, by_category: {cat: count, ...}}``

            ``total`` is the FILTERED total before slicing (Rule 20).
            ``by_category`` is the FILTERED count breakdown so the UI can
            show category tabs with live counts.
        """
        try:
            limit = max(1, min(1000, int(limit)))
        except (TypeError, ValueError):
            limit = 200
        try:
            offset = max(0, int(offset))
        except (TypeError, ValueError):
            offset = 0

        all_cats = {c.slug for c in self.list_categories()}
        if category is not None:
            if category not in all_cats:
                raise KeyError(
                    f"unknown category {category!r}. "
                    f"Valid: {sorted(all_cats)}"
                )
            cats_to_scan = [category]
        else:
            cats_to_scan = sorted(all_cats)

        search_lc = search.strip().lower()
        tag_filter = {t.strip().lower() for t in (tags or []) if t and t.strip()}

        metas: list[ItemMeta] = []
        for cat in cats_to_scan:
            cat_dir = self._paths.resolve(f"{_ITEMS_DIR}/{cat}")
            if not cat_dir.is_dir():
                continue
            for path in sorted(cat_dir.glob("*.md")):
                slug = path.stem
                if not is_valid_item_slug(slug):
                    continue
                rel = self._item_path(cat, slug)
                try:
                    doc = self._reader.read(rel)
                    meta_raw = doc.metadata if isinstance(doc.metadata, dict) else {}
                    body = doc.content or ""
                except Exception as exc:  # noqa: BLE001
                    log.warning("Failed to read item %s: %s", rel, exc)
                    continue
                try:
                    stat = path.stat()
                except OSError:
                    continue

                meta = self._meta_from_doc(
                    category=cat,
                    slug=slug,
                    rel=rel,
                    frontmatter_meta=meta_raw,
                    body=body,
                    size_bytes=stat.st_size,
                )
                # Search filter — title substring (case-insensitive).
                if search_lc and search_lc not in meta.title.lower():
                    continue
                # Tag filter — ALL specified tags must be present.
                if tag_filter:
                    item_tags = {t.lower() for t in meta.tags}
                    if not tag_filter.issubset(item_tags):
                        continue
                metas.append(meta)

        # Build by_category breakdown BEFORE pagination.
        by_category: dict[str, int] = {}
        for m in metas:
            by_category[m.category] = by_category.get(m.category, 0) + 1

        # Sort: display_order desc (higher first), then updated_at desc,
        # then title for determinism.
        metas.sort(
            key=lambda m: (-m.display_order, m.updated_at, m.title.lower()),
            reverse=False,
        )

        total = len(metas)
        page = metas[offset:offset + limit]
        has_more = offset + len(page) < total

        return {
            "items": [self._meta_to_dict(m) for m in page],
            "total": total,
            "has_more": has_more,
            "by_category": by_category,
        }

    def existing_slugs(self, category: str) -> set[str]:
        """Return the set of item slugs already on disk for a category.

        Cheap — globs ``*.md`` filenames, no frontmatter reads. Used by the
        CV-import commit path to dedup re-imports (skip items whose slug
        already exists) instead of letting create_item's collision-suffix
        manufacture ``foo-2`` / ``foo-3`` duplicates. Unknown / empty
        category → empty set (never raises).
        """
        try:
            cat_dir = self._paths.resolve(f"{_ITEMS_DIR}/{category}")
        except Exception:  # noqa: BLE001
            return set()
        if not cat_dir.is_dir():
            return set()
        return {p.stem for p in cat_dir.glob("*.md") if is_valid_item_slug(p.stem)}

    def get_item(self, category: str, slug: str) -> dict[str, Any]:
        """Return full body + parsed frontmatter for one item.

        Raises:
            KeyError: invalid category or slug shape (route → 400/404).
            FileNotFoundError: valid identifiers but no file on disk (404).
        """
        self._require_valid_category(category)
        if not is_valid_item_slug(slug):
            raise KeyError(f"invalid item slug shape: {slug!r}")
        rel = self._item_path(category, slug)
        doc = self._reader.read(rel)
        body = doc.content or ""
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
        return {
            "category": category,
            "slug": slug,
            "path": rel,
            "metadata": meta,
            "content": body,
        }

    def create_item(
        self,
        *,
        category: str,
        title: str,
        body: str = "",
        frontmatter_fields: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Create a new item file in the given category.

        Slug derived from title; collisions get a numeric suffix.

        Returns:
            ``{category, slug, path, created_at}``

        Raises:
            KeyError: unknown category.
            ValueError: empty title.
        """
        self._require_valid_category(category)
        if not isinstance(title, str) or not title.strip():
            raise ValueError("title is required")

        base_slug = derive_item_slug(title)
        cat_dir = self._paths.resolve(f"{_ITEMS_DIR}/{category}")
        cat_dir.mkdir(parents=True, exist_ok=True)
        slug = base_slug
        suffix = 1
        while (cat_dir / f"{slug}.md").exists():
            suffix += 1
            slug = f"{base_slug}-{suffix}"
            if suffix > 100:
                raise RuntimeError(
                    f"collision storm: 100+ items with similar title in {category}"
                )

        now = _now_iso()
        meta: dict[str, Any] = {
            "category": category,
            "title": title.strip(),
            "slug": slug,
            "tags": [],
            "relevance_hints": [],
            "display_order": 100,
            "created_at": now,
            "updated_at": now,
        }
        # Merge caller-provided frontmatter on top, but never let caller
        # override the structural identifiers.
        if frontmatter_fields:
            for k, v in frontmatter_fields.items():
                if k in ("category", "slug", "created_at"):
                    continue
                meta[k] = v
        # Normalise tag/relevance lists.
        meta["tags"] = [str(t).strip() for t in (meta.get("tags") or []) if str(t).strip()]
        meta["relevance_hints"] = [
            str(t).strip() for t in (meta.get("relevance_hints") or []) if str(t).strip()
        ]

        rel = self._item_path(category, slug)
        post = frontmatter.Post(body or "", **meta)
        self._writer.write(
            rel,
            frontmatter.dumps(post),
            versioned=False,  # new items aren't edits — no history needed
            trust_reason="career_item_edit",
        )
        self._log_activity(
            action="career_item_created",
            summary=f"Career item created: {category}/{slug}",
            importance="medium",
            details={"category": category, "slug": slug, "title": title.strip()},
        )
        return {
            "category": category,
            "slug": slug,
            "path": rel,
            "created_at": now,
        }

    def update_item(
        self,
        category: str,
        slug: str,
        *,
        title: str | None = None,
        body: str | None = None,
        frontmatter_fields: dict[str, Any] | None = None,
        merge: bool = True,
    ) -> dict[str, Any]:
        """Update an existing item.

        Args:
            category: category slug.
            slug: item slug.
            title: when set, updates the title (slug is NOT auto-renamed —
                rename via a separate method to keep external references stable).
            body: when set, replaces the entire body.
            frontmatter_fields: when set, merges (or replaces if merge=False)
                into existing frontmatter. Structural keys (category, slug,
                created_at) are protected.
            merge: when True (default), patch frontmatter — only listed keys
                change. When False, replace frontmatter entirely.

        Returns ``{category, slug, path, updated_fields}``.
        """
        self._require_valid_category(category)
        if not is_valid_item_slug(slug):
            raise KeyError(f"invalid item slug shape: {slug!r}")
        rel = self._item_path(category, slug)
        doc = self._reader.read(rel)
        existing_meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
        existing_body = doc.content or ""

        if merge:
            new_meta = dict(existing_meta)
        else:
            # Preserve structural identifiers even on full replace.
            new_meta = {
                "category": category,
                "slug": slug,
                "created_at": existing_meta.get("created_at", _now_iso()),
            }

        updated_fields: list[str] = []
        if title is not None:
            if not isinstance(title, str) or not title.strip():
                raise ValueError("title cannot be empty if provided")
            new_meta["title"] = title.strip()
            updated_fields.append("title")
        if frontmatter_fields:
            for k, v in frontmatter_fields.items():
                if k in ("category", "slug", "created_at"):
                    continue
                new_meta[k] = v
                updated_fields.append(k)

        new_body = body if body is not None else existing_body
        if body is not None:
            updated_fields.append("body")

        new_meta["updated_at"] = _now_iso()
        # Normalise list fields if present.
        if "tags" in new_meta and isinstance(new_meta["tags"], list):
            new_meta["tags"] = [str(t).strip() for t in new_meta["tags"] if str(t).strip()]
        if "relevance_hints" in new_meta and isinstance(new_meta["relevance_hints"], list):
            new_meta["relevance_hints"] = [
                str(t).strip() for t in new_meta["relevance_hints"] if str(t).strip()
            ]

        post = frontmatter.Post(new_body, **new_meta)
        self._writer.write(
            rel,
            frontmatter.dumps(post),
            versioned=True,
            trust_reason="career_item_edit",
        )
        self._log_activity(
            action="career_item_updated",
            summary=f"Career item updated: {category}/{slug}",
            importance="low",
            details={
                "category": category,
                "slug": slug,
                "fields": sorted(set(updated_fields)),
            },
        )
        return {
            "category": category,
            "slug": slug,
            "path": rel,
            "updated_fields": sorted(set(updated_fields)),
        }

    # ------------------------------------------------------------------
    # Composition helpers (consumed by CV builder + cover-letter generator)
    # ------------------------------------------------------------------

    def render_items_as_facts_text(
        self,
        selection: list[dict[str, str]] | None,
    ) -> str:
        """Compose selected items into a single facts-text blob.

        Produces the SAME shape ``CareerService._read_facts_for_llm`` does
        (category-headed sections joined by blank lines) so the existing
        CV builder + cover-letter generator + JD analyzer consume the
        items-based composition without contract changes.

        Args:
            selection: list of ``{category, slug}`` dicts naming items to
                include. Order preserved (caller controls CV section
                ordering). Items with unreadable files are silently
                dropped — never raises.

        Returns the composed text (may be empty if nothing resolves).
        """
        if not isinstance(selection, list) or not selection:
            return ""
        sections: dict[str, list[str]] = {}
        order: list[str] = []
        for entry in selection:
            if not isinstance(entry, dict):
                continue
            cat = entry.get("category")
            slug = entry.get("slug")
            if not isinstance(cat, str) or not isinstance(slug, str):
                continue
            if cat not in {c.slug for c in self.list_categories()}:
                continue
            if not is_valid_item_slug(slug):
                continue
            try:
                doc_dict = self.get_item(cat, slug)
            except Exception:  # noqa: BLE001 — missing / unreadable file
                continue
            meta = doc_dict.get("metadata", {})
            body = doc_dict.get("content", "")
            title = str(meta.get("title", slug.replace("-", " ").title()))
            chunk_parts: list[str] = [f"### {title}"]
            # Surface key structured fields inline before the body so
            # the LLM can ground claims without parsing frontmatter.
            for key in (
                "organization", "institution", "issuer", "venue",
                "start_date", "end_date", "current", "url",
                "proficiency", "years_experience", "subcategory",
                "fluency",
            ):
                val = meta.get(key)
                if val in (None, "", False):
                    continue
                label = key.replace("_", " ").title()
                chunk_parts.append(f"_{label}_: {val}")
            tags = meta.get("tags") or []
            if isinstance(tags, list) and tags:
                chunk_parts.append("_Tags_: " + ", ".join(str(t) for t in tags))
            body_stripped = (body or "").strip()
            if body_stripped:
                chunk_parts.append("")
                chunk_parts.append(body_stripped)
            chunk = "\n".join(chunk_parts).strip()
            if cat not in sections:
                sections[cat] = []
                order.append(cat)
            sections[cat].append(chunk)

        if not sections:
            return ""
        out_parts: list[str] = []
        for cat in order:
            label = cat.replace("-", " ").title()
            out_parts.append(f"## {label}\n\n" + "\n\n".join(sections[cat]))
        return "\n\n".join(out_parts).strip()

    def all_items_for_suggestion(self) -> list[dict[str, Any]]:
        """Return every item's frontmatter + slug for the suggest engine.

        Pure read; never raises. Used by ``CareerService.suggest_items_for_application``
        to score items against gap report terms.
        """
        out: list[dict[str, Any]] = []
        for cat in DEFAULT_ITEM_CATEGORIES + tuple(
            c.slug for c in self.list_categories() if not c.is_default
        ):
            cat_dir = self._paths.resolve(f"{_ITEMS_DIR}/{cat}")
            if not cat_dir.is_dir():
                continue
            for path in cat_dir.glob("*.md"):
                slug = path.stem
                if not is_valid_item_slug(slug):
                    continue
                rel = self._item_path(cat, slug)
                try:
                    doc = self._reader.read(rel)
                    meta = doc.metadata if isinstance(doc.metadata, dict) else {}
                    body = doc.content or ""
                except Exception:  # noqa: BLE001
                    continue
                out.append({
                    "category": cat,
                    "slug": slug,
                    "title": str(meta.get("title", slug)),
                    "tags": [str(t).strip() for t in (meta.get("tags") or [])
                             if isinstance(t, (str, int))],
                    "relevance_hints": [
                        str(t).strip() for t in (meta.get("relevance_hints") or [])
                        if isinstance(t, (str, int))
                    ],
                    "body_lower": body.lower(),
                    "display_order": int(meta.get("display_order", 100))
                    if isinstance(meta.get("display_order"), (int, float, str))
                    and str(meta.get("display_order", "")).lstrip("-").isdigit()
                    else 100,
                })
        return out

    # ------------------------------------------------------------------
    # Legacy → items migration (one-shot import helper)
    # ------------------------------------------------------------------

    def migrate_legacy_facts_to_items(
        self,
        *,
        confirm: bool = False,
        categories: list[str] | None = None,
        force: bool = False,
    ) -> dict[str, Any]:
        """Import existing legacy single-file fact bodies into items.

        Reads each of the 6 legacy facts at ``career/facts/<cat>.md``,
        splits on ``## `` headings via ``parse_legacy_fact_into_items``,
        and creates one item per heading block in the corresponding
        items category (LEGACY_TO_ITEM_CATEGORY map).

        Args:
            confirm: when False (default) returns the plan WITHOUT
                writing — UI / CLI shows the user what would be created.
                When True, actually creates the items.
            categories: optional subset of legacy categories to migrate
                (e.g. ``["work-history"]``). None = all 6.

        Returns:
            ``{
                migrated: bool,                 # echoes confirm
                plan: {legacy_cat: {target_cat, items: [{title, slug?, ...}]}},
                created_total: int,             # only meaningful when confirm=True
                skipped_template_only: list[str],   # legacy categories with no real content
                errors: list[str],
            }``

        Idempotent since 2026-08-16: a legacy file already stamped
        ``migrated_to_items_at`` is SKIPPED (reported under
        ``skipped_already_migrated``) unless ``force=True`` — re-running
        used to mint ``-2`` / ``-3`` duplicates. On ``confirm=True`` each
        source file that yielded items is stamped after its items are
        created (the stamp is what makes the next run a no-op).
        """
        plan: dict[str, Any] = {}
        skipped_template_only: list[str] = []
        skipped_already_migrated: list[str] = []
        errors: list[str] = []
        created_total = 0
        stamped: list[str] = []

        target_legacy_cats = list(LEGACY_TO_ITEM_CATEGORY.keys())
        if categories is not None:
            target_legacy_cats = [c for c in categories if c in LEGACY_TO_ITEM_CATEGORY]

        for legacy_cat in target_legacy_cats:
            target_cat = LEGACY_TO_ITEM_CATEGORY[legacy_cat]
            rel = f"career/facts/{legacy_cat}.md"
            try:
                doc = self._reader.read(rel)
                body = doc.content or ""
                doc_meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
            except FileNotFoundError:
                skipped_template_only.append(legacy_cat)
                continue
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{legacy_cat}: read failed: {exc}")
                continue
            if not force and str(doc_meta.get("migrated_to_items_at") or "").strip():
                skipped_already_migrated.append(legacy_cat)
                continue

            parsed_items = parse_legacy_fact_into_items(legacy_cat, body)
            if not parsed_items:
                skipped_template_only.append(legacy_cat)
                continue

            plan_entries: list[dict[str, str]] = []
            for parsed in parsed_items:
                entry: dict[str, str] = {
                    "title": parsed["title"],
                    "body_preview": parsed["body"][:160],
                }
                if confirm:
                    try:
                        result = self.create_item(
                            category=target_cat,
                            title=parsed["title"],
                            body=parsed["body"],
                            frontmatter_fields={
                                "tags": [],
                                "relevance_hints": [],
                                "imported_from_legacy": True,
                                "legacy_source_category": legacy_cat,
                            },
                        )
                        entry["slug"] = result["slug"]
                        entry["status"] = "created"
                        created_total += 1
                    except Exception as exc:  # noqa: BLE001
                        entry["status"] = f"failed:{exc}"
                        errors.append(f"{legacy_cat}/{parsed['title']}: {exc}")
                else:
                    entry["status"] = "would_create"
                plan_entries.append(entry)

            plan[legacy_cat] = {
                "target_category": target_cat,
                "items": plan_entries,
                "count": len(plan_entries),
            }
            if confirm and any(e.get("status") == "created" for e in plan_entries):
                # Stamp the SOURCE so a re-run is a no-op; the user's file
                # itself is kept (their text) — never deleted here.
                try:
                    doc_meta["migrated_to_items_at"] = _now_iso()
                    self._writer.write(
                        rel,
                        frontmatter.dumps(frontmatter.Post(body, **doc_meta)),
                        versioned=True,
                        trust_reason="career_facts_edit",
                    )
                    stamped.append(legacy_cat)
                except Exception as exc:  # noqa: BLE001
                    errors.append(f"{legacy_cat}: migrated but stamp failed: {exc}")

        if confirm and created_total > 0:
            self._log_activity(
                action="career_legacy_facts_migrated",
                summary=f"Migrated {created_total} legacy fact entries into items",
                importance="medium",
                details={
                    "created_total": created_total,
                    "skipped_template_only": skipped_template_only,
                    "errors_count": len(errors),
                    "plan_summary": {k: v["count"] for k, v in plan.items()},
                },
            )

        return {
            "migrated": confirm,
            "plan": plan,
            "created_total": created_total,
            "skipped_template_only": skipped_template_only,
            "skipped_already_migrated": skipped_already_migrated,
            "stamped": stamped,
            "errors": errors,
        }

    def delete_item(self, category: str, slug: str) -> dict[str, Any]:
        """Delete an item. Idempotent.

        Returns ``{deleted: True, category, slug}`` on real delete OR
        ``{deleted: False, category, slug, reason}`` on no-op.
        """
        self._require_valid_category(category)
        if not is_valid_item_slug(slug):
            return {
                "deleted": False,
                "category": category,
                "slug": slug,
                "reason": "invalid_slug",
            }
        rel = self._item_path(category, slug)
        phys = self._paths.resolve(rel)
        if not phys.is_file():
            return {
                "deleted": False,
                "category": category,
                "slug": slug,
                "reason": "not_found",
            }
        try:
            phys.unlink()
        except OSError as exc:
            raise RuntimeError(
                f"failed to delete item {category}/{slug}: {exc}"
            ) from exc
        self._log_activity(
            action="career_item_deleted",
            summary=f"Career item deleted: {category}/{slug}",
            importance="medium",
            details={"category": category, "slug": slug},
        )
        return {"deleted": True, "category": category, "slug": slug}

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    @staticmethod
    def _item_path(category: str, slug: str) -> str:
        return f"{_ITEMS_DIR}/{category}/{slug}.md"

    def _require_valid_category(self, category: str) -> None:
        if not isinstance(category, str):
            raise KeyError(f"category must be str, got {type(category).__name__}")
        valid = {c.slug for c in self.list_categories()}
        if category not in valid:
            raise KeyError(
                f"unknown category {category!r}. Valid: {sorted(valid)}"
            )

    @staticmethod
    def _meta_from_doc(
        *,
        category: str,
        slug: str,
        rel: str,
        frontmatter_meta: dict[str, Any],
        body: str,
        size_bytes: int,
    ) -> ItemMeta:
        title_raw = frontmatter_meta.get("title")
        title = str(title_raw).strip() if title_raw else slug.replace("-", " ").title()
        tags_raw = frontmatter_meta.get("tags")
        tags = [str(t).strip() for t in tags_raw if isinstance(t, (str, int))] if isinstance(tags_raw, list) else []
        hints_raw = frontmatter_meta.get("relevance_hints")
        hints = (
            [str(t).strip() for t in hints_raw if isinstance(t, (str, int))]
            if isinstance(hints_raw, list) else []
        )
        try:
            display_order = int(frontmatter_meta.get("display_order", 100))
        except (TypeError, ValueError):
            display_order = 100
        updated_at = str(frontmatter_meta.get("updated_at") or frontmatter_meta.get("created_at") or "")
        excerpt = ""
        if body:
            stripped = re.sub(r"^[#>*-]+\s*", "", body.strip().split("\n", 1)[0]).strip()
            excerpt = stripped[:120]
        return ItemMeta(
            category=category,
            slug=slug,
            title=title,
            path=rel,
            tags=tags,
            relevance_hints=hints,
            display_order=display_order,
            updated_at=updated_at,
            size_bytes=size_bytes,
            organization=str(frontmatter_meta.get("organization", "")).strip(),
            start_date=str(frontmatter_meta.get("start_date", "")).strip(),
            end_date=str(frontmatter_meta.get("end_date", "")).strip(),
            current=bool(frontmatter_meta.get("current", False)),
            subcategory=str(frontmatter_meta.get("subcategory", "")).strip(),
            proficiency=str(frontmatter_meta.get("proficiency", "")).strip(),
            summary_excerpt=excerpt,
        )

    @staticmethod
    def _meta_to_dict(m: ItemMeta) -> dict[str, Any]:
        return {
            "category": m.category,
            "slug": m.slug,
            "title": m.title,
            "path": m.path,
            "tags": list(m.tags),
            "relevance_hints": list(m.relevance_hints),
            "display_order": m.display_order,
            "updated_at": m.updated_at,
            "size_bytes": m.size_bytes,
            "organization": m.organization,
            "start_date": m.start_date,
            "end_date": m.end_date,
            "current": m.current,
            "subcategory": m.subcategory,
            "proficiency": m.proficiency,
            "summary_excerpt": m.summary_excerpt,
        }

    def _log_activity(
        self,
        *,
        action: str,
        summary: str,
        importance: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        logger = self._activity
        if logger is None:
            return
        try:
            log_fn = getattr(logger, "log", None)
            if log_fn is None:
                return
            log_fn(
                category="career",
                action=action,
                summary=summary,
                importance=importance,
                details=details or {},
            )
        except Exception as exc:  # noqa: BLE001
            log.debug("activity logger raised on %s: %s", action, exc)


__all__ = [
    "DEFAULT_ITEM_CATEGORIES",
    "CATEGORY_METADATA",
    "CategoryInfo",
    "ItemMeta",
    "CareerItemsService",
    "is_valid_category_slug",
    "is_valid_item_slug",
    "derive_item_slug",
    "load_user_categories",
    "list_all_categories",
    "parse_legacy_fact_into_items",
    "LEGACY_TO_ITEM_CATEGORY",
]


# ────────────────────────────────────────────────────────────────────
# Legacy → items migration (Slice 4 follow-up)
# ────────────────────────────────────────────────────────────────────
# Maps legacy single-file fact categories (6 entries from
# templates.FACT_CATEGORIES) onto the items system's 12-entry enum.
# Inline arch:deterministic — closed mapping; adding a new legacy
# category would require a deliberate cross-cutting change.
LEGACY_TO_ITEM_CATEGORY: dict[str, str] = {  # arch:deterministic — fixed 6→12 mapping
    "work-history":    "work-experience",
    "education":       "education",
    "skills":          "skills",
    "projects":        "projects",
    "achievements":    "achievements",
    "recommendations": "recommendations",
}


def _has_real_content(body: str) -> bool:
    """Heuristic: does this body have actual user content, or only template placeholders?

    The shipped templates ship every example line wrapped in
    ``[e.g., "..."]`` markers (matching the ProfilePage placeholder
    convention). When EVERY non-empty, non-heading line still starts
    with that marker, the user has not edited the file. Skip migration.
    """
    if not body or not body.strip():
        return False
    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    if not lines:
        return False
    real_lines = [
        ln for ln in lines
        if not ln.startswith("[e.g.,") and not ln.startswith("#")
    ]
    # Need at least one substantive non-placeholder line to call this "real".
    return len(real_lines) > 0


def parse_legacy_fact_into_items(
    legacy_category: str,
    legacy_body: str,
) -> list[dict[str, str]]:
    """Pure function: split a legacy single-file fact body into items.

    Strategy: each ``## Heading`` block becomes one item — title = the
    heading text, body = the content between that heading and the next
    ``## `` (or end of file). The pre-heading prose at the top of the
    file (if any) is treated as a single "Overview" item only when it
    contains real content.

    Args:
        legacy_category: one of the 6 legacy FACT_CATEGORIES.
        legacy_body: the file body AFTER frontmatter removal.

    Returns:
        list of ``{title, body}`` dicts ready for ``create_item``.
        Empty list when the legacy body is template-only / blank.

    Filters out items whose body is all-placeholder via
    ``_has_real_content``. Caller decides what to do with the empty
    return (skip the category, surface a warning, etc.).
    """
    if not isinstance(legacy_category, str) or legacy_category not in LEGACY_TO_ITEM_CATEGORY:
        return []
    if not isinstance(legacy_body, str) or not legacy_body.strip():
        return []

    lines = legacy_body.splitlines()
    items: list[dict[str, str]] = []
    current_title: str | None = None
    current_body_lines: list[str] = []

    def _flush_current() -> None:
        nonlocal current_title, current_body_lines
        if current_title is None:
            return
        body_text = "\n".join(current_body_lines).strip()
        # Load-bearing: BODY content is the signal. A real-looking title
        # over a placeholder body is still placeholder. Without this rule
        # the shipped template's "[e.g., \"## Acme Corp\"]" lines would
        # leak through as fake items.
        if _has_real_content(body_text):
            items.append({
                "title": current_title.strip(),
                "body": body_text,
            })
        current_title = None
        current_body_lines = []

    for raw in lines:
        line = raw.rstrip()
        if line.startswith("## "):
            # Flush whatever was being built.
            _flush_current()
            current_title = line[3:].strip()
            current_body_lines = []
        elif current_title is not None:
            current_body_lines.append(raw)
        # Else: pre-heading prose (file-level instructions in shipped
        # templates). Deliberately DROPPED — the migration's job is to
        # extract `##`-section items. A user who wants a summary/overview
        # item can create one explicitly via the items UI; promoting
        # pre-heading prose here would import the templates' instruction
        # blocks as fake items on first migration.

    _flush_current()
    return items
