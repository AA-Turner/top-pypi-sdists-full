"""CareerService — listings, applications, CV/cover-letter generation, and
the retirement of the legacy six-file "facts".

**Facts are per-item files** (``career/items/``, ``CareerItemsService``) —
consolidated 2026-08-16 (owner decision: "facts are facts"). This service
owns the job-search pipeline around them: listings (import, screen),
applications (gap analysis, CV, cover letter, item selection) and the
listing/application CRUD. It reads the user's facts THROUGH the wired items
service (``_items_service``); the engines' facts text is the application's
``selected_items`` when set, else all fact items.

The Phase-1 model — six single markdown files under ``career/facts/`` — is
retired. Nothing scaffolds or edits it. What remains here is the exit for a
vault that predates the consolidation: ``retire_pristine_legacy_facts``
(boot; removes untouched templates only), ``legacy_facts_status`` (the
Facts page's import banner), ``get_fact`` (import preview) and
``stamp_legacy_fact_migrated``. ``_read_facts_for_llm`` reads those old
files only as a last resort and never feeds template placeholders.

Architectural invariants:
    1. ``FACT_CATEGORIES`` is a closed enum tagged ``# arch:deterministic`` in
       ``templates.py``. Path injection is impossible — every legacy category
       is validated against the frozen set.
    2. Writes go through ``VaultWriter`` with ``trust_reason="career_..."``
       so the runtime guard accepts them without forcing every route to
       authorize a specific contract action (same pattern as graph
       persistence, session 59).
    3. Fail-soft at every boundary. A broken activity logger, missing reader,
       or write failure NEVER raises into the chat path.
"""
from __future__ import annotations

import logging
import re
import unicodedata
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import frontmatter

from agntspace.career.templates import (
    APPLICATION_FRONTMATTER_FIELDS,
    APPLICATION_METADATA_TEMPLATE,
    APPLICATION_STATUSES,
    DEFAULT_FACT_TEMPLATES,
    FACT_CATEGORIES,
    LISTING_FRONTMATTER_FIELDS,
    LISTING_STATUSES,
    LISTING_TEMPLATE,
    is_valid_application_status,
    is_valid_listing_status,
)
from agntspace.vault.paths import VaultPaths
from agntspace.vault.reader import VaultReader
from agntspace.vault.writer import VaultWriter

log = logging.getLogger(__name__)


def _record_llm_crash(template: str, exc: BaseException, fallback: str) -> str:
    """Log an LLM failure and return the message the route should show.

    A non-retryable provider rejection keeps the closed ``*_crashed`` reason
    code (the UI union) and replaces the "crashed unexpectedly" sentence
    with the provider's own reason.
    """
    from agntspace.llm.base import log_llm_failure

    if log_llm_failure(log, template, exc=exc):
        reason = (getattr(exc, "reason", "") or str(exc)).strip()
        return reason or fallback
    return fallback

# Closed enum re-exported for callers that import from service directly.
__all__ = [
    "CareerService",
    "FACT_CATEGORIES",
    "FactMeta",
    "ListingMeta",
    "LISTING_STATUSES",
]


_FACTS_DIR = "career/facts"  # logical path; VaultPaths resolves to agntspace-career/facts
_LISTINGS_DIR = "career/listings"  # → agntspace-career/listings
_APPLICATIONS_DIR = "career/applications"  # → agntspace-career/applications/{slug}/{metadata.md, cv.docx, ...}


def _int_or_none(value: object) -> int | None:
    """Frontmatter int reader — ``None`` for missing / non-numeric."""
    if value is None or value == "":
        return None
    try:
        return int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


@dataclass(frozen=True)
class FactMeta:
    """Per-category status of a LEGACY facts file (``career/facts/<cat>.md``).

    The six-file model was superseded by per-item facts (``career/items/``,
    ``CareerItemsService``) — consolidated 2026-08-16, owner decision "facts
    are facts". This record now exists only to answer the migration
    question for a vault that predates the consolidation: does the old file
    still hold content the user wrote, and has it been imported?
    """
    category: str                # one of FACT_CATEGORIES
    path: str                    # logical vault path (e.g. "career/facts/skills.md")
    exists: bool                 # False when no legacy file is on disk (the normal state now)
    size_bytes: int              # 0 if missing
    last_updated: str            # frontmatter ``last_updated`` if non-empty, else file mtime ISO
    is_empty: bool               # True if the file body still matches the shipped template (heuristic)
    days_since_update: int | None = None
    freshness: str = "unknown"
    # 2026-08-16 — the two answers the Facts page needs for an old file:
    has_user_content: bool = False   # not a pristine template → the user typed something
    migrated_at: str = ""            # ``migrated_to_items_at`` stamp once imported into items


# Per-category freshness thresholds in days. Each tuple is (aging, stale).
# Beyond stale is always "very_stale". Defaults pinned to domain-stable
# refresh cadences: skills change quarterly, work-history every 6 mo,
# education annually, recommendations rarely.
# Inline arch:deterministic marker per CLAUDE.md Rule 12 + lessons.md
# (block-comment markers above don't satisfy the scanner).
_FRESHNESS_THRESHOLDS_DAYS: dict[str, tuple[int, int]] = {  # arch:deterministic — domain-stable refresh cadences
    "work-history":     (180, 365),
    "education":        (365, 730),
    "skills":           (90, 180),
    "projects":         (180, 365),
    "achievements":     (180, 365),
    "recommendations":  (365, 730),
}


