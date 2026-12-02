"""Attachment routing — what is this inbound photo/file FOR?

Every channel that accepts attachments has to answer one question before it
does anything else: is this a receipt, reference material for a project, or a
source for a knowledge base? Until 2026-08-09 the Telegram channel answered it
with a constant — *receipt, always* — and the answer was unreachable from the
chat agent, from the caption, and from the image itself.

That made a whole class of user instruction into a lie. Live, on the day this
module was written::

    user:  Next picture is for knowledge base, project boat Felicia. Lock.
    agent: Locked. The next image will be treated as knowledge-base/project
           reference for Boalife Felicia, not as a receipt.
    [photo arrives → finance/inbox → ReceiptIngest]
    agent: The model couldn't read this receipt clearly. Why: This image is
           not a receipt (looks like product packaging). What to do: Send the
           original receipt photo or PDF instead.

Nothing was locked, because there was nothing that *could* be locked. This
module is the thing that can be locked (Rule 16 — a capability the agent
claims must exist).

Three inputs, strict priority, all of it config-driven
(``_meta/attachment-routing/config/routing.yaml``, Rule 12):

1. **Directive** — the user said so in chat and the agent called the
   ``route_attachment`` tool. One-shot, TTL-bounded, per conversation.
2. **Caption** — deterministic multilingual cue match on the attachment's own
   caption (Rule 11), so routing works without a prior turn.
3. **Default** — ``finance``. A photo with no directive and no cue is still a
   receipt; the canonical drop-a-receipt flow is untouched.

Target resolution ("which project?") is a **name match, not a language
judgment**: the caption is folded through :func:`ascii_slug` and compared
against the slugs and titles of the vault's real projects and knowledge bases,
so "boat project Felicia" reaches ``boalife-felicia`` in any language. A cue
with no resolvable target degrades to the general inbox — it never guesses.

Deliveries are remembered so ``route_attachment(when="last")`` can re-file an
attachment that has ALREADY landed in the wrong place, which is the state the
user is actually in when they notice.

**State is DURABLE, and that was learned the hard way.** The first version
kept all of this in process memory, reasoning that conversational state may
safely fail closed on a restart. Measured within the hour: a photo landed in
``finance/inbox`` at 10:32:35, the stack restarted at 10:33, and the agent
then told the owner *"there is no retrievable recent attachment in this
conversation — please resend the padlock image"* while the file sat on disk
the whole time. The owner's verdict — *"trivial tasks are failing"* — was
right, and "fails closed" was the wrong instinct: asking someone to re-send a
file the system is currently storing is not a safe degradation, it is
amnesia.

So there are three layers, most authoritative last:

1. **Memory** — the fast path inside one process.
2. **A vault-backed JSON store** — survives restarts, so a LOCK the owner set
   is still set after an upgrade.
3. **The filesystem** — the file on disk is the fact. When both caches miss,
   :meth:`AttachmentRouter.last_delivery` looks for the attachment where it
   was actually put. A record can be lost; a file cannot go missing unless
   something moved it, and if it has, the honest "it's gone" is what surfaces.

Timestamps are therefore WALL CLOCK (``time.time``), not ``time.monotonic``:
a monotonic value is meaningless once written to disk and read back in
another process.
"""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

_CONFIG_RELATIVE = "_meta/attachment-routing/config/routing.yaml"

# Degraded-mode bounds, used only when the skill YAML is missing entirely
# (fresh checkout, broken vault). Engine bounds, not strategy — the YAML wins
# whenever it is readable.
_DEFAULT_DIRECTIVE_TTL_MINUTES = 30.0  # arch:deterministic — fallback bound when skill YAML absent
_DEFAULT_STICKY_TTL_MINUTES = 720.0  # arch:deterministic — fallback bound when skill YAML absent
_DEFAULT_DELIVERY_TTL_MINUTES = 180.0  # arch:deterministic — fallback bound when skill YAML absent
_DEFAULT_MAX_CONVERSATIONS = 200  # arch:deterministic — fallback bound when skill YAML absent
_DEFAULT_MIN_TOKEN_CHARS = 4  # arch:deterministic — fallback bound when skill YAML absent
_DEFAULT_DESTINATION = "finance"  # arch:deterministic — preserves pre-routing behaviour

# The closed destination set the engine knows how to execute. The YAML owns
# each destination's LABEL, PATH and CUES; it may not invent a fourth
# destination, because a destination with no delivery path in the channel is
# a button that does nothing (Rule 26).
_KNOWN_DESTINATIONS = frozenset({  # arch:deterministic — the inventory of destinations a channel has a delivery path for; widening it means shipping that path first (same contract as Rule 26's _WIRED_ACTIONS)
    "finance", "project", "knowledge", "open_loop",
})

