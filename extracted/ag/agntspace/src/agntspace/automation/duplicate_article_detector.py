"""Duplicate-article detector — the same subject compiled into several wiki
pages under different taxonomy buckets.

**The gap this closes** (Rule 21). Article-level duplication had no detector at
all. The knowledge graph proposes ENTITY merges at 0.95+ cosine
(``/api/graph/merge-proposals``), which is a different substrate: measured
against 2456 real articles on 2026-07-29, it covered **1 of 12** within-KB
duplicate article clusters.

The clusters it misses share one mechanism — the same subject compiled into
different taxonomy buckets on different passes::

    Medog Hydropower Project  -> entities/organizations/ AND entities/places/
    Roberts Lake Dam Removal  -> knowledge/risk-safety/ AND entities/events/
    Russian dam burst         -> digests/articles/, digests/media/, entities/events/

One news story had fragmented into ~10 articles across three buckets. Nothing
noticed, because until 2026-09-10 the compile pass accepted a same-title page in
ANOTHER bucket only when the two bodies were at least 50 % similar — never true
of pages compiled from different sources on different days — so the split read
as a slug collision and the new page was written fresh.

**One rule, two callers.** ``DuplicateTitleRules`` below is the single answer to
"are these two pages the same subject?". This detector applies it to the whole
vault; ``KnowledgeBaseService._find_similar_article`` applies it to one proposed
page against one existing page at compile write time, and redirects the new
content into the existing page instead of creating a sibling. Two
implementations of the rule would be free to disagree — the detector reporting
exactly what compile had just allowed — so there is one. A cluster this detector
still reports either predates that check or arrived through a path that does
not compile (a manual create, an import, a rename).

**Approval is an acknowledgement, not a merge.** Merging two wiki pages means
choosing which title survives, reconciling two bodies, and repointing every
inbound wikilink — decisions this detector has no basis to make. It says so on
the proposal rather than implying a repair it cannot perform (Rule 16).

**Engine vs strategy split** (Rule 12): cadence, cluster size, the same-KB rule,
the flood cap and the ignore rules live in
``defaults/skills/_meta/duplicate-article-detect/config/detect.yaml``. Title
normalisation stays here — it is Unicode mechanics that must behave identically
in every language (Rule 11), not a judgement call.
"""
from __future__ import annotations

import logging
import re
import unicodedata
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from agntspace.automation.capability_proposals import (
    list_pending,
    stable_proposal_id,
    write_proposal,
)

log = logging.getLogger(__name__)

KIND = "duplicate-article"

# Collapses every run of non-alphanumeric characters to one space. Unicode-aware
# via `str.isalnum()` semantics of `\w`, so CJK / Cyrillic / Arabic titles
# normalise the same way Latin ones do (Rule 11).
_NON_ALNUM = re.compile(r"[^\w]+", re.UNICODE)


@dataclass
class DuplicateCluster:
    """Articles in one KB whose titles normalise to the same string."""

    normalized_title: str
    kb: str
    members: list[dict[str, Any]] = field(default_factory=list)

    @property
    def size(self) -> int:
        return len(self.members)

    @property
    def buckets(self) -> list[str]:
        """Distinct L1 buckets the members landed in, sorted."""
        return sorted({_l1_bucket(m.get("path", "")) for m in self.members} - {""})

    @property
    def display_title(self) -> str:
        """The longest member title — the most informative of the variants."""
        titles = [str(m.get("title") or "") for m in self.members]
        return max(titles, key=len) if titles else self.normalized_title


# ── Pure helpers (testable in isolation) ──────────────────────────────


