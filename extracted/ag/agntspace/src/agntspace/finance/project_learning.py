"""The project training loop — what YOU already attributed, read back.

Categories learned from the user's own decisions long before projects did
(``FinanceLedger.learned_category_index``), and projects were left with a
single signal: transaction-level consensus per merchant. Measured on this
vault that signal covers **47 transactions**, while the user had attributed
**1,328 line items** by hand — the training set was there the whole time and
nothing read it. Every receipt therefore arrived with an empty project
dropdown, and the user attributed it again.

This module is the missing reader. It has no store of its own, for the same
reason the category index has none: every attributed line on a verified
transaction IS a decision the user made or approved, so the ledger already
holds the training set. A separate store could drift from it; a derived
index cannot, and an approval improves the next suggestion with no training
step in between.

**Five tiers, most specific first** (order + thresholds are YAML, Rule 12 —
``defaults/skills/finance/project-attribution/config/learning.yaml``):

1. ``description_at_merchant`` — this exact line, at this shop.
2. ``description_anywhere`` — this exact line, anywhere.
3. ``distinctive_token`` — a rare product word shared with lines you filed
   (receipt OCR rarely repeats a description verbatim: "Sikaflex-591 Vit
   300ML" and "Sikaflex-591 white" are the same product to a human and two
   different keys to an exact match).
4. ``category_at_merchant`` — marine hardware bought at the chandlery.
5. ``merchant`` — everything from this merchant goes one place.

**The attribution-density gate is the load-bearing part.** An empty project
is not the same kind of blank as an empty category: on most receipts it is a
DECISION — "this is ordinary household spend, it belongs to no project". So
the two broad tiers speak only where the user already attributes most of
what they buy at that merchant. Measured: ungated, tiers 4-5 stamp a project
onto **44% of the lines the user deliberately left blank**; gated at 60%
density, **2.4%** — while coverage of the lines they DID attribute stays at
83% (89.8% with the token tier) at 98.9% accuracy, leave-one-out.

Pure and synchronous by construction: no I/O, no LLM, no ledger handle. The
caller supplies rows and config; this decides. That is what makes the
measurements above reproducible in a test.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from agntspace.finance.types import (
    USER_CORRECTION_SOURCES,
    USER_DECIDED_SOURCES,
    normalize_item_description,
)

__all__ = [
    "ProjectGuess",
    "ProjectLearningIndex",
    "TrainingRow",
    "brand_key",
]


# Tokens are split on anything that is not a letter or digit, in ANY script
# (Rule 11 — `\w` is Unicode-aware for `str`, so Cyrillic and CJK product
# names tokenize as well as Latin ones). The underscore is excluded because
# it is punctuation in product codes, not a letter.
_TOKEN_SPLIT = re.compile(r"[\W_]+", re.UNICODE)  # arch:deterministic — tokenization, not content strategy

# "The user deliberately filed this under NO project" as a candidate the
# tiers can rank, because otherwise it is not sayable: a blank fed only the
# density denominator, so the ONLY way to move the learner was to name a
# different project, and a user whose true answer is "this is not project
# spend" had no way to teach it at all. Never leaves this module — a tier
# that resolves to it returns ``project_slug=""`` (see ``ProjectGuess``),
# which the engine reads as "attribute nothing, and stop looking".
#
# A NUL byte keeps it un-collidable with any real slug: slugs are ASCII
# (Rule 11) and a NUL cannot survive `ascii_slug`, so no user-created
# project can ever be mistaken for this.
_DELIBERATE_NONE = "\x00none"

# Engine fallbacks, used only when the skill YAML is unreadable. They are the
# CONSERVATIVE end of each knob: fewer suggestions rather than more, because
# an over-eager project stamp misfiles money while a missing one only leaves
# a dropdown the user was already going to touch.
_FALLBACK: dict[str, Any] = {
    "enabled": True,
    "tiers": [
        "description_at_merchant",
        "description_anywhere",
        "distinctive_token",
        "category_at_merchant",
        "merchant",
    ],
    "min_samples": 2,
    "consensus": 0.66,
    "bucket_min_samples": 3,
    "attribution_density": 0.6,
    # Below the density gate: SUGGEST rather than fall silent. Conservative
    # like the rest of this block — the sparse path is stricter than the
    # dense one, never looser.
    "sparse_suggest": {
        "enabled": True,
        "consensus": 0.90,
        "min_samples": 5,
    },
    # How many prior lines a SPECIFIC tier needs when at least one of them is
    # an explicit user correction. One is the point: a correction is the user
    # telling us we were wrong about this exact product, and making them say
    # it twice before it counts is what kept a 173-line merchant consensus
    # unbeatable. Coarse tiers keep `bucket_min_samples` — a single override
    # must not re-aim a whole merchant.
    "override_min_samples": 1,
    # When lifetime consensus fails because an older project still holds
    # part of the vote, a unanimous run of the latest decisions for this
    # exact line still speaks. It never outranks a lifetime majority —
    # consensus is tried first. Three is the floor: two is still a batch,
    # and one click must not re-aim a line with a real history.
    "recent_run": {
        "enabled": True,
        "min_samples": 3,
    },
    # Whether a DELIBERATELY cleared line teaches "this belongs to no
    # project". Without it the only representable answers are projects, so
    # "none" can never win and the coarse consensus stamps forever.
    "learn_deliberate_none": True,
    "distinctive_token": {
        "min_length": 5,
        "min_distinct_descriptions": 2,
        "require_unanimous": True,
        "attribution_density": 0.6,
        "stopwords": {},
    },
    "brand_fold": {
        "enabled": True,
        "legal_suffixes": [],
        "fold_branch_suffix": True,
    },
}


class _Tally:
    """Weights decide, counts are reported — and they are NOT the same number.

    A user override counts triple when ranking candidates (an explicit
    correction outweighs an attribution merely not objected to), so the
    winning weight is 54 where the user filed 18 lines. Reporting that
    weight as "you filed 54 of 54 lines" would be a number the user can
    check and find false — the exact silent-cap failure Rule 20 forbids,
    arriving through arithmetic instead of a limit. So both are kept: the
    weight ranks, the count speaks.
    """

    __slots__ = ("corrected", "count", "weight")

    def __init__(self) -> None:
        self.weight: Counter[str] = Counter()
        self.count: Counter[str] = Counter()
        # How many of those observations were CORRECTIONS — the user changing
        # an answer the engine had already given. Not the same as "the user
        # decided it": filling an empty slot says what a line is, correcting
        # says the engine was WRONG about it, and only the second earns the
        # one-example shortcut. Tracked separately from weight because they
        # answer different questions — weight ranks candidates, this decides
        # whether the evidence is strong enough to act on at one observation.
        self.corrected: Counter[str] = Counter()

    def add(self, project: str, weight: float, *, corrected: bool = False) -> None:
        self.weight[project] += weight
        self.count[project] += 1
        if corrected:
            self.corrected[project] += 1

    @property
    def corrected_total(self) -> int:
        return sum(self.corrected.values())

    def __bool__(self) -> bool:
        return bool(self.weight)


@dataclass(frozen=True)
class TrainingRow:
    """One verified line item. ``project_slug`` empty = deliberately blank.

    The blanks are not filler — they are what the density gate counts. A
    corpus of only-attributed rows would make every merchant look 100%
    attributed and re-open the over-reach this module exists to close.
    """

    description: str
    merchant_slug: str
    category_slug: str
    project_slug: str
    project_source: str = ""
    # Identity and time of the decision, so a recent run can be ordered
    # without dropping older rows from the lifetime consensus. Empty in
    # callers that only have a bag of rows; those stay ordered by ingest.
    txn_id: str = ""
    decided_at: str = ""


@dataclass(frozen=True)
class ProjectGuess:
    """A project the user's own history points at, WITH its reason.

    ``reason`` is a sentence, not a code: it is what the UI and the agent
    show when asked why, and "you filed 18 of 21 SeaSea lines under
    Beneteau First 45" is a claim the user can check. A tier name alone
    would be a label they have to decode.
    """

    project_slug: str
    tier: str
    support: int
    total: int
    scope: str
    # SUGGEST, don't stamp. True when a broad tier spoke at a merchant whose
    # attribution density is below the gate — i.e. the user attributes only a
    # minority of what they buy there, but the minority they DO attribute is
    # overwhelmingly one project. The consensus is trustworthy; whether this
    # PARTICULAR line is project spend at all is not, so the engine offers it
    # and never writes it. A caller that ignores this flag re-creates exactly
    # the over-reach the density gate exists to prevent.
    advisory: bool = False

    @property
    def is_none(self) -> bool:
        """History says this line belongs to NO project.

        A different answer from ``suggest()`` returning ``None``, and the
        distinction is the whole point of the deliberate-none tier: ``None``
        means "nothing known, leave it blank and learn nothing", this means
        "you have told me, and I am not going to stamp it again".
        """
        return not self.project_slug

    @property
    def reason(self) -> str:
        # Phrased so the two numbers cannot be misread as "how many lines
        # exist here": ``total`` is how many lines in this scope the user
        # ATTRIBUTED, which is the population the consensus was taken over.
        # The merchant may well have hundreds more that they left blank —
        # that ratio is the density gate's business, not this sentence's.
        if self.is_none:
            return (
                f"of the {self.total} {self.scope} you decided, "
                f"{self.support} you filed under no project at all"
            )
        core = (
            f"of the {self.total} {self.scope} you attributed, "
            f"{self.support} went to this project"
        )
        if self.advisory:
            # Say WHY it is only a suggestion, in the same sentence. The user
            # is being shown a project on a line at a shop where most of what
            # they buy belongs to no project — without this clause the number
            # reads as a much stronger claim than it is (Rule 26).
            return f"{core} — though most of what you buy here you leave unattributed"
        return core

    def to_dict(self) -> dict:
        return {
            "project_slug": self.project_slug,
            "tier": self.tier,
            "support": self.support,
            "total": self.total,
            "scope": self.scope,
            "reason": self.reason,
            "is_none": self.is_none,
            "advisory": self.advisory,
        }


def brand_key(
    merchant_slug: str,
    *,
    legal_suffixes: Sequence[str] = (),
    known: Iterable[str] = (),
    fold_branch_suffix: bool = True,
) -> str:
    """Fold a merchant slug to the brand it belongs to, for LEARNING only.

    ``erlandsons-brygga-ab`` → ``erlandsons-brygga`` (legal form dropped),
    ``seasea-nacka`` → ``seasea`` (branch dropped, because ``seasea`` is
    itself a merchant this ledger knows).

    The branch fold is deliberately gated on ``known``: dropping a trailing
    segment that matches no existing merchant would merge two unrelated
    shops on a spelling coincidence. This never touches merchant identity
    anywhere else — the ledger keeps both slugs, and so do the reports.
    """
    slug = (merchant_slug or "").strip().lower()
    if not slug:
        return ""
    suffixes = {str(s).strip().lower() for s in legal_suffixes if str(s).strip()}
    parts = [p for p in slug.split("-") if p]
    while len(parts) > 1 and parts[-1] in suffixes:
        parts.pop()
    folded = "-".join(parts)
    if not fold_branch_suffix:
        return folded
    # SHORTEST known prefix wins — the root of the chain, not the nearest
    # parent. This has to be idempotent: if `shop`, `shop-north` and
    # `shop-north-annex` are all known, folding to the nearest parent sends
    # the annex to `shop-north` while `shop-north` itself goes to `shop`, and
    # two spellings of one chain end up in different buckets learning
    # separately. Folding every one of them to `shop` is the only rule where
    # applying it twice changes nothing.
    best = folded
    for candidate in known:
        cand = (candidate or "").strip().lower()
        if not cand or cand == folded:
            continue
        if folded.startswith(cand + "-") and len(cand) < len(best):
            best = cand
    return best


class ProjectLearningIndex:
    """Verified rows in, one explainable project suggestion out."""

    def __init__(self, config: dict | None = None) -> None:
        cfg = _merge_config(config)
        self._enabled = bool(cfg["enabled"])
        self._tiers: list[str] = [str(t) for t in cfg["tiers"]]
        self._min_samples = max(1, int(cfg["min_samples"]))
        self._consensus = float(cfg["consensus"])
        self._bucket_min = max(1, int(cfg["bucket_min_samples"]))
        self._density = float(cfg["attribution_density"])
        self._override_min = max(1, int(cfg["override_min_samples"]))
        self._learn_none = bool(cfg["learn_deliberate_none"])
        recent = cfg["recent_run"]
        self._recent_enabled = bool(recent["enabled"])
        self._recent_min = max(1, int(recent["min_samples"]))

        sparse = cfg["sparse_suggest"]
        self._sparse_enabled = bool(sparse["enabled"])
        # Clamped to be no looser than the dense path in EITHER dimension. A
        # sparse tier speaking on weaker evidence than a dense one is
        # backwards, and a config typo should degrade to "stricter", never to
        # "stamps a project on a shop where 90% of lines belong to none".
        self._sparse_consensus = max(float(sparse["consensus"]), self._consensus)
        self._sparse_min_samples = max(int(sparse["min_samples"]), self._bucket_min)

        tok = cfg["distinctive_token"]
        self._tok_min_len = max(1, int(tok.get("min_length", 5)))
        self._tok_min_docs = max(1, int(tok.get("min_distinct_descriptions", 2)))
        self._tok_unanimous = bool(tok.get("require_unanimous", True))
        self._tok_density = float(tok.get("attribution_density", 0.6))
        self._stopwords = _flatten_stopwords(tok.get("stopwords"))

        fold = cfg["brand_fold"]
        self._fold_enabled = bool(fold.get("enabled", True))
        self._legal_suffixes = [str(s) for s in (fold.get("legal_suffixes") or [])]
        self._fold_branch = bool(fold.get("fold_branch_suffix", True))

        # tier tallies: key -> (weights for ranking, counts for reporting)
        self._by_desc_merchant: dict[tuple[str, str], _Tally] = defaultdict(_Tally)
        self._by_desc: dict[str, _Tally] = defaultdict(_Tally)
        self._by_token: dict[str, _Tally] = defaultdict(_Tally)
        self._by_cat_merchant: dict[tuple[str, str], _Tally] = defaultdict(_Tally)
        self._by_merchant: dict[str, _Tally] = defaultdict(_Tally)
        # density denominators: every verified line, attributed or not
        self._merchant_total: Counter[str] = Counter()
        self._merchant_labelled: Counter[str] = Counter()
        self._cat_total: Counter[tuple[str, str]] = Counter()
        self._cat_labelled: Counter[tuple[str, str]] = Counter()
        # how many DISTINCT descriptions carry a token, across the whole
        # corpus — a token seen in one description only is that product's
        # name, not a family resemblance.
        self._token_docs: dict[str, set[str]] = defaultdict(set)
        # ...and the same denominators the broad tiers keep, per token. A
        # token's SPREAD says it names a family; only its DENSITY says the
        # family is project spend.
        self._token_total: Counter[str] = Counter()
        self._token_labelled: Counter[str] = Counter()
        self._brands: set[str] = set()
        # User decisions for one exact line at one merchant, in ingest order.
        # (decided_at, seq, txn identity, project). Lifetime consensus still
        # reads the tallies; this list exists only for the recent-run fallback.
        self._recent_desc_merchant: dict[
            tuple[str, str], list[tuple[str, int, str, str]],
        ] = defaultdict(list)
        self._seq = 0

    # ── Build ────────────────────────────────────────────────────────────

    @classmethod
    def build(
        cls, rows: Iterable[TrainingRow], config: dict | None = None,
    ) -> ProjectLearningIndex:
        index = cls(config)
        index._ingest(list(rows))
        return index

    def _ingest(self, rows: list[TrainingRow]) -> None:
        known = {(r.merchant_slug or "").strip().lower() for r in rows}
        known.discard("")

        def fold(slug: str) -> str:
            if not self._fold_enabled:
                return (slug or "").strip().lower()
            return brand_key(
                slug,
                legal_suffixes=self._legal_suffixes,
                known=known,
                fold_branch_suffix=self._fold_branch,
            )

        for row in rows:
            brand = fold(row.merchant_slug)
            self._brands.add(brand)
            key = normalize_item_description(row.description)
            cat = (row.category_slug or "").strip()
            project = (row.project_slug or "").strip()

            # Denominators first — they count blanks, which is the whole
            # point of the density gate.
            self._merchant_total[brand] += 1
            if cat:
                self._cat_total[(brand, cat)] += 1
            if project:
                self._merchant_labelled[brand] += 1
                if cat:
                    self._cat_labelled[(brand, cat)] += 1

            if key:
                for token in self._tokens(key):
                    self._token_docs[token].add(key)
                    # Counted here, BEFORE the blank check below returns, so
                    # the denominator sees every line carrying the token —
                    # which is the whole point. ``require_unanimous`` reads
                    # only the attributed lines, so a token the user filed
                    # three times and ignored six times looks 3/3 unanimous;
                    # it is the silent six that say the word is not about a
                    # project at all.
                    self._token_total[token] += 1
                    if project:
                        self._token_labelled[token] += 1

            # An explicit correction outweighs an inherited attribution, the
            # same way it does for categories: what the user actually said
            # beats what they merely did not object to.
            decided = row.project_source in USER_DECIDED_SOURCES
            corrected = row.project_source in USER_CORRECTION_SOURCES
            weight = 3.0 if decided else 1.0

            if decided and key and (project or self._learn_none):
                # One receipt is one decision. Lines that repeat the same
                # description on it collapse later; an empty txn id is its
                # own decision so a bag of rows still has an order.
                identity = (row.txn_id or "").strip() or f"#{self._seq}"
                self._recent_desc_merchant[(brand, key)].append((
                    row.decided_at or "",
                    self._seq,
                    identity,
                    project if project else _DELIBERATE_NONE,
                ))
            self._seq += 1

            if not project:
                # A blank the user DECIDED is evidence; a blank nobody has
                # touched is not. Distinguishing them is what makes "no
                # project" learnable without treating every untouched line as
                # a deliberate answer — most blanks are simply unfinished.
                if self._learn_none and decided and key:
                    self._by_desc_merchant[(brand, key)].add(
                        _DELIBERATE_NONE, weight, corrected=corrected,
                    )
                    self._by_desc[key].add(
                        _DELIBERATE_NONE, weight, corrected=corrected,
                    )
                    for token in self._tokens(key):
                        self._by_token[token].add(
                            _DELIBERATE_NONE, weight, corrected=corrected,
                        )
                # Deliberately NOT tallied into the category/merchant buckets:
                # "I don't file this product anywhere" is a statement about the
                # product, not about the shop. The coarse tiers already have a
                # way to fall silent — the density gate — and letting a handful
                # of cleared lines veto a merchant would swing the over-reach
                # this module exists to bound in the other direction.
                continue

            if key:
                self._by_desc_merchant[(brand, key)].add(
                    project, weight, corrected=corrected,
                )
                self._by_desc[key].add(project, weight, corrected=corrected)
                for token in self._tokens(key):
                    self._by_token[token].add(project, weight, corrected=corrected)
            if cat:
                self._by_cat_merchant[(brand, cat)].add(
                    project, weight, corrected=corrected,
                )
            self._by_merchant[brand].add(project, weight, corrected=corrected)

    # ── Query ────────────────────────────────────────────────────────────

    def suggest(
        self,
        *,
        description: str,
        merchant_slug: str = "",
        category_slug: str = "",
    ) -> ProjectGuess | None:
        """The first tier that reaches consensus, or None.

        None is a real answer, and the common one on a personal receipt: no
        tier speaking means the history does not point anywhere, and an
        empty project is what the user would have chosen anyway.
        """
        if not self._enabled:
            return None
        key = normalize_item_description(description)
        brand = (
            brand_key(
                merchant_slug,
                legal_suffixes=self._legal_suffixes,
                known=self._brands,
                fold_branch_suffix=self._fold_branch,
            )
            if self._fold_enabled
            else (merchant_slug or "").strip().lower()
        )
        cat = (category_slug or "").strip()

        for tier in self._tiers:
            guess = self._try_tier(tier, key=key, brand=brand, cat=cat)
            if guess is not None:
                return guess
        return None

    def _try_tier(
        self, tier: str, *, key: str, brand: str, cat: str,
    ) -> ProjectGuess | None:
        if tier == "description_at_merchant" and key and brand:
            guess = self._consensus_of(
                self._by_desc_merchant.get((brand, key)),
                tier=tier,
                min_samples=self._min_samples,
                override_min_samples=self._override_min,
                scope=f"lines reading “{key}” at this merchant",
            )
            # A lifetime split stays silent. A later unanimous run of this
            # exact line is a different fact — you changed which project it
            # belongs to — and it speaks only because nothing above did.
            if guess is not None:
                return guess
            return self._recent_run(brand, key)
        if tier == "description_anywhere" and key:
            return self._consensus_of(
                self._by_desc.get(key),
                tier=tier,
                min_samples=self._min_samples,
                override_min_samples=self._override_min,
                scope=f"lines reading “{key}”",
            )
        if tier == "distinctive_token" and key:
            return self._token_tier(key)
        if tier == "category_at_merchant" and cat and brand:
            scope = f"“{cat}” lines at this merchant"
            if not self._dense_enough(
                self._cat_labelled[(brand, cat)], self._cat_total[(brand, cat)],
            ):
                return self._sparse_suggestion(
                    self._by_cat_merchant.get((brand, cat)), tier=tier, scope=scope,
                )
            return self._consensus_of(
                self._by_cat_merchant.get((brand, cat)),
                tier=tier,
                min_samples=self._bucket_min,
                scope=scope,
            )
        if tier == "merchant" and brand:
            if not self._dense_enough(
                self._merchant_labelled[brand], self._merchant_total[brand],
            ):
                return self._sparse_suggestion(
                    self._by_merchant.get(brand),
                    tier=tier,
                    scope="lines from this merchant",
                )
            return self._consensus_of(
                self._by_merchant.get(brand),
                tier=tier,
                min_samples=self._bucket_min,
                scope="lines from this merchant",
            )
        return None

    def _sparse_suggestion(
        self, tally: _Tally | None, *, tier: str, scope: str,
    ) -> ProjectGuess | None:
        """A broad tier at a merchant BELOW the density gate — offered, never
        stamped.

        The gate conflates two probabilities. P(this line belongs to any
        project | merchant) is genuinely low at a mixed shop, and that is what
        the density measures. P(WHICH project | it belongs to one) is a
        different question, and at Jula it is 51 out of 51. Using the first to
        silence the second means the user's 51 identical decisions teach
        nothing, forever — a Rule 21 silent gap inside a Rule 27 loop that
        cannot converge.

        So the consensus still speaks here; it just speaks as a SUGGESTION the
        user accepts, because whether this particular line is project spend at
        all remains unknown. The bar is deliberately much stricter than the
        dense path, and it was fitted, not guessed — leave-one-out over the
        live ledger's 28 sub-gate merchants:

            consensus  min_n  merchants  covered  precision  blank lines
                 0.80      5         11      331      91.8%         1215
                 0.85      5         10      192      93.8%          979
                 0.90      5          9      169      98.2%          453   <-
                 0.95      5          8      167      99.4%          445

        0.90 is the knee: precision jumps 4.4pp for 12% less coverage and half
        the noise, while 0.95 buys 1.2pp more for another merchant lost. It is
        also where the three shops that would drown the surface fall out —
        Bauhaus (85%, 526 blank lines), Biltema (83%, 236) and `unspecified`
        (71%, 509) — which is 1,271 of the potential noise excluded by the
        threshold rather than by a hand-written list of shops.

        Returns None when disabled, so the previous silence is one config key
        away and the old behaviour is exactly recoverable.
        """
        if not self._sparse_enabled:
            return None
        return self._consensus_of(
            tally,
            tier=tier,
            min_samples=self._sparse_min_samples,
            consensus=self._sparse_consensus,
            scope=scope,
            advisory=True,
        )

    def _token_tier(self, key: str) -> ProjectGuess | None:
        # Longest token first: the longer word is the more distinctive one,
        # so "sikaflex" decides before "white" ever gets a chance to.
        for token in sorted(self._tokens(key), key=lambda t: (-len(t), t)):
            if len(self._token_docs.get(token, ())) < self._tok_min_docs:
                continue
            guess = self._consensus_of(
                self._by_token.get(token),
                tier="distinctive_token",
                min_samples=self._min_samples,
                override_min_samples=self._override_min,
                consensus=1.0 if self._tok_unanimous else self._consensus,
                scope=f"lines mentioning “{token}”",
            )
            if guess is None:
                continue
            # The gate bounds OVER-REACH, so it guards only a verdict that
            # ATTRIBUTES. "This belongs to no project" is the conservative
            # answer and the only way the loop can retract its own earlier
            # stamp (Rule 27) — gating that would make a wrong generalisation
            # unretractable at precisely the tokens most likely to carry one.
            if guess.is_none:
                return guess
            if self._dense_enough(
                self._token_labelled[token], self._token_total[token], self._tok_density,
            ):
                return guess
            # A generic token does not get to veto a specific one: keep
            # looking, because "frakt fender" should still reach `fender`.
        return None

    def _recent_run(self, brand: str, key: str) -> ProjectGuess | None:
        """The latest unanimous decisions for this exact line, or None.

        Lifetime consensus has already declined. This does not re-open that
        question. It asks a narrower one: of the receipts you filed most
        recently, did every one of them name the same project? One receipt
        is one vote — repeating the line on it does not count as a second
        decision, and a receipt whose own lines disagree is not a vote.
        """
        if not self._recent_enabled:
            return None
        raw = self._recent_desc_merchant.get((brand, key)) or []
        collapsed: dict[str, tuple[str, int, str]] = {}
        for decided_at, seq, identity, project in raw:
            prev = collapsed.get(identity)
            if prev is None:
                collapsed[identity] = (decided_at, seq, project)
                continue
            if prev[2] != project:
                # The receipt itself is split. It cannot extend a run.
                collapsed[identity] = (max(prev[0], decided_at), prev[1], "")
            else:
                collapsed[identity] = (max(prev[0], decided_at), prev[1], project)
        votes = sorted(
            (v for v in collapsed.values() if v[2]),
            key=lambda v: (v[0], v[1]),
        )
        if len(votes) < self._recent_min:
            return None
        project = votes[-1][2]
        run = 0
        for vote in reversed(votes):
            if vote[2] != project:
                break
            run += 1
        if run < self._recent_min:
            return None
        return ProjectGuess(
            project_slug="" if project == _DELIBERATE_NONE else project,
            tier="recent_run",
            support=run,
            total=run,
            scope="most recent receipts for this line at this merchant",
        )

    def _consensus_of(
        self,
        tally: _Tally | None,
        *,
        tier: str,
        min_samples: int,
        scope: str,
        consensus: float | None = None,
        override_min_samples: int | None = None,
        advisory: bool = False,
    ) -> ProjectGuess | None:
        if not tally:
            return None
        # ``min_samples`` is a count of prior lines, so it is checked against
        # the COUNT. Checking it against the weight would let two overrides
        # (weight 6) satisfy a "needs three examples" rule with two examples.
        observations = sum(tally.count.values())
        floor = min_samples
        # One explicit CORRECTION is enough — but only where the caller opted
        # in, which is the SPECIFIC tiers. The coarse buckets keep their full
        # floor: a single correction should re-aim this product, never a
        # whole merchant. A plain fill does NOT unlock this; `min_samples`
        # exists precisely because one filled line is an anecdote.
        if override_min_samples is not None and tally.corrected_total:
            floor = min(floor, max(1, override_min_samples))
        if observations < floor:
            return None
        total_weight = sum(tally.weight.values())
        ranked = sorted(tally.weight.items(), key=lambda kv: (-kv[1], kv[0]))
        slug, support = ranked[0]
        threshold = self._consensus if consensus is None else consensus
        if support / total_weight < threshold:
            return None
        # A tie is genuine ambiguity, not a coin flip to resolve. Same rule
        # the category index follows: the line stays blank for review.
        if len(ranked) > 1 and ranked[1][1] == support:
            return None
        return ProjectGuess(
            # The sentinel never leaves this module: an empty slug IS the
            # "no project" answer everywhere else in the system, so callers
            # need no new vocabulary to honour it.
            project_slug="" if slug == _DELIBERATE_NONE else slug,
            tier=tier,
            support=tally.count[slug],
            total=observations,
            scope=scope,
            advisory=advisory,
        )

    def _dense_enough(
        self, labelled: float, total: float, density: float | None = None,
    ) -> bool:
        if not total:
            return False
        threshold = self._density if density is None else density
        return (labelled / total) >= threshold

    def _tokens(self, key: str) -> set[str]:
        return {
            tok
            for tok in _TOKEN_SPLIT.split(key)
            if len(tok) >= self._tok_min_len and tok not in self._stopwords
        }

    # ── Introspection (used by tests + the explain surface) ──────────────

    @property
    def enabled(self) -> bool:
        return self._enabled

    def brand_of(self, merchant_slug: str) -> str:
        """The learning scope a merchant slug folds into. Exposed so a
        caller can SHOW the fold rather than have it happen invisibly."""
        if not self._fold_enabled:
            return (merchant_slug or "").strip().lower()
        return brand_key(
            merchant_slug,
            legal_suffixes=self._legal_suffixes,
            known=self._brands,
            fold_branch_suffix=self._fold_branch,
        )


# ── Config plumbing ──────────────────────────────────────────────────────


def _merge_config(config: dict | None) -> dict:
    """Fill missing keys from the engine fallback, one level deep.

    A partial YAML (someone tuning only ``consensus``) must not lose the
    other knobs, and an unreadable YAML must still produce a working engine
    rather than an exception at ingest time.
    """
    merged: dict[str, Any] = {}
    raw = config if isinstance(config, dict) else {}
    # Accept both the bare block and the file's top-level wrapper, so a
    # caller can pass either `yaml["project_learning"]` or `yaml`.
    if "project_learning" in raw and isinstance(raw.get("project_learning"), dict):
        raw = raw["project_learning"]
    for key, fallback in _FALLBACK.items():
        value = raw.get(key)
        if isinstance(fallback, dict):
            merged[key] = {**fallback, **(value if isinstance(value, dict) else {})}
        elif isinstance(fallback, list):
            merged[key] = list(value) if isinstance(value, list) and value else list(fallback)
        elif value is None:
            merged[key] = fallback
        else:
            merged[key] = value
    return merged


def _flatten_stopwords(raw: Any) -> frozenset[str]:
    """Every language's list, folded into one set.

    A receipt line carries no language tag, and a Swedish shop sells
    English-labelled products — so filtering by the "current" language would
    let the other language's filler words through. Union is the correct
    read: these are words that carry no product identity in ANY language,
    and a real product name is not going to collide with one.
    """
    if isinstance(raw, dict):
        words: set[str] = set()
        for value in raw.values():
            if isinstance(value, list):
                words |= {str(w).strip().lower() for w in value if str(w).strip()}
        return frozenset(words)
    if isinstance(raw, list):
        return frozenset(str(w).strip().lower() for w in raw if str(w).strip())
    return frozenset()
