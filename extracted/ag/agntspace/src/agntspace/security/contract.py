"""Contract enforcement: the law of the agent.

CONTRACT.md contains a YAML permissions block that is the single source of
truth for what the agent may and may not do. This module:

1. Parses the YAML block from CONTRACT.md
2. Provides a single check() function — every action goes through it
3. Re-reads CONTRACT.md on file change (no stale cache)
4. Default-deny: if an action isn't explicitly allowed, it's blocked
5. Logs every check to the audit trail

No hardcoded rules. Everything comes from CONTRACT.md.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

log = logging.getLogger(__name__)

# Sentinel for "not found in contract"
_NOT_FOUND = object()


@dataclass
class ActionResult:
    """Result of checking an action against the contract."""

    action: str
    allowed: bool
    requires_confirmation: bool = False
    reason: str = ""


@dataclass
class ContractRules:
    """Parsed contract permissions."""

    default: str = "deny"  # "deny" | "allow"
    allow: set[str] = field(default_factory=set)
    confirm: set[str] = field(default_factory=set)
    block: set[str] = field(default_factory=set)
    overrides: dict[str, str] = field(default_factory=dict)
    gated_dirs: list[str] = field(default_factory=list)
    proactivity: str = "advisor"
    privacy_mode: str = "cloud"
    coaching: bool = True
    autopilot: bool = False


class ContractEnforcer:
    """Parses CONTRACT.md and enforces permissions on every agent action.

    Usage:
        enforcer = ContractEnforcer(vault_dir)
        result = enforcer.check("send_email")
        if not result.allowed:
            raise PermissionError(result.reason)
        if result.requires_confirmation:
            # ask user first
    """

    def __init__(self, vault_dir: Path, audit_fn=None, *, paths=None) -> None:  # noqa: ANN001
        self._vault_dir = vault_dir
        self._paths = paths
        if paths:
            identity_path = paths.resolve("system/identity/CONTRACT.md")
        else:
            identity_path = vault_dir / "system" / "identity" / "CONTRACT.md"
        if identity_path.exists():
            self._contract_path = identity_path
        elif (vault_dir / "identity" / "CONTRACT.md").exists():
            self._contract_path = vault_dir / "identity" / "CONTRACT.md"
        else:
            self._contract_path = vault_dir / "CONTRACT.md"
        self._rules: ContractRules | None = None
        self._last_mtime: float = 0
        self._audit_fn = audit_fn  # optional: audit_trail.log_action

    @property
    def rules(self) -> ContractRules:
        """Get current rules, re-parsing if the file changed."""
        self._ensure_fresh()
        if self._rules is None:
            return ContractRules()
        return self._rules

    def check(self, action: str, integration: str | None = None) -> ActionResult:
        """Check if an action is permitted under the current contract.

        This is THE enforcement point. Every action in the system must
        call this before executing.

        Args:
            action: The action identifier (e.g., "send_email", "read_inbox")
            integration: Optional integration name for per-integration overrides

        Returns:
            ActionResult with allowed, requires_confirmation, and reason.
        """
        rules = self.rules

        # 1. Explicit block — ABSOLUTE. A per-integration override may narrow
        #    (block_all / confirm_all) or lift a confirmation (allow_send); it
        #    can never lift a block. Until 2026-09-02 the override ran FIRST
        #    and never marked the scope authorized — a governance hole that
        #    stayed latent only because no caller passed ``integration=``.
        if action in rules.block:
            result = ActionResult(
                action=action, allowed=False,
                reason=f"Blocked by contract: {action}",
            )
            self._audit(action, integration, result)
            self._log_block(action, integration, result)
            return result

        # 2. Per-integration override (None = the override has no opinion on
        #    this action; fall through to the tiers).
        if integration and integration in rules.overrides:
            override = rules.overrides[integration]
            result = self._apply_override(action, integration, override)
            if result is not None:
                self._audit(action, integration, result)
                if result.allowed:
                    self._mark_authorized(action)
                else:
                    self._log_block(action, integration, result)
                return result

        # 3. Check explicit allow
        if action in rules.allow:
            result = ActionResult(action=action, allowed=True)
            self._audit(action, integration, result)
            self._mark_authorized(action)
            return result

        # 4. Check requires confirmation
        if action in rules.confirm:
            result = ActionResult(
                action=action, allowed=True,
                requires_confirmation=True,
                reason=f"Requires confirmation: {action}",
            )
            self._audit(action, integration, result)
            self._mark_authorized(action)
            return result

        # 5. Default policy
        if rules.default == "allow":
            result = ActionResult(action=action, allowed=True)
        else:
            # Default-deny: unknown action is blocked
            result = ActionResult(
                action=action, allowed=False,
                reason=f"Not permitted by contract (default-deny): {action}",
            )

        self._audit(action, integration, result)
        if not result.allowed:
            self._log_block(action, integration, result)

        # Record allowed actions in the current correlation scope's
        # authorized set — the VaultWriter runtime guard reads this to
        # verify that a write is backed by a real contract decision.
        if result.allowed:
            self._mark_authorized(action)

        return result

    def _mark_authorized(self, action: str) -> None:
        """Record an allowed action in the correlation scope's authorized set.

        Import lazily to avoid a hard dependency cycle between
        security.contract and activity.decisions (contract is imported
        very early at startup before activity is wired).
        """
        try:
            from agntspace.activity.decisions import mark_action_authorized
            mark_action_authorized(action)
        except Exception:
            log.debug("mark_action_authorized skipped (decisions unavailable)", exc_info=True)

    def _log_block(self, action: str, integration: str | None, result: object) -> None:
        """Log contract blocks to activity logger."""
        if hasattr(self, "_activity") and self._activity:
            try:
                self._activity.log("contract", "blocked",
                                   f"'{action}'" + (f" for {integration}" if integration else ""),
                                   {"action": action, "integration": integration,
                                    "reason": getattr(result, "reason", "")},
                                   importance="high")
            except Exception:
                pass

    def _gate_path(self, path: str) -> str:
        """``path`` as the gated-folder gate compares it: the LOGICAL vault
        path of the file it leads to.

        The gate was a plain string prefix test on the path as written
        (2026-11-10). The reader then resolved that same string, and a
        different string can lead to the same file: ``../agntspace-journal/
        user/x.md``, ``memory/../../agntspace-journal/user/x.md`` and
        the same path written with backslashes all open a journal file while none of them
        starts with ``journal/``. So the one hard gate (``read_vault_file``)
        could be walked around by spelling the path differently.

        With a :class:`VaultPaths` the path is resolved the way the reader
        resolves it and mapped back to its logical form. Without one, or when
        it cannot be resolved (it leaves the vault: the reader refuses it
        too), separators, ``.``, ``..`` and doubled slashes are normalised.
        """
        import os
        import posixpath

        text = str(path or "").replace("\\", "/").strip()
        if not text:
            return ""
        paths = self._paths
        if paths is not None:
            try:
                physical = paths.resolve(text)
                logical = paths.to_logical(Path(os.path.normpath(str(physical))))
                # A folder's own name maps back as "projects/."; normalise so
                # a folder compares equal to itself.
                text = posixpath.normpath(str(logical).replace("\\", "/"))
            except Exception:
                text = posixpath.normpath(text)
        else:
            text = posixpath.normpath(text)
        if text == ".":
            return ""
        while text.startswith("./"):
            text = text[2:]
        return text

    def _gated_dir_of(self, path: str) -> str | None:
        """The gated folder ``path`` is under, or None. The ONE comparison
        both gates use. A folder written with a trailing slash still matches
        (``journal/`` used to become ``journal//`` and match nothing)."""
        target = self._gate_path(path)
        if not target:
            return None
        for gated_dir in self.rules.gated_dirs:
            folder = str(gated_dir or "").replace("\\", "/").strip().strip("/")
            if folder and (target == folder or target.startswith(f"{folder}/")):
                return folder
        return None

    def check_vault_access(self, path: str) -> ActionResult:
        """Check if accessing a vault path is allowed (cloud LLM gate)."""
        rules = self.rules
        if rules.privacy_mode == "local":
            return ActionResult(action="vault_access", allowed=True)

        gated_dir = self._gated_dir_of(path)
        if gated_dir is not None:
            return ActionResult(
                action="vault_access", allowed=True,
                requires_confirmation=True,
                reason=f"Gated directory: {gated_dir}/ requires confirmation before cloud LLM",
            )
        return ActionResult(action="vault_access", allowed=True)

    def is_gated_for_cloud(self, path: str) -> bool:
        """True when ``path``'s content must be kept OUT of cloud-LLM context.

        This is the enforcement gate for gated directories (``[gated_dirs]`` in
        CONTRACT.md). Until 2026-07-16 the whole feature was a promise the
        system never kept: gated content flowed to the cloud LLM through the
        ``# Relevant Memories`` auto-injection and the ``read_vault_file`` tool
        with no gate — ``check_vault_access`` (which this wraps, giving it its
        first production caller) had zero callers, so the "confirm before cloud"
        contract was advisory text the model could ignore.

        Owner decision 2026-07-16: **enforce by exclusion**. In cloud mode,
        content under a gated dir is EXCLUDED from cloud-LLM context entirely
        (not confirmed — there is no user present during background injection).
        In local mode nothing is gated (``check_vault_access`` early-returns),
        so this is a no-op and the agent uses everything.

        A single gate so every call site agrees; ``path`` is a vault logical
        path (``finance/2026-01/receipt.md``) matched against the gated-dir
        prefixes exactly as ``check_vault_access`` does. Empty path ⇒ not gated
        (nothing to protect).
        """
        if not path:
            return False
        return self.check_vault_access(path).requires_confirmation

    def gated_folder_touching(self, folder: str) -> str | None:
        """The gated folder that TOUCHES ``folder``, or None: ``folder`` lies
        inside it, or it lies inside ``folder``. Whatever the privacy mode.

        ``_gated_dir_of`` answers "is this file gated". A source that reads a
        whole folder (the task list reads all of ``projects``) needs the
        other direction too: gating ``projects/acme`` gates part of what the
        task list returns."""
        inside = self._gated_dir_of(folder)
        if inside is not None:
            return inside
        # A bare folder name comes back as "projects/".
        target = self._gate_path(folder).strip("/")
        if not target:
            return None
        for gated_dir in self.rules.gated_dirs:
            gated = str(gated_dir or "").replace("\\", "/").strip().strip("/")
            if gated and gated.startswith(f"{target}/"):
                return gated
        return None

    def gated_folder_for_cloud(self, folder: str) -> str | None:
        """The gated folder that keeps a source reading ``folder`` from a
        cloud model, or None. None in local mode, like ``is_gated_for_cloud``.

        For sources that take no file path (a service-backed tool, a prompt
        block); see ``security/gated_sources.py``."""
        if not folder or self.rules.privacy_mode == "local":
            return None
        return self.gated_folder_touching(folder)

    def is_under_gated_dir(self, path: str) -> bool:
        """True when ``path`` is under a gated directory — REGARDLESS of
        privacy_mode. This is the **mode-independent** sibling of
        ``is_gated_for_cloud`` (which is a no-op in local mode).

        Used to TAG content at CAPTURE time (e.g. a knowledge-graph triple's
        ``source_gated`` flag, set during ingest which may run in local mode)
        so the mode-dependent query-time gate can exclude it later in cloud
        mode. Threat-model §9.12: a fact extracted from a gated file carries no
        gate-able path in retrieval, so it is tagged at the source instead.
        Pure prefix match, same as ``check_vault_access``; empty path ⇒ False.
        """
        if not path:
            return False
        return self._gated_dir_of(path) is not None

    # check_proactivity — DELETED 2026-07-16. Zero callers since it was written.
    #
    # It was a SECOND proactivity gate, duplicating the one Rule 18 centralizes
    # in trust/service.py (`max(global_proactivity, domain_trust)`), and it had
    # already drifted: its routine set was hardcoded here as
    # {"journal_write", "log_observation", "heartbeat", "daily_briefing"} while
    # the live list is `routine_actions` in the trust skill's domains.yaml
    # (Rule 12 — strategy lives in YAML). Two gates that disagree is strictly
    # worse than one, and a dead one that disagrees is a trap for whoever wires
    # it next believing it is the real rule.
    #
    # Autopilot — the feature that most looked like it wanted this — went the
    # other way on purpose: it raises `global_proactivity` and feeds the SAME
    # gate. See automation/autopilot.py.

    def reload(self) -> ContractRules:
        """Force re-parse of CONTRACT.md."""
        self._rules = self._parse()
        return self._rules

    # ---- Internal ----

    def _ensure_fresh(self) -> None:
        """Re-parse if CONTRACT.md was modified since last read."""
        if not self._contract_path.exists():
            if self._rules is None:
                self._rules = ContractRules()
            return

        mtime = self._contract_path.stat().st_mtime
        if mtime != self._last_mtime:
            self._rules = self._parse()
            self._last_mtime = mtime
            log.info("Contract reloaded from %s", self._contract_path)

    def _parse(self) -> ContractRules:
        """Parse CONTRACT.md — extract YAML permissions block."""
        if not self._contract_path.exists():
            log.warning("CONTRACT.md not found — using default-deny")
            return ContractRules()

        content = self._contract_path.read_text(encoding="utf-8")
        rules = ContractRules()

        # Extract YAML block from markdown (```yaml ... ```)
        yaml_block = self._extract_yaml(content)
        if yaml_block:
            try:
                data = yaml.safe_load(yaml_block)
                if isinstance(data, dict):
                    rules.default = data.get("default") or "deny"
                    rules.allow = set(data.get("allow") or [])
                    rules.confirm = set(data.get("confirm") or [])
                    rules.block = set(data.get("block") or [])
                    rules.overrides = data.get("overrides") or {}
                    rules.gated_dirs = data.get("gated_dirs") or []
            except yaml.YAMLError:
                log.error("Failed to parse YAML permissions in CONTRACT.md")

        # Parse YAML frontmatter (between --- markers) for proactivity/privacy
        frontmatter: dict = {}
        fm_match = re.match(r"^---\s*\n(.*?)\n---", content, flags=re.DOTALL)
        if fm_match:
            try:
                frontmatter = yaml.safe_load(fm_match.group(1)) or {}
            except yaml.YAMLError:
                pass

        # Also parse markdown sections for proactivity, privacy, etc.
        # Frontmatter `proactivity:` wins (supports "custom" + named tiers).
        # Falls back to scanning markdown body for named tiers.
        lower = content.lower()

        fm_proactivity = frontmatter.get("proactivity")
        if fm_proactivity and fm_proactivity in ("observer", "advisor", "assistant", "partner", "custom"):
            rules.proactivity = fm_proactivity
        else:
            for tier in ("observer", "advisor", "assistant", "partner"):
                if re.search(rf"proactivity.*?:\s*\**{tier}\**", lower):
                    rules.proactivity = tier
                    break

        mode_match = re.search(r"\*\*mode\*\*:\s*(\w+)", lower)
        if mode_match:
            parsed_mode = mode_match.group(1)
            if parsed_mode in ("cloud", "local"):
                rules.privacy_mode = parsed_mode

        if re.search(r"coaching:\s*off", lower):
            rules.coaching = False

        # Autopilot permission — the `## Autopilot` section's `**Mode**` field.
        #
        # Parsed SECTION-SCOPED, because the old document-wide
        # `autopilot.*:\s*on` could never fire on the contract we actually
        # ship: `.` does not cross newlines, and the format puts `## Autopilot`
        # and `**Mode**: on` on separate lines. It returned False for BOTH
        # on and off (verified 2026-07-16) — invisible while nothing read
        # `rules.autopilot`, but it made the field unusable the moment
        # something did.
        #
        # Section-scoped rather than another document-wide `**mode**:` search
        # because there are TWO Mode fields — privacy's (`cloud|local`, under
        # "How the Agent Operates") and this one. A global search would return
        # whichever came first in the file.
        _auto = re.search(
            r"^##\s*autopilot\s*$(.*?)(?=^##\s|\Z)", lower, re.MULTILINE | re.DOTALL,
        )
        if _auto:
            _mode = re.search(r"\*\*mode\*\*:\s*(\w+)", _auto.group(1))
            if _mode and _mode.group(1) == "on":
                rules.autopilot = True
        elif re.search(r"autopilot.*:\s*on", lower):
            # Back-compat for a hand-written one-liner (`Autopilot: on`) in a
            # contract with no `## Autopilot` section.
            rules.autopilot = True

        log.info(
            "Contract parsed: default=%s, allow=%d, confirm=%d, block=%d, "
            "overrides=%d, proactivity=%s, privacy=%s",
            rules.default, len(rules.allow), len(rules.confirm),
            len(rules.block), len(rules.overrides),
            rules.proactivity, rules.privacy_mode,
        )
        return rules

    @staticmethod
    def _extract_yaml(content: str) -> str | None:
        """Extract the first ```yaml ... ``` block from markdown."""
        match = re.search(r"```yaml\s*\n(.*?)```", content, re.DOTALL)
        if match:
            return match.group(1)
        return None

    def _apply_override(self, action: str, integration: str, override: str) -> ActionResult | None:
        """Apply a per-integration override. ``block_all`` and ``confirm_all``
        narrow any action; ``allow_send`` lifts the confirmation of an action
        that is in the allow or confirm tier and has NO opinion (None) on an
        action the contract never granted — default-deny still decides.
        The block tier is checked before this is ever called."""
        if override == "block_all":
            return ActionResult(
                action=action, allowed=False,
                reason=f"Integration '{integration}' is blocked by contract override",
            )
        if override == "allow_send":
            rules = self.rules
            if action in rules.allow or action in rules.confirm:
                return ActionResult(action=action, allowed=True)
            return None
        if override == "confirm_all":
            return ActionResult(
                action=action, allowed=True,
                requires_confirmation=True,
                reason=f"Integration '{integration}' requires confirmation",
            )
        # Unknown override — default deny
        return ActionResult(
            action=action, allowed=False,
            reason=f"Unknown override '{override}' for {integration}",
        )

    def _audit(self, action: str, integration: str | None, result: ActionResult) -> None:
        """Log the contract check to audit trail."""
        if self._audit_fn:
            status = "allowed" if result.allowed else "blocked"
            if result.requires_confirmation:
                status = "needs_confirmation"
            self._audit_fn(
                action=f"contract_check:{action}",
                target=integration or "",
                approved=status,
            )
