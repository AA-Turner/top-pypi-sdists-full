"""Pre-create duplicate detection against existing Jira issues (METH-114).

The sync's CREATE path already blocks one duplicate class: METH-108's
resurrection guard refuses a create when a same-slug ``done/``-tier twin carries
a key. This module covers the complementary class — a *different-slug* story
whose title matches an existing **non-terminal** issue (re-drafted work, a
hand-created ticket, parallel authoring).

Matching is normalized-title only (v1): case-folded, punctuation-stripped,
whitespace-collapsed, compared with :class:`difflib.SequenceMatcher`. Default
posture is warn-only — a false positive must never silently block a green run.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher

from methodology_framework.ci_annotations import emit_annotation, flatten_lines
from methodology_framework.jira_client import JiraClient
from methodology_framework.story_model import StoryMeta

logger = logging.getLogger(__name__)

# The similarity bar a candidate must clear to be reported. Deliberately
# conservative (false-red-averse, the same posture check_story_lint.py takes):
# normalized titles must be near-identical, so a shared topic word or a common
# prefix is not enough. Under dedupe_strict a match withholds a create, so the
# cost of a false positive is a blocked sync — that asymmetry is why this sits
# high rather than at a "probably related" ratio.
DEDUPE_SIMILARITY_THRESHOLD = 0.92

_PUNCTUATION = re.compile(r"[^\w\s]", re.UNICODE)
_WHITESPACE = re.compile(r"\s+")


@dataclass(frozen=True)
class DuplicateCandidate:
    """A non-terminal Jira issue whose summary matches a story's title."""

    key: str
    summary: str
    score: float


@dataclass(frozen=True)
class DedupeFinding:
    """A story whose create was withheld by strict mode, with its candidates."""

    slug: str
    title: str
    candidates: tuple[DuplicateCandidate, ...]


def normalize_title(title: str) -> str:
    """Case-fold, strip punctuation and collapse whitespace in ``title``."""
    folded = title.casefold()
    stripped = _PUNCTUATION.sub(" ", folded)
    return _WHITESPACE.sub(" ", stripped).strip()


def title_similarity(left: str, right: str) -> float:
    """Similarity of two titles in ``[0.0, 1.0]`` after normalization."""
    left_norm = normalize_title(left)
    right_norm = normalize_title(right)
    if not left_norm or not right_norm:
        return 0.0
    return SequenceMatcher(None, left_norm, right_norm).ratio()


def format_candidate_warning(slug: str, candidates: list[DuplicateCandidate]) -> str:
    """Render the CI annotation naming the story and every candidate."""
    listed = "; ".join(f"{c.key} ({c.summary})" for c in candidates)
    return (
        f"::warning::Possible duplicate(s) of story '{slug}' already exist in Jira: "
        f"{listed}. Adjudicate the duplicate, or add the key(s) to the story's "
        f"dedupe_allow frontmatter to declare them distinct."
    )


def log_dedupe_skips(findings: list[DedupeFinding]) -> None:
    """Emit the complete strict-mode skip set for the run's non-zero exit."""
    logger.error(
        "dedupe_strict withheld %d create(s) whose title matches an existing "
        "non-terminal Jira issue — failing the run:",
        len(findings),
    )
    for finding in findings:
        listed = "; ".join(f"{c.key} ({c.summary})" for c in finding.candidates)
        logger.error(
            "  - %s (%r): candidate(s) %s. Adjudicate each candidate, or list the key(s) "
            "in the story's dedupe_allow frontmatter; the next run then creates cleanly.",
            finding.slug,
            finding.title,
            listed,
        )


@dataclass
class DedupeIndex:
    """Lazily-read index of the bound project's non-terminal issue summaries.

    One JQL read per sync run, issued on the first CREATE that needs it — a run
    with no creates issues no search at all.

    The read is a snapshot taken before the run's own creates, so issues this run
    creates are folded in via :meth:`record_created`. Without that, a run
    carrying two near-identical unkeyed stories creates both against the same
    pre-run snapshot — the parallel-authoring case this module exists to catch,
    arriving in one push instead of two.
    """

    client: JiraClient
    _summaries: list[tuple[str, str]] | None = field(default=None, init=False)
    _created: list[tuple[str, str]] = field(default_factory=list, init=False)

    @property
    def loaded(self) -> bool:
        return self._summaries is not None

    def record_created(self, key: str, title: str) -> None:
        """Fold an issue this run just created into the searched set."""
        self._created.append((key, flatten_lines(title)))

    def summaries(self) -> list[tuple[str, str]]:
        if self._summaries is None:
            self._summaries = self.client.search_nonterminal_summaries()
        return [*self._summaries, *self._created]

    def find_candidates(self, story: StoryMeta) -> list[DuplicateCandidate]:
        """Candidates for ``story``, minus the keys its ``dedupe_allow`` exempts.

        Entries in ``dedupe_allow`` that match no issue in the searched set —
        including malformed keys — are reported at ``::warning::`` grade rather
        than dropped silently (§ 3.13 loud-on-partial): an allow entry that
        exempts nothing is a stale or mistyped exemption, not a no-op.
        """
        summaries = self.summaries()
        allow = list(story.dedupe_allow)
        if allow:
            known = {key for key, _ in summaries}
            unknown = [key for key in allow if key not in known]
            if unknown:
                emit_annotation(
                    f"::warning::Story '{story.slug}' declares dedupe_allow key(s) that "
                    f"match no non-terminal issue in the project: {', '.join(unknown)}. "
                    "They exempt nothing — the key may be mistyped, already closed, or in "
                    "another project."
                )
        allowed = set(allow)
        candidates = [
            DuplicateCandidate(key=key, summary=summary, score=score)
            for key, summary in summaries
            if key not in allowed
            and (score := title_similarity(story.title, summary)) >= DEDUPE_SIMILARITY_THRESHOLD
        ]
        return sorted(candidates, key=lambda c: (-c.score, c.key))
