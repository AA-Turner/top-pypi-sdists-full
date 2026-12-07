"""PeopleService — canonical contact cards in the ``contacts`` collection.

The "contact model" the collections substrate deferred its ``person``
property type on, and the card store ``ContactProposer.approve()`` promised
as "Phase 5+" (its docstring named an ``agntspace-contacts/`` mirror that
was never built — cards live in the collections substrate instead, so the
UI, API, agent tools and typed schema are all inherited rather than
duplicated).

Division of labour:
- **card** (collections item): how to REACH a person — email, phone,
  company, role, birthday. One card per person; ``entity`` property links
  to the person's knowledge-graph entity.
- **graph** (entity registry + triples): who the person IS — identity,
  aliases, relationships, mentions. The registry stays the identity
  backbone; this service never mints a second identity vocabulary.

Strategy (card layout + matching fields) lives in the ``people-manage``
skill's ``config/contacts.yaml`` (Rule 12); this module only executes it.
Engine-shape service: sync, no LLM, fail-soft on optional collaborators.
"""

from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)

# Structural safety net (calendar_service._FALLBACK_REMINDERS precedent):
# used only when the people-manage skill config is unreadable, so a stale
# vault degrades to a working minimal card instead of a hard failure. The
# YAML is the real strategy; drift here is bounded by the guard test that
# asserts the fallback's keys are a subset of the shipped YAML's.
_FALLBACK_CONFIG: dict[str, Any] = {
    "collection": {
        "slug": "contacts",
        "name": "Contacts",
        "description": "Canonical contact cards maintained by the people-manager agent.",
        "properties": [
            {"key": "email", "name": "Email", "type": "text"},
            {"key": "phone", "name": "Phone", "type": "text"},
            {"key": "company", "name": "Company", "type": "text"},
            {"key": "role", "name": "Role", "type": "text"},
            {"key": "birthday", "name": "Birthday", "type": "date"},
            {"key": "category", "name": "Category", "type": "select",
             "options": ["family", "friend", "work", "client", "community",
                         "service", "other"]},
            {"key": "nickname", "name": "Nickname", "type": "text"},
            {"key": "pronouns", "name": "Pronouns", "type": "text"},
            {"key": "relationship", "name": "Relationship", "type": "text"},
            {"key": "address", "name": "Address", "type": "text"},
            {"key": "website", "name": "Website", "type": "url"},
            {"key": "entity", "name": "Entity", "type": "text"},
            {"key": "source", "name": "Source", "type": "select",
             "options": ["manual", "agent", "google"]},
        ],
    },
    "matching": {
        "search_fields": ["title", "email", "phone", "company", "role",
                          "nickname", "relationship", "category"],
        "max_matches": 8,
    },
}