def normalize_title(title: str) -> str:
    """Case-folded, accent-folded, punctuation-collapsed form of *title*.

    Accents FOLD rather than drop, matching ``agntspace.text.slug.ascii_slug``:
    deleting them collides distinct names and can split a word mid-token.
    """
    t = unicodedata.normalize("NFKD", (title or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return _NON_ALNUM.sub(" ", t).strip()


def _l1_bucket(path: str) -> str:
    """First path segment under ``wiki/`` — ``entities``, ``knowledge``, ..."""
    p = (path or "").replace("\\", "/")
    if "/wiki/" not in p:
        return ""
    return p.split("/wiki/", 1)[1].split("/", 1)[0]


def _matches_any(patterns: list[str], value: str) -> bool:
    for pat in patterns:
        try:
            if re.match(pat, value):
                return True
        except re.error:
            log.debug("duplicate-article: bad ignore pattern %r", pat)
    return False


@dataclass(frozen=True)
class DuplicateTitleRules:
    """The ONE answer to "are these two wiki pages the same subject?".

    Built from ``detect.yaml`` (Rule 12 — every judgement call is YAML). Shared
    by the heartbeat detector, which groups the whole vault, and by the compile
    write-time check in ``KnowledgeBaseService._find_similar_article``, which
    asks about one proposed page against one existing page. Keeping a single
    implementation is what stops the detector from reporting a cluster that
    compile had just decided was fine (Rule 26: a reason is recovered, never
    re-derived).

    Three parts, each measured on a real vault:

    * ``entity_types`` — only typed subject pages take part; a prose article
      may legitimately share a generic heading with another. An UNTYPED page
      (``""``) is excluded exactly as the detector excludes it. ``None`` means
      *not classified yet* — the shape a page has at compile time before the
      frontmatter normaliser assigns a type — and is NOT filtered, because the
      page will be typed by the time the detector sees it.
    * ``ignore`` — titles that legitimately repeat (bare dates, bare years) and
      exact titles the user has exempted.
    * ``repeat_ok_buckets`` — a digest summarises ONE source, so two digests of
      two sources about one event are two summaries, not a duplicate. A pair
      (or a cluster) living entirely inside those buckets is not the same
      subject; one that straddles them is.

    ``enabled`` is the master switch for BOTH callers: a user who switches the
    detector off wants same-title pages left alone, not silently merged at the
    next compile.
    """

    enabled: bool = True
    entity_types: frozenset[str] = frozenset()
    ignore_title_patterns: tuple[str, ...] = ()
    ignore_exact_titles: frozenset[str] = frozenset()  # normalised
    repeat_ok_buckets: frozenset[str] = frozenset()

    @classmethod
    def build(
        cls,
        *,
        enabled: bool = True,
        entity_types: list[str] | None = None,
        ignore_title_patterns: list[str] | None = None,
        ignore_exact_titles: list[str] | None = None,
        repeat_ok_buckets: list[str] | None = None,
    ) -> DuplicateTitleRules:
        return cls(
            enabled=bool(enabled),
            entity_types=frozenset(t for t in (entity_types or []) if isinstance(t, str) and t),
            ignore_title_patterns=tuple(
                p for p in (ignore_title_patterns or []) if isinstance(p, str) and p
            ),
            ignore_exact_titles=frozenset(
                normalize_title(t) for t in (ignore_exact_titles or []) if isinstance(t, str) and t
            ),
            repeat_ok_buckets=frozenset(
                b for b in (repeat_ok_buckets or []) if isinstance(b, str) and b
            ),
        )

    @classmethod
    def from_config(cls, config: dict | None) -> DuplicateTitleRules:
        """The ``detect.yaml`` mapping → rules. Tolerates a missing or malformed
        ``ignore`` block the same way the detector's own accessors do."""
        cfg = dict(config or {})
        ignore = cfg.get("ignore")
        if not isinstance(ignore, dict):
            ignore = {}
        raw_types = cfg.get("entity_types") or []
        return cls.build(
            enabled=cfg.get("enabled", True),
            entity_types=list(raw_types) if isinstance(raw_types, list) else [],
            ignore_title_patterns=list(ignore.get("title_patterns") or []),
            ignore_exact_titles=list(ignore.get("exact_titles") or []),
            repeat_ok_buckets=list(ignore.get("repeat_ok_buckets") or []),
        )

    def eligible_title(self, title: str, entity_type: str | None) -> str:
        """The normalised title when this page can take part in a duplicate
        cluster at all, else ``""``. See the class docstring for ``None`` vs
        ``""`` on ``entity_type``."""
        if self.entity_types and entity_type is not None and entity_type not in self.entity_types:
            return ""
        norm = normalize_title(title)
        if not norm or norm in self.ignore_exact_titles:
            return ""
        if _matches_any(list(self.ignore_title_patterns), norm):
            return ""
        return norm

    def expected_repeat(self, paths: Iterable[str]) -> bool:
        """True when every page lives in a bucket whose repetition is expected."""
        if not self.repeat_ok_buckets:
            return False
        buckets = {_l1_bucket(p) for p in paths} - {""}
        return buckets <= self.repeat_ok_buckets

    def same_subject(self, new: dict[str, Any], existing: dict[str, Any]) -> bool:
        """Would the detector report these two pages as one cluster?

        Each dict carries ``title``, ``entity_type`` (``None`` = not yet
        classified) and ``path`` (a logical path containing ``/wiki/``, so the
        bucket can be read off it). Same KB is the caller's responsibility —
        compile only ever compares within the base it is writing to.
        """
        if not self.enabled:
            return False
        a = self.eligible_title(str(new.get("title") or ""), new.get("entity_type"))
        if not a:
            return False
        b = self.eligible_title(str(existing.get("title") or ""), existing.get("entity_type"))
        if a != b:
            return False
        return not self.expected_repeat([str(new.get("path") or ""), str(existing.get("path") or "")])

    def same_slug(self, new: dict[str, Any], existing: dict[str, Any]) -> bool:
        """Are these two SUBJECT pages under one slug?

        Each dict carries ``slug`` (the frontmatter slug, else the file name's)
        beside ``title``, ``entity_type`` and ``path``. A subject page is
        linked and merged by its slug, so two of them under one slug are two
        pages for one thing, whatever their titles say ("ASML" and "ASML
        Holding NV", both ``asml``).

        A page in a bucket whose repetition is expected is never part of it,
        on EITHER side: a source page is named after its source file, and a
        file called ``asml.md`` does not hold the slug of the company's page.
        (The title rule only exempts a pair living entirely inside those
        buckets; a slug borrowed from a file name is weaker evidence than a
        title, so one member there is enough to say no.)
        """
        if not self.enabled:
            return False
        slug = str(new.get("slug") or "")
        if not slug or slug != str(existing.get("slug") or ""):
            return False
        if not self.eligible_title(str(new.get("title") or ""), new.get("entity_type")):
            return False
        if not self.eligible_title(str(existing.get("title") or ""), existing.get("entity_type")):
            return False
        buckets = {_l1_bucket(str(new.get("path") or "")), _l1_bucket(str(existing.get("path") or ""))}
        return not (buckets & self.repeat_ok_buckets)


def find_duplicate_clusters(
    articles: list[dict[str, Any]],
    *,
    min_cluster_size: int = 2,
    same_kb_only: bool = True,
    entity_types: list[str] | None = None,
    ignore_title_patterns: list[str] | None = None,
    ignore_exact_titles: list[str] | None = None,
    repeat_ok_buckets: list[str] | None = None,
) -> list[DuplicateCluster]:
    """Pure analysis. Returns clusters sorted biggest-first, then by title.

    Every judgement — which pages take part, which titles legitimately repeat,
    which buckets may hold the same title twice — is ``DuplicateTitleRules``,
    the same object the compile write-time check consults. Grouping is the only
    thing this function adds.
    """
    rules = DuplicateTitleRules.build(
        entity_types=entity_types,
        ignore_title_patterns=ignore_title_patterns,
        ignore_exact_titles=ignore_exact_titles,
        repeat_ok_buckets=repeat_ok_buckets,
    )

    grouped: dict[tuple[str, str], list[dict]] = {}
    for a in articles:
        # A provider row is always classified; a missing type is "untyped" and
        # excluded, never "not yet classified" (that meaning is compile's).
        norm = rules.eligible_title(str(a.get("title") or ""), a.get("entity_type") or "")
        if not norm:
            continue
        key = (norm, a.get("kb", "") if same_kb_only else "")
        grouped.setdefault(key, []).append(a)

    clusters: list[DuplicateCluster] = []
    for (norm, kb), members in grouped.items():
        if len(members) < min_cluster_size:
            continue
        cluster = DuplicateCluster(normalized_title=norm, kb=kb, members=members)
        # Repetition inside an expected-repeat bucket is not duplication.
        if rules.expected_repeat(str(m.get("path") or "") for m in members):
            continue
        clusters.append(cluster)

    clusters.sort(key=lambda c: (-c.size, c.normalized_title))
    return clusters


# ── Detector ──────────────────────────────────────────────────────────


class DuplicateArticleDetector:
    """Heartbeat-driven detector. Construct once at boot, call
    ``detect_and_propose()`` periodically.

    **Stateless** — proposals are keyed by a stable id derived from
    ``(kb, normalized_title)``, so re-running on an unchanged vault overwrites
    the same files and reports zero new work.
    """

    def __init__(
        self,
        vault_dir: Path,
        article_provider,
        *,
        config: dict | None = None,
    ):
        self._vault_dir = Path(vault_dir)
        # Callable returning the article list. Injected rather than reaching for
        # a service, so the pure analysis above stays the whole contract.
        self._article_provider = article_provider
        self._config = dict(config or {})
        self._activity = None

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> int:
        return int(self._config.get("cadence_hours", 24))

    @property
    def min_cluster_size(self) -> int:
        return int(self._config.get("min_cluster_size", 2))

    @property
    def same_kb_only(self) -> bool:
        return bool(self._config.get("same_kb_only", True))

    @property
    def max_proposals_per_run(self) -> int:
        return int(self._config.get("max_proposals_per_run", 10))

    @property
    def entity_types(self) -> list[str]:
        raw = self._config.get("entity_types") or []
        return [t for t in raw if isinstance(t, str) and t] if isinstance(raw, list) else []

    def _ignore(self, key: str) -> list[str]:
        ig = self._config.get("ignore")
        if not isinstance(ig, dict):
            return []
        raw = ig.get(key) or []
        return [v for v in raw if isinstance(v, str) and v] if isinstance(raw, list) else []

    def _fetch_articles(self) -> list[dict[str, Any]]:
        try:
            return list(self._article_provider() or [])
        except Exception:
            log.debug("duplicate-article: article provider failed", exc_info=True)
            return []

    async def detect_and_propose(self) -> dict[str, Any]:
        """One-shot scan. Returns a structured report."""
        if not self.enabled:
            return {
                "skipped": "disabled",
                "articles_scanned": 0,
                "clusters_found": 0,
                "proposals_written": 0,
                "suppressed_by_cap": 0,
            }

        articles = self._fetch_articles()
        clusters = find_duplicate_clusters(
            articles,
            min_cluster_size=self.min_cluster_size,
            same_kb_only=self.same_kb_only,
            entity_types=self.entity_types,
            ignore_title_patterns=self._ignore("title_patterns"),
            ignore_exact_titles=self._ignore("exact_titles"),
            repeat_ok_buckets=self._ignore("repeat_ok_buckets"),
        )

        cap = max(0, self.max_proposals_per_run)
        selected = clusters[:cap]
        # Rule 20: the cap bounds what is WRITTEN, never what is reported. A
        # caller that logs `proposals_written` as "duplicates found" would be
        # publishing the cap value as a count.
        suppressed = len(clusters) - len(selected)

        # `proposal_id`, not `id`. The first version wrote `p.id`, which raises
        # AttributeError — swallowed by a bare `except Exception` into an empty
        # set, so the dedup check silently never matched and every run rewrote
        # every proposal. A guard whose input can be empty is a no-op; catch
        # only what the filesystem can actually throw.
        try:
            pending_ids = {p.proposal_id for p in list_pending(self._vault_dir, KIND)}
        except OSError:
            log.debug("duplicate-article: could not read pending proposals", exc_info=True)
            pending_ids = set()

        written = 0
        skipped_dedup = 0
        for cluster in selected:
            target = f"{cluster.kb}:{cluster.normalized_title}" if cluster.kb else cluster.normalized_title
            pid = stable_proposal_id(KIND, target)
            if pid in pending_ids:
                skipped_dedup += 1
                continue
            proposal, err = write_proposal(
                self._vault_dir,
                KIND,
                target=target,
                title=f'{cluster.size} articles share the title "{cluster.display_title}"',
                description=self._describe(cluster),
                rationale=(
                    "The same subject was compiled into several pages under "
                    f"different taxonomy buckets ({', '.join(cluster.buckets) or 'unknown'}). "
                    "Compile now refuses to create a second page for a title that already "
                    "exists in another bucket of the same base, so these pages are older "
                    "than that check or arrived through a path that does not compile "
                    "(a manual create, an import, a rename)."
                ),
                proposed_by="duplicate-article-detect",
                examples=[str(m.get("path", "")) for m in cluster.members],
                payload={
                    "kb": cluster.kb,
                    "normalized_title": cluster.normalized_title,
                    "buckets": cluster.buckets,
                    "members": [
                        {
                            "slug": m.get("slug", ""),
                            "title": m.get("title", ""),
                            "path": m.get("path", ""),
                            "entity_type": m.get("entity_type", ""),
                        }
                        for m in cluster.members
                    ],
                },
            )
            if proposal is not None:
                written += 1
            else:
                log.debug("duplicate-article: proposal write failed: %s", err)

        if suppressed and self._activity is not None:
            try:
                # ``log`` — ActivityLogger has no ``record``; the previous call
                # raised AttributeError into the swallow below on every capped
                # run, so the cap event never fired (seen in the log 2026-09-10).
                self._activity.log(
                    category="knowledge",
                    action="duplicate_articles_capped",
                    summary=(
                        f"{len(clusters)} duplicate article clusters found; "
                        f"{len(selected)} proposed this run, {suppressed} held for later"
                    ),
                    details={"total": len(clusters), "written": written, "suppressed": suppressed},
                    importance="low",
                )
            except Exception:
                log.debug("duplicate-article: activity record failed", exc_info=True)

        return {
            "articles_scanned": len(articles),
            "clusters_found": len(clusters),
            "proposals_written": written,
            "skipped_dedup": skipped_dedup,
            "suppressed_by_cap": suppressed,
        }

    def _describe(self, cluster: DuplicateCluster) -> str:
        lines = [
            f"{cluster.size} articles in “{cluster.kb}” normalise to the same title.",
            "",
        ]
        for m in cluster.members:
            lines.append(f"- {m.get('title', '?')}  ({m.get('entity_type') or 'untyped'})")
            lines.append(f"    {m.get('path', '')}")
        lines += [
            "",
            "Approving RECORDS your judgement and clears this from the queue. It does "
            "not merge or delete anything — choosing which title survives, reconciling "
            "the bodies and repointing inbound links are decisions only you can make.",
        ]
        return "\n".join(lines)


# ── Two subject articles under one slug (2026-11-23) ─────────────────────────
#
# A different finding from a duplicate TITLE, and invisible to the clusters
# above: "ASML" and "ASML Holding NV" share no title, only the slug ``asml``.
# Ingest's create step wrote such pages until 2026-11-23 (151 on the owner's
# wiki); the write boundary refuses new ones, and this detector is how the
# existing ones reach the user. ``DuplicateTitleRules.same_slug`` is the one
# rule: the write guard, ingest and this scan cannot disagree.

SHARED_SLUG_KIND = "shared-slug"


def _stem_of(path: str) -> str:
    name = str(path).replace("\\", "/").rsplit("/", 1)[-1]
    return name[:-3] if name.lower().endswith(".md") else name


def find_shared_slug_pairs(
    articles: list[dict[str, Any]], rules: DuplicateTitleRules,
) -> list[dict[str, Any]]:
    """Pure analysis. One row per article that shares its slug with ANOTHER
    subject article of the same base: ``{kb, slug, keep, other}``.

    ``keep`` is the article the slug belongs to: the one whose FILE NAME is the
    slug, when exactly one member has that; else the first by title then path,
    which is the article the bare slug opens today. Every other member of the
    group is an ``other`` in a row of its own, because the decision (fold it
    in, or give it a slug of its own) is made per page.

    Sorted by base, then slug, then the other page's title, so the cap in the
    detector takes a stable slice.
    """
    from agntspace.vault.article_guard import stem_slug

    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for a in articles:
        slug = str(a.get("slug") or "")
        kb = str(a.get("kb") or "")
        if slug and kb and a.get("path"):
            groups[(kb, slug)].append(a)

    def row(a: dict[str, Any], slug: str) -> dict[str, Any]:
        return {"title": str(a.get("title") or ""), "entity_type": a.get("entity_type"),
                "path": str(a.get("path") or ""), "slug": slug}

    pairs: list[dict[str, Any]] = []
    for (kb, slug), members in groups.items():
        if len(members) < 2:
            continue
        # Only members that are subject pages under this rule with at least
        # one OTHER member take part (a source page beside an entity does not).
        rows = [row(a, slug) for a in members]
        subjects = [
            r for r in rows
            if any(o is not r and rules.same_slug(r, o) for o in rows)
        ]
        if len(subjects) < 2:
            continue
        subjects.sort(key=lambda r: (r["title"].lower(), r["path"]))
        named = [r for r in subjects if stem_slug(_stem_of(r["path"])) == slug]
        keep = named[0] if len(named) == 1 else subjects[0]
        for other in subjects:
            if other is keep:
                continue
            pairs.append({
                "kb": kb, "slug": slug,
                "keep": {"title": keep["title"], "path": keep["path"], "entity_type": keep["entity_type"] or ""},
                "other": {"title": other["title"], "path": other["path"], "entity_type": other["entity_type"] or ""},
                "keep_holds_by_name": len(named) == 1,
            })
    pairs.sort(key=lambda p: (p["kb"], p["slug"], p["other"]["title"].lower(), p["other"]["path"]))
    return pairs


class SharedSlugDetector:
    """Heartbeat-driven. One proposal per article that shares its slug with
    another subject article of its base. Stateless: the proposal id is derived
    from the other page's path, so a re-run rewrites nothing."""

    def __init__(self, vault_dir: Path, article_provider, *, config: dict | None = None):
        self._vault_dir = Path(vault_dir)
        self._article_provider = article_provider
        # The whole detect.yaml: the title rules decide which pages are
        # subjects, and the ``shared_slug`` block holds this scan's own knobs.
        self._config = dict(config or {})
        self._activity = None

    @property
    def _own(self) -> dict:
        block = self._config.get("shared_slug")
        return block if isinstance(block, dict) else {}

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True)) and bool(self._own.get("enabled", True))

    @property
    def cadence_hours(self) -> int:
        return int(self._own.get("cadence_hours", self._config.get("cadence_hours", 24)))

    @property
    def max_proposals_per_run(self) -> int:
        return int(self._own.get("max_proposals_per_run", 10))

    def find(self) -> list[dict[str, Any]]:
        try:
            articles = list(self._article_provider() or [])
        except Exception:
            log.debug("shared-slug: article provider failed", exc_info=True)
            return []
        return find_shared_slug_pairs(articles, DuplicateTitleRules.from_config(self._config))

    async def detect_and_propose(self) -> dict[str, Any]:
        if not self.enabled:
            return {"skipped": "disabled", "pairs_found": 0, "proposals_written": 0, "suppressed_by_cap": 0}
        pairs = self.find()
        try:
            pending_ids = {p.proposal_id for p in list_pending(self._vault_dir, SHARED_SLUG_KIND)}
        except OSError:
            log.debug("shared-slug: could not read pending proposals", exc_info=True)
            pending_ids = set()

        # The cap bounds how many cards wait at once, not how many exist
        # (Rule 20): `pairs_found` is the true number, and each card says it.
        cap = max(0, self.max_proposals_per_run)
        room = max(0, cap - len(pending_ids))
        written = skipped_dedup = 0
        for pair in pairs:
            pid = stable_proposal_id(SHARED_SLUG_KIND, pair["other"]["path"])
            if pid in pending_ids:
                skipped_dedup += 1
                continue
            if written >= room:
                continue
            keep, other = pair["keep"], pair["other"]
            proposal, err = write_proposal(
                self._vault_dir,
                SHARED_SLUG_KIND,
                target=other["path"],
                title=f'"{other["title"]}" shares the slug "{pair["slug"]}" with "{keep["title"]}"',
                description=self._describe(pair, len(pairs)),
                rationale=(
                    "Two subject articles in one knowledge base answer to one slug, so a link or an "
                    "address that names the slug can only reach one of them. Ingest created pages like "
                    "this until 2026-11-23, when it compared titles only before creating an article; "
                    "it now reuses the article that holds the slug."
                ),
                proposed_by="duplicate-article-detect",
                examples=[keep["path"], other["path"]],
                payload={
                    "kb": pair["kb"], "slug": pair["slug"],
                    "keep": keep, "other": other,
                    "keep_holds_by_name": pair["keep_holds_by_name"],
                    "pairs_total": len(pairs),
                },
            )
            if proposal is not None:
                written += 1
            else:
                log.debug("shared-slug: proposal write failed: %s", err)

        held = len(pairs) - skipped_dedup - written
        if held > 0 and self._activity is not None:
            try:
                self._activity.log(
                    category="knowledge",
                    action="shared_slug_pairs_capped",
                    summary=(
                        f"{len(pairs)} articles share a slug with another article; "
                        f"{skipped_dedup + written} are waiting for a decision, {held} held for later"
                    ),
                    details={"total": len(pairs), "written": written, "held": held},
                    importance="low",
                )
            except Exception:
                log.debug("shared-slug: activity record failed", exc_info=True)
        return {
            "pairs_found": len(pairs),
            "proposals_written": written,
            "skipped_dedup": skipped_dedup,
            "suppressed_by_cap": max(0, held),
        }

    def _describe(self, pair: dict[str, Any], total: int) -> str:
        keep, other = pair["keep"], pair["other"]
        why = (
            f'"{keep["title"]}" holds the slug by its file name.'
            if pair["keep_holds_by_name"]
            else f'Neither file is named after the slug; "{keep["title"]}" is the one the slug opens today.'
        )
        return "\n".join([
            f'Two articles in "{pair["kb"]}" answer to the slug "{pair["slug"]}". {why}',
            "",
            f'- {keep["title"]}  ({keep["entity_type"] or "untyped"})',
            f'    {keep["path"]}',
            f'- {other["title"]}  ({other["entity_type"] or "untyped"})',
            f'    {other["path"]}',
            "",
            f"{total} articles in this wiki share a slug with another article; this card is one of them.",
        ])
