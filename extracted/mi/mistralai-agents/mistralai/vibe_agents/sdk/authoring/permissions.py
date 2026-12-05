"""Strict permission values accepted by the Agents SDK authoring API."""

from fnmatch import fnmatchcase

from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe.harness.core import protocol as core_protocol
from mistralai.vibe_agents.session_workflow.agent_settings import PermissionPolicy, PermissionRule

type AnyPermissionPolicy = harness_session.PermissionPolicy | core_protocol.PermissionPolicy
"""A permission policy as an agent declares it, such as ``PermissionPolicy``, or as a Session's Core enforces it."""


def always_denies(policy: AnyPermissionPolicy, tool_id: str) -> bool:
    """Return whether ``policy`` denies every call to ``tool_id``, whatever its arguments.

    Mirrors the runtime: rules match the stable tool ID with glob patterns, first match wins, and
    the default applies when no rule matches. In the matching rule, a denylist hit denies, then a
    sensitive hit asks, then a non-empty allowlist allows or asks, and otherwise the rule's
    decision applies. So the rule denies every call when a denylist pattern matches any text, or
    when it has no sensitive or allowlist patterns and its decision is ``deny``.
    """

    for rule in policy.rules:
        if not any(fnmatchcase(tool_id, pattern) for pattern in rule.tools):
            continue
        if any(_matches_any_text(pattern) for pattern in rule.denylist):
            return True
        if rule.allowlist or rule.sensitive:
            return False
        return rule.decision == "deny"
    return policy.default == "deny"


def always_allows(policy: AnyPermissionPolicy, tool_id: str) -> bool:
    """Return whether ``policy`` runs every call to ``tool_id`` without asking, whatever its arguments.

    Reads the policy as ``always_denies`` does. The matching rule allows every call when it has no denylist or
    sensitive pattern, and either an allowlist pattern matches any text or it has no allowlist and its decision is
    ``allow``.
    """

    for rule in policy.rules:
        if not any(fnmatchcase(tool_id, pattern) for pattern in rule.tools):
            continue
        if rule.denylist or rule.sensitive:
            return False
        if rule.allowlist:
            return any(_matches_any_text(pattern) for pattern in rule.allowlist)
        return rule.decision == "allow"
    return policy.default == "allow"


def _matches_any_text(pattern: str) -> bool:
    return bool(pattern) and set(pattern) == {"*"}


__all__ = ["AnyPermissionPolicy", "PermissionPolicy", "PermissionRule", "always_allows", "always_denies"]