_FALLBACK_DESTINATIONS: dict[str, dict[str, Any]] = {
    "finance": {"label": "receipt", "inbox": "finance/inbox", "pipeline": "receipt"},
    # 2026-08-16. The destination a photo captioned "To buy" needed and did
    # not have: the open-loops store (shopping / todo / followup) that the
    # `capture_open_loop` chat tool has written to since 2026-07-15. Without
    # it, "a thing I want" had nowhere to go, so the intelligent classifier
    # would have had a correct reading and no way to act on it.
    "open_loop": {
        "label": "buy/do list",
        "inbox": "memory/open-loop-attachments",
        "pipeline": "open_loop",
    },
    "project": {
        "label": "project reference",
        "inbox": "projects/{target}/inbox",
        "fallback_inbox": "inbox",
        "pipeline": "knowledge",
        "requires_target": True,
    },
    "knowledge": {
        "label": "knowledge base",
        "inbox": "knowledge/{target}/inbox",
        "fallback_inbox": "inbox",
        "pipeline": "knowledge",
    },
}

_WORD_SPLIT = re.compile(r"[^a-z0-9]+")

# Sub-directories of an inbox that still hold the user's attachment. A photo
# that ISN'T a readable receipt is moved to `inbox/quarantine/` by the finance
# watcher — which is precisely the photo someone wants to re-file, so a scan
# that only looked at the inbox root would miss the exact case it exists for.
# (Measured: the reported padlock sat in `finance/inbox/quarantine/`.)
_INBOX_SUBDIRS = ("quarantine",)  # arch:deterministic — mirrors finance/quarantine.py::_QUARANTINE_DIRNAME

# Sidecars written BESIDE an attachment. They share its name prefix and are
# written AFTER it, so a newest-wins scan picks the sidecar over the photo
# unless they are excluded explicitly.
_SIDECAR_SUFFIXES = (".reason.txt", ".source")  # arch:deterministic — the two sidecar shapes the pipelines write


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def collect_candidates(
    *, project_service: Any = None, kb_service: Any = None,
) -> dict[str, list[dict]]:
    """``{destination: [{"slug", "title"}, …]}`` for target-name resolution.

    ONE reader, called by both the ``route_attachment`` tool and the channel's
    caption classifier, so the two can never disagree about which projects
    exist — the recurring "two hand-kept copies of one truth" failure this
    codebase keeps paying for.

    An unwired or throwing service yields an empty list for its destination:
    the caller then falls back to that destination's generic inbox, which is
    honest, rather than resolving a target that may not exist (Rule 16).

    Synchronous and FS-touching (``list_kbs`` walks the vault) — async
    callers must run it in a worker thread.
    """
    out: dict[str, list[dict]] = {}
    try:
        if project_service is not None:
            out["project"] = [
                {"slug": p.get("slug", ""), "title": p.get("title", "")}
                for p in (project_service.list_projects() or [])
            ]
    except Exception:
        log.debug("attachment-routing: project candidate lookup failed", exc_info=True)
    try:
        if kb_service is not None:
            out["knowledge"] = [
                {"slug": k.get("slug", ""), "title": k.get("title", "")}
                for k in (kb_service.list_kbs() or [])
            ]
    except Exception:
        log.debug("attachment-routing: kb candidate lookup failed", exc_info=True)
    return out


@dataclass
class _ConfigCache:
    mtime: float = -1.0
    path: Path | None = None
    values: dict = field(default_factory=dict)


@dataclass
class RoutingDirective:
    """One standing answer to "where does the next attachment go?".

    ``scope`` is the difference between "the next picture is for the boat"
    and "**Lock.**" — and getting it wrong is what made the first version of
    this module feel stupid. The owner said *"Next picture is for knowledge
    base, project boat Felicia. Lock."*, which is a request for a MODE, and
    the directive was built one-shot with a 30-minute TTL. The next photo
    they sent, outside that window, defaulted to finance and they had to say
    it a second time. A person who says "lock" has told you clearly; asking
    them again is the system forgetting, not the user being unclear.

      ``once``          — consumed by the next attachment (the default).
      ``until_changed`` — survives every attachment until replaced or
                          cleared. Still TTL-bounded, because an in-memory
                          lock that outlives the conversation would misfile
                          a receipt sent tomorrow morning.
    """

    conversation_id: str
    destination: str
    target: str = ""          # project / KB slug, "" when none resolved
    target_label: str = ""    # human name for the reply ("Boalife Felicia")
    note: str = ""            # the user's own words, for the reply + audit
    source: str = "directive"  # "directive" | "caption" | "default"
    scope: str = "once"        # "once" | "until_changed"
    created_at_epoch: float = 0.0
    created_iso: str = ""

    @property
    def sticky(self) -> bool:
        return self.scope == "until_changed"

    def as_dict(self) -> dict:
        return {
            "conversation_id": self.conversation_id,
            "destination": self.destination,
            "target": self.target,
            "target_label": self.target_label,
            "note": self.note,
            "source": self.source,
            "scope": self.scope,
            "created_at": self.created_iso,
        }


