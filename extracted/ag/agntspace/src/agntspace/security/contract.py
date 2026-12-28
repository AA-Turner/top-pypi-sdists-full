"""Contract enforcement: the law of the agent.

CONTRACT.md contains a YAML permissions block that is the single source of
truth for what the agent may and may not do. This module:

1. Parses the YAML block from CONTRACT.md
2. Provides a single check() function — every action goes through it
3. Re-reads CONTRACT.md on file change (no stale cache)
4. Default-deny: if an action isn't explicitly allowed, it's blocked
5. Logs every check to the audit trail

Editable rules come from CONTRACT.md. The reserved private root is never downgraded.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from agntspace.security.vault_privacy import (
    PRIVATE_ROOT,
    STRICT,
    match,
    policy_paths,
    reserved_private,
)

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
    strictly_private_dirs: list[str] = field(default_factory=list)
    private_root_present: bool = False
    privacy_invalid: bool = False

    def evaluate(self, action: str, integration: str | None = None) -> ActionResult:
        """Describe a permission on this snapshot. Only ContractEnforcer.check authorizes actions."""
        # An explicit block is absolute, even when an integration lifts confirmation.
        if action in self.block:
            return ActionResult(action=action, allowed=False, reason=f"Blocked by contract: {action}")

        if integration and integration in self.overrides:
            result = self._apply_override(action, integration, self.overrides[integration])
            if result is not None:
                return result

        if action in self.allow:
            return ActionResult(action=action, allowed=True)
        if action in self.confirm:
            return ActionResult(
                action=action, allowed=True, requires_confirmation=True,
                reason=f"Requires confirmation: {action}",
            )
        if self.default == "allow":
            return ActionResult(action=action, allowed=True)
        return ActionResult(
            action=action, allowed=False,
            reason=f"Not permitted by contract (default-deny): {action}",
        )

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
            if action in self.allow or action in self.confirm:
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
        self._observed_policy_ns = 0
        self._finance_privacy = None
        self._private_root = (paths.root_dir if paths else vault_dir) / PRIVATE_ROOT
        self._private_root_seen = False
        self._audit_fn = audit_fn  # optional: audit_trail.log_action

    @property
    def rules(self) -> ContractRules:
        """Get current rules, re-parsing if the file changed."""
        self._ensure_fresh()
        if self._rules is None:
            return ContractRules()
        return self._rules

    def replay_after(self) -> str:
        """Old chat has no reliable source paths. Start model replay at this policy revision."""
        from datetime import UTC, datetime

        from agntspace.security.vault_privacy import strict_enabled

        if not strict_enabled(self.rules):
            return ""
        if self.rules.privacy_invalid or not self._last_mtime:
            return "9999"
        floor = max(self._last_mtime, self._observed_policy_ns)
        return datetime.fromtimestamp(floor / 1e9, UTC).isoformat(timespec="microseconds")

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
        result = self.rules.evaluate(action, integration)
        self._audit(action, integration, result)
        if result.allowed:
            # VaultWriter requires a real permission check in the current scope.
            self._mark_authorized(action)
        else:
            self._log_block(action, integration, result)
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
            # Browser and MCP tools may pass physical Vault-root paths.
            # Resolve them back through the same confined logical mapping.
            if Path(text).is_absolute():
                try:
                    location = Path(text).resolve()
                    if location.is_relative_to(paths.root_dir.resolve()):
                        return paths.to_logical(location).replace("\\", "/")
                except (OSError, ValueError):
                    pass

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

    def privacy_level(self, path: str) -> str | None:
        """Effective level of a single logical Vault file, independent of chat mode."""
        from agntspace.security.vault_privacy import PROTECTED
        if self.is_strictly_private(path):
            return STRICT
        return PROTECTED if match(self._gate_path(path), self.rules.gated_dirs) else None

    def bind_finance_privacy(self, privacy) -> None:
        self._finance_privacy = privacy

    def finance_privacy_revision(self):
        return self._finance_privacy.revision() if self._finance_privacy is not None else False

    def observe_private_root(self) -> None:
        """A current folder or a recorded receipt path activates historical filtering."""
        if not self._private_root_seen:
            import time
            self._private_root_seen = True
            self._observed_policy_ns = time.time_ns()
        if self._rules is not None:
            self._rules.private_root_present = True

    def is_strictly_private(self, path: str, *, tree: bool = False) -> bool:
        """Strict sources never enter normal chat, even in local mode."""
        rules = self.rules
        if rules.privacy_invalid:
            return True
        if reserved_private(path):
            return True
        logical = self._gate_path(path)
        if reserved_private(logical):
            return True
        strict = rules.strictly_private_dirs
        if rules.private_root_present:
            strict = [PRIVATE_ROOT, *strict]
        if not strict:
            return False
        if match(logical, strict, tree=tree) is not None:
            return True
        if self._finance_privacy is not None:
            # Historical, pre-rendered reports may include now-private transactions.
            from agntspace.security.vault_privacy import canonical
            logical = canonical(logical)
            if logical.startswith("finance/reports/") and self.is_strictly_private("finance", tree=True):
                return True
            return self._finance_privacy.linked(logical, tree)
        return False

    def _gated_dir_of(self, path: str) -> str | None:
        if self.is_strictly_private(path):
            return STRICT
        return match(self._gate_path(path), self.rules.gated_dirs)

    def check_vault_access(self, path: str) -> ActionResult:
        """Check if accessing a vault path is allowed (cloud LLM gate)."""
        rules = self.rules
        if self.is_strictly_private(path):
            return ActionResult(action="vault_access", allowed=False, reason=STRICT)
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
        Local mode permits Protected reads. Strict reads use a separate agent.

        A single gate so every call site agrees; ``path`` is a vault logical
        path (``finance/2026-01/receipt.md``) matched against the gated-dir
        prefixes exactly as ``check_vault_access`` does. Empty path ⇒ not gated
        (nothing to protect).
        """
        if not path:
            return False
        result = self.check_vault_access(path)
        return not result.allowed or result.requires_confirmation

    def gated_folder_touching(self, folder: str) -> str | None:
        """The gated folder that TOUCHES ``folder``, or None: ``folder`` lies
        inside it, or it lies inside ``folder``. Whatever the privacy mode.

        ``_gated_dir_of`` answers "is this file gated". A source that reads a
        whole folder (the task list reads all of ``projects``) needs the
        other direction too: gating ``projects/acme`` gates part of what the
        task list returns."""
        if self.is_strictly_private(folder, tree=True):
            return STRICT
        if not folder:
            return None
        return match(self._gate_path(folder), self.rules.gated_dirs, tree=True)

    def gated_folder_for_cloud(self, folder: str) -> str | None:
        """The gate for model-facing sources, including ordinary local agents."""
        hit = self.gated_folder_touching(folder)
        if (hit == STRICT and folder == "finance" and self._finance_privacy is not None
                and self._finance_privacy.mixed and not self.is_strictly_private("finance")):
            return None if self.rules.privacy_mode == "local" else "finance"
        if hit == STRICT or self.rules.privacy_mode != "local":
            return hit
        return None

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
        # Reload even on filesystems where two saves can share a timestamp.
        self._last_mtime = 0
        self._ensure_fresh()
        return self.rules

    # ---- Internal ----

    def _ensure_fresh(self) -> None:
        """Re-parse if CONTRACT.md was modified since last read."""
        try:
            mtime = self._contract_path.stat().st_mtime_ns
        except OSError:
            self._rules = ContractRules(privacy_invalid=True)
            self._last_mtime = 0
            return

        if mtime != self._last_mtime or self._rules is None:
            # Filesystem timestamps can precede the last pre-save message by a
            # clock tick. A live policy change starts replay at observation.
            if self._rules is not None:
                import time
                self._observed_policy_ns = time.time_ns()
            self._rules = self._parse()
            self._last_mtime = mtime
            log.info("Contract reloaded from %s", self._contract_path)

        # An owner may create the reserved tree without editing the contract.
        # Once present, keep the historical filters on even if it is renamed.
        if not self._private_root_seen:
            try:
                self._private_root.lstat()
            except FileNotFoundError:
                return
            except OSError:
                # Inaccessible is not evidence that the directory is absent.
                pass
        self.observe_private_root()

    def _parse(self) -> ContractRules:
        """Parse CONTRACT.md — extract YAML permissions block."""
        if not self._contract_path.exists():
            log.warning("CONTRACT.md not found — using default-deny")
            return ContractRules(privacy_invalid=True)

        content = self._contract_path.read_text(encoding="utf-8")
        rules = ContractRules(privacy_invalid=True)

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
                    rules.gated_dirs = policy_paths(data.get("gated_dirs"))
                    rules.strictly_private_dirs = policy_paths(data.get("strictly_private_dirs"))
                    rules.privacy_invalid = False
            except (yaml.YAMLError, ValueError, TypeError):
                rules = ContractRules(privacy_invalid=True)
                log.error("Invalid CONTRACT.md permissions. Withholding Vault sources.")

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