class PeopleService:
    """Contact-card engine over CollectionsService + EntityRegistry."""

    def __init__(
        self,
        collections_service: Any,
        *,
        entity_registry: Any = None,
        skill_loader: Any = None,
        activity_logger: Any = None,
        graph: Any = None,
    ) -> None:
        self._collections = collections_service
        self._registry = entity_registry
        self._skill_loader = skill_loader
        self._activity = activity_logger
        self._graph = graph
        self._config_cache: dict[str, Any] | None = None

    # ── config (skill-driven strategy) ─────────────────────────────────

    def config(self) -> dict[str, Any]:
        if self._config_cache is not None:
            return self._config_cache
        cfg: dict[str, Any] = {}
        if self._skill_loader is not None:
            try:
                raw = self._skill_loader.load_skill_config_file("people-manage", "contacts.yaml")
                if isinstance(raw, dict) and raw.get("collection"):
                    cfg = raw
            except Exception:  # noqa: BLE001
                log.debug("people-manage contacts.yaml load failed", exc_info=True)
        if not cfg:
            log.warning("people-manage contacts.yaml unavailable — using fallback card schema")
            cfg = _FALLBACK_CONFIG
        self._config_cache = cfg
        return cfg

    @property
    def collection_slug(self) -> str:
        return str((self.config().get("collection") or {}).get("slug") or "contacts")

    # ── collection lifecycle ───────────────────────────────────────────

    def ensure_contacts_collection(self) -> str:
        """Create the contacts collection if missing. Idempotent.

        An EXISTING collection is reconciled ADDITIVELY against the skill
        YAML: properties the YAML declares but the vault schema lacks are
        appended (how a vault created before the 2026-08-28 attribute set
        gains ``category``/``nickname``/…). Properties already present are
        NEVER modified — the user's renames, retypes and option edits win
        ("Edit freely — your edits win" is the collection's own contract).
        """
        slug = self.collection_slug
        coll = self.config().get("collection") or {}
        try:
            existing = self._collections.get_collection(slug)
        except KeyError:
            existing = None
        if existing is not None:
            self._reconcile_schema_additive(slug, existing, coll)
            return slug
        try:
            created = self._collections.create_collection(
                str(coll.get("name") or "Contacts"),
                description=str(coll.get("description") or ""),
                properties=list(coll.get("properties") or []),
            )
            return str(created.get("slug") or slug)
        except FileExistsError:
            return slug

    def reconcile_contacts_schema(self) -> None:
        """Boot-time hook: reconcile an EXISTING contacts collection against
        the skill YAML so a vault upgraded across a schema change can edit
        the new fields immediately (the inspector PATCHes every key — an
        unreconciled schema would refuse ``category`` until the next card
        write). A vault with no contacts collection is left alone — boot
        never mints substrate the user hasn't asked for."""
        slug = self.collection_slug
        try:
            existing = self._collections.get_collection(slug)
        except KeyError:
            return
        except Exception:  # noqa: BLE001
            log.debug("contacts boot reconcile read failed", exc_info=True)
            return
        self._reconcile_schema_additive(
            slug, existing, self.config().get("collection") or {},
        )

    def _reconcile_schema_additive(
        self, slug: str, existing: dict[str, Any], coll: dict[str, Any]
    ) -> None:
        """Append YAML properties missing from the vault schema. Add-only:
        never reorders, retypes or edits what the user already has."""
        try:
            have = {str(p.get("key") or "") for p in (existing.get("properties") or [])}
            missing = [
                p for p in (coll.get("properties") or [])
                if isinstance(p, dict) and str(p.get("key") or "") not in have
            ]
            if not missing:
                return
            merged = list(existing.get("properties") or []) + missing
            self._collections.update_collection(slug, properties=merged)
            self._emit(
                "contacts_schema_extended",
                f"Added {len(missing)} new field(s) to the contacts collection: "
                + ", ".join(str(p.get("key")) for p in missing),
                {"collection": slug,
                 "added": [str(p.get("key")) for p in missing]},
            )
        except Exception:  # noqa: BLE001
            # A reconcile failure must never block the write that asked for
            # the collection — the card still lands on the old schema.
            log.warning("contacts schema reconcile failed", exc_info=True)

    # ── writes ─────────────────────────────────────────────────────────

    def upsert_contact(
        self,
        name: str,
        *,
        email: str = "",
        phone: str = "",
        company: str = "",
        role: str = "",
        birthday: str = "",
        category: str = "",
        nickname: str = "",
        pronouns: str = "",
        relationship: str = "",
        address: str = "",
        website: str = "",
        notes: str = "",
        source: str = "agent",
        force_new: bool = False,
    ) -> dict[str, Any]:
        """Create or update the one card for ``name``.

        Matching order: existing card whose ``entity`` equals the resolved
        registry slug for ``name`` → existing card whose title equals
        ``name`` case-insensitively → new card. Only non-empty fields are
        written on update, so a partial correction never blanks the rest
        of the card. Returns ``{ok, created, item, collection, entity}``.

        ``force_new=True`` is the escape hatch for "this is a DIFFERENT person
        who happens to share a name". The default resolves ``name`` through the
        entity registry, which matches aliases — so "Anna" resolves to an
        existing "Anna Lindqvist" and this method MERGES the new details onto
        her card, losing the intent to create a distinct person. ``force_new``
        skips both the registry resolution and the card match and always writes
        a NEW card, deliberately UNLINKED (``entity=""``): the registry dedups
        by name (``add`` merges an existing name), so a distinct entity can't be
        minted here without registry work — the user/agent links it later.
        """
        clean = str(name or "").strip()
        if not clean:
            return {"ok": False, "error": "name is required"}

        slug = self.ensure_contacts_collection()
        entity_slug = "" if force_new else self._resolve_or_register_entity(clean)

        # Deterministic canonicalization, not strategy: the collections url
        # type requires a scheme, and "example.se" is unambiguous intent.
        website_clean = str(website or "").strip()
        if website_clean and "://" not in website_clean:
            website_clean = f"https://{website_clean}"

        values: dict[str, Any] = {}
        for key, val in (
            ("email", email), ("phone", phone), ("company", company),
            ("role", role), ("birthday", birthday), ("category", category),
            ("nickname", nickname), ("pronouns", pronouns),
            ("relationship", relationship), ("address", address),
            ("website", website_clean), ("source", source),
        ):
            v = str(val or "").strip()
            if v:
                values[key] = v
        if entity_slug:
            values["entity"] = entity_slug

        existing = None if force_new else self._find_card(clean, entity_slug)
        try:
            if existing is not None:
                item = self._collections.update_item(
                    slug, existing["slug"], values=values,
                    body=self._merged_body(existing, notes),
                )
                created = False
            else:
                item = self._collections.create_item(
                    slug, title=clean, values=values, body=str(notes or ""),
                )
                created = True
        except (KeyError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}

        self._emit(
            "contact_upserted",
            f"{'Created' if created else 'Updated'} contact card for \"{clean}\"",
            {"collection": slug, "item": item.get("slug", ""),
             "entity": entity_slug, "created": created,
             "fields": sorted(values)},
        )
        return {
            "ok": True, "created": created, "collection": slug,
            "item": {k: item.get(k) for k in ("slug", "title", "values")},
            "entity": entity_slug,
        }

    def write_card_from_proposal(self, proposal: dict[str, Any]) -> dict[str, Any]:
        """The ContactProposer approve hook — persist EVERY contact field
        the proposal carries (the pre-2026-08-27 approve dropped emails,
        phones and organizations on the floor). First email/phone become
        card properties; the rest land in the body so nothing is lost.
        """
        name = str(proposal.get("display_name") or "").strip()
        emails = [str(e) for e in (proposal.get("email_addresses") or []) if str(e).strip()]
        phones = [str(p) for p in (proposal.get("phone_numbers") or []) if str(p).strip()]
        orgs = [str(o) for o in (proposal.get("organizations") or []) if str(o).strip()]
        body_lines: list[str] = []
        if len(emails) > 1:
            body_lines.append("Other emails: " + ", ".join(emails[1:]))
        if len(phones) > 1:
            body_lines.append("Other phones: " + ", ".join(phones[1:]))
        photo = str(proposal.get("photo_url") or "").strip()
        if photo:
            body_lines.append(f"Photo: {photo}")
        return self.upsert_contact(
            name,
            email=emails[0] if emails else "",
            phone=phones[0] if phones else "",
            company=orgs[0] if orgs else "",
            notes="\n".join(body_lines),
            source="google",
        )

    # ── reads ──────────────────────────────────────────────────────────

    def card_title(self, slug: str) -> str | None:
        """The name on one card, or None when no card has that slug."""
        try:
            item = self._collections.get_item(self.collection_slug, slug)
        except KeyError:
            return None
        return str(item.get("title") or slug)

    def find_contact(self, query: str = "", *, limit: int = 0) -> dict[str, Any]:
        """Look up cards. Empty query = the whole address book (paged) —
        which also answers the aggregate "how many contacts do I have"
        (``total`` is the collection's true count, Rule 20)."""
        matching = self.config().get("matching") or {}
        fields = [str(f) for f in (matching.get("search_fields") or ["title"])]
        cap = int(limit or matching.get("max_matches") or 8)

        try:
            page = self._collections.list_items(self.collection_slug, limit=500)
        except KeyError:
            return {"found": False, "matches": [], "total": 0,
                    "note": "no contacts collection yet — no cards have been saved"}
        items = list(page.get("items") or [])
        total = int(page.get("total") or 0)

        q = str(query or "").strip().lower()
        if not q:
            return {"found": total > 0, "matches": items[:max(cap, 20)], "total": total}

        alias_names = self._alias_names(q)
        matches = []
        for it in items:
            hay = [str(it.get("title") or "")]
            vals = it.get("values") or {}
            hay += [str(vals.get(f) or "") for f in fields if f != "title"]
            text = " ".join(hay).lower()
            if q in text or any(a in text for a in alias_names):
                matches.append(it)
            if len(matches) >= cap:
                break
        return {"found": bool(matches), "matches": matches, "total": total}

    def carded_entity_slugs(self) -> set[str]:
        """Entity slugs of EVERY card — pages through the whole collection,
        never one capped page (Rule 20: a page is not the set; the
        contact-candidate detector reads this to decide who is already
        carded, and a card past a cap would be re-proposed forever)."""
        out: set[str] = set()
        offset = 0
        while True:
            try:
                page = self._collections.list_items(
                    self.collection_slug, limit=500, offset=offset,
                )
            except KeyError:
                return out  # no collection yet — nobody is carded
            except Exception:  # noqa: BLE001
                log.debug("carded_entity_slugs page read failed", exc_info=True)
                return out
            items = page.get("items") or []
            for it in items:
                slug = str((it.get("values") or {}).get("entity") or "")
                if slug:
                    out.add(slug)
            if not items or not page.get("has_more"):
                return out
            offset += len(items)

    def list_other_people(self, *, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        """People the graph knows who have NO contact card — the /contacts
        page's "Other people" section. Same enumeration the contact-
        candidate detector runs (person + active, never the owner, never a
        carded entity), evidence-sorted strongest first. Informational and
        opt-in by design: the user clicks "Add to contacts" per person —
        this is a browse surface, never a review queue (the reverted
        three-tier resolver is the cautionary precedent). ``total`` is the
        true filtered count before paging (Rule 20)."""
        if self._registry is None:
            return {"items": [], "total": 0, "has_more": False,
                    "note": "entity registry not wired"}
        try:
            entities = self._registry.list_all()
        except Exception:  # noqa: BLE001
            log.debug("list_other_people: registry list failed", exc_info=True)
            return {"items": [], "total": 0, "has_more": False,
                    "note": "entity registry unavailable"}

        owner_slug = str(getattr(self._graph, "_owner_slug", "") or "")
        carded = self.carded_entity_slugs()
        triple_counts = self._triple_counts()

        rows: list[dict[str, Any]] = []
        for ent in entities or []:
            if not isinstance(ent, dict):
                continue
            slug = str(ent.get("slug") or "")
            if not slug or ent.get("entity_type") != "person":
                continue
            if ent.get("status", "active") != "active":
                continue
            if slug == owner_slug or slug in carded:
                continue
            mentions = 0
            for bucket in (ent.get("aggregated_mentions") or {}).values():
                try:
                    mentions += int(bucket.get("count") or 0)
                except Exception:  # noqa: BLE001
                    continue
            rows.append({
                "slug": slug,
                "name": str(ent.get("canonical_name") or slug),
                "mentions": mentions,
                "triples": int(triple_counts.get(slug, 0)),
            })
        rows.sort(key=lambda r: (-r["mentions"], -r["triples"], r["slug"]))
        total = len(rows)
        lo = max(int(offset or 0), 0)
        hi = lo + max(int(limit or 0), 1)
        page = rows[lo:hi]
        return {"items": page, "total": total, "has_more": hi < total}

    def _triple_counts(self) -> dict[str, int]:
        """Per-slug triple counts from ONE graph snapshot (the detector's
        `_triple_counts` shape — never a per-person graph query)."""
        if self._graph is None:
            return {}
        try:
            from agntspace.memory.entity_identity import count_triples_per_slug
            triples = list(getattr(self._graph, "_triples", None) or [])
            return count_triples_per_slug(triples)
        except Exception:  # noqa: BLE001
            return {}

    # ── internals ──────────────────────────────────────────────────────

    def _resolve_or_register_entity(self, name: str) -> str:
        """Registry slug for the person — resolve first, register on miss.
        User-stated contact details are explicit-authority identity."""
        if self._registry is None:
            return ""
        try:
            resolved = self._registry.resolve(name)
            if resolved:
                return str(resolved)
        except Exception:  # noqa: BLE001
            log.debug("entity resolve failed for contact %r", name, exc_info=True)
        try:
            return str(self._registry.add(name, entity_type="person", authority="explicit"))
        except Exception:  # noqa: BLE001
            log.debug("entity registration failed for contact %r", name, exc_info=True)
            return ""

    def _alias_names(self, query_lower: str) -> list[str]:
        """Other names the registry knows for whatever the query resolves
        to — so "Anna" finds the "Anna Lindqvist" card via aliases."""
        if self._registry is None:
            return []
        try:
            slug = self._registry.resolve(query_lower)
            if not slug:
                return []
            name = str(self._registry.get_name(slug) or "").lower()
            return [name] if name and name != query_lower else []
        except Exception:  # noqa: BLE001
            return []

    def _find_card(self, name: str, entity_slug: str) -> dict[str, Any] | None:
        try:
            page = self._collections.list_items(self.collection_slug, limit=500)
        except KeyError:
            return None
        name_l = name.strip().lower()
        by_title = None
        for it in page.get("items") or []:
            vals = it.get("values") or {}
            if entity_slug and str(vals.get("entity") or "") == entity_slug:
                return it
            if by_title is None and str(it.get("title") or "").strip().lower() == name_l:
                by_title = it
        return by_title

    def _merged_body(self, existing: dict[str, Any], notes: str) -> str | None:
        """Append new notes below the existing body; None = leave untouched."""
        add = str(notes or "").strip()
        if not add:
            return None
        # list_items pages trim body to body_preview; re-read for the truth.
        try:
            full = self._collections.get_item(self.collection_slug, existing["slug"])
            current = str(full.get("body") or "").strip()
        except Exception:  # noqa: BLE001
            current = ""
        if add in current:
            return None
        return f"{current}\n\n{add}".strip()

    def _emit(self, action: str, summary: str, details: dict[str, Any]) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="knowledge", action=action, summary=summary,
                importance="medium", details=details,
            )
        except Exception:  # noqa: BLE001
            log.debug("activity log failed for %s", action, exc_info=True)