@dataclass
class DeliveredAttachment:
    """One attachment this conversation already delivered somewhere.

    Kept so ``route_attachment(when="last")`` can move it after the fact —
    the user usually only learns the route was wrong by reading the reply.
    """

    conversation_id: str
    filename: str
    logical_path: str          # e.g. "finance/inbox/telegram-…-…jpg"
    destination: str
    target: str = ""
    draft_id: str = ""         # finance draft created for it, when any
    caption: str = ""
    delivered_at_epoch: float = 0.0
    delivered_iso: str = ""

    def as_dict(self) -> dict:
        return {
            "conversation_id": self.conversation_id,
            "filename": self.filename,
            "logical_path": self.logical_path,
            "destination": self.destination,
            "target": self.target,
            "draft_id": self.draft_id,
            "delivered_at": self.delivered_iso,
        }


class AttachmentRouter:
    """Per-conversation routing directives + delivery ledger + caption classifier."""

    def __init__(
        self,
        vault_dir: Path | None = None,
        activity: Any = None,
        *,
        vault_paths: Any = None,
    ) -> None:
        self._vault_dir = vault_dir
        self._activity = activity
        # Resolves logical inbox paths for the disk fallback. Optional: without
        # it the memory + JSON layers still work, only the last-resort scan is
        # unavailable (and says so rather than pretending nothing was sent).
        self._vault_paths = vault_paths
        self._directives: dict[str, RoutingDirective] = {}
        self._deliveries: dict[str, DeliveredAttachment] = {}
        self._config_cache = _ConfigCache()
        self._loaded = False

    # ── durable state (survives the restart that lost a live attachment) ──

    @property
    def _store_path(self) -> Path | None:
        if self._vault_dir is None:
            return None
        try:
            return (
                Path(self._vault_dir) / "agntspace" / "system" / "attachment-routing.json"
            )
        except Exception:
            return None

    def _ensure_loaded(self) -> None:
        """Hydrate memory from the JSON store, once per process.

        Called from every reader. Failure is non-fatal and logged: a corrupt
        store must degrade to "no remembered state", never take down the
        channel that is trying to file a photo.
        """
        if self._loaded:
            return
        self._loaded = True
        path = self._store_path
        if path is None or not path.is_file():
            return
        try:
            import json

            raw = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            log.warning("attachment-routing: store unreadable at %s", path, exc_info=True)
            return
        for conv, d in (raw.get("directives") or {}).items():
            try:
                self._directives[str(conv)] = RoutingDirective(**d)
            except Exception:
                log.debug("attachment-routing: bad directive row for %s", conv, exc_info=True)
        for conv, d in (raw.get("deliveries") or {}).items():
            try:
                self._deliveries[str(conv)] = DeliveredAttachment(**d)
            except Exception:
                log.debug("attachment-routing: bad delivery row for %s", conv, exc_info=True)

    def _save(self) -> None:
        """Persist both stores. Atomic (temp + replace) so a crash mid-write
        cannot leave a half-written file that the next boot refuses to parse."""
        path = self._store_path
        if path is None:
            return
        try:
            import json
            from dataclasses import asdict

            payload = {
                "directives": {k: asdict(v) for k, v in self._directives.items()},
                "deliveries": {k: asdict(v) for k, v in self._deliveries.items()},
            }
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            tmp.replace(path)
        except Exception:
            # Best-effort: losing persistence degrades to the old in-memory
            # behaviour, which is worse but not broken. Never raise into a
            # channel handler that is mid-delivery.
            log.warning("attachment-routing: could not persist state", exc_info=True)

    # ── configuration (skill YAML, mtime-cached) ─────────────────────

    def config(self) -> dict:
        """The parsed routing YAML. Empty dict when unreadable — every reader
        below carries its own documented fallback, so a missing config
        degrades to pre-routing behaviour rather than to an exception."""
        from agntspace.infra.language_patterns import resolve_pattern_path

        path = resolve_pattern_path(_CONFIG_RELATIVE, self._vault_dir)
        cache = self._config_cache
        if path is None:
            return cache.values or {}
        try:
            mtime = path.stat().st_mtime
        except OSError:
            return cache.values or {}
        if cache.path == path and cache.mtime == mtime:
            return cache.values
        values: dict = {}
        try:
            import yaml

            with open(path, encoding="utf-8") as f:
                loaded = yaml.safe_load(f)
            if isinstance(loaded, dict):
                values = loaded
        except Exception:
            log.warning("attachment-routing config unreadable: %s", path, exc_info=True)
        self._config_cache = _ConfigCache(mtime=mtime, path=path, values=values)
        return values

    def _float_setting(self, key: str, default: float, *, minimum: float) -> float:
        try:
            return max(minimum, float(self.config().get(key, default)))
        except (TypeError, ValueError):
            return default

    def _directive_ttl_seconds(self) -> float:
        return self._float_setting(
            "directive_ttl_minutes", _DEFAULT_DIRECTIVE_TTL_MINUTES, minimum=1.0,
        ) * 60.0

    def _sticky_ttl_seconds(self) -> float:
        """Lifetime of a LOCKED directive.

        Much longer than a one-shot hint (the user asked for a mode, not a
        hint) but still finite: this store is process-local and in-memory, so
        an unbounded lock would quietly misfile a receipt sent tomorrow
        morning after the user forgot the lock existed. The reply says the
        lock is on, and clearing it is one sentence.
        """
        return self._float_setting(
            "sticky_ttl_minutes", _DEFAULT_STICKY_TTL_MINUTES, minimum=1.0,
        ) * 60.0

    def _delivery_ttl_seconds(self) -> float:
        return self._float_setting(
            "delivery_ttl_minutes", _DEFAULT_DELIVERY_TTL_MINUTES, minimum=1.0,
        ) * 60.0

    def _max_conversations(self) -> int:
        try:
            return max(1, int(self.config().get("max_conversations", _DEFAULT_MAX_CONVERSATIONS)))
        except (TypeError, ValueError):
            return _DEFAULT_MAX_CONVERSATIONS

    def default_destination(self) -> str:
        value = str(self.config().get("default_destination", "") or "").strip().lower()
        return value if value in _KNOWN_DESTINATIONS else _DEFAULT_DESTINATION

    def destinations(self) -> dict[str, dict]:
        """Destination specs, restricted to the closed set the channels can
        actually execute. A YAML entry naming an unknown destination is
        DROPPED with a warning — same reasoning as Rule 26's ``_WIRED_ACTIONS``:
        a destination with no delivery path is a promise nothing keeps."""
        raw = self.config().get("destinations")
        if not isinstance(raw, dict):
            return dict(_FALLBACK_DESTINATIONS)
        out: dict[str, dict] = {}
        for name, spec in raw.items():
            key = str(name).strip().lower()
            if key not in _KNOWN_DESTINATIONS:
                log.warning(
                    "attachment-routing: destination '%s' is not one of %s — dropped",
                    name, sorted(_KNOWN_DESTINATIONS),
                )
                continue
            if isinstance(spec, dict):
                out[key] = spec
        return out or dict(_FALLBACK_DESTINATIONS)

    def destination_label(self, destination: str) -> str:
        spec = self.destinations().get(destination) or {}
        return str(spec.get("label") or destination)

    def is_known_destination(self, destination: str) -> bool:
        return str(destination or "").strip().lower() in self.destinations()

    def resolution_order(self) -> tuple[str, ...]:
        raw = self.config().get("resolution_order")
        if isinstance(raw, list) and raw:
            # `intent` is the LLM tier (channels/attachment_intent.py). It is
            # listed after `caption` on purpose and must stay there: the
            # deterministic tiers are free, instant, and already right when
            # they fire — a LOCK the user set must never be second-guessed by
            # a model. Removing `intent` reverts to pre-2026-08-16 routing.
            allowed = {"directive", "caption", "intent", "default"}
            order = tuple(
                str(x).strip().lower() for x in raw
                if str(x).strip().lower() in allowed
            )
            if order:
                return order
        return ("directive", "caption", "intent", "default")

    def inbox_path(self, destination: str, target: str = "") -> str:
        """The LOGICAL vault path an attachment for this destination lands in.

        Falls back to the destination's ``fallback_inbox`` (and finally to the
        general ``inbox``) when a target is required but none resolved — never
        a path with an unsubstituted ``{target}`` in it.
        """
        spec = self.destinations().get(destination) or {}
        template = str(spec.get("inbox") or "")
        fallback = str(spec.get("fallback_inbox") or "inbox")
        if not template:
            return fallback
        if "{target}" in template:
            if not target:
                return fallback
            return template.replace("{target}", target)
        return template

    # ── directives ───────────────────────────────────────────────────

    def set_directive(
        self,
        conversation_id: str,
        *,
        destination: str,
        target: str = "",
        target_label: str = "",
        note: str = "",
        source: str = "directive",
        scope: str = "once",
    ) -> RoutingDirective | None:
        """Record where attachments in this conversation go.

        ``scope="once"`` covers the next attachment only; ``"until_changed"``
        is the LOCK — it survives every attachment until replaced or cleared.

        Returns the stored directive, or ``None`` when the destination is not
        one the channels can execute — the caller MUST surface that as a
        failure rather than telling the user it was locked.
        """
        conv = str(conversation_id or "").strip()
        dest = str(destination or "").strip().lower()
        if not conv or dest not in self.destinations():
            return None
        scope_val = str(scope or "once").strip().lower()
        if scope_val not in ("once", "until_changed"):
            scope_val = "once"
        directive = RoutingDirective(
            conversation_id=conv,
            destination=dest,
            target=str(target or "").strip(),
            target_label=str(target_label or "").strip(),
            note=str(note or "").strip(),
            source=source,
            scope=scope_val,
            created_at_epoch=time.time(),
            created_iso=_now_iso(),
        )
        self._ensure_loaded()
        self._directives[conv] = directive
        # Prune at the LONGER of the two lifetimes — this pass is only a
        # memory bound, and per-record expiry is enforced exactly in
        # `peek_directive`. Pruning at the one-shot TTL would silently drop
        # every lock after 30 minutes, re-creating the bug locks exist to fix.
        self._prune(
            self._directives,
            max(self._directive_ttl_seconds(), self._sticky_ttl_seconds()),
            "created_at_epoch",
        )
        self._save()
        self._emit(
            "attachment_route_set",
            f"Next attachment in {conv} routed to {self.destination_label(dest)}"
            + (f" ({directive.target_label or directive.target})" if directive.target else ""),
            directive.as_dict(),
        )
        return directive

    def peek_directive(self, conversation_id: str) -> RoutingDirective | None:
        """The live directive for this conversation, without consuming it."""
        self._ensure_loaded()
        conv = str(conversation_id or "").strip()
        directive = self._directives.get(conv)
        if directive is None:
            return None
        ttl = (
            self._sticky_ttl_seconds() if directive.sticky
            else self._directive_ttl_seconds()
        )
        if time.time() - directive.created_at_epoch > ttl:
            self._directives.pop(conv, None)
            return None
        return directive

    def consume_directive(self, conversation_id: str) -> RoutingDirective | None:
        """Take the directive that applies to the attachment arriving now.

        A ``once`` directive is removed — the attachment after it is a
        receipt again. A ``until_changed`` (locked) directive is RETURNED BUT
        KEPT, which is the whole point of the word "lock": the user stated it
        clearly once and should not have to restate it per photo.
        """
        directive = self.peek_directive(conversation_id)
        if directive is not None and not directive.sticky:
            self._directives.pop(str(conversation_id or "").strip(), None)
        return directive

    def clear_directive(self, conversation_id: str) -> bool:
        """Remove any standing directive (the "unlock" path). Persisted, or a
        lock the user just turned off would come back on the next restart."""
        self._ensure_loaded()
        removed = self._directives.pop(str(conversation_id or "").strip(), None) is not None
        if removed:
            self._save()
        return removed

    # ── delivery ledger ──────────────────────────────────────────────

    def record_delivery(
        self,
        conversation_id: str,
        *,
        filename: str,
        logical_path: str,
        destination: str,
        target: str = "",
        draft_id: str = "",
        caption: str = "",
    ) -> DeliveredAttachment | None:
        conv = str(conversation_id or "").strip()
        if not conv or not filename:
            return None
        record = DeliveredAttachment(
            conversation_id=conv,
            filename=str(filename),
            logical_path=str(logical_path),
            destination=str(destination or "").strip().lower(),
            target=str(target or "").strip(),
            draft_id=str(draft_id or "").strip(),
            caption=str(caption or ""),
            delivered_at_epoch=time.time(),
            delivered_iso=_now_iso(),
        )
        self._ensure_loaded()
        self._deliveries[conv] = record
        self._prune(self._deliveries, self._delivery_ttl_seconds(), "delivered_at_epoch")
        self._save()
        return record

    def last_delivery(self, conversation_id: str) -> DeliveredAttachment | None:
        """The most recent attachment this conversation delivered.

        Memory → JSON store → **the filesystem**. The last layer is what
        stops the failure this whole class of bug produces: on 2026-08-09 a
        photo reached ``finance/inbox`` a minute before a restart, and the
        agent then told the owner to re-send a file it was actively storing.
        The record was gone; the file never was.
        """
        self._ensure_loaded()
        conv = str(conversation_id or "").strip()
        record = self._deliveries.get(conv)
        if record is not None:
            if time.time() - record.delivered_at_epoch <= self._delivery_ttl_seconds():
                return record
            self._deliveries.pop(conv, None)
        return self._recover_delivery_from_disk(conv)

    def _recover_delivery_from_disk(self, conv: str) -> DeliveredAttachment | None:
        """Rebuild a delivery record by finding the file itself.

        Scans each destination's inbox for the newest attachment belonging to
        this conversation. Deliberately bounded by the SAME delivery TTL as
        the in-memory record: "re-file the last one" must mean the one just
        sent, never a file from last week that happens to still be sitting in
        the inbox.

        Returns None when nothing matches — which is then the honest answer,
        because the file genuinely is not where it was put.
        """
        if self._vault_paths is None or not conv:
            return None
        prefix = self._delivery_filename_prefix(conv)
        if not prefix:
            return None
        cutoff = time.time() - self._delivery_ttl_seconds()
        best: tuple[float, Path, str] | None = None
        for dest, spec in self.destinations().items():
            for logical in self._scan_roots(dest, spec):
                try:
                    root = Path(self._vault_paths.resolve(logical))
                except Exception:
                    continue
                if not root.is_dir():
                    continue
                # The inbox root AND the sub-dirs the pipelines move files
                # into. A quarantined photo is still the user's attachment.
                for sub, sub_logical in [(root, logical)] + [
                    (root / d, f"{logical}/{d}") for d in _INBOX_SUBDIRS
                ]:
                    if not sub.is_dir():
                        continue
                    try:
                        entries = list(sub.glob(f"{prefix}*"))
                    except OSError:
                        continue
                    for f in entries:
                        name = f.name
                        if any(name.endswith(sfx) for sfx in _SIDECAR_SUFFIXES):
                            continue  # a sidecar is not the attachment
                        try:
                            if not f.is_file():
                                continue
                            mtime = f.stat().st_mtime
                        except OSError:
                            continue
                        if mtime < cutoff:
                            continue
                        if best is None or mtime > best[0]:
                            best = (mtime, f, sub_logical)
        if best is None:
            return None
        mtime, path, logical = best
        log.info(
            "attachment-routing: recovered last delivery for %s from disk (%s)",
            conv, path.name,
        )
        return DeliveredAttachment(
            conversation_id=conv,
            filename=path.name,
            logical_path=f"{logical}/{path.name}",
            # The destination is re-derived from WHERE THE FILE IS, not from a
            # remembered claim — the two cannot disagree this way.
            destination=self._destination_for_logical(logical),
            target="",
            # A draft id cannot be recovered from the filename. The caller
            # reports "no draft needed rejecting" rather than inventing one;
            # the finance ledger keys drafts by source_file, so a follow-up
            # can find it without this module guessing (Rule 16).
            draft_id="",
            caption="",
            delivered_at_epoch=mtime,
            delivered_iso=datetime.fromtimestamp(mtime, UTC).isoformat(),
        )

    def _scan_roots(self, dest: str, spec: dict) -> list[str]:
        """Logical inbox paths to scan for ``dest``.

        Literal inboxes (finance) are scanned as-is. Templated destinations
        (``projects/{target}/inbox``, ``knowledge/{target}/inbox``) expand to
        every existing sibling inbox under the parent — a web paste that
        already landed in a project inbox must be recoverable after a ledger
        miss, not only files still sitting in finance. Fallback inboxes are
        always included.
        """
        out: list[str] = []
        inbox = str(spec.get("inbox") or "")
        if inbox and "{target}" not in inbox:
            out.append(inbox)
        elif inbox and "{target}" in inbox:
            out.extend(self._expand_templated_inboxes(inbox))
        fallback = str(spec.get("fallback_inbox") or "")
        if fallback and fallback not in out:
            out.append(fallback)
        return out

    def _expand_templated_inboxes(self, template: str) -> list[str]:
        """``projects/{target}/inbox`` → every ``projects/<slug>/inbox`` on disk.

        Bounded walk: only immediate children of the template parent that
        already have the trailing inbox segment. Missing vault_paths or a
        missing parent directory yields an empty list (honest miss).
        """
        if self._vault_paths is None or "{target}" not in template:
            return []
        parts = [p for p in str(template).split("/") if p]
        try:
            ti = parts.index("{target}")
        except ValueError:
            return []
        if ti == 0:
            return []
        parent_logical = "/".join(parts[:ti])
        suffix_parts = parts[ti + 1 :]
        try:
            parent = Path(self._vault_paths.resolve(parent_logical))
        except Exception:
            return []
        if not parent.is_dir():
            return []
        found: list[str] = []
        try:
            children = sorted(parent.iterdir(), key=lambda p: p.name)
        except OSError:
            return []
        # Cap so a vault with thousands of projects cannot turn recovery into
        # an unbounded directory walk on every when=last call.
        for child in children[:500]:
            if not child.is_dir():
                continue
            inbox_phys = child.joinpath(*suffix_parts) if suffix_parts else child
            if not inbox_phys.is_dir():
                continue
            logical = "/".join([parent_logical, child.name, *suffix_parts])
            found.append(logical)
        return found

    def _destination_for_logical(self, logical: str) -> str:
        """Which destination a logical inbox path belongs to.

        Prefix-matched, because a recovered file may sit in a SUB-directory
        of the inbox (``finance/inbox/quarantine``). An exact compare returns
        the default for those and mislabels a quarantined receipt.

        Templated inboxes (``projects/{target}/inbox``) match structurally —
        ``{target}`` is exactly one path segment — so a file recovered from a
        project inbox is labelled ``project``, not the finance default.
        """
        logical = str(logical or "").strip().strip("/")
        for dest, spec in self.destinations().items():
            inbox = str(spec.get("inbox") or "").strip().strip("/")
            if not inbox:
                continue
            if "{target}" in inbox:
                if self._logical_matches_template(logical, inbox):
                    return dest
            elif logical == inbox or logical.startswith(f"{inbox}/"):
                return dest
        return self.default_destination()

    @staticmethod
    def _logical_matches_template(logical: str, template: str) -> bool:
        """True when ``logical`` matches ``template`` with ``{target}`` = one segment."""
        t_parts = [p for p in template.split("/") if p]
        l_parts = [p for p in logical.split("/") if p]
        if len(l_parts) < len(t_parts):
            return False
        for i, tp in enumerate(t_parts):
            if tp == "{target}":
                if not l_parts[i]:
                    return False
                continue
            if l_parts[i] != tp:
                return False
        return True

    def _delivery_filename_prefix(self, conv: str) -> str:
        """Filename prefix for a conversation's attachments.

        Delivered names are ``<channel>-<sender_id>-<timestamp><ext>`` and the
        conversation id is ``channel-<channel>-<chat_id>``. For the personal
        self-chat this product is built around, chat id IS the sender id, so
        the prefix matches. When it does not, recovery finds nothing and the
        honest "no recent attachment" stands — a wrong file would be worse
        than no file.

        Web chat (2026-10-10) uses UUID conversation ids and filenames
        ``web-<compact_id>-…`` — see ``channels.web_attachments.web_delivery_id``.
        Without this branch, a web delivery survived restart only in the JSON
        store; disk recovery was structurally blind to every web file.

        The channel branch sanitizes the chat id (``delivery_filename_prefix``)
        so a Matrix room id and the file on disk share one token. Telegram
        numeric ids, including a leading ``-``, stay the same.
        """
        from agntspace.channels.inbound_attachments import delivery_filename_prefix

        return delivery_filename_prefix(conv)

    def forget_delivery(self, conversation_id: str) -> None:
        """Drop the record after a correction, so a second "move it" cannot
        move a file that is no longer there.

        NOTE this cannot un-remember the FILE: the disk layer still sees an
        attachment if one is sitting in an inbox. That is correct — after a
        re-file the file has MOVED to a templated project inbox, which the
        recovery scan deliberately does not walk, so the corrected attachment
        is not re-offered.
        """
        self._ensure_loaded()
        self._deliveries.pop(str(conversation_id or "").strip(), None)
        self._save()

    # ── caption classification (deterministic, multilingual) ─────────

    @staticmethod
    def fold(text: str) -> str:
        """Accent-folded, lowercase, punctuation-collapsed form of ``text``.

        Uses the ONE slug generator (``ascii_slug``) so the caption and the
        slugs it is compared against are folded identically — "Älvsala" on
        both sides becomes "alvsala", never "lvsala" on one side and
        "alvsala" on the other.
        """
        from agntspace.text.slug import ascii_slug

        slug = ascii_slug(str(text or ""))
        return " " + slug.replace("-", " ") + " " if slug else ""

    def _cue_priority(self) -> tuple[str, ...]:
        raw = self.config().get("cue_priority")
        known = self.destinations()
        if isinstance(raw, list) and raw:
            order = tuple(
                str(x).strip().lower() for x in raw
                if str(x).strip().lower() in known
            )
            if order:
                return order
        # Non-finance first is load-bearing: "not a receipt" contains
        # "receipt". See SKILL.md.
        return ("project", "knowledge", "finance")

    def _cues_for(self, destination: str) -> tuple[str, ...]:
        raw = self.config().get("caption_cues")
        if not isinstance(raw, dict):
            return ()
        per_dest = raw.get(destination)
        if not isinstance(per_dest, dict):
            return ()
        phrases: list[str] = []
        for _lang, words in per_dest.items():
            if isinstance(words, list):
                phrases.extend(str(w) for w in words if str(w).strip())
        return tuple(phrases)

    def _min_token_chars(self) -> int:
        try:
            return max(2, int(self.config().get("min_target_token_chars", _DEFAULT_MIN_TOKEN_CHARS)))
        except (TypeError, ValueError):
            return _DEFAULT_MIN_TOKEN_CHARS

    def classify_caption(
        self,
        caption: str,
        *,
        conversation_id: str = "",
        candidates: dict[str, list[dict]] | None = None,
    ) -> RoutingDirective | None:
        """Route from the attachment's OWN caption, or ``None`` when no cue
        matches (in which case the caller falls through to the default).

        ``candidates`` maps a destination to the vault objects it can target,
        each ``{"slug": ..., "title": ...}`` — projects for ``project``,
        knowledge bases for ``knowledge``. Passing it is what lets "boat
        project Felicia" resolve to ``boalife-felicia``; without it the cue
        still routes, just to the destination's fallback inbox.

        Cue phrases are first-match-wins, but a **generic cue with no
        resolved target** (e.g. knowledge's ``file this`` / ``save this``)
        yields to a name-match when the caption names a known project or
        KB — measured 2026-10-11: "File this upload in Dev - InfraAgent
        project inbox" was stolen by ``file this`` → knowledge/fallback
        ``inbox`` while the project name sat unused. Finance cues still
        win unconditionally (``kvitto Felicia`` stays a receipt).
        """
        folded = self.fold(caption)
        if not folded.strip():
            return None
        for destination in self._cue_priority():
            for phrase in self._cues_for(destination):
                needle = self.fold(phrase).strip()
                if needle and f" {needle} " in folded:
                    slug, label = self.resolve_target(
                        caption,
                        (candidates or {}).get(destination) or [],
                    )
                    if not slug and destination != "finance":
                        named = self._name_match_caption(
                            caption,
                            conversation_id=conversation_id,
                            candidates=candidates,
                        )
                        if named is not None:
                            return named
                    return RoutingDirective(
                        conversation_id=str(conversation_id or "").strip(),
                        destination=destination,
                        target=slug,
                        target_label=label,
                        note=str(caption or "").strip(),
                        source="caption",
                        created_at_epoch=time.time(),
                        created_iso=_now_iso(),
                    )

        # No cue phrase — but a caption that NAMES a known project or KB is
        # itself the clearest cue there is, in any language (2026-08-15,
        # "Info to the boat Felicia": every human reads the destination, no
        # phrase list ever will — a name is not a phrase you can enumerate).
        # Deterministic name matching via the same resolve_target scorer the
        # cue path uses, gated to the destinations the YAML lists, and only
        # ever AFTER the cue pass: "kvitto Felicia" must stay a receipt
        # (finance cue) even though it names the boat.
        return self._name_match_caption(
            caption,
            conversation_id=conversation_id,
            candidates=candidates,
        )

    def _name_match_caption(
        self,
        caption: str,
        *,
        conversation_id: str = "",
        candidates: dict[str, list[dict]] | None = None,
    ) -> RoutingDirective | None:
        """Name-match fallback / generic-cue override — ``None`` when no slug hits."""
        for destination in self._name_match_destinations():
            slug, label = self.resolve_target(
                caption, (candidates or {}).get(destination) or [],
            )
            if slug:
                return RoutingDirective(
                    conversation_id=str(conversation_id or "").strip(),
                    destination=destination,
                    target=slug,
                    target_label=label,
                    note=str(caption or "").strip(),
                    source="caption_name",
                    created_at_epoch=time.time(),
                    created_iso=_now_iso(),
                )
        return None

    def _name_match_destinations(self) -> tuple[str, ...]:
        """Destinations the name-match fallback may route to, in test order.

        Read from ``target_name_match.destinations`` (Rule 12 — whether a
        bare name routes, and where it may route, is strategy). Defaults to
        OFF when the block is absent: name matching fires on any caption
        containing a project's name, so it must be a choice the YAML makes,
        never something an engine upgrade turns on silently. ``finance`` is
        excluded structurally — it has no targets to name-match against.
        """
        raw = self.config().get("target_name_match")
        if not isinstance(raw, dict) or not raw.get("enabled"):
            return ()
        known = self.destinations()
        dests = raw.get("destinations")
        if not isinstance(dests, list):
            return ()
        return tuple(
            d for x in dests
            if (d := str(x).strip().lower()) in known and d != "finance"
        )

    def resolve_target(
        self,
        text: str,
        candidates: list[dict] | None,
    ) -> tuple[str, str]:
        """Best ``(slug, title)`` match for ``text`` among ``candidates``.

        A NAME match, not a language judgment (SKILL.md): every candidate's
        slug and title is folded to tokens, and a candidate scores one point
        per distinctive token present in the folded text. Ties break toward
        the higher score then the shorter slug, so "felicia" prefers
        ``boalife-felicia`` over a hypothetical
        ``boalife-felicia-winter-refit``.

        Returns ``("", "")`` when nothing matches — the caller then uses the
        destination's fallback inbox. It never guesses a target.
        """
        if not candidates:
            return ("", "")
        folded = self.fold(text)
        if not folded.strip():
            return ("", "")
        haystack = set(_WORD_SPLIT.split(folded.strip()))
        floor = self._min_token_chars()
        best: tuple[int, int, str, str] | None = None
        for cand in candidates:
            slug = str((cand or {}).get("slug") or "").strip()
            if not slug:
                continue
            title = str((cand or {}).get("title") or "").strip()
            tokens = {
                t for t in _WORD_SPLIT.split(self.fold(f"{slug} {title}").strip())
                if len(t) >= floor
            }
            if not tokens:
                continue
            score = len(tokens & haystack)
            if score <= 0:
                continue
            key = (score, -len(slug), slug, title)
            if best is None or key > best:
                best = key
        if best is None:
            return ("", "")
        return (best[2], best[3] or best[2])

    # ── internals ────────────────────────────────────────────────────

    def _prune(self, store: dict, ttl_seconds: float, stamp_attr: str) -> None:
        """Drop expired records, then cap the store size (oldest first).

        Both bounds matter: TTL keeps a stale directive from misfiling an
        attachment an hour later, the cap keeps a long-lived process from
        growing a record per conversation forever.
        """
        now = time.time()
        for key in [
            k for k, v in store.items()
            if now - getattr(v, stamp_attr, 0.0) > ttl_seconds
        ]:
            store.pop(key, None)
        cap = self._max_conversations()
        if len(store) > cap:
            ordered = sorted(store.items(), key=lambda kv: getattr(kv[1], stamp_attr, 0.0))
            for key, _ in ordered[: len(store) - cap]:
                store.pop(key, None)

    def _emit(self, action: str, summary: str, details: dict) -> None:
        """Rule 13 — a routing decision the user made by hand is an event."""
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="attachment_routing",
                action=action,
                summary=summary,
                details=details,
                importance="low",
            )
        except Exception:
            log.debug("attachment-routing activity emit failed", exc_info=True)
