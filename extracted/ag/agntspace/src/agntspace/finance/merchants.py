"""MerchantResolver — canonicalise raw merchant strings into stable slugs.

Receipts present merchant identity in many forms: ``AMZN MKTP US*8XK4N`` /
``Amazon.com`` / ``Amazon EU S.à r.l.`` / ``アマゾン`` all describe one entity.
This module is the resolution layer: given raw text, find the canonical slug,
or signal "no match — propose a new merchant for the user to approve".

Resolution tiers (cheapest first):

1. **Exact** — ``canonical_name`` case-insensitive match.
2. **Alias index** — case-insensitive match against any stored alias.
3. **Prefix heuristic** — strip POS noise (``*8XK4N``, ``#1234``, trailing
   amount suffixes) and re-run tiers 1+2.

No fuzzy matching, no embeddings, no auto-merge in Phase 1 — per the
session-107 entity-dedup memory, suggesting a merge for user approval is the
right default. Above-threshold pairs surface as proposals; the user clicks
merge or dismiss. Auto-classification of the middle band breaks trust.

Storage shares ``FinanceLedger``'s ``finance_merchants`` table — same
``aiosqlite.Connection``, separate lock. SQLite WAL + ``busy_timeout=5000``
handles cross-service serialisation; the per-service lock just coordinates
within-service multi-statement transactions.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import TYPE_CHECKING

from agntspace.finance.types import Merchant
from agntspace.text.slug import ascii_slug

if TYPE_CHECKING:
    import aiosqlite

log = logging.getLogger(__name__)


# Common POS noise patterns. Conservative — strips suffixes that are obviously
# transaction-specific (auth codes, store numbers, dates) without touching the
# merchant identity. Tuned later in skill YAML if needed.
_POS_NOISE = [
    re.compile(r"\*[A-Z0-9]{4,}\b"),       # ``*8XK4N``, ``*123456`` auth codes
    re.compile(r"#\d{2,}\b"),              # ``#1234`` store numbers
    re.compile(r"\b\d{2}/\d{2}\b"),        # ``11/24`` partial dates
    re.compile(r"\bUS\*\b"),               # ``US*`` regional marker
    re.compile(r"\bMKTP\b", re.IGNORECASE), # marketplace marker
]


def _slugify(text: str) -> str:
    """ASCII slug for filesystem + URL safety, keyed into ``merchant_slug``.

    Delegates to the shared :func:`agntspace.text.slug.ascii_slug` (Rule 12 —
    one slug generator). Empty body → ``""`` so the caller supplies its own
    fallback, same as before.

    **Migration-verified byte-identical.** All 234 live ``finance_merchants``
    rows (44 from accented Swedish names — Granngården, Coop Värmdö, …) slug to
    exactly the same key under the shared helper as under the old NFKD +
    ``ascii``-ignore, because every accent in the data is combining-
    decomposable (å/ä/ö/é), which both implementations fold identically. The
    only place they diverge is the atomic codepoints ß/ø/æ, which no merchant
    name contains. So no key — and no transaction referencing one — moves.
    """
    return ascii_slug(text)


def _normalize_alias(text: str) -> str:
    """Lowercase + collapse whitespace, but preserve script.

    Used for alias-index lookups. Keeps Cyrillic/CJK text intact so an
    ``Amazon``/``アマゾン`` alias still matches when re-observed.
    """
    return " ".join(str(text or "").strip().lower().split())


def _strip_pos_noise(text: str) -> str:
    """Remove transaction-specific suffixes from a merchant string."""
    cleaned = text
    for pattern in _POS_NOISE:
        cleaned = pattern.sub("", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned.strip("-_*. ")


def _now_iso_date() -> str:
    """Today's date on the USER's calendar.

    This seeds ``last_seen``, whose domain is ``txn_date`` — user-local receipt
    dates. Seeding it from the UTC clock mixed two calendars in one column: west
    of UTC (18:00 in Los Angeles is already tomorrow in UTC) it seeded a date the
    user has not reached yet, and ``touch_last_seen``'s
    ``txn_date <= existing.last_seen`` guard then declined to bump ``last_seen``
    until real receipts caught up with the phantom date — so the merchant list's
    ``ORDER BY last_seen DESC`` mis-sorted until then.

    Residual (not fixed here): the ideal seed is the *transaction's* date, but
    ``upsert`` has no ``txn_date`` in scope. Local today is the closest correct
    value without a signature change.
    """
    from agntspace.infra.timezone import local_today

    return local_today()


class MerchantResolver:
    """Resolves raw merchant strings to canonical merchant records.

    Lifecycle:
        resolver = MerchantResolver(db)
        await resolver.initialize()
        match = await resolver.resolve("AMZN MKTP US*8XK4N")
        if match is None:
            slug = await resolver.upsert_merchant(
                slug="", canonical_name="Amazon", aliases=["AMZN MKTP US*8XK4N"]
            )

    The resolver NEVER guesses a slug for a brand-new merchant — that's the
    bookkeeper skill's job (it has the LLM context and the user-approval gate).
    Resolver returns ``None`` on miss so the caller can drive the right flow.
    """

    def __init__(self, db: aiosqlite.Connection | None = None) -> None:
        self._db = db
        self._lock = asyncio.Lock()
        self._initialized = False
        # In-memory fallback for tests
        self._mem: dict[str, dict] = {}
        # Alias → slug lookup (lowercased). Rebuilt on initialize() and
        # maintained on upsert_merchant / add_alias.
        self._alias_index: dict[str, str] = {}

    def bind_privacy(self, privacy):
        from agntspace.finance.privacy import ScopedConnection
        if self._db is not None:
            self._db = ScopedConnection(privacy.writer, privacy)

    async def initialize(self) -> None:
        """Build the alias index from the existing merchants table.

        Schema is owned by ``FinanceLedger._SCHEMA``; we just populate the
        index. Safe to call multiple times.
        """
        if self._initialized:
            return
        if self._db is None:
            self._initialized = True
            return
        async with self._lock:
            try:
                cur = await self._db.execute(
                    "SELECT merchant_slug, canonical_name, aliases FROM finance_merchants"
                )
                rows = await cur.fetchall()
                await cur.close()
                for slug, canonical_name, aliases_json in rows:
                    self._alias_index[_normalize_alias(canonical_name)] = slug
                    try:
                        for alias in json.loads(aliases_json or "[]"):
                            key = _normalize_alias(alias)
                            if key:
                                self._alias_index[key] = slug
                    except (json.JSONDecodeError, TypeError):
                        continue
                self._initialized = True
            except Exception:
                log.exception("Failed to initialize merchant resolver")

    # ────────────────────────────────────────────────────────────────────
    # Resolution
    # ────────────────────────────────────────────────────────────────────
    async def resolve(self, raw_text: str) -> Merchant | None:
        """Return the canonical merchant for a raw string, or None on miss.

        Tiers:
            1. exact canonical/alias index lookup (case-insensitive)
            2. POS-noise-stripped re-lookup
        Returns ``None`` if no tier hits — the caller decides whether to
        create a new merchant (with user approval) or skip.
        """
        if not self._initialized:
            await self.initialize()
        text = (raw_text or "").strip()
        if not text:
            return None

        # Tier 1 — exact alias / canonical match
        slug = self._alias_index.get(_normalize_alias(text))
        if slug:
            return await self.get(slug)

        # Tier 2 — strip POS noise and retry
        stripped = _strip_pos_noise(text)
        if stripped and stripped != text:
            slug = self._alias_index.get(_normalize_alias(stripped))
            if slug:
                return await self.get(slug)

        return None

    async def get(self, merchant_slug: str) -> Merchant | None:
        """Fetch one merchant by slug."""
        if not self._initialized:
            await self.initialize()
        if not merchant_slug:
            return None
        if self._db is None:
            row = self._mem.get(merchant_slug)
            return _row_to_merchant(row) if row else None
        try:
            cur = await self._db.execute(
                "SELECT merchant_slug, canonical_name, aliases, country, "
                "default_category, notes, last_seen, tax_id, default_project, "
                "extraction_hints "
                "FROM finance_merchants WHERE merchant_slug = ?",
                (merchant_slug,),
            )
            row = await cur.fetchone()
            await cur.close()
            if row is None:
                return None
            return _row_to_merchant(
                {
                    "merchant_slug": row[0],
                    "canonical_name": row[1],
                    "aliases": row[2],
                    "country": row[3],
                    "default_category": row[4],
                    "notes": row[5],
                    "last_seen": row[6],
                    "tax_id": row[7] if len(row) > 7 else "",
                    "default_project": row[8] if len(row) > 8 else "",
                    "extraction_hints": row[9] if len(row) > 9 else "",
                }
            )
        except Exception:
            log.exception("Failed to fetch merchant %s", merchant_slug)
            return None

    async def count_merchants(self) -> int:
        """True total merchant count — independent of list limit/offset (Rule 20)."""
        if not self._initialized:
            await self.initialize()
        if self._db is None:
            return len(self._mem)
        try:
            cur = await self._db.execute("SELECT COUNT(*) FROM finance_merchants")
            row = await cur.fetchone()
            await cur.close()
            return int(row[0]) if row else 0
        except Exception:
            log.exception("Failed to count merchants")
            return 0

    async def list_merchants(self, *, limit: int = 200, offset: int = 0) -> list[Merchant]:
        if not self._initialized:
            await self.initialize()
        if self._db is None:
            rows = sorted(
                self._mem.values(),
                key=lambda r: r.get("last_seen", ""),
                reverse=True,
            )
            return [_row_to_merchant(r) for r in rows[offset : offset + limit]]
        try:
            cur = await self._db.execute(
                "SELECT merchant_slug, canonical_name, aliases, country, "
                "default_category, notes, last_seen, tax_id, default_project, "
                "extraction_hints "
                "FROM finance_merchants "
                "ORDER BY last_seen DESC, canonical_name ASC "
                "LIMIT ? OFFSET ?",
                (limit, offset),
            )
            rows = await cur.fetchall()
            await cur.close()
            return [
                _row_to_merchant({
                    "merchant_slug": r[0],
                    "canonical_name": r[1],
                    "aliases": r[2],
                    "country": r[3],
                    "default_category": r[4],
                    "notes": r[5],
                    "last_seen": r[6],
                    "tax_id": r[7] if len(r) > 7 else "",
                    "default_project": r[8] if len(r) > 8 else "",
                    "extraction_hints": r[9] if len(r) > 9 else "",
                })
                for r in rows
            ]
        except Exception:
            log.exception("Failed to list merchants")
            return []

    # ────────────────────────────────────────────────────────────────────
    # Mutations
    # ────────────────────────────────────────────────────────────────────
    async def _target_slug(
        self, slug: str, canonical_name: str,
    ) -> tuple[str, Merchant | None]:
        """The slug ``upsert_merchant`` writes to, and the record found at
        the slug it first derived. One derivation, shared with
        ``peek_merchant``, so a preview can never name a different merchant
        than the write would."""
        target_slug = slug or _slugify(canonical_name)
        if not target_slug:
            # Non-Latin canonical name → use a stable hash of the name
            import hashlib
            digest = hashlib.sha256(canonical_name.encode("utf-8")).hexdigest()[:8]
            target_slug = f"merchant-{digest}"

        existing = await self.get(target_slug)
        if existing and existing.canonical_name.lower() != canonical_name.strip().lower():
            # Slug collision with a different merchant — disambiguate
            import hashlib
            digest = hashlib.sha256(canonical_name.encode("utf-8")).hexdigest()[:6]
            target_slug = f"{target_slug}-{digest}"
        return target_slug, existing

    async def peek_merchant(self, *, slug: str = "", canonical_name: str) -> tuple[str, bool]:
        """Read-only twin of ``upsert_merchant``: the slug it would write to
        and whether a merchant is already stored there. Writes nothing — a
        dry run asks this instead of creating merchants to find out."""
        if not self._initialized:
            await self.initialize()
        if not canonical_name.strip():
            return "", False
        target_slug, _ = await self._target_slug(slug, canonical_name)
        return target_slug, (await self.get(target_slug)) is not None

    async def upsert_merchant(
        self,
        *,
        slug: str = "",
        canonical_name: str,
        aliases: list[str] | None = None,
        country: str = "",
        default_category: str | None = None,
        default_project: str | None = None,
        extraction_hints: str | None = None,
        notes: str = "",
        tax_id: str = "",
    ) -> str:
        """Create or update a merchant. Returns the slug.

        If ``slug`` is empty, derive from ``canonical_name`` via _slugify;
        if the derived slug is empty (non-Latin script) or already taken
        by a DIFFERENT canonical name, append a short hash for uniqueness.

        ``tax_id`` (Phase 1.5) — when provided, persisted on the record so
        future receipts can cross-validate merchant identity. Empty input
        does NOT clear an existing tax_id (idempotent observation pattern).
        """
        if not self._initialized:
            await self.initialize()
        if not canonical_name.strip():
            return ""

        target_slug, existing = await self._target_slug(slug, canonical_name)
        privacy = getattr(self._db, "privacy", None)
        if getattr(privacy, "mixed", False) is True and target_slug in (await privacy.visible()).merchants:
            # An upsert must never overwrite an invisible existing identity.
            raise PermissionError("Merchant is unavailable")

        merged_aliases: list[str] = []
        seen: set[str] = set()
        for alias in (existing.aliases if existing else ()) + tuple(aliases or ()):
            key = _normalize_alias(alias)
            if key and key not in seen and key != _normalize_alias(canonical_name):
                seen.add(key)
                merged_aliases.append(alias.strip())

        last_seen = existing.last_seen if existing else _now_iso_date()
        # default_category / default_project semantics:
        #   None  → leave unchanged (use existing)
        #   ""    → explicit clear (caller wants to remove the default)
        #   value → set to that value
        # The `or` fallback would conflate "" with None — fixed by using
        # explicit None checks for these two fields.
        if default_category is None:
            new_default_category = existing.default_category if existing else ""
        else:
            new_default_category = default_category
        if default_project is None:
            new_default_project = existing.default_project if existing else ""
        else:
            new_default_project = default_project
        # extraction_hints — same None/""/value contract as the defaults above.
        if extraction_hints is None:
            new_extraction_hints = existing.extraction_hints if existing else ""
        else:
            new_extraction_hints = extraction_hints

        record = {
            "merchant_slug": target_slug,
            "canonical_name": canonical_name.strip(),
            "aliases": json.dumps(merged_aliases, ensure_ascii=False),
            "country": (country or (existing.country if existing else "")).upper()[:2],
            "default_category": new_default_category,
            "default_project": new_default_project,
            "extraction_hints": new_extraction_hints,
            "notes": notes or (existing.notes if existing else ""),
            "last_seen": last_seen,
            "tax_id": tax_id.strip() or (existing.tax_id if existing else ""),
        }

        if self._db is None:
            self._mem[target_slug] = record
        else:
            try:
                async with self._lock:
                    await self._db.execute(
                        "INSERT INTO finance_merchants ("
                        "merchant_slug, canonical_name, aliases, country, "
                        "default_category, notes, last_seen, tax_id, default_project, "
                        "extraction_hints"
                        ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
                        "ON CONFLICT(merchant_slug) DO UPDATE SET "
                        "canonical_name = excluded.canonical_name, "
                        "aliases = excluded.aliases, "
                        "country = excluded.country, "
                        "default_category = excluded.default_category, "
                        "default_project = excluded.default_project, "
                        "extraction_hints = excluded.extraction_hints, "
                        "notes = excluded.notes, "
                        "tax_id = CASE "
                        "  WHEN excluded.tax_id != '' THEN excluded.tax_id "
                        "  ELSE finance_merchants.tax_id "
                        "END",
                        (
                            record["merchant_slug"],
                            record["canonical_name"],
                            record["aliases"],
                            record["country"],
                            record["default_category"],
                            record["notes"],
                            record["last_seen"],
                            record["tax_id"],
                            record["default_project"],
                            record["extraction_hints"],
                        ),
                    )
                    await self._db.commit()
            except Exception:
                log.exception("Failed to upsert merchant %s", target_slug)
                return ""

        # Refresh alias index
        self._alias_index[_normalize_alias(canonical_name)] = target_slug
        for alias in merged_aliases:
            key = _normalize_alias(alias)
            if key:
                self._alias_index[key] = target_slug
        return target_slug

    async def add_alias(self, merchant_slug: str, alias: str) -> bool:
        """Append a newly-observed alias. Idempotent.

        Called from the receipt-ingest pipeline when a transaction's
        ``merchant_raw`` differs from any known alias for the resolved
        merchant — captures spelling variants without user prompting.
        """
        if not self._initialized:
            await self.initialize()
        normalised = _normalize_alias(alias)
        if not normalised or self._alias_index.get(normalised) == merchant_slug:
            return False
        existing = await self.get(merchant_slug)
        if existing is None:
            return False
        new_aliases = list(existing.aliases) + [alias.strip()]
        await self.upsert_merchant(
            slug=merchant_slug,
            canonical_name=existing.canonical_name,
            aliases=new_aliases,
            country=existing.country,
            default_category=existing.default_category,
            notes=existing.notes,
        )
        return True

    async def update_identity(
        self,
        merchant_slug: str,
        *,
        canonical_name: str | None = None,
        tax_id: str | None = None,
        aliases: list[str] | None = None,
    ) -> bool:
        """Correct WHO a merchant record says it is. ``None`` leaves a field
        unchanged; ``""`` clears ``tax_id``; a list REPLACES the aliases
        exactly (``[]`` removes them all). Returns False when the slug is
        unknown, raises ValueError on a blank ``canonical_name``.

        Alias replacement is the only way to take a name back OFF a merchant.
        ``add_alias`` exists and has no counterpart, and ``upsert_merchant``
        unions aliases rather than setting them — so before this, a name
        written by a merge was permanent. That is not hypothetical: a merge on
        2026-08-05 wrote "OXXO" onto Systembolaget, and a genuine receipt from
        the real OXXO chain would have filed itself there forever with no way
        for the user to undo it.

        **Deliberately not ``upsert_merchant``**, which cannot express either
        half of this operation:

        - A changed ``canonical_name`` for an existing slug hits the
          slug-collision branch and mints a SECOND merchant at
          ``<slug>-<hash>``, silently leaving the wrong record in place with
          every transaction still attached to it.
        - ``tax_id=""`` is defined there as "no observation", not "clear" (the
          SQL is an explicit ``CASE WHEN excluded.tax_id != ''``), so a
          fabricated id like the real ``DE123456789`` case can be observed but
          never retracted.

        Both are correct for the ingest path that upsert serves — a receipt
        naming a merchant should never blank a field it simply didn't print.
        Neither is correct for a user saying "this is wrong".

        The SLUG never changes. It is the stable identifier joining
        transactions, budgets and the merchant page, so renaming it is a
        migration, and ``merge_merchants`` already performs exactly that
        migration when a record genuinely needs to become another one.
        """
        if not self._initialized:
            await self.initialize()
        existing = await self.get(merchant_slug)
        if existing is None:
            return False

        new_name = existing.canonical_name
        if canonical_name is not None:
            new_name = canonical_name.strip()
            if not new_name:
                raise ValueError("canonical_name cannot be blank")
        new_tax_id = existing.tax_id if tax_id is None else tax_id.strip()

        if aliases is None:
            new_aliases = list(existing.aliases)
        else:
            # De-dupe on the same normalised key the resolver matches on, and
            # drop anything equal to the canonical name — storing a name as
            # both would make the alias index disagree with itself.
            new_aliases = []
            seen_alias = {_normalize_alias(new_name)}
            for alias in aliases:
                key = _normalize_alias(alias)
                if key and key not in seen_alias:
                    seen_alias.add(key)
                    new_aliases.append(alias.strip())

        if self._db is None:
            row = self._mem.get(merchant_slug)
            if row is None:
                return False
            row["canonical_name"] = new_name
            row["tax_id"] = new_tax_id
            row["aliases"] = json.dumps(new_aliases, ensure_ascii=False)
        else:
            try:
                async with self._lock:
                    await self._db.execute(
                        "UPDATE finance_merchants SET canonical_name = ?, "
                        "tax_id = ?, aliases = ? WHERE merchant_slug = ?",
                        (
                            new_name,
                            new_tax_id,
                            json.dumps(new_aliases, ensure_ascii=False),
                            merchant_slug,
                        ),
                    )
                    await self._db.commit()
            except Exception:
                log.exception("Failed to update identity for %s", merchant_slug)
                raise

        # Rebuild this merchant's slice of the alias index from what the record
        # now says: drop every entry pointing here, then re-add the surviving
        # names. Both halves matter and both are the "cosmetic edit" failure
        # mode — a REMOVED alias must stop resolving, or the spelling keeps
        # routing here until the next restart despite being gone from the
        # record; and the OLD canonical name must stop resolving, or the next
        # receipt printing it lands right back on the merchant being renamed.
        #
        # Rebuild-from-truth rather than surgical pops because the two edits
        # interact: an old canonical name that the caller ALSO passed in
        # `aliases` is deliberately kept, and any guard trying to reason about
        # that case pairwise gets it wrong in one direction or the other.
        for key, slug in list(self._alias_index.items()):
            if slug == merchant_slug:
                self._alias_index.pop(key, None)
        for name in [new_name, *new_aliases]:
            key = _normalize_alias(name)
            if key:
                self._alias_index[key] = merchant_slug
        return True

    async def delete_merchant(self, merchant_slug: str) -> bool:
        """Remove a merchant record. Returns False when it doesn't exist.

        Registry-only: it does NOT touch transactions. Re-pointing rows is the
        CALLER's job (``FinanceLedger.retag_merchant``), because a merchant
        deleted out from under live transactions orphans every one of them —
        the slug is the only link. The API refuses that case; merge is the
        path that has somewhere to put the rows.
        """
        if not self._initialized:
            await self.initialize()
        existing = await self.get(merchant_slug)
        if existing is None:
            return False
        # Drop this merchant's aliases from the in-memory resolution index, or
        # a later receipt naming a deleted merchant resolves to a slug that no
        # longer exists.
        for alias, slug in list(self._alias_index.items()):
            if slug == merchant_slug:
                self._alias_index.pop(alias, None)
        if self._db is None:
            self._mem.pop(merchant_slug, None)
            return True
        try:
            async with self._lock:
                await self._db.execute(
                    "DELETE FROM finance_merchants WHERE merchant_slug = ?",
                    (merchant_slug,),
                )
                await self._db.commit()
            return True
        except Exception:
            log.exception("Failed to delete merchant %s", merchant_slug)
            raise

    async def merge_merchants(
        self, source_slug: str, target_slug: str, *, keep_alias: bool = True,
    ) -> dict:
        """Fold ``source_slug`` into ``target_slug`` in the REGISTRY.

        Returns ``{"aliases_moved": N, "canonical_kept": str}``. The caller
        retags the ledger FIRST and then calls this, mirroring the ordering in
        ``category_service.merge_categories``: a failed registry write then
        leaves a retryable state (rows already point at the survivor) rather
        than a registry that has forgotten a merchant whose rows still name it.

        **By default the source's canonical name becomes an alias of the
        target.** That is the whole point of merging rather than deleting: the
        duplicate exists because some receipt produced that spelling, so the
        next receipt that produces it must resolve to the survivor instead of
        re-creating the duplicate. Verified on the real 2026-08-05 case — a
        vision model read "Stora Coop Värmdö" as "Stora Coop Värnamo", and
        without the alias the very next photo of that receipt would mint the
        duplicate again.

        ``keep_alias=False`` is the OTHER failure mode, and it is not the same
        one. A misREAD name belongs to the survivor; a HALLUCINATED name does
        not belong to anybody. The real 2026-08-05 case: a Systembolaget
        receipt (org nr 556059-9473, Gustavsberg) was extracted as "OXXO" — a
        real Mexican convenience-store chain that the user has never shopped
        at. Aliasing that into Systembolaget would mean a genuine OXXO receipt,
        years later, silently files itself under Systembolaget. The rows still
        move; what is forgotten is the source's IDENTITY — its name, its
        aliases, and its ``tax_id``/``country`` (see the field merge below for
        why those two travel with the name and the behaviour fields do not).
        """
        if not self._initialized:
            await self.initialize()
        if not source_slug or not target_slug or source_slug == target_slug:
            return {"aliases_moved": 0, "canonical_kept": target_slug}
        source = await self.get(source_slug)
        target = await self.get(target_slug)
        if source is None or target is None:
            return {"aliases_moved": 0, "canonical_kept": target_slug}

        merged = list(target.aliases)
        seen = {_normalize_alias(a) for a in merged}
        seen.add(_normalize_alias(target.canonical_name))
        moved = 0
        # keep_alias=False drops the source's names on the floor. Note it skips
        # the source's OWN aliases too, not just its canonical name: those were
        # accumulated by earlier merges into the bogus record, so they describe
        # the same thing that was wrong about it.
        for candidate in [source.canonical_name, *source.aliases] if keep_alias else []:
            norm = _normalize_alias(candidate)
            if not norm or norm in seen:
                continue
            merged.append(candidate.strip())
            seen.add(norm)
            moved += 1

        # Every field: the survivor's value wins, the source's fills a blank.
        # A merge must never LOSE curated data — extraction_hints and
        # default_project in particular are hand-written by the user, and
        # silently dropping them would be the worst kind of data loss here
        # (invisible until a later receipt misreads and nobody knows why).
        #
        # EXCEPT the source's IDENTITY fields when keep_alias is False. `tax_id`
        # and `country` say WHO the counterparty is, and this branch exists
        # precisely because the source record described the wrong party — the
        # OXXO record carried `DE123456789`, a placeholder VAT number, which
        # would have filled a blank `tax_id` on the real merchant and looked
        # authoritative forever after. Behaviour fields (defaults, hints, notes)
        # are still inherited: those are the user's curation, not the
        # extractor's misreading, and losing them is the failure mode the
        # comment above is about.
        await self.upsert_merchant(
            slug=target_slug,
            canonical_name=target.canonical_name,
            aliases=merged,
            country=target.country or (source.country if keep_alias else ""),
            default_category=target.default_category or source.default_category,
            default_project=target.default_project or source.default_project,
            extraction_hints=target.extraction_hints or source.extraction_hints,
            notes=target.notes or source.notes,
            tax_id=target.tax_id or (source.tax_id if keep_alias else ""),
        )
        # `upsert_merchant` has no last_seen parameter — bump it separately so
        # the survivor reflects the more recent of the two sightings.
        newer = max(target.last_seen or "", source.last_seen or "")
        if newer and newer != (target.last_seen or ""):
            await self.touch_last_seen(target_slug, newer)
        await self.delete_merchant(source_slug)
        return {"aliases_moved": moved, "canonical_kept": target.canonical_name}

    async def retag_default_project(self, old_slug: str, new_slug: str) -> list[str]:
        """Point merchants whose default project is ``old_slug`` at ``new_slug``.

        A project merge. The merchant record stays; only the project it
        files new receipts under changes. Returns the merchant slugs that
        moved, from the rows themselves (Rule 20). Empty or identical
        slugs change nothing.
        """
        if not self._initialized:
            await self.initialize()
        if not old_slug or not new_slug or old_slug == new_slug:
            return []
        if self._db is None:
            moved: list[str] = []
            for slug, row in self._mem.items():
                if row.get("default_project") == old_slug:
                    row["default_project"] = new_slug
                    moved.append(slug)
            return sorted(moved)
        try:
            async with self._lock:
                cur = await self._db.execute(
                    "SELECT merchant_slug FROM finance_merchants "
                    "WHERE default_project = ?",
                    (old_slug,),
                )
                slugs = sorted(row[0] for row in await cur.fetchall())
                await cur.close()
                if slugs:
                    await self._db.execute(
                        "UPDATE finance_merchants SET default_project = ? "
                        "WHERE default_project = ?",
                        (new_slug, old_slug),
                    )
                await self._db.commit()
            return slugs
        except Exception:
            log.exception(
                "Failed to retag merchant default project %s -> %s",
                old_slug, new_slug,
            )
            try:
                await self._db.rollback()
            except Exception:
                log.debug("retag_default_project rollback failed", exc_info=True)
            raise

    async def touch_last_seen(self, merchant_slug: str, txn_date: str) -> None:
        """Bump last_seen if the new date is more recent. Cheap; called per commit."""
        if not self._initialized:
            await self.initialize()
        existing = await self.get(merchant_slug)
        if existing is None or not txn_date:
            return
        if existing.last_seen and txn_date <= existing.last_seen:
            return
        if self._db is None:
            row = self._mem.get(merchant_slug)
            if row is not None:
                row["last_seen"] = txn_date
            return
        try:
            async with self._lock:
                await self._db.execute(
                    "UPDATE finance_merchants SET last_seen = ? WHERE merchant_slug = ?",
                    (txn_date, merchant_slug),
                )
                await self._db.commit()
        except Exception:
            log.exception("Failed to touch last_seen for %s", merchant_slug)


def _row_to_merchant(row: dict | None) -> Merchant | None:
    if row is None:
        return None
    try:
        aliases = tuple(json.loads(row.get("aliases") or "[]"))
    except (json.JSONDecodeError, TypeError):
        aliases = ()
    return Merchant(
        merchant_slug=row.get("merchant_slug", ""),
        canonical_name=row.get("canonical_name", ""),
        aliases=aliases,
        country=row.get("country", "") or "",
        default_category=row.get("default_category", "") or "",
        default_project=row.get("default_project", "") or "",
        notes=row.get("notes", "") or "",
        last_seen=row.get("last_seen", "") or "",
        tax_id=row.get("tax_id", "") or "",
        extraction_hints=row.get("extraction_hints", "") or "",
    )


__all__ = ["MerchantResolver", "_slugify", "_strip_pos_noise"]
