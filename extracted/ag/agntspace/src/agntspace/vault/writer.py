"""Write and update markdown files in the vault, preserving YAML frontmatter.

Versioning strategy: caller-driven, not heuristic.
- User/API edits: versioned=True (default) — always saves history
- Pipeline operations (compile, cross-link): versioned=False — no history noise
"""

from __future__ import annotations

import asyncio
import contextvars
import hashlib
import logging
import re
import threading
from datetime import UTC, datetime
from pathlib import Path

import frontmatter

from agntspace.infra.path_security import confine
from agntspace.vault.paths import VaultPaths

# Scope-default trust reason for vault writes (G3 fix, 2026-07-19).
# CONTEXTVAR, not writer-instance state: the instance attribute it replaced
# was shared by every concurrent background pipeline in the process, and a
# non-LIFO enter/exit interleave across tasks (reflection awaiting an LLM
# while another pipeline's trusted_scope closed) stomped the active reason —
# the nightly daily_reflection ContractBypassError, 2026-07-09 → 07-18.
# Per-context isolation makes the clash structurally impossible; to_thread /
# awrite offloads inherit the value via their context copy.
_trusted_reason_var: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "vault_writer_trusted_reason", default=None,
)

log = logging.getLogger(__name__)

# Version history: knowledge/ is wiki-articles-only (the original scope);
# the user-facing trees (§9.17, owner decision 2026-07-17) version EVERY .md so
# an overwrite is recoverable from .history/. Kept as two sets because the
# knowledge rule is narrower (only /wiki/) than the whole-tree rule.
_VERSIONED_DIRS = {"knowledge/"}
_VERSIONED_TREES = {"journal/", "goals/", "projects/", "finance/", "collections/"}  # arch:deterministic — fixed set of user-facing vault trees that get .history version backups (§9.17); structural infrastructure, not tunable strategy

# §9.17 — Rule #4 made real in code: the agent MUST NEVER overwrite a file the
# user authored. The guard fires only when ALL of: (a) the target is under a tree
# where user-authorship is the ENFORCED CONVENTION and the agent never writes,
# (b) its on-disk frontmatter is `author: user`, and (c) the write is not
# user-driven. Two allow-signals for (c): an `http-*` correlation scope (a direct
# user API edit — agent writes run under chat-*/daily-*/no-scope, never http-*),
# or a journal-service user-write trust_reason.
#
# The TREE SCOPE is load-bearing and was corrected 2026-07-18 after CI proved the
# earlier "any author:user file" scope too broad: the `author:` field is used
# LOOSELY in mixed trees. `knowledge/` legitimately carries `author: user` on
# files the agent maintains — `create_article` defaults `author="user"` and
# `evolve_schema` is DESIGNED to rewrite a user-authored SCHEMA.md while
# PRESERVING its author. So author:user there is metadata, not a "never touch"
# flag. The enforced-convention, agent-never-writes trees are `journal/user/`
# (the demonstrated §9.17 probe) and `collections/` (the user's typed records).
_USER_AUTHORED_TREES = ("journal/user/", "collections/")  # arch:deterministic — trees where author:user is the enforced "agent never writes" convention (§9.17); structural, not tunable strategy
_USER_WRITE_TRUST_REASONS = frozenset({"journal_write", "journal_create"})


class UserFileOverwriteError(RuntimeError):
    """Raised when a non-user-driven write would overwrite an `author: user` file.

    This is the §9.17 authorship guard. It is orthogonal to the §9.2 contract
    guard (`ContractBypassError`): that one asks "was this action authorized?";
    this one asks "whose file is being clobbered?".
    """

    def __init__(self, path: str, correlation_id: str | None) -> None:
        self.path = path
        self.correlation_id = correlation_id
        super().__init__(
            f"Refusing to overwrite user-authored file {path!r}: the agent must "
            f"never write files whose frontmatter is `author: user` (Rule #4). "
            f"Only a user HTTP edit may. correlation_id={correlation_id!r}"
        )


# Frontmatter is a leading `---\n...\n---` block. This cheap scan reads the
# declared `author:` without a full YAML parse (which would choke on malformed
# frontmatter and is needless overhead on the write hot path).
_AUTHOR_RE = re.compile(r"(?mi)^author:\s*(\S+)")


def _declared_author(text: str) -> str | None:
    """Return the lowercased `author:` from a file's leading frontmatter block,
    or None when there is no frontmatter / no author field."""
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end == -1:
        return None
    m = _AUTHOR_RE.search(text[3:end])
    if not m:
        return None
    return m.group(1).strip().strip("\"'").lower()

# Windows reserved device names (cannot be used as filenames)
_WINDOWS_RESERVED = frozenset({
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
})

_MAX_FILENAME_LEN = 180  # Leave room for directory path within Windows MAX_PATH

# Per-article retention cap for BOTH regular versions (_save_version) and
# scope snapshots (_scope_snapshot). Structural retention limit, not a
# behavioral strategy — deterministic infrastructure.
_MAX_VERSIONS_PER_ARTICLE = 20  # arch:deterministic — version-history retention cap


def title_to_filename(title: str) -> str:
    """Convert a display title to a safe, human-readable filename (without extension).

    Design: filenames should look like the title, not a slug.
    'Sarah Chen' → 'Sarah Chen'  (not 'sarah-chen')
    'AC/DC'      → 'AC-DC'       (/ is path separator)
    'What: Why?' → 'What Why'    (strip illegal chars)
    'CON'        → 'CON_'        (Windows reserved)

    The result is safe on Windows, macOS, and Linux.
    """
    if not title or not title.strip():
        return "untitled"

    # Strip characters illegal in filenames on any OS: / \ : * ? " < > |
    name = re.sub(r'[/\\:*?"<>|]', "", title)

    # Collapse multiple spaces, strip leading/trailing whitespace and dots
    name = re.sub(r"\s+", " ", name).strip().strip(".")

    # Handle Windows reserved device names
    base = name.split(".")[0].upper()
    if base in _WINDOWS_RESERVED:
        name = name + "_"

    # Truncate to safe length
    if len(name) > _MAX_FILENAME_LEN:
        name = name[:_MAX_FILENAME_LEN].rstrip()

    return name or "untitled"