def compute_freshness(
    last_updated: str,
    category: str,
    *,
    now: datetime | None = None,
) -> tuple[int | None, str]:
    """Return ``(days_since_update, freshness)`` for a fact's last-edit ts.

    Args:
        last_updated: ISO-8601 timestamp string from frontmatter / mtime,
            empty string when missing.
        category: One of FACT_CATEGORIES (used to look up per-category
            thresholds). Unknown categories fall back to the median
            (180 aging, 365 stale).
        now: Override for testability. Defaults to ``datetime.now(UTC)``.

    Returns:
        ``(days, freshness)``. ``days`` is ``None`` when the timestamp
        cannot be parsed OR ``last_updated`` is empty (the file was never
        edited). ``freshness`` is one of:
            ``"fresh"``       — within aging threshold
            ``"aging"``       — between aging + stale
            ``"stale"``       — between stale + 2× stale
            ``"very_stale"``  — beyond 2× stale
            ``"unknown"``     — when ``days`` is ``None``

        Negative days (future timestamp due to clock drift) → ``"fresh"``
        with the actual negative day count preserved.

    Never raises; malformed input + missing timestamp both return
    ``(None, "unknown")``.
    """
    if not last_updated:
        return (None, "unknown")
    try:
        ts = datetime.fromisoformat(last_updated)
    except (ValueError, TypeError):
        return (None, "unknown")
    # Bare dates / naive datetimes default to UTC so the diff math works
    # consistently regardless of how the stamp was written.
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=UTC)
    current = now if now is not None else datetime.now(UTC)
    days = int((current - ts).total_seconds() // 86400)
    aging, stale = _FRESHNESS_THRESHOLDS_DAYS.get(category, (180, 365))
    if days < aging:
        return (days, "fresh")
    if days < stale:
        return (days, "aging")
    if days < (stale * 2):
        return (days, "stale")
    return (days, "very_stale")


@dataclass(frozen=True)
class ListingMeta:
    """Per-listing summary returned by ``list_listings``."""
    slug: str
    path: str                    # logical vault path (e.g. "career/listings/stripe-platform-eng-2026-05.md")
    company: str
    role: str
    status: str                  # one of LISTING_STATUSES
    url: str
    deadline: str                # ISO date string or empty
    posted_at: str               # ISO date string or empty
    created_at: str              # ISO timestamp
    enrichment_status: str = ""  # "pending" | "complete" | "failed" | "skipped" | "" (legacy/no-enrichment-pending)
    # Career-coach screening (2026-08-16). ``verdict`` is the EFFECTIVE one:
    # the user's override when present, else the coach's. Empty = unscreened.
    screen_status: str = ""      # "" | pending | screened | failed | skipped
    screen_score: int | None = None
    screen_verdict: str = ""     # coach's band
    screen_user_verdict: str = ""
    screen_verdict_source: str = ""
    screened_at: str = ""
    screen_summary: str = ""
    # The user's own annotations (frontmatter `notes` — a LIST of dated
    # entries, see normalize_notes). Rows carry the joined text, newest
    # first: list_listings already reads every file's frontmatter so this
    # costs no extra I/O, and the agent tool forwards these rows, which is
    # what makes the notes agent-visible (Rule 25) without a second read
    # path. `notes_count` is the true entry count (Rule 20).
    notes: str = ""
    notes_count: int = 0

    @property
    def verdict(self) -> str:
        return self.screen_user_verdict or self.screen_verdict


@dataclass(frozen=True)
class ApplicationMeta:
    """Per-application summary returned by ``list_applications``.

    Phase 3 — Slice A. Each application lives at
    ``agntspace-career/applications/<slug>/metadata.md`` plus sibling
    deliverable files (cv.docx, cover_letter.docx, jd_analysis.md)
    inside the same folder.
    """
    slug: str
    path: str                    # logical vault path to the metadata.md file
    folder: str                  # logical vault path to the application folder
    listing_slug: str            # linked listing
    status: str                  # one of APPLICATION_STATUSES
    created_at: str              # ISO timestamp
    generated_assets: list[str]  # relative paths inside the folder (e.g. ["cv.docx"])


# ── Pure helpers (testable without the service) ────────────────────

def normalize_notes(value: object) -> list[dict[str, str]]:
    """The listing's notes as a list of ``{at, text}`` entries, newest first.

    ONE substrate, two historical shapes: the first cut (2026-08-21, never
    released) stored a single string — normalized here to one UNDATED entry
    (``at: ""`` — we do not know when it was written, and inventing a
    timestamp would be fabricated data). Anything malformed is dropped
    rather than crashing the list view. Entries sort newest first; undated
    legacy entries sink to the end.
    """
    if isinstance(value, str):
        text = value.strip()
        return [{"at": "", "text": text}] if text else []
    if not isinstance(value, list):
        return []
    entries: list[dict[str, str]] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        text = str(item.get("text", "") or "").strip()
        if not text:
            continue
        entries.append({"at": str(item.get("at", "") or "").strip(), "text": text})
    entries.sort(key=lambda e: e["at"], reverse=True)
    return entries


def notes_preview(entries: list[dict[str, str]]) -> str:
    """Row/agent rendering: every note's text, newest first, one per line."""
    return "\n".join(e["text"] for e in entries)


_SLUG_TRAILING = re.compile(r"-+$")
_SLUG_LEADING = re.compile(r"^-+")
_SLUG_BAD = re.compile(r"[^a-z0-9]+")


def derive_listing_slug(company: str, role: str, posted_at: str = "") -> str:
    """Build a deterministic, URL-safe slug from a listing's identity.

    Format: ``<company>-<role-head>-<YYYY-MM>``. Year-month suffix lets the
    same company + role be tracked across re-postings (companies frequently
    re-list the same req months apart). Falls back to current YYYY-MM when
    posted_at is empty so a slug always carries a date component.

    The slug must round-trip through pathlib + URL encoding without
    surprises — strict ASCII-lower-with-dashes only.
    """
    if not isinstance(company, str) or not company.strip():
        raise ValueError("company is required for slug derivation")
    if not isinstance(role, str) or not role.strip():
        raise ValueError("role is required for slug derivation")

    # ASCII-fold diacritics (Müller → muller) so slugs don't depend on Unicode form.
    def _ascii(s: str) -> str:
        norm = unicodedata.normalize("NFKD", s)
        ascii_only = norm.encode("ascii", "ignore").decode("ascii")
        return ascii_only.lower()

    company_slug = _SLUG_BAD.sub("-", _ascii(company)).strip("-")
    role_head = " ".join(role.split()[:3])  # cap role at first 3 words to keep slugs reasonable
    role_slug = _SLUG_BAD.sub("-", _ascii(role_head)).strip("-")

    # Year-month suffix. LOCAL month — this lands in the on-disk filename
    # (``listings/<slug>.md``), which is a calendar bucket, not an instant.
    # The record's own ``created_at`` stays UTC (see _now_iso).
    from agntspace.infra.timezone import now_local

    if posted_at and isinstance(posted_at, str) and len(posted_at) >= 7:
        # Accept YYYY-MM, YYYY-MM-DD, full ISO timestamp — slice the leading YYYY-MM.
        ym = posted_at[:7]
        if re.match(r"^\d{4}-\d{2}$", ym):
            date_suffix = ym
        else:
            date_suffix = now_local().strftime("%Y-%m")
    else:
        date_suffix = now_local().strftime("%Y-%m")

    parts = [p for p in (company_slug, role_slug, date_suffix) if p]
    slug = "-".join(parts)
    slug = _SLUG_LEADING.sub("", slug)
    slug = _SLUG_TRAILING.sub("", slug)
    if not slug:
        raise ValueError(
            f"derive_listing_slug produced empty slug from "
            f"company={company!r}, role={role!r}"
        )
    return slug


def normalize_tech_stack(value: object) -> list[str]:
    """Coerce a freeform tech_stack input to a clean list of strings.

    Accepts list, comma-string, or single string. Drops empty/whitespace
    entries. Preserves caller order (de-dup keeps first occurrence).
    """
    if value is None:
        return []
    if isinstance(value, str):
        items = [p.strip() for p in value.split(",")]
    elif isinstance(value, (list, tuple)):
        items = [str(p).strip() for p in value]
    else:
        return []
    seen: set[str] = set()
    out: list[str] = []
    for it in items:
        if not it or it in seen:
            continue
        seen.add(it)
        out.append(it)
    return out


def _yaml_tech_stack(items: list[str]) -> str:
    """Render a tech_stack list as inline YAML for the listing template."""
    if not items:
        return "[]"
    # Quote each entry; escape embedded double quotes.
    quoted = ", ".join(f'"{it.replace(chr(34), chr(39))}"' for it in items)
    return f"[{quoted}]"


def derive_application_slug(listing_slug: str, attempt: int = 1) -> str:
    """Build a deterministic, URL-safe slug for an application.

    Phase 3 — Slice A. Format: ``<listing_slug>-app-<NN>`` where NN is
    zero-padded to 2 digits. First application to a listing → ``-app-01``;
    retry → ``-app-02``; etc. Numeric suffix lets the user retry an
    application (e.g. after improving facts/, regenerate the CV) without
    losing the prior application's artifacts.

    The slug must round-trip through pathlib + URL encoding without
    surprises — strict ASCII-lower-with-dashes only.

    Args:
        listing_slug: the slug of the listing this application targets.
            MUST be a valid listing slug (already passes
            ``CareerService._validate_slug``); we re-validate the shape
            defensively here so a caller can't sneak a path-injection
            string through.
        attempt: 1-based retry counter. Defaults to 1 (the first
            application against this listing).

    Raises:
        ValueError: listing_slug empty / bad shape OR attempt < 1.
    """
    if not isinstance(listing_slug, str) or not listing_slug.strip():
        raise ValueError("listing_slug is required for application slug derivation")
    # Re-validate the listing slug shape (defensive — closes path-injection class).
    if "/" in listing_slug or "\\" in listing_slug or ".." in listing_slug:
        raise ValueError(
            f"listing_slug contains forbidden chars: {listing_slug!r}"
        )
    if not re.match(r"^[a-z0-9][a-z0-9-]*[a-z0-9]$|^[a-z0-9]$", listing_slug):
        raise ValueError(
            f"listing_slug must be ASCII lowercase + digits + hyphens "
            f"(got {listing_slug!r})"
        )
    if not isinstance(attempt, int) or attempt < 1:
        raise ValueError(f"attempt must be a positive integer, got {attempt!r}")
    return f"{listing_slug}-app-{attempt:02d}"


class CareerService:
    """Manage the user's professional facts (Phase 1 of the career subsystem).

    Phase 2+ additions (listings, applications, CV generation) will be
    sibling methods on this same class so the activity-logger + vault-paths
    dependency wiring lives in one place.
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
        # Fail-soft optional dependency. None = no events emitted.
        self._activity = activity_logger
        # Phase 3 Slice B Part 2: post-wired in main.py after the agent
        # is built. Slice B's analyze_application_gaps + Slice C's CV /
        # cover-letter builders need both. Stay None-friendly so existing
        # consumers (FactsPage, listings CRUD) work without the agent.
        self._agent: Any | None = None
        self._skill_loader: Any | None = None
        # Phase 4 — items-based composition. When attached, CV builder
        # + cover-letter generator + JD analyzer prefer composing from
        # the application's ``selected_items`` over the legacy facts/
        # blob. Fallback to legacy when None OR when application has
        # no selected_items (existing vaults keep working unchanged).
        self._items_service: Any | None = None

    # ------------------------------------------------------------------
    # Legacy facts files — retirement (2026-08-16)
    # ------------------------------------------------------------------
    #
    # Until 2026-08-16 every boot scaffolded six template files into
    # ``career/facts/`` (work-history / education / skills / projects /
    # achievements / recommendations) — the Phase-1 "facts" model. Per-item
    # facts (``career/items/``) replaced it and are the ONLY substrate the
    # engines, the agent tools and the UI use. Nothing scaffolds the six
    # files any more; this section retires what an older vault still has:
    #
    #   * a PRISTINE file (body identical to the shipped template, i.e. the
    #     user never touched it) is an app scaffold, not the user's record —
    #     it is removed at boot, once, with an activity event naming it;
    #   * a file the user DID edit is never deleted here. It is reported by
    #     ``legacy_facts_status()`` so the Facts page can offer to import it
    #     into items (``CareerItemsService.migrate_legacy_facts_to_items``),
    #     and it is stamped ``migrated_to_items_at`` when that happens.

    def retire_pristine_legacy_facts(self) -> dict[str, str]:
        """Remove legacy fact files that are byte-identical to the shipped
        template (whitespace-normalized) — the scaffolds nobody edited.

        Idempotent; safe on every boot. Returns ``{category: outcome}`` with
        outcome ``"removed"`` / ``"kept:user_content"`` /
        ``"kept:migrated"`` / ``"absent"`` / ``"failed:<reason>"``.
        A file the user touched is NEVER removed — even by one character.
        """
        outcomes: dict[str, str] = {}
        removed: list[str] = []
        for category in FACT_CATEGORIES:
            rel = self._path_for(category)
            phys = self._paths.resolve(rel)
            if not phys.is_file():
                outcomes[category] = "absent"
                continue
            try:
                doc = self._reader.read(rel)
                body = doc.content or ""
                meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
            except Exception as exc:  # noqa: BLE001 — unreadable → keep, name it
                outcomes[category] = f"failed:read:{exc}"
                continue
            if str(meta.get("migrated_to_items_at") or "").strip():
                outcomes[category] = "kept:migrated"
                continue
            if not self._is_pristine_template(category, body):
                outcomes[category] = "kept:user_content"
                continue
            try:
                phys.unlink()
                outcomes[category] = "removed"
                removed.append(category)
            except OSError as exc:
                outcomes[category] = f"failed:unlink:{exc}"
        if removed:
            self._log_activity(
                action="career_legacy_facts_retired",
                summary=(
                    f"Retired {len(removed)} untouched career facts template file(s) "
                    f"({', '.join(removed)}) — facts now live as items"
                ),
                importance="medium",
                details={"removed": removed, "outcomes": outcomes},
            )
        return outcomes

    def legacy_facts_status(self) -> list[FactMeta]:
        """Status of any legacy fact files still on disk — see ``FactMeta``.

        Only files that EXIST are returned (an absent file is the normal
        state after retirement); each carries ``has_user_content`` and
        ``migrated_at`` so a UI can offer the import for exactly the files
        that need it.
        """
        return [fm for fm in self.list_facts() if fm.exists]

    def stamp_legacy_fact_migrated(self, category: str, *, when: str = "") -> None:
        """Mark a legacy fact file as imported into items (frontmatter
        ``migrated_to_items_at``). The file is kept — it is the user's text."""
        self._require_valid_category(category)
        rel = self._path_for(category)
        doc = self._reader.read(rel)
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
        meta["migrated_to_items_at"] = when or _now_iso()
        self._writer.write(
            rel,
            frontmatter.dumps(frontmatter.Post(doc.content or "", **meta)),
            versioned=True,
            trust_reason="career_facts_edit",
        )

    # ------------------------------------------------------------------
    # Read operations
    # ------------------------------------------------------------------

    def list_facts(self) -> list[FactMeta]:
        """Per-category status of the LEGACY facts files (always 6 entries,
        canonical order; ``exists=False`` for the — now normal — absent case).
        Prefer ``legacy_facts_status()`` (existing files only)."""
        out: list[FactMeta] = []
        for category in FACT_CATEGORIES:
            rel = self._path_for(category)
            phys = self._paths.resolve(rel)
            if not phys.is_file():
                out.append(FactMeta(
                    category=category, path=rel, exists=False,
                    size_bytes=0, last_updated="", is_empty=True,
                    days_since_update=None, freshness="unknown",
                ))
                continue
            try:
                stat = phys.stat()
                doc = self._reader.read(rel)
                body = doc.content or ""
                meta = doc.metadata or {}
                # Prefer explicit frontmatter timestamp; fall back to mtime.
                last_updated = ""
                raw_lu = meta.get("last_updated") if isinstance(meta, dict) else None
                if isinstance(raw_lu, str) and raw_lu.strip():
                    last_updated = raw_lu.strip()
                else:
                    last_updated = datetime.fromtimestamp(stat.st_mtime, UTC).isoformat(
                        timespec="seconds"
                    )
                is_empty = self._body_is_template(category, body)
                # Template-content facts surface as "unknown" freshness so the
                # UI doesn't nag the user to update a placeholder.
                if is_empty:
                    days_since, freshness = (None, "unknown")
                else:
                    days_since, freshness = compute_freshness(last_updated, category)
                migrated_at = ""
                if isinstance(meta, dict):
                    migrated_at = str(meta.get("migrated_to_items_at") or "").strip()
                out.append(FactMeta(
                    category=category, path=rel, exists=True,
                    size_bytes=stat.st_size, last_updated=last_updated,
                    is_empty=is_empty,
                    days_since_update=days_since, freshness=freshness,
                    has_user_content=not self._is_pristine_template(category, body),
                    migrated_at=migrated_at,
                ))
            except Exception as exc:  # noqa: BLE001
                log.warning("Failed to inspect career fact %s: %s", rel, exc)
                out.append(FactMeta(
                    category=category, path=rel, exists=True,
                    size_bytes=0, last_updated="", is_empty=True,
                    days_since_update=None, freshness="unknown",
                ))
        return out

    def get_fact(self, category: str) -> dict[str, Any]:
        """Return the full body + parsed frontmatter for one category.

        Raises:
            KeyError: when ``category`` is not in ``FACT_CATEGORIES``. The
                route layer translates this to 404.
            FileNotFoundError: when the category is valid but no file
                exists yet (route → 404, suggest running scaffolding).
        """
        self._require_valid_category(category)
        rel = self._path_for(category)
        doc = self._reader.read(rel)  # raises FileNotFoundError naturally
        body = doc.content or ""
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
        return {
            "category": category,
            "path": rel,
            "metadata": meta,
            "content": body,
            "is_empty": self._body_is_template(category, body),
        }

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    @staticmethod
    def _path_for(category: str) -> str:
        return f"{_FACTS_DIR}/{category}.md"

    @staticmethod
    def _require_valid_category(category: str) -> None:
        if not isinstance(category, str):
            raise KeyError(f"category must be str, got {type(category).__name__}")
        if category not in FACT_CATEGORIES:
            raise KeyError(
                f"Unknown career fact category {category!r}. Valid: "
                f"{sorted(FACT_CATEGORIES)}"
            )

    @staticmethod
    def _stamp_last_updated(content: str) -> str:
        """Rewrite ``last_updated:`` in frontmatter to now, or insert it.

        Caller MAY have already updated ``last_updated`` via the editor —
        we overwrite anyway so the displayed timestamp always matches the
        actual save moment. Same idempotency model the journal uses.
        """
        try:
            post = frontmatter.loads(content)
        except Exception:  # noqa: BLE001 — malformed yaml, write through
            return content
        post.metadata["last_updated"] = _now_iso()
        return frontmatter.dumps(post)

    @staticmethod
    def _normalized(text: str) -> str:
        return "\n".join(line.rstrip() for line in (text or "").strip().splitlines()).strip()

    def _is_pristine_template(self, category: str, body: str) -> bool:
        """EXACT test (whitespace-normalized): the body IS the shipped template
        — the user never typed a character. This, not the heuristic below,
        is what licenses removing a file at boot: a file the user edited by
        one line is theirs, whatever the heuristic thinks."""
        template = DEFAULT_FACT_TEMPLATES.get(category, "")
        try:
            template_body = frontmatter.loads(template).content or ""
        except Exception:  # noqa: BLE001
            template_body = template
        if not template_body:
            return False
        return self._normalized(body) == self._normalized(template_body)

    def _body_is_template(self, category: str, body: str) -> bool:
        """Heuristic: True if the body is still mostly the shipped template.

        Two signals:
          1. Body length is within 10% of the template length.
          2. Body contains ``[e.g.,`` placeholder markers (the template
             convention) on any line.

        Both signals together is a high-confidence "user hasn't edited
        yet". Either alone is suggestive — we use OR so the UI nudges
        more readily, matching the ProfilePage placeholder-detection
        heuristic (lesson 2026-04-27 line 1303).
        """
        if not body:
            return True
        template = DEFAULT_FACT_TEMPLATES.get(category, "")
        # Extract the template body the same way the file would render.
        try:
            template_body = frontmatter.loads(template).content or ""
        except Exception:  # noqa: BLE001
            template_body = template
        if not template_body:
            return False
        # Signal 1: any [e.g., placeholder still in the body?
        if "[e.g.," in body:
            return True
        # Signal 2: byte-length within 10% of template indicates no user content.
        body_len = len(body.strip())
        tmpl_len = len(template_body.strip())
        if tmpl_len > 0 and abs(body_len - tmpl_len) / tmpl_len < 0.10:
            return True
        return False

    def _log_activity(self, *, action: str, summary: str, importance: str,
                      details: dict[str, Any] | None = None,
                      category: str = "career") -> None:
        """Fail-soft activity emission. ``category`` is ``career`` for the
        subsystem's own events; a USER correction of an agent suggestion is
        recorded as ``user_override`` (Rule 27 — the correction-loop guard
        discovers those sites by that literal)."""
        logger = self._activity
        if logger is None:
            return
        try:
            log_fn = getattr(logger, "log", None)
            if log_fn is None:
                return
            log_fn(
                category=category,
                action=action,
                summary=summary,
                importance=importance,
                details=details or {},
            )
        except Exception as exc:  # noqa: BLE001
            log.debug("activity logger raised on %s: %s", action, exc)

    # ==================================================================
    # Phase 2 — Listings (job announcements) CRUD
    # ==================================================================

    @staticmethod
    def _listing_path(slug: str) -> str:
        """Logical vault path for a listing's markdown file."""
        return f"{_LISTINGS_DIR}/{slug}.md"

    @staticmethod
    def _validate_slug(slug: object) -> str:
        """Validate a slug at the boundary. Closes the path-injection class."""
        if not isinstance(slug, str):
            raise KeyError(f"listing slug must be str, got {type(slug).__name__}")
        if not slug:
            raise KeyError("listing slug cannot be empty")
        if "/" in slug or "\\" in slug or ".." in slug:
            raise KeyError(f"listing slug contains forbidden chars: {slug!r}")
        if not re.match(r"^[a-z0-9][a-z0-9-]*[a-z0-9]$|^[a-z0-9]$", slug):
            raise KeyError(
                f"listing slug must be ASCII lowercase + digits + hyphens "
                f"(got {slug!r})"
            )
        return slug

    def list_listings(
        self,
        *,
        status: str | None = None,
        verdict: str | None = None,
        screened: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict[str, Any]:
        """Return a Rule-20-shaped page of listings.

        Args:
            status: optional filter by pipeline status. Invalid status →
                raises KeyError (route → 400).
            verdict: optional filter by EFFECTIVE screening verdict
                (``strong`` / ``possible`` / ``weak`` — the user's override
                wins over the coach's). Invalid → KeyError.
            screened: ``True`` = only listings with a verdict, ``False`` =
                only listings never screened (or whose screening failed),
                ``None`` = no filter.
            limit: max items per page. Clamped to [1, 500].
            offset: pagination offset. Clamped to >= 0.

        Returns:
            ``{"items": [ListingMeta-as-dict, ...], "total": N, "has_more": bool}``

            ``total`` is the FILTERED total (after every filter applies),
            never ``len(items)`` after slicing. Rule 20 compliant.
        """
        if status is not None and not is_valid_listing_status(status):
            raise KeyError(
                f"unknown listing status {status!r}. Valid: {sorted(LISTING_STATUSES)}"
            )
        if verdict is not None:
            from agntspace.career.screener import VERDICTS

            if verdict not in VERDICTS:
                raise KeyError(
                    f"unknown screening verdict {verdict!r}. Valid: {list(VERDICTS)}"
                )
        try:
            limit = max(1, min(500, int(limit)))
        except (TypeError, ValueError):
            limit = 100
        try:
            offset = max(0, int(offset))
        except (TypeError, ValueError):
            offset = 0

        listings_dir = self._paths.resolve(_LISTINGS_DIR)
        if not listings_dir.is_dir():
            return {"items": [], "total": 0, "has_more": False}

        # Collect + sort by created_at desc (newest first). Defensive against
        # broken / missing frontmatter: a corrupt file shows up as an empty
        # ListingMeta with its slug derived from filename, so it's still
        # editable + deletable via the API.
        metas: list[ListingMeta] = []
        for path in sorted(listings_dir.glob("*.md")):
            slug = path.stem
            rel = self._listing_path(slug)
            try:
                doc = self._reader.read(rel)
                meta = doc.metadata if isinstance(doc.metadata, dict) else {}
            except Exception as exc:  # noqa: BLE001
                log.warning("Failed to read listing %s: %s", rel, exc)
                meta = {}
            metas.append(ListingMeta(
                slug=slug,
                path=rel,
                company=str(meta.get("company", "")).strip(),
                role=str(meta.get("role", "")).strip(),
                status=str(meta.get("status", "saved")).strip() or "saved",
                url=str(meta.get("url", "")).strip(),
                deadline=str(meta.get("deadline", "")).strip(),
                posted_at=str(meta.get("posted_at", "")).strip(),
                created_at=str(meta.get("created_at", "")).strip(),
                enrichment_status=str(meta.get("enrichment_status", "")).strip(),
                screen_status=str(meta.get("screen_status", "") or "").strip(),
                screen_score=_int_or_none(meta.get("screen_score")),
                screen_verdict=str(meta.get("screen_verdict", "") or "").strip(),
                screen_user_verdict=str(meta.get("screen_user_verdict", "") or "").strip(),
                screen_verdict_source=str(meta.get("screen_verdict_source", "") or "").strip(),
                screened_at=str(meta.get("screened_at", "") or "").strip(),
                screen_summary=str(meta.get("screen_summary", "") or "").strip(),
                notes=notes_preview(normalize_notes(meta.get("notes"))),
                notes_count=len(normalize_notes(meta.get("notes"))),
            ))

        # Filter BEFORE the total count (Rule 20).
        if status is not None:
            metas = [m for m in metas if m.status == status]
        if verdict is not None:
            metas = [m for m in metas if m.verdict == verdict]
        if screened is True:
            metas = [m for m in metas if m.verdict]
        elif screened is False:
            metas = [m for m in metas if not m.verdict]

        # Sort newest-first by created_at. Fall back to slug for ties /
        # missing timestamps.
        metas.sort(key=lambda m: (m.created_at, m.slug), reverse=True)

        total = len(metas)
        page = metas[offset : offset + limit]
        has_more = offset + len(page) < total
        return {
            "items": [
                {
                    "slug": m.slug,
                    "path": m.path,
                    "company": m.company,
                    "role": m.role,
                    "status": m.status,
                    "url": m.url,
                    "deadline": m.deadline,
                    "posted_at": m.posted_at,
                    "created_at": m.created_at,
                    "enrichment_status": m.enrichment_status,
                    "screen_status": m.screen_status,
                    "screen_score": m.screen_score,
                    "screen_verdict": m.screen_verdict,
                    "screen_user_verdict": m.screen_user_verdict,
                    "screen_verdict_source": m.screen_verdict_source,
                    "verdict": m.verdict,
                    "screened_at": m.screened_at,
                    "screen_summary": m.screen_summary,
                    "notes": m.notes,
                    "notes_count": m.notes_count,
                    "has_notes": bool(m.notes),
                }
                for m in page
            ],
            "total": total,
            "has_more": has_more,
        }

    def get_listing(self, slug: str) -> dict[str, Any]:
        """Return full body + parsed frontmatter for one listing.

        Raises:
            KeyError: invalid slug shape (route → 404 / 400).
            FileNotFoundError: valid slug but no file on disk (route → 404).
        """
        slug = self._validate_slug(slug)
        rel = self._listing_path(slug)
        doc = self._reader.read(rel)  # raises FileNotFoundError naturally
        body = doc.content or ""
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
        # The UI timeline consumes structured entries; a pre-migration file
        # may still hold the legacy string — normalize at the boundary.
        meta["notes"] = normalize_notes(meta.get("notes"))
        return {
            "slug": slug,
            "path": rel,
            "metadata": meta,
            "content": body,
        }

    def create_listing(
        self,
        *,
        company: str,
        role: str,
        url: str = "",
        raw_jd_text: str = "",
        status: str = "saved",
        source: str = "manual",
        location: str = "",
        salary_range: str = "",
        deadline: str = "",
        tech_stack: list[str] | str | None = None,
        recruiter: str = "",
        posted_at: str = "",
    ) -> dict[str, Any]:
        """Create a new listing markdown file.

        Slug derived from ``derive_listing_slug(company, role, posted_at)``.
        Collisions get a numeric suffix (``-2``, ``-3``, ...) so re-applying
        to the same role does NOT silently overwrite a prior listing.

        Returns:
            ``{slug, path, status, created_at}`` so the caller can navigate
            to the detail view without a second round-trip.

        Raises:
            ValueError: company/role missing OR status invalid (route → 400).
        """
        if not isinstance(company, str) or not company.strip():
            raise ValueError("company is required")
        if not isinstance(role, str) or not role.strip():
            raise ValueError("role is required")
        if not is_valid_listing_status(status):
            raise ValueError(
                f"unknown status {status!r}. Valid: {sorted(LISTING_STATUSES)}"
            )

        # Slug + collision suffix.
        base_slug = derive_listing_slug(company, role, posted_at)
        listings_dir = self._paths.resolve(_LISTINGS_DIR)
        listings_dir.mkdir(parents=True, exist_ok=True)
        slug = base_slug
        suffix = 1
        while (listings_dir / f"{slug}.md").exists():
            suffix += 1
            slug = f"{base_slug}-{suffix}"

        # Normalise tech_stack to a clean list and emit valid inline YAML.
        tech_list = normalize_tech_stack(tech_stack)
        created_at = _now_iso()

        # Escape any embedded quotes / newlines that would break the
        # YAML frontmatter shape. Lightweight — full YAML round-trip via
        # python-frontmatter would be heavier but here every field is a
        # short string so simple replacement suffices.
        def _esc(v: str) -> str:
            return v.replace('"', "'").replace("\n", " ").strip()

        body = LISTING_TEMPLATE.format(
            slug=_esc(slug),
            company=_esc(company),
            role=_esc(role),
            url=_esc(url),
            status=_esc(status),
            source=_esc(source),
            location=_esc(location),
            salary_range=_esc(salary_range),
            deadline=_esc(deadline),
            tech_stack_yaml=_yaml_tech_stack(tech_list),
            recruiter=_esc(recruiter),
            posted_at=_esc(posted_at),
            created_at=created_at,
            jd_body=(raw_jd_text or "").strip()
            or "_No JD body captured. Paste the full job description here._",
        )

        rel = self._listing_path(slug)
        self._writer.write(
            rel,
            body,
            versioned=True,
            trust_reason="career_listing_edit",
        )
        self._log_activity(
            action="career_listing_created",
            summary=f"Career listing created: {company} — {role}",
            importance="medium",
            details={"slug": slug, "company": company, "role": role, "status": status},
        )
        return {"slug": slug, "path": rel, "status": status, "created_at": created_at}

    def update_listing(self, slug: str, **fields: Any) -> dict[str, Any]:
        """Patch listing frontmatter fields (status uses update_listing_status).

        Only fields in ``LISTING_FRONTMATTER_FIELDS`` are accepted — unknown
        keys raise ``KeyError`` (route → 400). Closes route-injection of
        arbitrary metadata.

        Args:
            slug: listing slug (path-injection-validated).
            **fields: subset of LISTING_FRONTMATTER_FIELDS.

        Returns:
            ``{slug, path, updated_fields}``.

        Raises:
            KeyError: invalid slug or unknown field (route → 400/404).
            FileNotFoundError: slug valid but no file (route → 404).
        """
        slug = self._validate_slug(slug)
        # Reject status updates here — they're routed through
        # update_listing_status which maintains the status_history timeline.
        bad_keys = set(fields.keys()) - LISTING_FRONTMATTER_FIELDS
        if "status" in fields:
            raise KeyError(
                "status updates must go through PATCH /api/career/listings/{slug}/status"
            )
        if "notes" in fields:
            raise KeyError(
                "notes are dated entries — add via POST /api/career/listings/"
                "{slug}/notes, remove via DELETE .../notes/{note_at}"
            )
        if bad_keys:
            raise KeyError(
                f"unknown listing fields: {sorted(bad_keys)}. "
                f"Allowed: {sorted(LISTING_FRONTMATTER_FIELDS)}"
            )

        rel = self._listing_path(slug)
        doc = self._reader.read(rel)
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}

        updated: dict[str, Any] = {}
        for key, value in fields.items():
            if key == "tech_stack":
                value = normalize_tech_stack(value)
            meta[key] = value
            updated[key] = value

        new_content = frontmatter.dumps(frontmatter.Post(doc.content or "", **meta))
        self._writer.write(
            rel,
            new_content,
            versioned=True,
            trust_reason="career_listing_edit",
        )
        self._log_activity(
            action="career_listing_updated",
            summary=f"Career listing patched: {slug}",
            importance="low",
            details={"slug": slug, "fields_changed": sorted(updated.keys())},
        )
        return {"slug": slug, "path": rel, "updated_fields": updated}

    def update_listing_status(
        self, slug: str, new_status: str, note: str = "",
    ) -> dict[str, Any]:
        """Move a listing through the pipeline + append to status timeline.

        The status_history list in frontmatter is APPEND-ONLY — every
        transition is preserved for audit (when did "applied" happen? when
        did "rejected" arrive?). Same status as current is a no-op (no
        timeline pollution from accidental re-clicks).

        Raises:
            KeyError: invalid slug / unknown status (route → 400/404).
            FileNotFoundError: slug valid but no file (route → 404).
        """
        slug = self._validate_slug(slug)
        if not is_valid_listing_status(new_status):
            raise KeyError(
                f"unknown status {new_status!r}. Valid: {sorted(LISTING_STATUSES)}"
            )

        rel = self._listing_path(slug)
        doc = self._reader.read(rel)
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
        prev_status = str(meta.get("status", "saved"))

        if new_status == prev_status:
            return {
                "slug": slug,
                "path": rel,
                "status": new_status,
                "changed": False,
                "previous_status": prev_status,
            }

        meta["status"] = new_status
        history = meta.get("status_history")
        if not isinstance(history, list):
            history = []
        history.append({
            "status": new_status,
            "at": _now_iso(),
            "note": (note or "").strip(),
        })
        meta["status_history"] = history

        new_content = frontmatter.dumps(frontmatter.Post(doc.content or "", **meta))
        self._writer.write(
            rel,
            new_content,
            versioned=True,
            trust_reason="career_listing_status_change",
        )
        self._log_activity(
            action="career_listing_status_changed",
            summary=f"Career listing {slug}: {prev_status} → {new_status}",
            importance="medium",
            details={
                "slug": slug,
                "previous_status": prev_status,
                "new_status": new_status,
                "note": (note or "").strip(),
            },
        )
        return {
            "slug": slug,
            "path": rel,
            "status": new_status,
            "previous_status": prev_status,
            "changed": True,
        }

    def add_listing_note(self, slug: str, text: str) -> dict[str, Any]:
        """Append a dated note entry to the listing (owner request 2026-08-21).

        Notes are a LIST in frontmatter — each entry ``{at, text}``, the
        ``at`` timestamp doubling as the entry's id for deletion. Written
        through python-frontmatter's real YAML emitter (multi-line safe);
        the JD body is untouched. A legacy single-string value is folded in
        as an undated entry on first write (lazy lossless migration).

        Raises:
            ValueError: empty text (route -> 400).
            KeyError / FileNotFoundError: bad slug / no file (route -> 404).
        """
        if not isinstance(text, str) or not text.strip():
            raise ValueError("note text is required")
        slug = self._validate_slug(slug)
        rel = self._listing_path(slug)
        doc = self._reader.read(rel)
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
        entries = normalize_notes(meta.get("notes"))
        at = datetime.now(UTC).isoformat(timespec="microseconds")
        while any(e["at"] == at for e in entries):  # same-microsecond add
            at += "+"
        entry = {"at": at, "text": text.strip()}
        entries.insert(0, entry)
        meta["notes"] = entries
        self._writer.write(
            rel,
            frontmatter.dumps(frontmatter.Post(doc.content or "", **meta)),
            versioned=True,
            trust_reason="career_listing_edit",
        )
        self._log_activity(
            action="career_note_added",
            summary=f"Note added to career listing {slug}",
            importance="low",
            details={"slug": slug, "note_at": at, "notes_count": len(entries)},
        )
        return {"slug": slug, "note": entry, "notes_count": len(entries)}

    def delete_listing_note(self, slug: str, note_at: str) -> dict[str, Any]:
        """Remove ONE note entry by its ``at`` id.

        Raises:
            KeyError: bad slug OR no entry with that id (route -> 404,
                naming the surviving ids so the caller sees what exists).
            FileNotFoundError: no such listing (route -> 404).
        """
        slug = self._validate_slug(slug)
        rel = self._listing_path(slug)
        doc = self._reader.read(rel)
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
        entries = normalize_notes(meta.get("notes"))
        kept = [e for e in entries if e["at"] != note_at]
        if len(kept) == len(entries):
            ids = [e["at"] for e in entries]
            raise KeyError(f"no note with id {note_at!r} on {slug}. Existing ids: {ids}")
        meta["notes"] = kept
        self._writer.write(
            rel,
            frontmatter.dumps(frontmatter.Post(doc.content or "", **meta)),
            versioned=True,
            trust_reason="career_listing_edit",
        )
        self._log_activity(
            action="career_note_deleted",
            summary=f"Note removed from career listing {slug}",
            importance="low",
            details={"slug": slug, "note_at": note_at, "notes_count": len(kept)},
        )
        return {"slug": slug, "deleted": note_at, "notes_count": len(kept)}

    def delete_listing(self, slug: str) -> dict[str, Any]:
        """Delete a listing by slug. Idempotent.

        Returns:
            ``{deleted: True, slug}`` on real delete.
            ``{deleted: False, slug, reason: "not_found"}`` on idempotent
            no-op (file already gone). Same shape as the wiki article
            delete pattern from CLAUDE.md Rule 18 phantom-cleanup.
        """
        slug = self._validate_slug(slug)
        rel = self._listing_path(slug)
        phys = self._paths.resolve(rel)
        if not phys.is_file():
            return {"deleted": False, "slug": slug, "reason": "not_found"}
        try:
            phys.unlink()
        except OSError as exc:
            raise RuntimeError(f"failed to delete listing {slug}: {exc}") from exc
        self._log_activity(
            action="career_listing_deleted",
            summary=f"Career listing deleted: {slug}",
            importance="medium",
            details={"slug": slug},
        )
        return {"deleted": True, "slug": slug}

    def replace_jd_body(
        self, slug: str, jd_text: str, *, extraction: str = "", refetched_at: str = "",
    ) -> dict[str, Any]:
        """Replace the ``## Job Description`` body of a listing, keeping every
        frontmatter field. Used by re-fetch (a better extraction of the SAME
        posting) — the frontmatter is the listing's identity and history; the
        body is the source text, so it is what a re-fetch legitimately
        replaces. Stamps ``jd_extraction`` / ``jd_refetched_at``.

        Raises ``KeyError`` (bad slug) / ``FileNotFoundError`` (no listing);
        ``ValueError`` when ``jd_text`` is empty.
        """
        slug = self._validate_slug(slug)
        text = (jd_text or "").strip()
        if not text:
            raise ValueError("jd_text is required")
        rel = self._listing_path(slug)
        doc = self._reader.read(rel)
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
        old_body = doc.content or ""
        if extraction:
            meta["jd_extraction"] = extraction
        meta["jd_refetched_at"] = refetched_at or _now_iso()
        body_text = "## Job Description" + "\n\n" + text + "\n"
        new_content = frontmatter.dumps(frontmatter.Post(body_text, **meta))
        self._writer.write(rel, new_content, versioned=True, trust_reason="career_listing_edit")
        self._log_activity(
            action="career_listing_jd_replaced",
            summary=f"Career listing {slug}: job description re-fetched from source ({len(text)} chars)",
            importance="low",
            details={
                "slug": slug, "chars": len(text), "previous_chars": len(old_body),
                "extraction": extraction,
            },
        )
        return {"slug": slug, "path": rel, "chars": len(text), "previous_chars": len(old_body)}

    # ==================================================================
    # Screening (2026-08-16) — the career coach's verdict on a listing
    # ==================================================================
    #
    # Engine: career/screener.py (pure functions + the LLM call). This
    # layer owns the listing I/O: read JD + profile, stamp the verdict (or
    # the failure) on the listing, record the user's override with Rule-27
    # provenance, and answer "which listings still need screening?".

    @staticmethod
    def _jd_text_from_body(body: str) -> str:
        """The verbatim JD stored under ``## Job Description``. Legacy
        listings without the heading contribute their whole body."""
        m = re.search(r"##\s*Job\s+Description\s*\n+(.*?)(?:\n##\s|\Z)", body or "", re.S | re.I)
        text = (m.group(1) if m else (body or "")).strip()
        if text.startswith("_No JD body captured"):
            return ""
        return text

    def _screen_items(self) -> list[dict[str, Any]]:
        items_svc = self._items_service
        if items_svc is None or not hasattr(items_svc, "all_items_for_suggestion"):
            return []
        try:
            rows = items_svc.all_items_for_suggestion()
        except Exception:  # noqa: BLE001
            log.debug("career-screener: items read failed", exc_info=True)
            return []
        return [r for r in rows if isinstance(r, dict)]

    def verdict_corrections(self, *, limit: int = 8) -> list[dict[str, str]]:
        """Rule 27 reader — the user's verdict overrides, newest first."""
        from agntspace.career.screener import collect_verdict_corrections

        try:
            rows = self.list_listings(limit=500).get("items") or []
        except Exception:  # noqa: BLE001
            return []
        # ``list_listings`` rows carry the note only via a second read; keep
        # it cheap by reading the frontmatter of the overridden ones only.
        enriched: list[dict[str, Any]] = []
        for row in rows:
            if str(row.get("screen_verdict_source", "") or "") != "user_override":
                continue
            try:
                meta = self.get_listing(row["slug"]).get("metadata") or {}
            except Exception:  # noqa: BLE001
                continue
            merged = dict(row)
            merged["screen_user_note"] = meta.get("screen_user_note", "")
            merged["screen_user_verdict_at"] = meta.get("screen_user_verdict_at", "")
            enriched.append(merged)
        return collect_verdict_corrections(enriched, limit=limit)

    def unscreened_listings(
        self, *, statuses: list[str] | None = None, limit: int = 5,
    ) -> list[dict[str, Any]]:
        """Listings with no verdict yet (never screened, or a failed run),
        oldest first so nothing starves, restricted to ``statuses``."""
        res = self.list_listings(screened=False, limit=500)
        rows = [r for r in (res.get("items") or []) if isinstance(r, dict)]
        if statuses:
            allowed = {str(s) for s in statuses}
            rows = [r for r in rows if r.get("status") in allowed]
        rows.sort(key=lambda r: (str(r.get("created_at", "")), str(r.get("slug", ""))))
        return rows[: max(0, int(limit))]

    async def screen_listing(self, slug: str) -> dict[str, Any]:
        """Screen ONE listing and stamp the result on it.

        Returns ``{slug, ok, screen: {...}}`` on success, or
        ``{slug, ok: False, reason, screen_status: "failed"}`` when the
        engine could not produce a verdict — and in that case the failure
        is ALSO stamped on the listing (``screen_status=failed`` +
        ``screen_error``) so the card shows it (never a silent skip).

        Raises ``KeyError`` (bad slug) / ``FileNotFoundError`` (no listing)
        exactly like ``get_listing`` — the route maps those to 404.
        """
        from agntspace.career.screener import resolve_config, screen_via_llm

        listing = self.get_listing(slug)  # raises for the route to map
        meta = listing.get("metadata") or {}
        jd_text = self._jd_text_from_body(listing.get("content") or "")
        cfg = resolve_config(self._skill_loader)

        if not jd_text:
            await self._stamp_screen_failure(slug, "no_jd_text", status="skipped")
            return {"slug": slug, "ok": False, "reason": "no_jd_text", "screen_status": "skipped"}

        items = self._screen_items()
        corrections = self.verdict_corrections(
            limit=int(cfg.get("max_correction_examples", 8) or 8),
        )
        verdict, error = await screen_via_llm(
            jd_text=jd_text,
            company=str(meta.get("company", "") or ""),
            role=str(meta.get("role", "") or ""),
            location=str(meta.get("location", "") or ""),
            # The candidate's own note timeline, newest first — what they
            # flagged as important informs the coach's verdict.
            user_notes=notes_preview(normalize_notes(meta.get("notes"))),
            items=items,
            corrections=corrections,
            agent=self._agent,
            skill_loader=self._skill_loader,
            cfg=cfg,
        )
        if verdict is None:
            await self._stamp_screen_failure(slug, error or "unknown")
            self._log_activity(
                action="career_listing_screen_failed",
                summary=f"Career coach could not screen {slug}: {error}",
                importance="medium",
                details={"slug": slug, "reason": error},
            )
            return {"slug": slug, "ok": False, "reason": error, "screen_status": "failed"}

        fields = verdict.to_listing_fields()
        # A user override survives a re-screen: the coach's verdict updates,
        # the user's answer stays the effective one (Rule 27 — the user is
        # not overruled by a rerun).
        if str(meta.get("screen_verdict_source", "") or "") == "user_override" and meta.get("screen_user_verdict"):
            fields["screen_verdict_source"] = "user_override"
        from agntspace.infra.sync_offload import run_sync_service

        await run_sync_service(self.update_listing, slug, **fields)
        effective = str(meta.get("screen_user_verdict") or verdict.verdict)
        self._log_activity(
            action="career_listing_screened",
            summary=(
                f"Career coach screened {meta.get('company', '')} — {meta.get('role', '')}: "
                f"{verdict.verdict} ({verdict.fit_score}/100)"
            ),
            importance="high" if verdict.verdict == "strong" else "medium",
            details={
                "slug": slug,
                "fit_score": verdict.fit_score,
                "verdict": verdict.verdict,
                "effective_verdict": effective,
                "gaps": list(verdict.gaps),
                "items_considered": len(items),
                "corrections_used": len(corrections),
            },
        )
        return {
            "slug": slug,
            "ok": True,
            "screen": {**fields, "effective_verdict": effective},
            "items_considered": len(items),
            "corrections_used": len(corrections),
        }

    async def _stamp_screen_failure(self, slug: str, reason: str, *, status: str = "failed") -> None:
        from agntspace.infra.sync_offload import run_sync_service

        try:
            await run_sync_service(
                self.update_listing, slug,
                screen_status=status,
                screen_error=str(reason)[:300],
                screened_at=_now_iso(),
            )
        except Exception:  # noqa: BLE001
            log.debug("career-screener: failure stamp failed for %s", slug, exc_info=True)

    def set_screen_verdict_override(
        self, slug: str, verdict: str, note: str = "",
    ) -> dict[str, Any]:
        """Record the USER's verdict on a listing (Rule 27 correction).

        ``verdict`` in ``VERDICTS`` sets the override (effective verdict =
        the user's; provenance ``user_override``); ``""`` clears it and the
        coach's verdict is effective again (provenance back to ``agent``).
        Raises ``KeyError`` on an unknown verdict / bad slug,
        ``FileNotFoundError`` when the listing is missing.
        """
        from agntspace.career.screener import SOURCE_AGENT, SOURCE_USER_OVERRIDE, VERDICTS

        verdict = (verdict or "").strip().lower()
        if verdict and verdict not in VERDICTS:
            raise KeyError(f"unknown verdict {verdict!r}. Valid: {list(VERDICTS)} or '' to clear")
        listing = self.get_listing(slug)
        meta = listing.get("metadata") or {}
        agent_verdict = str(meta.get("screen_verdict", "") or "")
        if verdict:
            fields = {
                "screen_user_verdict": verdict,
                "screen_user_note": (note or "").strip()[:500],
                "screen_user_verdict_at": _now_iso(),
                "screen_verdict_source": SOURCE_USER_OVERRIDE,
            }
        else:
            fields = {
                "screen_user_verdict": "",
                "screen_user_note": "",
                "screen_user_verdict_at": "",
                "screen_verdict_source": SOURCE_AGENT if agent_verdict else "",
            }
        result = self.update_listing(slug, **fields)
        # Rule 27 correction site — read back by career/screener.py
        # (collect_verdict_corrections) as calibration for the next verdict.
        # Two literal calls, not one with a conditional action: the
        # correction-loop guard discovers sites by their literal action name.
        if verdict:
            self._log_activity(
                category="user_override",
                action="career_screen_verdict_overridden",
                summary=(
                    f"User rated {meta.get('company', '')} — {meta.get('role', '')} as {verdict}"
                    f" (coach said {agent_verdict or 'nothing'})"
                ),
                importance="medium",
                details={
                    "slug": slug,
                    "user_verdict": verdict,
                    "agent_verdict": agent_verdict,
                    "note": (note or "").strip()[:200],
                },
            )
        else:
            self._log_activity(
                category="user_override",
                action="career_screen_verdict_override_cleared",
                summary=f"User cleared their verdict on {slug} (coach's {agent_verdict or 'none'} applies)",
                importance="low",
                details={"slug": slug, "agent_verdict": agent_verdict},
            )
        return {
            "slug": slug,
            "path": result.get("path"),
            "effective_verdict": verdict or agent_verdict,
            "agent_verdict": agent_verdict,
            "user_verdict": verdict,
            "screen_verdict_source": fields["screen_verdict_source"],
        }

    # ==================================================================
    # Applications (Phase 3 Slice B)
    # ==================================================================
    #
    # Architectural decision (locked in night-5): each application is a
    # FOLDER under agntspace-career/applications/{slug}/, NOT a single
    # markdown file. The folder carries metadata.md plus deliverables
    # (cv.docx, cover_letter.docx, jd_analysis.md) added by Phase 3
    # Slice C's CV builder + this slice's JD analyzer.
    #
    # Slug shape: <listing_slug>-app-<NN> with 2-digit zero-padded
    # attempt counter (avoids -app-1 vs -app-10 sort surprise + lets
    # users retry an application against the same listing).
    #
    # status_history is append-only — every transition preserved for
    # audit. The dedicated update_application_status route mutates it;
    # the generic update_application PATCH route refuses to mutate
    # immutable fields (slug, listing_slug, status, created_at,
    # status_history) via APPLICATION_FRONTMATTER_FIELDS allowlist.

    @staticmethod
    def _application_folder(slug: str) -> str:
        """Logical vault path to the application FOLDER."""
        return f"{_APPLICATIONS_DIR}/{slug}"

    @staticmethod
    def _application_metadata_path(slug: str) -> str:
        """Logical vault path to the application's metadata.md FILE."""
        return f"{_APPLICATIONS_DIR}/{slug}/metadata.md"

    def _existing_listing_slugs(self) -> set[str]:
        """Set of slugs that exist as valid listings on disk.

        Used to validate that create_application's listing_slug actually
        points at a real listing. Closes the "create an application
        against a typo'd listing" silent-orphan class.
        """
        listings_dir = self._paths.resolve(_LISTINGS_DIR)
        if not listings_dir.is_dir():
            return set()
        return {p.stem for p in listings_dir.glob("*.md")}

    def _next_application_attempt(self, listing_slug: str) -> int:
        """Find the next free attempt number for a listing.

        Returns 1 if no application exists for this listing; 2 if -app-01
        exists; etc. Caller passes the result to derive_application_slug.
        """
        apps_dir = self._paths.resolve(_APPLICATIONS_DIR)
        if not apps_dir.is_dir():
            return 1
        # Match folders named ``<listing_slug>-app-NN``.
        attempts: list[int] = []
        prefix = f"{listing_slug}-app-"
        for entry in apps_dir.iterdir():
            if not entry.is_dir() or not entry.name.startswith(prefix):
                continue
            suffix = entry.name[len(prefix):]
            try:
                n = int(suffix)
            except ValueError:
                continue
            if n >= 1:
                attempts.append(n)
        return (max(attempts) + 1) if attempts else 1

    def list_applications(
        self,
        *,
        status: str | None = None,
        listing_slug: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict[str, Any]:
        """Return a Rule-20-shaped page of applications.

        Args:
            status: optional filter by preparation pipeline status.
                Invalid status → raises KeyError (route → 400).
            listing_slug: optional filter — return only applications
                targeting this listing. Useful for "how many CV
                versions have I made for X?" queries.
            limit: max items per page. Clamped to [1, 500].
            offset: pagination offset. Clamped to >= 0.

        Returns:
            ``{"items": [ApplicationMeta-as-dict, ...], "total": N, "has_more": bool}``

            ``total`` is the FILTERED total (after status + listing_slug
            filters apply), never ``len(items)`` after slicing.
        """
        if status is not None and not is_valid_application_status(status):
            raise KeyError(
                f"unknown application status {status!r}. "
                f"Valid: {sorted(APPLICATION_STATUSES)}"
            )
        try:
            limit = max(1, min(500, int(limit)))
        except (TypeError, ValueError):
            limit = 100
        try:
            offset = max(0, int(offset))
        except (TypeError, ValueError):
            offset = 0

        apps_dir = self._paths.resolve(_APPLICATIONS_DIR)
        if not apps_dir.is_dir():
            return {"items": [], "total": 0, "has_more": False}

        # Walk folders, read metadata.md from each.
        metas: list[ApplicationMeta] = []
        for entry in sorted(apps_dir.iterdir()):
            if not entry.is_dir():
                continue
            slug = entry.name
            md_path = entry / "metadata.md"
            if not md_path.is_file():
                # Folder exists but metadata.md missing — could be
                # half-created or user-deleted. Skip silently rather
                # than poisoning the list with a broken row.
                continue
            rel = self._application_metadata_path(slug)
            folder_rel = self._application_folder(slug)
            try:
                doc = self._reader.read(rel)
                meta = doc.metadata if isinstance(doc.metadata, dict) else {}
            except Exception as exc:  # noqa: BLE001
                log.warning("Failed to read application %s: %s", rel, exc)
                meta = {}
            assets = meta.get("generated_assets", [])
            if not isinstance(assets, list):
                assets = []
            metas.append(ApplicationMeta(
                slug=slug,
                path=rel,
                folder=folder_rel,
                listing_slug=str(meta.get("listing_slug", "")).strip(),
                status=str(meta.get("status", "draft")).strip() or "draft",
                created_at=str(meta.get("created_at", "")).strip(),
                generated_assets=[str(a) for a in assets if isinstance(a, str)],
            ))

        # Filter by status + listing_slug BEFORE the total count (Rule 20).
        if status is not None:
            metas = [m for m in metas if m.status == status]
        if listing_slug is not None:
            metas = [m for m in metas if m.listing_slug == listing_slug]

        # Sort newest-first by created_at; ties broken by slug for determinism.
        metas.sort(key=lambda m: (m.created_at, m.slug), reverse=True)

        total = len(metas)
        page = metas[offset : offset + limit]
        has_more = offset + len(page) < total
        return {
            "items": [
                {
                    "slug": m.slug,
                    "path": m.path,
                    "folder": m.folder,
                    "listing_slug": m.listing_slug,
                    "status": m.status,
                    "created_at": m.created_at,
                    "generated_assets": list(m.generated_assets),
                }
                for m in page
            ],
            "total": total,
            "has_more": has_more,
        }

    def get_application(self, slug: str) -> dict[str, Any]:
        """Return full body + parsed frontmatter for one application.

        Raises:
            KeyError: invalid slug shape (route → 400).
            FileNotFoundError: valid slug but no metadata.md on disk
                (route → 404).
        """
        slug = self._validate_slug(slug)
        rel = self._application_metadata_path(slug)
        doc = self._reader.read(rel)  # raises FileNotFoundError naturally
        body = doc.content or ""
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
        return {
            "slug": slug,
            "path": rel,
            "folder": self._application_folder(slug),
            "metadata": meta,
            "content": body,
        }

    def create_application(
        self,
        *,
        listing_slug: str,
        status: str = "draft",
    ) -> dict[str, Any]:
        """Create a new application folder + metadata.md for a listing.

        Slug derived from ``derive_application_slug(listing_slug,
        attempt)`` where ``attempt`` is the next free integer for this
        listing (1 if first, 2 if -app-01 exists, etc.). Multiple
        applications to the same listing get distinct folders.

        Returns:
            ``{slug, path, folder, status, created_at, listing_slug}``
            so the caller can navigate to the application detail view
            without a second round-trip.

        Raises:
            ValueError: listing_slug missing/invalid OR status invalid
                OR listing_slug doesn't point at a real listing
                (route → 400).
        """
        if not isinstance(listing_slug, str) or not listing_slug.strip():
            raise ValueError("listing_slug is required")
        listing_slug = listing_slug.strip()
        if not is_valid_application_status(status):
            raise ValueError(
                f"unknown application status {status!r}. "
                f"Valid: {sorted(APPLICATION_STATUSES)}"
            )

        # Confirm the listing actually exists — closes the silent-orphan
        # class where an application is created against a typo'd slug.
        existing = self._existing_listing_slugs()
        if listing_slug not in existing:
            raise ValueError(
                f"listing_slug {listing_slug!r} does not match any existing "
                f"listing on disk"
            )

        attempt = self._next_application_attempt(listing_slug)
        slug = derive_application_slug(listing_slug, attempt=attempt)
        created_at = _now_iso()

        # Materialise the folder + metadata.md.
        apps_dir = self._paths.resolve(_APPLICATIONS_DIR)
        apps_dir.mkdir(parents=True, exist_ok=True)
        app_folder = apps_dir / slug
        app_folder.mkdir(parents=True, exist_ok=True)

        def _esc(v: str) -> str:
            return v.replace('"', "'").replace("\n", " ").strip()

        body = APPLICATION_METADATA_TEMPLATE.format(
            slug=_esc(slug),
            listing_slug=_esc(listing_slug),
            status=_esc(status),
            created_at=created_at,
        )

        rel = self._application_metadata_path(slug)
        self._writer.write(
            rel,
            body,
            versioned=True,
            trust_reason="career_application_edit",
        )
        self._log_activity(
            action="career_application_created",
            summary=f"Career application created for listing {listing_slug}",
            importance="medium",
            details={
                "slug": slug,
                "listing_slug": listing_slug,
                "attempt": attempt,
                "status": status,
            },
        )
        return {
            "slug": slug,
            "path": rel,
            "folder": self._application_folder(slug),
            "listing_slug": listing_slug,
            "status": status,
            "created_at": created_at,
            "attempt": attempt,
        }

    def update_application(self, slug: str, **fields: Any) -> dict[str, Any]:
        """Patch application frontmatter fields (status uses
        ``update_application_status``).

        Only fields in ``APPLICATION_FRONTMATTER_FIELDS`` are accepted —
        unknown fields raise ValueError (route → 400). Immutable fields
        (slug, listing_slug, status, created_at, status_history) are
        rejected by the same allowlist — they're DELIBERATELY excluded
        from the constant so the PATCH route can never bypass the
        dedicated /status route or mutate the audit trail.

        Raises:
            KeyError: invalid slug shape OR metadata.md missing.
            ValueError: unknown / disallowed field in patch body.
        """
        slug = self._validate_slug(slug)
        if not fields:
            raise ValueError("at least one field must be provided in PATCH body")

        unknown = set(fields) - APPLICATION_FRONTMATTER_FIELDS
        if unknown:
            raise ValueError(
                f"unknown / disallowed application fields: {sorted(unknown)}. "
                f"Allowed: {sorted(APPLICATION_FRONTMATTER_FIELDS)}. "
                f"Status changes go through update_application_status; "
                f"slug / listing_slug / created_at / status_history are immutable."
            )

        rel = self._application_metadata_path(slug)
        doc = self._reader.read(rel)
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}

        # Coerce generated_assets to a clean list of strings.
        for key, value in fields.items():
            if key == "generated_assets":
                if not isinstance(value, list):
                    raise ValueError(
                        f"generated_assets must be a list, got {type(value).__name__}"
                    )
                meta[key] = [str(v) for v in value if isinstance(v, (str, int, float))]
            else:
                meta[key] = value

        new_content = frontmatter.dumps(frontmatter.Post(doc.content or "", **meta))
        self._writer.write(
            rel,
            new_content,
            versioned=True,
            trust_reason="career_application_edit",
        )
        self._log_activity(
            action="career_application_updated",
            summary=f"Career application updated: {slug}",
            importance="low",
            details={"slug": slug, "fields": sorted(fields.keys())},
        )
        return {
            "slug": slug,
            "path": rel,
            "folder": self._application_folder(slug),
            "fields_updated": sorted(fields.keys()),
        }

    def update_application_status(
        self, slug: str, new_status: str, note: str = "",
    ) -> dict[str, Any]:
        """Move an application through the preparation pipeline + append
        to status timeline.

        The status_history list in frontmatter is APPEND-ONLY — every
        transition preserved for audit. Same-status transition is a
        no-op (no timeline pollution from accidental re-clicks).

        Raises:
            KeyError: invalid slug / unknown status (route → 400/404).
            FileNotFoundError: slug valid but no metadata.md (route → 404).
        """
        slug = self._validate_slug(slug)
        if not is_valid_application_status(new_status):
            raise KeyError(
                f"unknown application status {new_status!r}. "
                f"Valid: {sorted(APPLICATION_STATUSES)}"
            )

        rel = self._application_metadata_path(slug)
        doc = self._reader.read(rel)
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
        prev_status = str(meta.get("status", "draft"))

        if new_status == prev_status:
            return {
                "slug": slug,
                "path": rel,
                "status": new_status,
                "changed": False,
                "previous_status": prev_status,
            }

        meta["status"] = new_status
        history = meta.get("status_history")
        if not isinstance(history, list):
            history = []
        history.append({
            "status": new_status,
            "at": _now_iso(),
            "note": (note or "").strip(),
        })
        meta["status_history"] = history

        new_content = frontmatter.dumps(frontmatter.Post(doc.content or "", **meta))
        self._writer.write(
            rel,
            new_content,
            versioned=True,
            trust_reason="career_application_status_change",
        )
        self._log_activity(
            action="career_application_status_changed",
            summary=f"Career application {slug}: {prev_status} → {new_status}",
            importance="medium",
            details={
                "slug": slug,
                "previous_status": prev_status,
                "new_status": new_status,
                "note": (note or "").strip(),
            },
        )
        return {
            "slug": slug,
            "path": rel,
            "status": new_status,
            "previous_status": prev_status,
            "changed": True,
        }

    def delete_application(self, slug: str) -> dict[str, Any]:
        """Delete an application FOLDER by slug. Idempotent.

        Removes the entire ``applications/{slug}/`` directory including
        all generated deliverables (cv.docx, cover_letter.docx,
        jd_analysis.md). The user's choice to delete an application is
        a clean wipe — the deliverables are derived from the listing +
        facts, so they can always be regenerated.

        Returns:
            ``{deleted: True, slug, removed_files: [...]}`` on real delete.
            ``{deleted: False, slug, reason: "not_found"}`` on idempotent
            no-op (folder already gone). Same Rule 18 phantom-cleanup
            shape as delete_listing.
        """
        slug = self._validate_slug(slug)
        folder = self._paths.resolve(self._application_folder(slug))
        if not folder.is_dir():
            return {"deleted": False, "slug": slug, "reason": "not_found"}
        # Collect the file inventory BEFORE delete so the activity event
        # carries it (audit value — "you deleted these assets").
        removed_files: list[str] = []
        try:
            for entry in folder.rglob("*"):
                if entry.is_file():
                    removed_files.append(entry.relative_to(folder).as_posix())
        except OSError:
            pass
        try:
            import shutil
            shutil.rmtree(folder)
        except OSError as exc:
            raise RuntimeError(
                f"failed to delete application folder {slug}: {exc}"
            ) from exc
        self._log_activity(
            action="career_application_deleted",
            summary=f"Career application deleted: {slug}",
            importance="medium",
            details={"slug": slug, "removed_files": removed_files},
        )
        return {"deleted": True, "slug": slug, "removed_files": removed_files}

    # ==================================================================
    # Privacy — forget-all (Phase 4)
    # ==================================================================
    #
    # GDPR-aligned wipe of every piece of user career data: facts,
    # listings, applications + their deliverables, captured library
    # files, pending inbox drops.
    #
    # Two-step UX gate:
    #   1. ``confirm=False`` (default) returns the inventory WITHOUT
    #      deleting. UI/CLI shows the user what would be wiped.
    #   2. ``confirm=True`` actually wipes. Single high-importance
    #      activity event records the operation for the audit trail
    #      even after the source files are gone.
    #
    # Idempotent: re-running on an empty vault returns zero counts,
    # never raises. Mirrors the Rule 18 phantom-cleanup discipline
    # used by ``delete_listing`` / ``delete_application``.
    #
    # CONTENT-only delete: the parent directories
    # (``career/facts/``, ``career/inbox/``, etc.) stay in place so
    # the existing watchers, scaffolding, and Rule 18 layout
    # invariants keep working. Only files + the per-application
    # subdirectories are removed.

    _FORGET_ALL_DIRS = (
        ("facts", _FACTS_DIR),
        ("listings", _LISTINGS_DIR),
        ("applications", _APPLICATIONS_DIR),
        ("library", "career/library"),
        ("inbox", "career/inbox"),
    )

    def _scan_forget_all_inventory(self) -> dict[str, dict[str, Any]]:
        """Pure-ish helper: walk each forget-all dir and count files.

        Returns ``{category: {file_count, removed_paths}}`` where
        ``removed_paths`` is the list of file paths relative to the
        category root (used for the activity event's audit detail).

        Never raises; missing dirs simply report zero counts. Lock-in
        with ``_FORGET_ALL_DIRS`` ensures any future addition to the
        category list propagates automatically through inventory +
        wipe + tests.
        """
        inventory: dict[str, dict[str, Any]] = {}
        for label, rel_dir in self._FORGET_ALL_DIRS:
            phys_dir = self._paths.resolve(rel_dir)
            files: list[str] = []
            if phys_dir.is_dir():
                try:
                    for entry in phys_dir.rglob("*"):
                        if entry.is_file():
                            try:
                                files.append(entry.relative_to(phys_dir).as_posix())
                            except ValueError:
                                # Symlink or path-outside-root edge case.
                                # Skip rather than crash the inventory.
                                continue
                except OSError as exc:
                    log.warning("Could not walk %s for forget-all: %s", phys_dir, exc)
            inventory[label] = {
                "file_count": len(files),
                "removed_paths": files,
            }
        return inventory

    def forget_all(self, *, confirm: bool = False) -> dict[str, Any]:
        """Wipe ALL career data when ``confirm=True``; otherwise dry-run.

        Args:
            confirm: When False (default) returns the inventory WITHOUT
                deleting anything. When True, actually wipes every file
                under ``career/{facts,listings,applications,library,inbox}/``.

        Returns:
            ``{
                wiped: bool,                  # echoes confirm
                total_files: int,             # aggregate count
                categories: {
                    facts: {file_count, removed_paths},
                    listings: {file_count, removed_paths},
                    applications: {file_count, removed_paths},
                    library: {file_count, removed_paths},
                    inbox: {file_count, removed_paths},
                },
                errors: list[str],            # per-file errors during wipe
            }``

        Idempotent on empty vault (returns zero counts).
        Files are deleted; parent directories survive so watchers,
        scaffolding, and Rule 18 layout invariants keep working.

        Architectural commitment: a single high-importance
        ``career_forget_all`` activity event fires on wipe (NOT on
        dry-run). The event details carry the per-category file lists
        so the audit trail survives the data wipe.
        """
        inventory = self._scan_forget_all_inventory()
        total_files = sum(cat["file_count"] for cat in inventory.values())

        if not confirm:
            return {
                "wiped": False,
                "total_files": total_files,
                "categories": inventory,
                "errors": [],
            }

        errors: list[str] = []
        for label, rel_dir in self._FORGET_ALL_DIRS:
            phys_dir = self._paths.resolve(rel_dir)
            if not phys_dir.is_dir():
                continue
            try:
                for entry in sorted(phys_dir.iterdir()):
                    try:
                        if entry.is_file() or entry.is_symlink():
                            entry.unlink()
                        elif entry.is_dir():
                            import shutil
                            shutil.rmtree(entry)
                    except OSError as exc:
                        errors.append(f"{label}:{entry.name}:{type(exc).__name__}:{exc}")
            except OSError as exc:
                errors.append(f"{label}:iterdir:{type(exc).__name__}:{exc}")

        # Single aggregate event AFTER the wipe. High importance because
        # destructive + irreversible. Carries per-category audit detail
        # so the trail survives the data wipe.
        self._log_activity(
            action="career_forget_all",
            summary=(
                f"Career forget-all wiped {total_files} file(s) "
                f"across {sum(1 for c in inventory.values() if c['file_count'])} categories"
            ),
            importance="high",
            details={
                "total_files": total_files,
                "categories": {
                    label: cat["file_count"] for label, cat in inventory.items()
                },
                "errors": errors,
            },
        )

        return {
            "wiped": True,
            "total_files": total_files,
            "categories": inventory,
            "errors": errors,
        }

    # ==================================================================
    # Applications (Phase 3 Slice B Part 2) — JD gap analysis
    # ==================================================================
    #
    # Reads the listing's JD + the candidate's facts/, calls the LLM
    # analyzer in ``agntspace.career.jd_analyzer``, writes
    # ``applications/<slug>/jd_analysis.md``, appends ``jd_analysis.md``
    # to the application's ``generated_assets``. Optionally moves status
    # ``draft → preparing`` so the user sees forward motion on the
    # pipeline.
    #
    # Slice C's CV builder + cover letter generator read the written
    # ``jd_analysis.md`` as their anti-fabrication ground truth.

    def _read_listing_body(self, listing_slug: str) -> str:
        """Return the raw JD body for a listing slug (empty on miss)."""
        rel = self._listing_path(listing_slug)
        try:
            doc = self._reader.read(rel)
            return doc.content or ""
        except FileNotFoundError:
            return ""
        except Exception:  # noqa: BLE001 — fail-soft
            log.debug("career: could not read listing %s", listing_slug, exc_info=True)
            return ""

    def _read_facts_for_llm(self) -> str:
        """LEGACY: concatenate the old six fact files' bodies — ONLY the ones
        the user actually wrote in (a pristine template contributes
        nothing). Last-resort input for a pre-consolidation vault that has
        content in the old files and no items yet.

        Until 2026-08-16 this fed the shipped TEMPLATE placeholders
        (``[e.g., "Acme Corp — Senior Engineer"]``) to the CV builder as
        "candidate facts" whenever an application had no selected items —
        a fabrication vector by construction. Templates are filtered now,
        and this is no longer the default input (see the items-aware reader).
        """
        parts: list[str] = []
        for category in FACT_CATEGORIES:
            rel = self._path_for(category)
            phys = self._paths.resolve(rel)
            if not phys.is_file():
                continue
            try:
                doc = self._reader.read(rel)
                body = (doc.content or "").strip()
            except Exception:  # noqa: BLE001
                log.debug("career: could not read fact %s", rel, exc_info=True)
                continue
            if not body or self._is_pristine_template(category, body):
                continue
            # Drop the template's own example lines even inside an edited file.
            kept = [ln for ln in body.splitlines() if "[e.g.," not in ln]
            body = "\n".join(kept).strip()
            if not body:
                continue
            parts.append(f"## {category.replace('-', ' ').title()}\n\n{body}\n")
        return "\n".join(parts).strip()

    def _all_items_as_facts_text(self) -> str:
        """Every fact item, rendered in the CV/cover-letter/gap shape."""
        items_svc = self._items_service
        if items_svc is None:
            return ""
        try:
            rows = items_svc.all_items_for_suggestion()
        except Exception:  # noqa: BLE001
            log.debug("career: items read failed", exc_info=True)
            return ""
        refs = [
            {"category": r.get("category"), "slug": r.get("slug")}
            for r in rows if isinstance(r, dict) and r.get("category") and r.get("slug")
        ]
        if not refs:
            return ""
        try:
            return items_svc.render_items_as_facts_text(refs)
        except Exception:  # noqa: BLE001
            log.debug("career: items render failed", exc_info=True)
            return ""

    def _read_facts_for_llm_items_aware(self, app_meta: dict[str, Any]) -> str:
        """The candidate's facts for the CV builder / cover letter / gap
        analyzer. Items are the facts (consolidated 2026-08-16); precedence:

        1. the application's ``selected_items`` when set — a deliberate
           subset; if it resolves to nothing, return "" (the user's intent
           is not widened silently);
        2. otherwise ALL fact items — the honest default for an application
           that has not narrowed yet;
        3. otherwise the OLD six files, template lines filtered — only for a
           pre-consolidation vault that wrote into them and never imported.

        Same text shape on every path so the engines never know which one
        produced it.
        """
        items_svc = self._items_service
        selected = app_meta.get("selected_items") if isinstance(app_meta, dict) else None
        if items_svc is not None and isinstance(selected, list) and selected:
            try:
                rendered = items_svc.render_items_as_facts_text(selected)
            except Exception:  # noqa: BLE001
                log.debug("career: items-render failed for selected_items", exc_info=True)
                rendered = ""
            if rendered.strip():
                return rendered
            log.warning(
                "career: application has selected_items but rendered text is empty; "
                "user likely deleted the underlying items. Returning empty blob."
            )
            return ""
        everything = self._all_items_as_facts_text()
        if everything.strip():
            return everything
        return self._read_facts_for_llm()

    def set_application_selected_items(
        self,
        slug: str,
        selected: list[dict[str, str]],
    ) -> dict[str, Any]:
        """Replace the application's ``selected_items`` frontmatter list.

        Each entry MUST be a dict with ``category`` + ``slug`` string keys.
        Invalid entries are dropped silently (frontend renders structured
        forms so malformed entries shouldn't reach here in practice).

        Returns ``{slug, path, selected_items, count}``.
        """
        slug = self._validate_slug(slug)
        if not isinstance(selected, list):
            raise ValueError("selected must be a list of {category, slug} dicts")

        rel = self._application_metadata_path(slug)
        doc = self._reader.read(rel)
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}

        cleaned: list[dict[str, str]] = []
        for entry in selected:
            if not isinstance(entry, dict):
                continue
            cat = entry.get("category")
            item_slug = entry.get("slug")
            if not isinstance(cat, str) or not isinstance(item_slug, str):
                continue
            if not cat.strip() or not item_slug.strip():
                continue
            cleaned.append({"category": cat.strip(), "slug": item_slug.strip()})

        meta["selected_items"] = cleaned
        new_content = frontmatter.dumps(frontmatter.Post(doc.content or "", **meta))
        self._writer.write(
            rel,
            new_content,
            versioned=True,
            trust_reason="career_application_edit",
        )
        self._log_activity(
            action="career_application_items_selected",
            summary=f"Career application {slug}: selected {len(cleaned)} items",
            importance="low",
            details={"slug": slug, "count": len(cleaned)},
        )
        return {
            "slug": slug,
            "path": rel,
            "selected_items": cleaned,
            "count": len(cleaned),
        }

    def suggest_items_for_application(self, slug: str) -> dict[str, Any]:
        """Score items against the application's gap report + JD.

        Pure-function scoring (no LLM): each item's score is the sum of
        weighted signals — relevance_hints/tag overlap with gap report
        terms (covered + partial weight higher than missing-avoid), body
        keyword presence, and a small display_order tie-breaker.

        Returns ``{slug, suggestions: [{category, slug, score, reasons}],
        gap_present, by_category}`` so the UI can render grouped lists.

        Falls back to empty suggestions when the items service is unwired
        OR no items exist. Always succeeds (no errors raised).
        """
        slug = self._validate_slug(slug)
        items_svc = self._items_service
        if items_svc is None:
            return {
                "slug": slug,
                "suggestions": [],
                "gap_present": False,
                "by_category": {},
                "reason": "items_service_not_wired",
            }
        try:
            items = items_svc.all_items_for_suggestion()
        except Exception:  # noqa: BLE001
            log.debug("career: suggestion item-walk failed", exc_info=True)
            items = []
        if not items:
            return {
                "slug": slug,
                "suggestions": [],
                "gap_present": False,
                "by_category": {},
                "reason": "no_items_on_file",
            }

        # Gap report is optional — when absent, score against the JD body
        # tokens alone (still useful for "what's relevant" suggestions).
        gap_report = self._read_gap_report_dict(slug)
        gap_present = gap_report is not None
        covered = self._normalise_term_list(
            (gap_report or {}).get("covered", [])
        )
        partial = self._normalise_term_list(
            (gap_report or {}).get("partial", [])
        )
        missing = self._normalise_term_list(
            (gap_report or {}).get("missing", [])
        )

        # JD tokens as a baseline signal.
        try:
            app = self.get_application(slug)
            listing_slug = str(app.get("metadata", {}).get("listing_slug", "")).strip()
            jd_text = self._read_listing_body(listing_slug) if listing_slug else ""
        except Exception:  # noqa: BLE001
            jd_text = ""
        jd_tokens = self._extract_jd_keywords(jd_text)

        scored: list[dict[str, Any]] = []
        for item in items:
            item_terms = {t.lower() for t in item["tags"] + item["relevance_hints"]}
            body_lower = item["body_lower"]
            reasons: list[str] = []
            score = 0.0
            for term in covered:
                if term in item_terms or term in body_lower:
                    score += 3.0
                    reasons.append(f"covered:{term}")
            for term in partial:
                if term in item_terms or term in body_lower:
                    score += 2.0
                    reasons.append(f"partial:{term}")
            for term in jd_tokens:
                if term in item_terms:
                    score += 1.0
                    reasons.append(f"jd-tag:{term}")
                elif term in body_lower:
                    score += 0.3
            # Missing terms IN the item are a slight penalty — claiming a
            # missing requirement would hurt the CV.
            for term in missing:
                if term in item_terms or term in body_lower:
                    score -= 1.0
                    reasons.append(f"avoid:{term}")
            # Tie-breaker by display_order desc.
            score += item["display_order"] / 1000.0
            if score > 0 or not (covered or partial or jd_tokens):
                # Items with no signal still surface when gap report is
                # absent — the user might be in early exploration mode.
                scored.append({
                    "category": item["category"],
                    "slug": item["slug"],
                    "title": item["title"],
                    "score": round(score, 2),
                    "reasons": reasons[:6],  # cap to keep response tidy
                    "display_order": item["display_order"],
                })

        scored.sort(key=lambda x: (-x["score"], -x["display_order"], x["title"].lower()))

        by_category: dict[str, int] = {}
        for s in scored:
            by_category[s["category"]] = by_category.get(s["category"], 0) + 1

        return {
            "slug": slug,
            "suggestions": scored,
            "gap_present": gap_present,
            "by_category": by_category,
        }

    async def score_items_relevance(
        self, slug: str, *, force: bool = False,
    ) -> dict[str, Any]:
        """Semantic AI relevance scoring of all items against the JD.

        ONE LLM call (strong local model) scores each item 0-100 with a
        one-line reason. Results are cached on the application metadata
        (``item_ai_scores`` + ``item_ai_scored_at``) so the selection
        panel can show them without re-running the LLM.

        Replaces the brittle keyword scorer for users who want real
        relevance judgement. Never raises into the route — returns a
        closed-enum ``reason`` on every non-fatal failure.
        """
        from agntspace.career.relevance import (
            resolve_config as resolve_rel_config,
        )
        from agntspace.career.relevance import (
            score_items_via_llm,
        )

        slug = self._validate_slug(slug)
        items_svc = self._items_service
        agent = self._agent
        if items_svc is None:
            return {"ok": False, "reason": "items_service_not_wired", "slug": slug}
        if agent is None:
            return {
                "ok": False,
                "reason": "agent_not_wired",
                "slug": slug,
                "message": "AI scoring needs the agent wired (server config).",
            }
        cfg = resolve_rel_config(self._skill_loader)
        if not cfg.get("enabled", True):
            return {"ok": False, "reason": "scoring_disabled", "slug": slug}

        rel = self._application_metadata_path(slug)
        doc = self._reader.read(rel)  # raises FileNotFoundError naturally
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
        listing_slug = str(meta.get("listing_slug", "")).strip()
        jd_text = self._read_listing_body(listing_slug) if listing_slug else ""
        if not jd_text.strip():
            return {
                "ok": False,
                "reason": "listing_jd_empty",
                "slug": slug,
                "message": "The parent listing has no JD body to score against.",
            }

        try:
            items = items_svc.all_items_for_suggestion()
        except Exception:  # noqa: BLE001
            log.debug("career: relevance item-walk failed", exc_info=True)
            items = []
        if not items:
            return {"ok": False, "reason": "no_items_on_file", "slug": slug}

        scores = await score_items_via_llm(
            jd_text=jd_text,
            items=items,
            agent=agent,
            skill_loader=self._skill_loader,
            cfg=cfg,
        )
        if not scores:
            return {
                "ok": False,
                "reason": "no_usable_scores",
                "slug": slug,
                "message": (
                    "The model did not return usable relevance scores. "
                    "Try again, or check the local model is reachable."
                ),
            }

        # Cache on the application metadata so the panel reads it without
        # re-running the LLM.
        meta["item_ai_scores"] = scores
        meta["item_ai_scored_at"] = _now_iso()
        import frontmatter as _fm
        new_content = _fm.dumps(_fm.Post(doc.content or "", **meta))
        await self._writer.awrite(
            rel,
            new_content,
            versioned=True,
            trust_reason="career_application_edit",
        )

        self._log_activity(
            action="career_relevance_scored",
            summary=f"AI relevance scored {len(scores)} item(s) for application {slug}",
            importance="low",
            details={"slug": slug, "scored": len(scores)},
        )

        return {"ok": True, "slug": slug, "scores": scores, "count": len(scores)}

    @staticmethod
    def _normalise_term_list(raw: object) -> list[str]:
        """Coerce gap-report term lists to clean lowercase strings.

        Each entry might be a dict (with ``requirement`` key) or a string.
        Normalises both to lowercase trimmed strings, drops empties.
        """
        if not isinstance(raw, list):
            return []
        out: list[str] = []
        seen: set[str] = set()
        for entry in raw:
            if isinstance(entry, dict):
                term = str(entry.get("requirement") or entry.get("term") or "").strip().lower()
            elif isinstance(entry, str):
                term = entry.strip().lower()
            else:
                continue
            if term and term not in seen:
                seen.add(term)
                out.append(term)
        return out

    @staticmethod
    def _extract_jd_keywords(jd_text: str) -> list[str]:
        """Extract candidate keywords from a JD body.

        Conservative: extracts multi-word Title Case phrases + 4+-char
        lowercase tokens. Used by suggest_items_for_application as a
        baseline signal when gap report is absent. Deduplicated.
        """
        if not isinstance(jd_text, str) or not jd_text.strip():
            return []
        # Find Title Case multi-word phrases.
        import re as _re
        title_case = _re.findall(r"\b[A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)+\b", jd_text)
        # 4+-char tokens.
        tokens = _re.findall(r"\b[a-zA-Z]{4,}\b", jd_text.lower())
        # Generic noise to drop.
        noise = {
            "with", "have", "will", "from", "this", "that", "your", "team",
            "year", "years", "role", "able", "must", "such", "very", "into",
            "what", "when", "where", "their", "they", "more", "some", "well",
            "work", "make", "made", "good", "best", "ours", "ourselves",
        }
        out: list[str] = []
        seen: set[str] = set()
        for p in title_case:
            low = p.lower().strip()
            if low and low not in seen:
                seen.add(low)
                out.append(low)
        for t in tokens:
            if t in noise or t in seen:
                continue
            seen.add(t)
            out.append(t)
            if len(out) >= 50:
                break
        return out

    async def analyze_application_gaps(
        self,
        slug: str,
        *,
        force_refresh: bool = True,
    ) -> dict[str, Any]:
        """Run JD gap analysis for an application.

        Pipeline:
        1. Read application metadata → resolve listing_slug.
        2. Read listing's JD body.
        3. Concatenate the candidate's facts/ files.
        4. Call ``analyze_gaps_via_llm`` at capable tier.
        5. Render the result as ``jd_analysis.md``.
        6. Write the file inside the application folder.
        7. Append ``jd_analysis.md`` to generated_assets if not already there.
        8. If application status was ``draft`` and the analysis succeeded,
           promote to ``preparing``.

        Args:
            slug: application slug. Invalid slug → KeyError → 400.
            force_refresh: when False AND ``jd_analysis.md`` already
                exists, return the existing analysis without an LLM
                call. Default True (always re-run).

        Returns the result dict (see body for shape).

        Raises:
            KeyError: invalid slug → route 400.
            FileNotFoundError: valid slug but no metadata.md on disk
                → route 404.
        """
        from agntspace.career.jd_analyzer import (
            analyze_gaps_via_llm,
            render_gap_report_markdown,
            resolve_config,
        )

        slug = self._validate_slug(slug)
        rel = self._application_metadata_path(slug)
        # Surface 404 cleanly when the application doesn't exist.
        doc = self._reader.read(rel)  # raises FileNotFoundError naturally
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
        listing_slug = str(meta.get("listing_slug", "")).strip()
        if not listing_slug:
            return {
                "ok": False,
                "reason": "application_missing_listing_slug",
                "slug": slug,
                "message": (
                    "This application's metadata.md is missing the "
                    "listing_slug field. Fix manually or recreate the "
                    "application."
                ),
            }

        # Master kill switch check — give a clean diagnostic before any
        # LLM is touched.
        cfg = resolve_config(self._skill_loader)
        if not cfg.get("enabled", True):
            return {
                "ok": False,
                "reason": "analyzer_disabled",
                "slug": slug,
                "message": (
                    "Career JD analyzer is disabled in "
                    "_meta/career-jd-analyzer/config/analyze.yaml. "
                    "Flip enabled: true to re-enable."
                ),
            }

        # Idempotency short-circuit — return the existing rendered file
        # if force_refresh is False and the file is on disk.
        analysis_rel = f"{self._application_folder(slug)}/jd_analysis.md"
        analysis_phys = self._paths.resolve(analysis_rel)
        if not force_refresh and analysis_phys.is_file():
            return {
                "ok": True,
                "slug": slug,
                "listing_slug": listing_slug,
                "path": analysis_rel,
                "cached": True,
            }

        if self._agent is None:
            return {
                "ok": False,
                "reason": "agent_not_wired",
                "slug": slug,
                "message": (
                    "Career analyzer is unwired (no Agent attached). "
                    "This is a server-config issue; check main.py."
                ),
            }

        jd_text = self._read_listing_body(listing_slug)
        if not jd_text.strip():
            return {
                "ok": False,
                "reason": "listing_jd_empty",
                "slug": slug,
                "listing_slug": listing_slug,
                "message": (
                    f"Listing {listing_slug!r} has no JD body on disk. "
                    "Open the listing and paste the JD or re-import the URL."
                ),
            }

        # Items are the facts (see _read_facts_for_llm_items_aware).
        facts_text = self._read_facts_for_llm_items_aware(meta)

        try:
            report = await analyze_gaps_via_llm(
                jd_text,
                facts_text,
                agent=self._agent,
                skill_loader=self._skill_loader,
                cfg=cfg,
            )
        except Exception as exc:  # noqa: BLE001 — analyzer is fail-soft; this is belt-and-braces
            message = _record_llm_crash(
                "career: analyze_gaps_via_llm raised unexpectedly",
                exc,
                "Analyzer crashed unexpectedly. Check server logs.",
            )
            return {
                "ok": False,
                "reason": "analyzer_crashed",
                "slug": slug,
                "listing_slug": listing_slug,
                "message": message,
            }

        if not report.has_minimum_signal:
            return {
                "ok": False,
                "reason": "no_usable_signal",
                "slug": slug,
                "listing_slug": listing_slug,
                "message": (
                    "LLM did not produce a usable gap report. Common "
                    "causes: malformed JSON response, model timeout, "
                    "or LLM tier too weak. Re-run; if it persists, "
                    "check the analyzer config."
                ),
            }

        markdown = render_gap_report_markdown(
            report,
            application_slug=slug,
            listing_slug=listing_slug,
        )

        # Write the analysis file. versioned=True so re-runs land in
        # .history/ for safety — the user can recover a prior analysis
        # if the new one drifted.
        await self._writer.awrite(
            analysis_rel,
            markdown,
            versioned=True,
            trust_reason="career_application_analyze_gaps",
        )

        # Append jd_analysis.md to generated_assets if not already there.
        assets = meta.get("generated_assets", [])
        if not isinstance(assets, list):
            assets = []
        if "jd_analysis.md" not in assets:
            assets.append("jd_analysis.md")
            meta["generated_assets"] = [str(a) for a in assets]
            import frontmatter as _fm  # local import — keep top of file thin
            new_content = _fm.dumps(_fm.Post(doc.content or "", **meta))
            await self._writer.awrite(
                rel,
                new_content,
                versioned=True,
                trust_reason="career_application_edit",
            )

        # Promote draft → preparing so the user sees forward motion on
        # the pipeline. Other statuses left alone.
        prev_status = str(meta.get("status", "draft"))
        status_promoted = False
        if prev_status == "draft":
            try:
                self.update_application_status(
                    slug, "preparing",
                    note="Status auto-promoted by JD gap analysis.",
                )
                status_promoted = True
            except Exception:  # noqa: BLE001 — promotion failure shouldn't break the analysis
                log.debug(
                    "career: could not auto-promote status for %s", slug,
                    exc_info=True,
                )

        self._log_activity(
            action="career_application_analyzed",
            summary=(
                f"Career application gap-analyzed: {slug} "
                f"(covered={len(report.covered)}, "
                f"partial={len(report.partial)}, "
                f"missing={len(report.missing)})"
            ),
            importance="medium",
            details={
                "slug": slug,
                "listing_slug": listing_slug,
                "covered_count": len(report.covered),
                "partial_count": len(report.partial),
                "missing_count": len(report.missing),
                "coverage_ratio": report.coverage_ratio,
                "status_promoted": status_promoted,
            },
        )

        return {
            "ok": True,
            "slug": slug,
            "listing_slug": listing_slug,
            "path": analysis_rel,
            "covered_count": len(report.covered),
            "partial_count": len(report.partial),
            "missing_count": len(report.missing),
            "total_requirements": (
                len(report.covered) + len(report.partial) + len(report.missing)
            ),
            "coverage_ratio": report.coverage_ratio,
            "honest_summary": report.honest_summary,
            "status_promoted": status_promoted,
            "previous_status": prev_status,
        }

    # ==================================================================
    # Applications (Phase 3 Slice C) — CV + cover letter builders
    # ==================================================================
    #
    # Both builders read the previously-generated jd_analysis.md as the
    # anti-fabrication ground truth. If no analysis exists, both refuse
    # with reason="missing_gap_report" and instruct the user to run
    # analyze-gaps first. This contract is load-bearing — without the
    # gap report, the builders have no MISSING list to exclude and the
    # anti-fabrication guarantee collapses.

    def _read_gap_report_dict(self, slug: str) -> dict[str, Any] | None:
        """Read ``applications/<slug>/jd_analysis.md`` and reconstruct
        the gap-report dict the builders consume.

        Returns ``None`` when the file is missing OR malformed.

        Two paths, preferred → fallback:

        1. **Frontmatter ``gap_report_json``** (post-tightening canonical
           source). Single-line JSON string carrying the structured
           shape verbatim. If the user hand-edits the markdown body
           (adds notes, deletes bullets), the JSON in frontmatter
           still round-trips cleanly. This is the load-bearing
           anti-fabrication contract for the CV/cover-letter builders.

        2. **Markdown body re-parse** (legacy, pre-tightening). Files
           already on disk from before the JSON-stash shipment don't
           carry the frontmatter field — fall back to walking the
           rendered sections. Brittle (user edits to the body leak
           into the parse) but only fires for legacy files; a re-run
           of analyze-gaps writes the JSON field and the path returns
           to the canonical surface forever.
        """
        analysis_rel = f"{self._application_folder(slug)}/jd_analysis.md"
        analysis_phys = self._paths.resolve(analysis_rel)
        if not analysis_phys.is_file():
            return None
        try:
            doc = self._reader.read(analysis_rel)
        except Exception:  # noqa: BLE001
            log.debug("career: could not read gap report %s", analysis_rel, exc_info=True)
            return None
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
        body = doc.content or ""

        # ── Preferred path: frontmatter gap_report_json ─────────────
        raw_json = meta.get("gap_report_json")
        if isinstance(raw_json, str) and raw_json.strip():
            try:
                import json as _json
                parsed = _json.loads(raw_json)
            except Exception:  # noqa: BLE001
                log.debug(
                    "career: gap_report_json malformed for %s, falling back to body parse",
                    slug, exc_info=True,
                )
                parsed = None
            if isinstance(parsed, dict):
                # Defensive shape coercion — drop non-list / non-string
                # entries silently so a corrupt JSON can't poison the
                # builder downstream. Same fail-soft posture the
                # legacy parser uses.
                covered = [
                    s for s in parsed.get("covered", [])
                    if isinstance(s, str) and s.strip()
                ]
                partial_raw = parsed.get("partial", [])
                partial: list[dict[str, str]] = []
                if isinstance(partial_raw, list):
                    for item in partial_raw:
                        if isinstance(item, dict):
                            req = str(item.get("requirement", "")).strip()
                            if not req:
                                continue
                            partial.append({
                                "requirement": req,
                                "gap": str(item.get("gap", "")).strip(),
                            })
                missing = [
                    s for s in parsed.get("missing", [])
                    if isinstance(s, str) and s.strip()
                ]
                honest = str(parsed.get("honest_summary", "")).strip()
                return {
                    "covered": covered,
                    "partial": partial,
                    "missing": missing,
                    "honest_summary": honest,
                }

        # ── Fallback path: re-parse the rendered markdown body ──────
        # (Legacy — only fires for files written before the
        # gap_report_json field shipped. Subject to the user-edit
        # leakage class noted above; running analyze-gaps once
        # rewrites the file with the JSON field and the preferred
        # path takes over forever.)
        covered: list[str] = []
        partial: list[dict[str, str]] = []
        missing: list[str] = []
        honest_summary = ""

        section = None
        # Match ``## Honest Summary``, ``## Covered (N)``, ``## Partial
        # (N)``, ``## Missing (N)``.
        summary_lines: list[str] = []
        for raw_line in body.splitlines():
            line = raw_line.rstrip()
            if line.startswith("## Honest Summary"):
                section = "summary"
                continue
            if line.startswith("## Covered"):
                section = "covered"
                continue
            if line.startswith("## Partial"):
                section = "partial"
                continue
            if line.startswith("## Missing"):
                section = "missing"
                continue
            if line.startswith("## ") or line.startswith("---"):
                section = None
                continue
            if section == "summary":
                summary_lines.append(line)
            elif section == "covered" and line.startswith("- "):
                item = line[2:].strip()
                if item and item != "_None._":
                    covered.append(item)
            elif section == "partial" and line.startswith("- "):
                item = line[2:].strip()
                if not item or item == "_None._":
                    continue
                # Match ``**Requirement** — _gap_`` or ``**Requirement**``.
                m = re.match(r"\*\*(.+?)\*\*(?:\s*—\s*_(.+?)_)?$", item)
                if m:
                    req = m.group(1).strip()
                    gap = (m.group(2) or "").strip()
                    partial.append({"requirement": req, "gap": gap})
                else:
                    partial.append({"requirement": item, "gap": ""})
            elif section == "missing" and line.startswith("- "):
                item = line[2:].strip()
                if item and item != "_None._":
                    missing.append(item)

        honest_summary = " ".join(s for s in summary_lines if s.strip()).strip()

        return {
            "covered": covered,
            "partial": partial,
            "missing": missing,
            "honest_summary": honest_summary,
        }

    async def build_application_cv(
        self,
        slug: str,
        *,
        force_refresh: bool = True,
    ) -> dict[str, Any]:
        """Build a tailored CV .docx for an application.

        Pipeline mirrors analyze_application_gaps — read application
        metadata, read listing JD, read gap report, read facts/, LLM
        build via cv_builder.py, render to .docx, append cv.docx to
        generated_assets, auto-promote draft→preparing.

        Requires a prior jd_analysis.md (the gap report is the
        anti-fabrication ground truth). Returns
        ``{ok: False, reason: "missing_gap_report"}`` if not present.

        Args:
            slug: application slug.
            force_refresh: when False AND cv.docx exists on disk,
                short-circuit. Default True.

        Raises:
            KeyError: invalid slug → 400.
            FileNotFoundError: valid slug but no metadata.md → 404.
        """
        from agntspace.career.cv_builder import (
            build_cv_content_via_llm,
            render_cv_to_docx,
            render_cv_to_markdown,
        )
        from agntspace.career.cv_builder import (
            resolve_config as resolve_cv_config,
        )

        slug = self._validate_slug(slug)
        rel = self._application_metadata_path(slug)
        doc = self._reader.read(rel)  # raises FileNotFoundError naturally
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
        listing_slug = str(meta.get("listing_slug", "")).strip()
        if not listing_slug:
            return {
                "ok": False,
                "reason": "application_missing_listing_slug",
                "slug": slug,
                "message": (
                    "This application's metadata.md is missing the "
                    "listing_slug field. Fix manually or recreate the "
                    "application."
                ),
            }

        cfg = resolve_cv_config(self._skill_loader)
        if not cfg.get("enabled", True):
            return {
                "ok": False,
                "reason": "builder_disabled",
                "slug": slug,
                "message": (
                    "Career CV builder is disabled in "
                    "_meta/career-cv-builder/config/build.yaml. "
                    "Flip enabled: true to re-enable."
                ),
            }

        cv_rel = f"{self._application_folder(slug)}/cv.docx"
        cv_phys = self._paths.resolve(cv_rel)
        if not force_refresh and cv_phys.is_file():
            return {
                "ok": True,
                "slug": slug,
                "listing_slug": listing_slug,
                "path": cv_rel,
                "cached": True,
            }

        if self._agent is None:
            return {
                "ok": False,
                "reason": "agent_not_wired",
                "slug": slug,
                "message": "CV builder is unwired (no Agent attached).",
            }

        gap_report = self._read_gap_report_dict(slug)
        if gap_report is None:
            return {
                "ok": False,
                "reason": "missing_gap_report",
                "slug": slug,
                "message": (
                    f"No jd_analysis.md found for application {slug!r}. "
                    "Run analyze-gaps first — the gap report is the "
                    "anti-fabrication ground truth for the CV builder."
                ),
            }

        jd_text = self._read_listing_body(listing_slug)
        if not jd_text.strip():
            return {
                "ok": False,
                "reason": "listing_jd_empty",
                "slug": slug,
                "listing_slug": listing_slug,
                "message": f"Listing {listing_slug!r} has no JD body.",
            }

        # Items are the facts: the application's selected facts when set,
        # else all of them (see _read_facts_for_llm_items_aware).
        facts_text = self._read_facts_for_llm_items_aware(meta)
        if not facts_text.strip():
            return {
                "ok": False,
                "reason": "no_facts_on_file",
                "slug": slug,
                "message": (
                    "You have no career facts yet, so there is nothing to ground a CV in. "
                    "Add facts on the Career → Facts page or import your CV there first."
                ),
            }

        # Resolve candidate name from USER.md if present (best-effort).
        candidate_name = self._read_candidate_name()

        try:
            content = await build_cv_content_via_llm(
                jd_text=jd_text,
                facts_text=facts_text,
                gap_report=gap_report,
                agent=self._agent,
                skill_loader=self._skill_loader,
                cfg=cfg,
            )
        except Exception as exc:  # noqa: BLE001
            message = _record_llm_crash(
                "career: build_cv_content_via_llm raised unexpectedly",
                exc,
                "CV builder crashed unexpectedly. Check server logs.",
            )
            return {
                "ok": False,
                "reason": "builder_crashed",
                "slug": slug,
                "message": message,
            }

        if content.is_empty:
            return {
                "ok": False,
                "reason": "no_usable_content",
                "slug": slug,
                "listing_slug": listing_slug,
                "message": (
                    "LLM did not produce usable CV content. Common "
                    "causes: malformed JSON response, model timeout, "
                    "facts/ files are all template-only."
                ),
            }

        # Render directly to the physical path via python-docx — the
        # docx isn't VaultWriter-friendly (binary, no versioning).
        # We bypass VaultWriter for the actual write but DO touch the
        # metadata.md update through VaultWriter so the runtime guard
        # accepts the generated_assets append.
        ok = render_cv_to_docx(
            content,
            output_path=cv_phys,
            cfg=cfg,
            candidate_name=candidate_name,
        )
        if not ok:
            return {
                "ok": False,
                "reason": "docx_render_failed",
                "slug": slug,
                "message": (
                    "python-docx render failed. Ensure the `documents` "
                    "extra is installed (`pip install agntspace[documents]`)."
                ),
            }

        # Append cv.docx to generated_assets.
        assets = meta.get("generated_assets", [])
        if not isinstance(assets, list):
            assets = []
        if "cv.docx" not in assets:
            assets.append("cv.docx")
            meta["generated_assets"] = [str(a) for a in assets]
            import frontmatter as _fm
            new_content = _fm.dumps(_fm.Post(doc.content or "", **meta))
            await self._writer.awrite(
                rel,
                new_content,
                versioned=True,
                trust_reason="career_application_edit",
            )

        # Promote draft → preparing.
        prev_status = str(meta.get("status", "draft"))
        status_promoted = False
        if prev_status == "draft":
            try:
                self.update_application_status(
                    slug, "preparing",
                    note="Status auto-promoted by CV build.",
                )
                status_promoted = True
            except Exception:  # noqa: BLE001
                log.debug(
                    "career: could not auto-promote status for %s", slug,
                    exc_info=True,
                )

        self._log_activity(
            action="career_application_cv_built",
            summary=f"Career CV built for application {slug}",
            importance="medium",
            details={
                "slug": slug,
                "listing_slug": listing_slug,
                "experience_count": len(content.experience),
                "skills_count": len(content.skills),
                "status_promoted": status_promoted,
            },
        )

        return {
            "ok": True,
            "slug": slug,
            "listing_slug": listing_slug,
            "path": cv_rel,
            "experience_count": len(content.experience),
            "education_count": len(content.education),
            "skills_count": len(content.skills),
            "projects_count": len(content.projects),
            "achievements_count": len(content.achievements),
            "status_promoted": status_promoted,
            "previous_status": prev_status,
            # Inline preview so the user can READ the generated CV without
            # downloading the .docx (closes the "did it include my items?" loop).
            "preview_markdown": render_cv_to_markdown(
                content, candidate_name=candidate_name,
            ),
        }

    async def build_application_cover_letter(
        self,
        slug: str,
        *,
        force_refresh: bool = True,
    ) -> dict[str, Any]:
        """Build a tailored cover letter .docx for an application.

        Same pipeline shape as build_application_cv — read application
        metadata, read listing JD + company/role/recruiter from listing
        frontmatter, read gap report, read facts/, LLM build, render
        .docx, append to generated_assets, auto-promote draft→preparing.

        Requires a prior jd_analysis.md.
        """
        from agntspace.career.cover_letter import (
            build_cover_letter_via_llm,
            render_cover_letter_to_docx,
            render_cover_letter_to_markdown,
        )
        from agntspace.career.cover_letter import (
            resolve_config as resolve_cl_config,
        )

        slug = self._validate_slug(slug)
        rel = self._application_metadata_path(slug)
        doc = self._reader.read(rel)
        meta = dict(doc.metadata) if isinstance(doc.metadata, dict) else {}
        listing_slug = str(meta.get("listing_slug", "")).strip()
        if not listing_slug:
            return {
                "ok": False,
                "reason": "application_missing_listing_slug",
                "slug": slug,
                "message": (
                    "This application's metadata.md is missing the "
                    "listing_slug field. Fix manually or recreate."
                ),
            }

        cfg = resolve_cl_config(self._skill_loader)
        if not cfg.get("enabled", True):
            return {
                "ok": False,
                "reason": "builder_disabled",
                "slug": slug,
                "message": (
                    "Career cover letter builder is disabled in "
                    "_meta/career-cover-letter/config/build.yaml."
                ),
            }

        cl_rel = f"{self._application_folder(slug)}/cover_letter.docx"
        cl_phys = self._paths.resolve(cl_rel)
        if not force_refresh and cl_phys.is_file():
            return {
                "ok": True,
                "slug": slug,
                "listing_slug": listing_slug,
                "path": cl_rel,
                "cached": True,
            }

        if self._agent is None:
            return {
                "ok": False,
                "reason": "agent_not_wired",
                "slug": slug,
                "message": "Cover letter builder is unwired.",
            }

        gap_report = self._read_gap_report_dict(slug)
        if gap_report is None:
            return {
                "ok": False,
                "reason": "missing_gap_report",
                "slug": slug,
                "message": (
                    f"No jd_analysis.md found for application {slug!r}. "
                    "Run analyze-gaps first."
                ),
            }

        # Read listing frontmatter for company/role/recruiter.
        try:
            listing_doc = self._reader.read(self._listing_path(listing_slug))
            listing_meta = (
                dict(listing_doc.metadata) if isinstance(listing_doc.metadata, dict) else {}
            )
            jd_text = listing_doc.content or ""
        except FileNotFoundError:
            return {
                "ok": False,
                "reason": "listing_not_found",
                "slug": slug,
                "listing_slug": listing_slug,
                "message": (
                    f"Listing {listing_slug!r} not on disk. Was the "
                    "listing deleted after this application was created?"
                ),
            }

        if not jd_text.strip():
            return {
                "ok": False,
                "reason": "listing_jd_empty",
                "slug": slug,
                "listing_slug": listing_slug,
                "message": f"Listing {listing_slug!r} has no JD body.",
            }

        # Items are the facts (see _read_facts_for_llm_items_aware).
        facts_text = self._read_facts_for_llm_items_aware(meta)
        if not facts_text.strip():
            return {
                "ok": False,
                "reason": "no_facts_on_file",
                "slug": slug,
                "message": (
                    "You have no career facts yet, so there is nothing to ground a cover "
                    "letter in. Add facts on the Career → Facts page or import your CV there first."
                ),
            }

        company = str(listing_meta.get("company", "")).strip()
        role = str(listing_meta.get("role", "")).strip()
        recruiter = str(listing_meta.get("recruiter", "")).strip()

        try:
            content = await build_cover_letter_via_llm(
                jd_text=jd_text,
                facts_text=facts_text,
                gap_report=gap_report,
                company=company,
                role=role,
                recruiter=recruiter,
                agent=self._agent,
                skill_loader=self._skill_loader,
                cfg=cfg,
            )
        except Exception as exc:  # noqa: BLE001
            message = _record_llm_crash(
                "career: build_cover_letter_via_llm raised unexpectedly",
                exc,
                "Cover letter builder crashed unexpectedly.",
            )
            return {
                "ok": False,
                "reason": "builder_crashed",
                "slug": slug,
                "message": message,
            }

        if content.is_empty:
            return {
                "ok": False,
                "reason": "no_usable_content",
                "slug": slug,
                "listing_slug": listing_slug,
                "message": (
                    "LLM did not produce a usable cover letter. Common "
                    "causes: malformed JSON response, model timeout."
                ),
            }

        ok = render_cover_letter_to_docx(
            content,
            output_path=cl_phys,
            cfg=cfg,
        )
        if not ok:
            return {
                "ok": False,
                "reason": "docx_render_failed",
                "slug": slug,
                "message": "python-docx render failed.",
            }

        assets = meta.get("generated_assets", [])
        if not isinstance(assets, list):
            assets = []
        if "cover_letter.docx" not in assets:
            assets.append("cover_letter.docx")
            meta["generated_assets"] = [str(a) for a in assets]
            import frontmatter as _fm
            new_content = _fm.dumps(_fm.Post(doc.content or "", **meta))
            await self._writer.awrite(
                rel,
                new_content,
                versioned=True,
                trust_reason="career_application_edit",
            )

        prev_status = str(meta.get("status", "draft"))
        status_promoted = False
        if prev_status == "draft":
            try:
                self.update_application_status(
                    slug, "preparing",
                    note="Status auto-promoted by cover-letter build.",
                )
                status_promoted = True
            except Exception:  # noqa: BLE001
                log.debug(
                    "career: could not auto-promote status for %s", slug,
                    exc_info=True,
                )

        self._log_activity(
            action="career_application_cover_letter_built",
            summary=f"Career cover letter built for application {slug}",
            importance="medium",
            details={
                "slug": slug,
                "listing_slug": listing_slug,
                "company": company,
                "role": role,
                "status_promoted": status_promoted,
            },
        )

        return {
            "ok": True,
            "slug": slug,
            "listing_slug": listing_slug,
            "path": cl_rel,
            "company": company,
            "role": role,
            "status_promoted": status_promoted,
            "previous_status": prev_status,
            # Inline preview so the user can READ the letter without
            # downloading the .docx (closes the "does it match the job?" loop).
            "preview_markdown": render_cover_letter_to_markdown(content),
        }

    def _read_candidate_name(self) -> str:
        """Best-effort read of the candidate name from USER.md.

        Looks for a ``Name:`` field in the kv-style identity block.
        Empty string when missing — the CV renderer just omits the
        title row.
        """
        try:
            doc = self._reader.read("system/identity/USER.md")
        except Exception:  # noqa: BLE001
            return ""
        body = doc.content or ""
        # Match ``- **Name**: Some Name`` or ``Name: Some Name``.
        m = re.search(r"^\s*-?\s*\*?\*?Name\*?\*?\s*:\s*(.+?)\s*$", body, re.MULTILINE)
        if not m:
            return ""
        value = m.group(1).strip()
        # Drop bracketed placeholders.
        if value.startswith("[") and value.endswith("]"):
            return ""
        return value