class VaultWriter:
    """Creates and updates markdown files in the vault directory."""

    # ── Recent API-write tracking (for VaultEditWatcher) ──
    # Shared class-level dict so any writer instance is visible to the watcher.
    # Maps absolute_path_str → (mtime_after_write, expiry_ts).
    #
    # IMPORTANT (2026-06-29 fix): the "is this our write?" decision is
    # mtime-EQUALITY, NOT recency. A file whose on-disk mtime is unchanged
    # since our last write cannot have been hand-edited, no matter how much
    # wall-clock time has passed. The `expiry_ts` is purely a memory-cleanup
    # bound — it never gates classification.
    #
    # The previous design gated the mtime check behind a 30s TTL. Because the
    # VaultEditWatcher polls every 30s AND a full scan can take minutes on a
    # large vault, the stamp routinely expired before the watcher reached the
    # freshly-written file — so the agent's own pipeline writes (ingest,
    # compile, consolidate) were misclassified as "User hand-edited a wiki
    # article". That false signal then fed deep-dream consolidation as a
    # fabricated "hands-on correction" user pattern. Decoupling the match
    # from the TTL kills the entire false-positive class.
    _recent_writes: dict[str, tuple[float, float]] = {}
    # Retention window for cleanup ordering only — NOT a classification gate.
    # Generous enough to comfortably outlive one watcher poll + slow scan.
    _RECENT_WRITE_TTL: float = 600.0
    # Hard cap so a bulk recompile/ingest of thousands of articles can't grow
    # the map without bound. Far above any single batch we write.
    _RECENT_WRITE_MAX: int = 4000

    @classmethod
    def was_recently_written(cls, abs_path: str, current_mtime: float) -> bool:
        """Return True iff this exact path+mtime was produced by a VaultWriter write.

        The test is mtime-equality, NOT recency: if the on-disk mtime matches
        what we stamped on our last write, the file has not been touched since,
        so it IS our write regardless of how long ago that was. A mtime that
        differs from our stamp means something edited the file after us — that
        is the genuine manual-edit signal the VaultEditWatcher looks for.

        The watcher only consults this method when a file's mtime has INCREASED
        past its last-known value (i.e. immediately after a fresh write that
        just re-stamped the entry), so retaining matched entries indefinitely
        until the cleanup cap evicts them never changes a classification.
        """
        entry = cls._recent_writes.get(abs_path)
        if not entry:
            return False
        stamped_mtime, _expiry = entry
        # Allow small float drift (filesystem mtime resolution).
        return abs(stamped_mtime - current_mtime) < 1.0

    @classmethod
    def _stamp_recent_write(cls, abs_path: str, mtime: float) -> None:
        """Record that VaultWriter just wrote this path at this mtime."""
        import time as _time
        now = _time.time()
        cls._recent_writes[abs_path] = (mtime, now + cls._RECENT_WRITE_TTL)
        # Opportunistic cleanup, purely to bound memory. Evict the
        # oldest-expiry entries (expired ones first, since they sort lowest)
        # until back under the cap. Safe because the watcher only reads an
        # entry on the single scan right after the write that created it.
        if len(cls._recent_writes) > cls._RECENT_WRITE_MAX:
            for k, _v in sorted(
                cls._recent_writes.items(), key=lambda kv: kv[1][1]
            ):
                if len(cls._recent_writes) <= cls._RECENT_WRITE_MAX:
                    break
                cls._recent_writes.pop(k, None)

    def __init__(self, vault_dir: Path, *, paths: VaultPaths | None = None) -> None:
        self._vault_dir = vault_dir
        self._paths = paths
        self._privacy_contract = None
        self._write_lock = threading.Lock()  # guards file I/O in write()/append()
        self._pipeline_mode = False  # when True, all writes skip versioning
        # NOTE: the scope-default trust_reason lives in the module-level
        # _trusted_reason_var CONTEXTVAR (G3 fix, 2026-07-19), not on the
        # instance — see _TrustedScopeContext. _pipeline_mode above still
        # carries the same instance-attribute race class (raw pokes from
        # kb/service.py), but its blast radius is versioning churn, not
        # write failure — tracked as a same-class follow-up.
        self._activity: object | None = None  # injected post-hoc — ActivityLogger
        self._scope_writes: object | None = None  # injected; ScopeWritesRecorder
        # P3.3 post-write delta lint — injected post-hoc so YAML knobs
        # (master switch / size cap / ignore prefixes) can live in
        # ``_meta/post-write-lint/config/lint.yaml`` per Rule 12. When
        # None the linter reads the deterministic _FALLBACK_CONFIG
        # (enabled=true, 2 MiB cap, history/archives/quarantine ignored).
        self._skill_loader: object | None = None
        # SQL-primary dual-write hook — a callable(relative_path) fired after
        # every successful write(). kb_service registers self.mirror_upsert_article
        # here via attach_article_sink so all wiki article writes mirror into
        # articles.db from one choke point. None = no mirroring (default).
        self._article_mirror_hook: object | None = None
        # SQL-primary journal/memory dual-write hook (Phase 4) — a
        # callable(relative_path) fired after every write() AND append() (journal
        # entries are mutated via append). attach_journal_sink registers it; the
        # hook self-guards (classify_journal_path returns None for non-journal/
        # memory paths) so firing on unrelated writes is a cheap no-op.
        self._journal_mirror_hook: object | None = None

    # ─────────────────────────────────────────────────────────────────
    # Runtime contract-bypass guard
    # ─────────────────────────────────────────────────────────────────
    #
    # Every write goes through `_check_authorization()` before any file
    # I/O happens. The guard makes Rule #3 (Contract is the law) true in
    # code, not just convention: a write inside a correlation scope MUST
    # be backed by a real contract decision, and internal/trusted writes
    # MUST declare the reason they're bypassing.
    #
    # Four-case decision table:
    #
    #   | correlation scope? | trust_reason? | contract_action? | result        |
    #   |-------------------|---------------|-------------------|---------------|
    #   | no                | any           | any               | ALLOW (log)   |
    #   | yes               | set           | ignored           | ALLOW (log)   |
    #   | yes               | unset         | unset             | BLOCK         |
    #   | yes               | unset         | set, authorized   | ALLOW (log)   |
    #   | yes               | unset         | set, unauthorized | BLOCK         |
    #
    # "No correlation scope" is the trusted-internal case: init, migrations,
    # daily cycle, memory consolidation, background workers. None of these
    # run inside a correlation_scope(), so the guard falls through.
    #
    # "Inside scope with trust_reason" is the legitimate-but-external case:
    # an API route or tool handler that's inside a correlation scope but
    # writes something the contract doesn't model (e.g., onboarding init
    # writes PROFILE.md before the contract even exists). These callers
    # document WHY they're bypassing via trust_reason, which lands in the
    # activity log for audit.
    #
    # Everything else must declare a contract_action and that action must
    # be in the authorized-actions set for the current scope (populated
    # by ContractEnforcer.check()). This closes the "plugin imports
    # VaultWriter directly" bypass from threat model §9.2.

    def _check_authorization(
        self,
        relative_path: str,
        contract_action: str | None,
        trust_reason: str | None,
    ) -> str:
        """Guard the write. Returns the short audit label for the write.

        Raises:
            ContractBypassError: if the guard rejects the write.
        """
        # Lazy imports — writer is imported very early at startup, before
        # the activity/security modules are fully wired.
        from agntspace.activity.decisions import (
            authorized_actions_snapshot,
            current_correlation_id,
        )
        from agntspace.security.middleware import ContractBypassError

        corr_id = current_correlation_id()

        # Case 1: No correlation scope → trusted internal write.
        # Covers init, migrations, daily cycle, memory consolidation,
        # heartbeat, background workers, tests. These paths run outside
        # any scope because they were never part of a user-initiated
        # correlation chain.
        if not corr_id:
            return "internal"

        # Apply a scope-level default trust_reason if the caller didn't
        # pass one. Services like KB ingest set this at the entry point
        # (via trusted_scope) so every writer.write() inside the batch
        # inherits it — avoids touching dozens of call sites while still
        # leaving an audit trail via the returned label. The explicit
        # caller value wins. Contextvar read (G3): each task/thread sees
        # only ITS OWN scope's reason, never a concurrent pipeline's.
        if not contract_action and not trust_reason:
            default = _trusted_reason_var.get()
            if default:
                trust_reason = default

        # Case 2: Explicit opt-out — inside a scope but the caller
        # declares it's legitimately bypassing because the write is
        # pre-contract (onboarding init, initial vault setup) or is
        # documented as trusted for a specific reason.
        if trust_reason:
            return f"trusted:{trust_reason}"

        # Case 3: Inside a scope with no contract_action — bypass.
        if not contract_action:
            authorized = authorized_actions_snapshot()
            # Emit a high-importance security_violation event before
            # raising so the user sees it in the next agent turn.
            self._emit_security_violation(
                relative_path, None, authorized, corr_id,
            )
            raise ContractBypassError(
                path=relative_path,
                attempted_action=None,
                authorized=authorized,
                correlation_id=corr_id,
            )

        # Case 4: Inside a scope with a declared contract_action — verify
        # it was authorized by the ContractEnforcer in this same scope.
        authorized = authorized_actions_snapshot()
        if contract_action not in authorized:
            self._emit_security_violation(
                relative_path, contract_action, authorized, corr_id,
            )
            raise ContractBypassError(
                path=relative_path,
                attempted_action=contract_action,
                authorized=authorized,
                correlation_id=corr_id,
            )

        return f"authorized:{contract_action}"

    def _emit_security_violation(
        self,
        path: str,
        attempted_action: str | None,
        authorized: frozenset[str],
        corr_id: str,
    ) -> None:
        """Emit a high-importance activity event for a contract bypass attempt."""
        if self._activity and hasattr(self._activity, "log"):
            try:
                self._activity.log(  # type: ignore[attr-defined]
                    "contract",
                    "security_violation",
                    f"vault write bypass: {path}",
                    {
                        "path": path,
                        "attempted_action": attempted_action,
                        "authorized_in_scope": sorted(authorized),
                        "correlation_id": corr_id,
                    },
                    importance="high",
                )
            except Exception:
                log.exception("failed to emit security_violation event")

    def _enforce_authorship(
        self, relative_path: str, existing_text: str, trust_reason: str | None,
    ) -> None:
        """§9.17 — refuse an agent overwrite of an ``author: user`` file (Rule #4).

        Called on OVERWRITE only (a new file cannot clobber a user file). Fires
        only in the ``_USER_AUTHORED_TREES`` (where author:user is the enforced
        "agent never writes" convention — NOT mixed trees like ``knowledge/``
        where the agent legitimately maintains author:user files). Within those
        trees, allows the write iff it is user-driven: a journal-service
        user-write ``trust_reason``, or an ``http-*`` correlation scope (agent
        writes run under ``chat-*``/``daily-*``/no scope, never ``http-*``).
        Anything else is the agent overwriting a user file — refuse and log.
        """
        normalized = relative_path.replace("\\", "/")
        if not normalized.startswith(_USER_AUTHORED_TREES):
            return  # not a user-owned tree — author:user here is loose metadata
        if _declared_author(existing_text) != "user":
            return  # not a user file — nothing to protect
        if trust_reason in _USER_WRITE_TRUST_REASONS:
            return  # explicit user-write from the journal service
        from agntspace.activity.decisions import current_correlation_id

        cid = current_correlation_id()
        if cid and cid.startswith("http-"):
            return  # a direct user API edit
        self._emit_authorship_violation(relative_path, cid)
        raise UserFileOverwriteError(path=relative_path, correlation_id=cid)

    def _emit_authorship_violation(self, path: str, corr_id: str | None) -> None:
        """High-importance activity event for a blocked user-file overwrite."""
        if self._activity and hasattr(self._activity, "log"):
            try:
                self._activity.log(  # type: ignore[attr-defined]
                    "security",
                    "authorship_violation",
                    f"blocked agent overwrite of user-authored file: {path}",
                    {"path": path, "correlation_id": corr_id, "rule": "Rule #4"},
                    importance="high",
                )
            except Exception:
                log.exception("failed to emit authorship_violation event")

    def bind_privacy(self, contract) -> None:
        """Ordinary writes must not replace private data or create fresh history copies."""
        self._privacy_contract = contract

    def _resolve(self, relative_path: str) -> Path:
        """Resolve a logical vault path to a physical path.

        BOTH branches confine to the vault — see ``VaultReader._resolve``
        for the full rationale. The write side is the sharper half: a fresh
        ``VaultWriter(settings.vault_dir)`` (no ``paths=``) is a live pattern
        in the route layer, and ``PUT /api/skills/{name}/files/{file_path}``
        interpolates a request-supplied path straight into it. Starlette
        passes percent-encoded ``..`` through ``{file_path:path}`` decoded
        (verified 2026-07-25), so the bare join was a reachable
        arbitrary-WRITE primitive, not a theoretical one.
        """
        contract = self._privacy_contract
        from agntspace.security.vault_privacy import reserved_private
        if reserved_private(relative_path) or (
            contract is not None and contract.is_strictly_private(relative_path)
        ):
            raise PermissionError("Strictly private Vault path. The private reader is read-only.")
        if self._paths:
            return self._paths.resolve(relative_path)
        return confine(self._vault_dir / relative_path, self._vault_dir)

    def pipeline(self) -> _PipelineContext:
        """Context manager to suppress versioning during pipeline operations.

        Usage:
            with writer.pipeline():
                writer.write(...)  # no versioning
                writer.append(...)  # no versioning
        """
        return _PipelineContext(self)

    def trusted_scope(self, reason: str) -> _TrustedScopeContext:
        """Context manager that sets a default `trust_reason` for every
        write inside the `with` block.

        Exists so batch operations — KB ingest, daily cycle, memory
        consolidation — can declare ONCE that every write inside them is
        trusted (with a documented reason), instead of threading a
        `trust_reason=...` kwarg through dozens of internal call sites.
        The explicit caller value still wins if a specific call passes
        its own `contract_action` or `trust_reason`.

        Usage:
            with writer.trusted_scope("kb_ingest_pipeline"):
                for file in files:
                    writer.write(...)  # inherits trust_reason
                    other.do_work()    # any nested writer call also inherits

        Not re-entrant safe for different reasons: nesting the same
        writer in two trusted_scope blocks stacks the reasons; the inner
        wins, then the outer is restored on exit. That's intended.
        """
        return _TrustedScopeContext(self, reason)

    def write(
        self, relative_path: str, content: str, metadata: dict | None = None,
        versioned: bool = True, *, contract_action: str | None = None,
        trust_reason: str | None = None,
    ) -> Path:
        from agntspace.vault.article_guard import article_lock, check_article, load_rules, wiki_root

        self._check_authorization(relative_path, contract_action, trust_reason)
        path = self._resolve(relative_path)
        with article_lock(path):
            if wiki_root(path) is not None:
                text = frontmatter.dumps(frontmatter.Post(content, **metadata)) if metadata else content
                check_article(path, text, load_rules(getattr(self, "_skill_loader", None), path=path))
            return self._write_content(relative_path, content, metadata, versioned,
                                       contract_action=contract_action, trust_reason=trust_reason)

    def move_article(
        self, source: str, destination: str, content: str, metadata: dict | None = None,
        *, trust_reason: str,
    ) -> Path:
        """Move/rename an article without a duplicate window or overwriting a target."""
        from agntspace.vault.article_guard import article_lock, check_article, load_rules, wiki_root

        self._check_authorization(destination, None, trust_reason)
        src, dest = self._resolve(source), self._resolve(destination)
        if wiki_root(src) != wiki_root(dest) or wiki_root(src) is None:
            raise ValueError("Article moves must stay within one knowledge base")
        with article_lock(dest):
            if not src.is_file():
                raise FileNotFoundError(source)
            if dest != src and dest.exists():
                raise FileExistsError(destination)
            text = frontmatter.dumps(frontmatter.Post(content, **metadata)) if metadata else content
            check_article(dest, text, load_rules(getattr(self, "_skill_loader", None), path=dest), previous=src.resolve())
            result = self._write_content(destination, content, metadata, trust_reason=trust_reason)
            if src != dest:
                src.unlink()
            return result

    def _write_content(
        self,
        relative_path: str,
        content: str,
        metadata: dict | None = None,
        versioned: bool = True,
        *,
        contract_action: str | None = None,
        trust_reason: str | None = None,
    ) -> Path:
        """Write a vault file. Creates parent directories if needed.

        versioned=True (default): saves previous version to .history/ if file
        is in a versioned directory (knowledge/wiki/) and content actually changed.
        versioned=False: skip versioning (for pipeline operations).
        Pipeline mode (via writer.pipeline() context) also suppresses versioning.

        contract_action: the contract action authorizing this write. Required
            when the call is inside a correlation scope (agent tool call,
            API request, workflow step). Must match an action that the
            ContractEnforcer has already `check()`ed in this scope.

        trust_reason: opt-out from the runtime guard for callers that are
            legitimately internal (init, migrations, daily cycle, memory
            consolidation) OR are inside a scope but write something the
            contract doesn't model (onboarding init, initial setup). Pass
            a short stable string — it's logged to activity for audit.

        Raises:
            ContractBypassError: if the call is inside a correlation scope
                and neither contract_action nor trust_reason is set, or if
                contract_action isn't in the scope's authorized set.
        """
        audit_label = self._check_authorization(
            relative_path, contract_action, trust_reason,
        )

        path = self._resolve(relative_path)

        # Serialize the would-be content ONCE — reused for the identical-skip
        # check below AND the actual write, so we never serialize twice.
        if metadata:
            new_text = frontmatter.dumps(frontmatter.Post(content, **metadata))
        else:
            new_text = content

        existed_before = path.is_file()

        # Identical-content skip — the anti-churn guard. A write whose
        # serialized bytes already match what is on disk is a NO-OP, and
        # performing it anyway is actively harmful: it bumps the file mtime
        # (which triggers a search reindex, a KB-graph incremental rebuild,
        # and a /recent resort — all three key off mtime), spawns a
        # .history / scope-snapshot version, and registers a phantom mutation
        # in the zero-effect counter — all for zero change. A
        # materialize/reconcile loop that re-emits an unchanged article every
        # heartbeat is exactly how the production vault piled up 21
        # byte-identical .history versions of a single digest in one day
        # (2026-07-02 vault audit). Byte-equality only: any real change, even
        # a single frontmatter field, still writes normally. Read failure
        # falls through to a normal overwrite — never suppress a real write.
        if existed_before:
            try:
                existing = path.read_text(encoding="utf-8")
            except OSError:
                existing = None
            if existing is not None:
                if existing == new_text:
                    return path
                # §9.17 authorship guard — refuse an agent overwrite of a
                # user-authored file. Reuses the read above (near-zero cost).
                self._enforce_authorship(relative_path, existing, trust_reason)

        # Scope snapshot BEFORE any mutation so we always capture the
        # pre-write state. Gated on having a correlation_id — cheap no-op
        # when outside a scope.
        scope_pre_hash: str | None = None
        scope_history_version: str | None = None
        try:
            from agntspace.activity.decisions import current_correlation_id
            cid = current_correlation_id() or ""
        except Exception:
            cid = ""
        if cid and self._scope_writes is not None:
            scope_pre_hash, scope_history_version = self._scope_snapshot(path, cid)

        with self._write_lock:
            path.parent.mkdir(parents=True, exist_ok=True)

            effective_versioned = versioned and not self._pipeline_mode
            if effective_versioned and path.is_file() and self._is_versionable(relative_path):
                self._save_version(path)

            path.write_text(new_text, encoding="utf-8", newline="")

        # Record this as a real mutation in the current skill scope (if any)
        # so Agent.invoke_skill can detect zero-effect runs and re-queue.
        try:
            from agntspace.activity.decisions import note_vault_write
            note_vault_write()
        except Exception:
            pass

        # Scope-write trail for turn-revert. Intentionally AFTER the
        # file write + note_vault_write so we only record successful
        # writes. Uses the pre-snapshot we captured at the top.
        if cid and self._scope_writes is not None:
            self._record_scope_write_if_any(
                relative_path, path, scope_pre_hash,
                scope_history_version, existed_before,
            )

        # Stamp as API-initiated so VaultEditWatcher ignores this change
        try:
            self._stamp_recent_write(str(path.resolve()), path.stat().st_mtime)
        except OSError:
            pass

        # Log vault write for observability. The audit_label exposes the
        # guard's decision (internal/trusted:<reason>/authorized:<action>)
        # so a future operator grepping activity logs can see exactly
        # which authorization path each write took.
        if self._activity and hasattr(self._activity, "log"):
            try:
                self._activity.log(
                    "system", "vault_write", relative_path,
                    {
                        "path": relative_path,
                        "size": len(content),
                        "versioned": effective_versioned,
                        "auth": audit_label,
                    },
                    importance="low",
                )
            except Exception:
                pass

        # P3.3 — post-write delta lint (Hermes-borrow). Syntax-check
        # the final content based on the file's extension. Bad output
        # (broken Python, malformed JSON, etc.) surfaces immediately
        # as a medium-importance ``tool_output_lint_failed`` activity
        # event so the agent's next turn sees it via the relationship
        # context. NEVER reverts the write — the broken file lands on
        # disk + the failure is visible; reverting would be a worse
        # failure mode.
        #
        # Strategy in ``_meta/post-write-lint/config/lint.yaml`` (Rule
        # 12); engine fail-opens on every error path so a broken
        # linter cannot break the write.
        try:
            from agntspace.vault.lint import run_post_write_lint
            run_post_write_lint(
                path=path,
                relative_path=relative_path,
                content=content if not metadata else None,
                skill_loader=getattr(self, "_skill_loader", None),
                activity_logger=self._activity,
            )
        except Exception:
            # Defense-in-depth: even an import error or unexpected
            # signature mismatch must NOT propagate.
            pass

        # SQL-primary dual-write (Phase 3): mirror wiki ARTICLE writes into
        # articles.db. The single choke point for incremental dual-write — fires
        # on EVERY write so the agent pipeline (ingest/compile/synthesize/
        # consolidate/decision-records) stays in sync, not just the manual CRUD
        # paths. kb_service registers the hook via attach_article_sink; the hook
        # self-guards (parse_article returns None for non-article paths), so
        # firing on journal/memory/index/library writes is a cheap no-op. Never
        # propagates — a mirror failure must not break the authoritative write.
        hook = getattr(self, "_article_mirror_hook", None)
        if hook is not None:
            try:
                hook(relative_path)
            except Exception:
                pass

        # SQL-primary dual-write (Phase 4): mirror journal/memory writes into
        # journal.db. Same choke-point discipline as the article hook above — the
        # hook self-guards (classify_journal_path returns None for non-journal/
        # memory paths), so this is a cheap no-op on the vast majority of writes.
        # Never propagates.
        jhook = getattr(self, "_journal_mirror_hook", None)
        if jhook is not None:
            try:
                jhook(relative_path)
            except Exception:
                pass

        return path

    async def awrite(
        self,
        relative_path: str,
        content: str,
        metadata: dict | None = None,
        versioned: bool = True,
        *,
        contract_action: str | None = None,
        trust_reason: str | None = None,
    ) -> Path:
        """Async ``write()`` — runs the sync body in a worker thread so its
        disk I/O + mirror hooks can never block the event loop.

        The sync-write-on-loop fix (2026-07-13): a bare ``writer.write()``
        inside an ``async def`` serializes snapshot/version/file I/O and the
        articles.db/journal.db mirror hooks onto the loop; in bulk cascades
        (daily cycle, memory→wiki bridge, KB pipeline) the accumulated blocking
        froze heartbeats and wedged the scheduler. EVERY write call inside an
        async function should use this (or ``aappend``) instead.

        Semantics are identical to ``write()``: ``asyncio.to_thread`` copies
        the current ``contextvars`` context, so the correlation scope, the
        authorized-actions guard, and the ScopeMutations counter (a shared
        object mutated in place) all behave exactly as on the loop. The
        instance-level ``trusted_scope()``/``pipeline()`` state also applies —
        with the same already-documented caveat that it is per-writer, not
        per-context.
        """
        return await asyncio.to_thread(
            self.write,
            relative_path, content, metadata, versioned,
            contract_action=contract_action, trust_reason=trust_reason,
        )

    def write_bytes(
        self,
        relative_path: str,
        data: bytes,
        *,
        contract_action: str | None = None,
        trust_reason: str | None = None,
    ) -> Path:
        """Write a BINARY vault file (email attachments, downloaded assets).

        Exists because the vault is not only markdown: the Outlook add-in saves
        the PDF a contract arrived as, and that file has to reach the inbox the
        same way every other write does — through ``_check_authorization`` and
        ``_resolve``. The alternative that suggests itself, a bare
        ``path.write_bytes()`` next to the writer, silently bypasses BOTH the
        runtime contract guard and path confinement, which is exactly the class
        of hole threat-model §9.9 documents.

        Deliberately narrower than :meth:`write`, and each omission is a
        property of binary data rather than an oversight:

        - **No versioning / .history.** Diffing and reverting binaries is not
          something the history mechanism can do usefully, and binary targets
          (inbox drop-offs) are not in a versioned directory anyway.
        - **No post-write lint, no articles.db / journal.db mirror hooks.** All
          three parse text; a PDF is not a document they model.
        - **No authorship guard.** It classifies by reading frontmatter, which
          binary content does not have.
        - **No scope-write snapshot.** Turn-revert stores text hashes.

        Everything that protects the vault rather than interpreting the content
        is kept: authorization, confinement, the write lock, the
        identical-content skip, the mutation counter, and the recent-write stamp
        that keeps ``VaultEditWatcher`` from treating our own write as a manual
        user edit.
        """
        from agntspace.vault.article_guard import wiki_root

        if wiki_root(self._resolve(relative_path)) is not None:
            return self.write(relative_path, data.decode("utf-8-sig"),
                              contract_action=contract_action, trust_reason=trust_reason)

        audit_label = self._check_authorization(
            relative_path, contract_action, trust_reason,
        )

        path = self._resolve(relative_path)

        # Identical-content skip, same anti-churn reasoning as write(): an
        # unchanged rewrite still bumps mtime, which costs a search reindex and
        # a graph rebuild for zero change.
        if path.is_file():
            try:
                if path.read_bytes() == data:
                    return path
            except OSError:
                pass  # unreadable → fall through to a normal overwrite

        with self._write_lock:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

        try:
            from agntspace.activity.decisions import note_vault_write
            note_vault_write()
        except Exception:
            pass

        try:
            self._stamp_recent_write(str(path.resolve()), path.stat().st_mtime)
        except OSError:
            pass

        if self._activity and hasattr(self._activity, "log"):
            try:
                self._activity.log(
                    "system", "vault_write", relative_path,
                    {
                        "path": relative_path,
                        "size": len(data),
                        "binary": True,
                        "versioned": False,
                        "auth": audit_label,
                    },
                    importance="low",
                )
            except Exception:
                pass

        return path

    async def awrite_bytes(
        self,
        relative_path: str,
        data: bytes,
        *,
        contract_action: str | None = None,
        trust_reason: str | None = None,
    ) -> Path:
        """Async ``write_bytes()`` — see ``awrite`` for rationale + semantics."""
        return await asyncio.to_thread(
            self.write_bytes,
            relative_path, data,
            contract_action=contract_action, trust_reason=trust_reason,
        )

    def authorize_stream(
        self,
        relative_path: str,
        *,
        contract_action: str | None = None,
        trust_reason: str | None = None,
    ) -> Path:
        """Authorize and confine a file the CALLER streams to disk (VID1-01:
        a screen recording can be gigabytes, so it cannot pass through
        :meth:`write_bytes` as one ``bytes``). Runs the same runtime contract
        guard and the same confinement as every other write and returns the
        physical path; the caller writes a temporary sibling and renames it
        into place, then calls :meth:`note_stream_written`."""
        self._check_authorization(relative_path, contract_action, trust_reason)
        path = self._resolve(relative_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def note_stream_written(self, relative_path: str, size: int) -> None:
        """The bookkeeping :meth:`write_bytes` does after a write: the mutation
        counter, the recent-write stamp (so ``VaultEditWatcher`` does not read
        our own file as a manual edit) and the low-importance write row."""
        path = self._resolve(relative_path)
        try:
            from agntspace.activity.decisions import note_vault_write
            note_vault_write()
        except Exception:
            pass
        try:
            self._stamp_recent_write(str(path.resolve()), path.stat().st_mtime)
        except OSError:
            pass
        if self._activity and hasattr(self._activity, "log"):
            try:
                self._activity.log("system", "vault_write", relative_path,
                                   {"path": relative_path, "size": int(size), "binary": True, "streamed": True},
                                   importance="low")
            except Exception:
                pass

    async def aappend(
        self,
        relative_path: str,
        text: str,
        versioned: bool = False,
        *,
        contract_action: str | None = None,
        trust_reason: str | None = None,
    ) -> None:
        """Async ``append()`` — see ``awrite`` for rationale + semantics."""
        await asyncio.to_thread(
            self.append,
            relative_path, text, versioned,
            contract_action=contract_action, trust_reason=trust_reason,
        )

    def append(
        self,
        relative_path: str,
        text: str,
        versioned: bool = False,
        *,
        contract_action: str | None = None,
        trust_reason: str | None = None,
    ) -> None:
        """Append text to an existing vault file.

        versioned defaults to False for append — appends are typically pipeline
        operations (compile enrichment markers). Set True for user-initiated appends.

        contract_action / trust_reason: see `write()` for semantics. Same
        runtime guard applies to appends as to full writes.
        """
        from agntspace.vault.article_guard import article_lock, wiki_root

        article_path = self._resolve(relative_path)
        if wiki_root(article_path) is not None:
            with article_lock(article_path):
                current = article_path.read_text(encoding="utf-8")
                self.write(relative_path, current + text, versioned=versioned,
                           contract_action=contract_action, trust_reason=trust_reason)
            return

        self._check_authorization(relative_path, contract_action, trust_reason)

        path = self._resolve(relative_path)
        if not path.is_file():
            raise FileNotFoundError(f"Vault file not found: {path}")

        # §9.17 authorship guard — refuse an agent append to a user-authored
        # file (append always targets an existing file). Journal files are
        # small, so reading to check the frontmatter author is cheap.
        try:
            existing_head = path.read_text(encoding="utf-8")
        except OSError:
            existing_head = ""
        if existing_head:
            self._enforce_authorship(relative_path, existing_head, trust_reason)

        # Scope snapshot BEFORE mutation — same pattern as write().
        # append always targets an existing file, so action is always 'modify'.
        scope_pre_hash: str | None = None
        scope_history_version: str | None = None
        try:
            from agntspace.activity.decisions import current_correlation_id
            cid = current_correlation_id() or ""
        except Exception:
            cid = ""
        if cid and self._scope_writes is not None:
            scope_pre_hash, scope_history_version = self._scope_snapshot(path, cid)

        with self._write_lock:
            effective_versioned = versioned and not self._pipeline_mode
            if effective_versioned and self._is_versionable(relative_path):
                self._save_version(path)

            with open(path, "a", encoding="utf-8") as f:
                f.write(text)

        # Record this as a real mutation in the current skill scope (if any)
        try:
            from agntspace.activity.decisions import note_vault_write
            note_vault_write()
        except Exception:
            pass

        # Scope-write trail — action='modify' (append always on existing file).
        if cid and self._scope_writes is not None:
            self._record_scope_write_if_any(
                relative_path, path, scope_pre_hash,
                scope_history_version, existed_before=True,
            )

        try:
            self._stamp_recent_write(str(path.resolve()), path.stat().st_mtime)
        except OSError:
            pass

        # P3.3 post-write lint — append path re-reads the FINAL file
        # content from disk (partial appends can't be linted, e.g.
        # appending one JSON array element to a valid array would
        # leave a syntactically-invalid intermediate state if read
        # before the full new array was written).
        try:
            from agntspace.vault.lint import run_post_write_lint
            run_post_write_lint(
                path=path,
                relative_path=relative_path,
                content=None,  # re-read from disk
                skill_loader=getattr(self, "_skill_loader", None),
                activity_logger=self._activity,
            )
        except Exception:
            pass

        # SQL-primary journal/memory dual-write (Phase 4) — fire on append too, so
        # timestamped journal lines (append_to_user / append_mood / …) mirror into
        # journal.db. The file holds the full new content post-append, so the
        # re-parse is faithful. Self-guards on non-journal/memory paths. Never
        # propagates.
        jhook = getattr(self, "_journal_mirror_hook", None)
        if jhook is not None:
            try:
                jhook(relative_path)
            except Exception:
                pass

    def _is_versionable(self, relative_path: str) -> bool:
        """Check if a file is in a versioned directory.

        knowledge/ versions wiki articles only (the original scope); the
        user-facing trees (§9.17) version every ``.md``. Internal/generated
        files (``_``/``.`` basenames) and the ``.history``/``.archives`` dirs
        themselves are never versioned (the latter prevents recursive growth).
        """
        normalized = relative_path.replace("\\", "/")
        if not normalized.endswith(".md"):
            return False
        basename = normalized.split("/")[-1]
        if basename.startswith(("_", ".")) or "/.archives/" in normalized or "/.history/" in normalized:
            return False
        # knowledge/: wiki articles only.
        for prefix in _VERSIONED_DIRS:
            if normalized.startswith(prefix) and "/wiki/" in normalized:
                return True
        # User-facing trees: version every .md so an overwrite is recoverable.
        return any(normalized.startswith(prefix) for prefix in _VERSIONED_TREES)

    def _save_version(self, path: Path) -> None:
        """Save current file content as a version in .history/.

        Only skips if content is identical to the last saved version (hash match).
        No size thresholds — every real change is versioned.
        """
        try:
            old_content = path.read_text(encoding="utf-8")
        except Exception:
            return

        if not old_content.strip():
            return

        history_dir = path.parent / ".history"
        old_hash = hashlib.md5(old_content.encode()).hexdigest()[:12]

        # Skip if identical to last version
        if history_dir.exists():
            existing = sorted(history_dir.glob(f"{path.stem}_*.md"), reverse=True)
            if existing:
                try:
                    last_hash = hashlib.md5(
                        existing[0].read_text(encoding="utf-8").encode()
                    ).hexdigest()[:12]
                    if old_hash == last_hash:
                        return
                except Exception:
                    pass

        history_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
        version_path = history_dir / f"{path.stem}_{timestamp}.md"
        version_path.write_text(old_content, encoding="utf-8")
        log.debug("Version saved: %s", version_path)

        # Keep only the most recent N versions per article.
        existing = sorted(history_dir.glob(f"{path.stem}_*.md"), reverse=True)
        for old_version in existing[_MAX_VERSIONS_PER_ARTICLE:]:
            try:
                old_version.unlink()
            except Exception:
                pass

    def _scope_snapshot(self, path: Path, correlation_id: str) -> tuple[str | None, str | None]:
        """Capture a pre-write snapshot for scope-revert.

        Returns ``(pre_hash, history_version_rel)``. Either may be None:

          - If the file doesn't exist yet: (None, None) — this is a
            'create' from the scope's perspective.
          - If it exists: hashes the current content, saves a copy into
            the file's ``.history/`` with a correlation-scoped filename,
            returns (hash, history_path_relative_to_vault).

        Unlike ``_save_version``, this fires on every write inside a
        correlation scope regardless of whether the file is in a
        "versioned directory" — revert has to cover the whole vault.

        Two bloat guards (added 2026-06-07 after a live vault accumulated
        4.4M unbounded scope snapshots — ~290x over the per-article cap):

          1. Recursion guard — never snapshot a file that already lives
             inside a ``.history`` dir, or each scoped write to a snapshot
             would spawn ``.history/.history`` nesting. ``_save_version``
             is already immune (``_is_versionable`` excludes ``/.history/``);
             this path was not.
          2. Cap enforcement — scope snapshots are pruned to the last
             ``_MAX_VERSIONS_PER_ARTICLE`` per stem on every write. The
             cap was previously only applied by ``_save_version``, which
             is skipped in pipeline mode — so pipeline writes (compile,
             cross-link, synthesize, reflect) dropped uncapped snapshots
             that nothing ever pruned. Pruning old scope snapshots is
             safe: scope-revert reports ``snapshot_missing`` and skips
             gracefully when the breadcrumb is gone.
        """
        # Recursion guard — a write target inside .history must not be
        # re-snapshotted into a nested .history.
        if ".history" in path.parts:
            return (None, None)

        try:
            if not path.is_file():
                return (None, None)
            old_content = path.read_text(encoding="utf-8")
        except Exception:
            return (None, None)

        pre_hash = hashlib.md5(old_content.encode("utf-8")).hexdigest()[:12]

        # Scope-tagged snapshot filename — short prefix + timestamp so
        # many scope writes to the same file don't collide and the file
        # is clearly distinguishable from regular ``_save_version`` entries.
        cid_tag = (correlation_id[:8] or "scope").replace("/", "_")
        timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
        history_dir = path.parent / ".history"
        try:
            history_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            return (pre_hash, None)

        snap_path = history_dir / f"{path.stem}_scope-{cid_tag}_{timestamp}.md"
        try:
            snap_path.write_text(old_content, encoding="utf-8")
        except OSError:
            return (pre_hash, None)

        # Cap scope snapshots per article. Glob matches ONLY scope
        # snapshots (``_scope-`` infix) so it never fights the regular
        # version cap in ``_save_version``. Best-effort: a failed unlink
        # never breaks the write that already succeeded.
        try:
            scope_snaps = sorted(
                history_dir.glob(f"{path.stem}_scope-*.md"), reverse=True
            )
            for stale in scope_snaps[_MAX_VERSIONS_PER_ARTICLE:]:
                try:
                    stale.unlink()
                except OSError:
                    pass
        except OSError:
            pass

        # Stored as vault-relative so revert is portable across vault moves.
        try:
            rel = snap_path.resolve().relative_to(self._vault_dir.resolve())
            return (pre_hash, str(rel).replace("\\", "/"))
        except ValueError:
            return (pre_hash, str(snap_path))

    def _record_scope_write_if_any(
        self,
        relative_path: str,
        path: Path,
        pre_hash: str | None,
        history_version: str | None,
        existed_before: bool,
    ) -> None:
        """Best-effort: record this write to scope_file_writes for later revert.

        No-ops when either the recorder isn't wired (tests, legacy init)
        or we're not inside a correlation scope. Never raises.
        """
        recorder = self._scope_writes
        if recorder is None:
            return
        try:
            from agntspace.activity.decisions import current_correlation_id
            correlation_id = current_correlation_id() or ""
        except Exception:
            correlation_id = ""
        if not correlation_id:
            return

        action = "modify" if existed_before else "create"
        try:
            post_content = path.read_text(encoding="utf-8") if path.is_file() else ""
            post_hash = hashlib.md5(post_content.encode("utf-8")).hexdigest()[:12] if post_content else None
        except Exception:
            post_hash = None

        try:
            recorder.record(
                correlation_id=correlation_id,
                path=relative_path.replace("\\", "/"),
                action=action,
                pre_hash=pre_hash,
                history_version=history_version,
                post_hash=post_hash,
            )
        except Exception:
            # Scope-recording must never break a write that already succeeded.
            log.debug("_record_scope_write_if_any failed", exc_info=True)

    def _visible_version(self, path: Path, version: str) -> bool:
        import re

        if not re.fullmatch(re.escape(path.stem) + r"_(?:scope-[^/\\]{1,8}_)?\d{8}T\d{6,12}\.md", version):
            return False
        candidate = path.parent / ".history" / version
        if candidate.resolve() != candidate or not candidate.is_file():
            return False
        logical = (self._paths.to_logical(candidate) if self._paths else
                   candidate.relative_to(self._vault_dir).as_posix())
        return not (self._privacy_contract and self._privacy_contract.is_strictly_private(logical))

    def list_versions(self, relative_path: str) -> list[dict]:
        """List version history for a file."""
        path = self._resolve(relative_path)
        history_dir = path.parent / ".history"
        if not history_dir.is_dir():
            return []

        versions = []
        for vf in sorted(history_dir.glob(f"{path.stem}_*.md"), reverse=True):
            if not self._visible_version(path, vf.name):
                continue
            parts = vf.stem.rsplit("_", 1)
            timestamp = parts[-1] if len(parts) >= 2 else ""
            versions.append({
                "version": vf.name,
                "timestamp": timestamp,
                "size": vf.stat().st_size,
                "path": self._paths.to_logical(vf) if self._paths else str(vf.relative_to(self._vault_dir)),
            })
        return versions

    def read_version(self, relative_path: str, version: str) -> str | None:
        """Read a specific version of a file."""
        path = self._resolve(relative_path)
        version_path = path.parent / ".history" / version
        if self._visible_version(path, version):
            return version_path.read_text(encoding="utf-8")
        return None


class _PipelineContext:
    """Context manager that suppresses versioning during pipeline operations."""

    def __init__(self, writer: VaultWriter) -> None:
        self._writer = writer

    def __enter__(self) -> VaultWriter:
        self._writer._pipeline_mode = True
        return self._writer

    def __exit__(self, *args: object) -> None:
        self._writer._pipeline_mode = False


class _TrustedScopeContext:
    """Context manager that sets a default trust_reason for every write
    inside the `with` block. Stackable — on exit, the previous reason
    (if any) is restored.

    CONTEXTVAR-BACKED (G3 root-cause fix, 2026-07-19). The original
    implementation stored the reason as an instance attribute on the
    (singleton) writer and documented the concurrency clash as
    "theoretical". The process split made it nightly reality: the daily
    reflection entered its trusted_scope, awaited an LLM call for
    minutes, and any OTHER background pipeline entering-and-exiting its
    own trusted_scope during that await restored ITS previous value —
    stomping the reflection's reason to None before the write landed
    (ContractBypassError every night at 22:00, 2026-07-09 → 07-18).
    A contextvar isolates each task's scope: token-based enter/exit is
    LIFO per context, concurrent tasks can't see (or clobber) each
    other's reason, and ``asyncio.to_thread`` / ``awrite`` worker
    threads inherit it via the context copy taken at call time.
    """

    def __init__(self, writer: VaultWriter, reason: str) -> None:
        self._writer = writer
        self._reason = reason
        self._token: contextvars.Token | None = None

    def __enter__(self) -> VaultWriter:
        self._token = _trusted_reason_var.set(self._reason)
        return self._writer

    def __exit__(self, *args: object) -> None:
        if self._token is not None:
            try:
                _trusted_reason_var.reset(self._token)
            except (LookupError, ValueError):
                # Token from another context (exotic teardown) — the
                # var is context-local, so there is nothing to leak.
                pass
            self._token = None
