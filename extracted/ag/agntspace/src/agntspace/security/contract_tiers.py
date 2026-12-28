"""CONTRACT.md tier edits — ONE writer for the permissions block (A2, 2026-09-02).

Three hand-rolled copies of "rewrite the ```yaml permissions block" existed
(the contract editor route, the onboarding tier applier, the tier-defaults
preview); the editor's copy also hard-coded ``default: deny`` and silently
discarded a ``default: allow`` contract on every save. This module is the
single implementation the contract editor and the confirmation bar's
"Always allow" verb both call, so a tier move made from a chat card and one
made in the editor cannot disagree about what the file looks like afterwards.

The block's three tiers are sets; ``move_action_tier`` moves an action from
whichever tier holds it (or none) into the requested one and reports where
it came from — the Undo the UI offers is ``move_action_tier(action,
previous_tier)``. Contract writes go through ``VaultWriter`` with the
editor's ``trust_reason`` so the runtime guard sees a deliberate user edit,
and the enforcer is reloaded so the next check reads the new tier.
"""

from __future__ import annotations

import re
from typing import Any

import yaml

TIERS = ("allow", "confirm", "block")
_YAML_BLOCK_RE = re.compile(r"```yaml\s*\n(.*?)```", re.DOTALL)


def parse_permissions_block(content: str) -> dict[str, Any] | None:
    """The parsed ```yaml block of a CONTRACT.md, or None when absent/invalid."""
    m = _YAML_BLOCK_RE.search(content)
    if not m:
        return None
    try:
        data = yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        return None
    return data if isinstance(data, dict) else None


def render_permissions_block(
    *,
    default: str = "deny",
    allow: list[str] | set[str] | None = None,
    confirm: list[str] | set[str] | None = None,
    block: list[str] | set[str] | None = None,
    overrides: dict[str, str] | None = None,
    gated_dirs: list[str] | None = None,
    strictly_private_dirs: list[str] | None = None,
) -> str:
    """Render the YAML text (no fences) in the shape the enforcer parses and
    the editor shows: tiers sorted, overrides as a mapping, gated_dirs in the
    order given. ``default`` is PRESERVED — never rewritten to ``deny``."""
    lines = [f"default: {default or 'deny'}", "", "allow:"]
    lines += [f"  - {a}" for a in sorted(allow or [])]
    lines += ["", "confirm:"]
    lines += [f"  - {a}" for a in sorted(confirm or [])]
    lines += ["", "block:"]
    lines += [f"  - {a}" for a in sorted(block or [])]
    lines += ["", "overrides:"]
    if overrides:
        lines += [f"  {k}: {v}" for k, v in overrides.items()]
    else:
        lines.append("  # No overrides configured")
    from agntspace.security.vault_privacy import policy_paths

    for key, values in (("gated_dirs", gated_dirs), ("strictly_private_dirs", strictly_private_dirs)):
        if key == "strictly_private_dirs" and values is None:
            continue
        paths = policy_paths(values)
        lines += ["", yaml.safe_dump({key: paths}, allow_unicode=True, width=4096).strip()]
    return "\n".join(lines)


def replace_permissions_block(content: str, yaml_text: str) -> str:
    """Put ``yaml_text`` into the content's ```yaml fence (or append one)."""
    fenced = f"```yaml\n{yaml_text}\n```"
    if _YAML_BLOCK_RE.search(content):
        return _YAML_BLOCK_RE.sub(lambda _m: fenced, content, count=1)
    fm = re.search(r"^---\n.*?\n---\n", content, flags=re.DOTALL)
    if fm:
        at = fm.end()
        return content[:at] + "\n" + fenced + "\n" + content[at:]
    return content.rstrip() + "\n\n" + fenced + "\n"


def tier_of(data: dict[str, Any], action: str) -> str | None:
    for tier in TIERS:
        if action in (data.get(tier) or []):
            return tier
    return None


def move_action_tier(content: str, action: str, tier: str) -> tuple[str, str | None]:
    """Return ``(new_content, previous_tier)``. ``tier`` must be one of
    :data:`TIERS`; ``previous_tier`` is None when the action was unlisted
    (default-deny territory). Idempotent: moving into the tier an action
    already holds returns the content unchanged."""
    if tier not in TIERS:
        raise ValueError(f"unknown tier {tier!r}")
    data = parse_permissions_block(content)
    if data is None and _YAML_BLOCK_RE.search(content):
        raise ValueError("Invalid contract. Repair its permissions before changing a tier.")
    data = data or {}
    previous = tier_of(data, action)
    if previous == tier:
        return content, previous
    tiers = {t: [a for a in (data.get(t) or []) if a != action] for t in TIERS}
    tiers[tier].append(action)
    text = render_permissions_block(
        default=str(data.get("default") or "deny"),
        allow=tiers["allow"], confirm=tiers["confirm"], block=tiers["block"],
        overrides=data.get("overrides") if isinstance(data.get("overrides"), dict) else None,
        gated_dirs=data.get("gated_dirs"),
        strictly_private_dirs=data.get("strictly_private_dirs"),
    )
    return replace_permissions_block(content, text), previous


async def set_action_tier(
    *,
    vault: Any,
    writer: Any,
    contract: Any,
    action: str,
    tier: str,
    trust_reason: str = "contract_editor",
) -> dict[str, Any]:
    """Move ``action`` into ``tier`` in the live CONTRACT.md and reload the
    enforcer. Returns ``{action, tier, previous_tier, changed}``.

    The write carries the contract editor's ``trust_reason`` — a deliberate
    user edit of their own contract, the same label the editor route uses —
    so the VaultWriter runtime guard treats it as one.
    """
    # Same resolution the contract editor route uses (identity/ canonical
    # location first), so both writers read and write one file.
    resolve = getattr(vault, "resolve_identity_path", None)
    path = resolve("CONTRACT.md") if callable(resolve) else "system/identity/CONTRACT.md"
    doc = vault.read(path)
    content = doc.raw if hasattr(doc, "raw") and isinstance(doc.raw, str) else _reassemble(doc)
    new_content, previous = move_action_tier(content, action, tier)
    changed = new_content != content
    if changed:
        await writer.awrite("system/identity/CONTRACT.md", new_content, trust_reason=trust_reason)
        try:
            contract.reload()
        except Exception:
            pass
    return {"action": action, "tier": tier, "previous_tier": previous, "changed": changed}


def _reassemble(doc: Any) -> str:
    """A VaultDocument without a raw text: frontmatter + content."""
    from agntspace.vault.reader import dump_frontmatter

    meta = getattr(doc, "metadata", None)
    body = getattr(doc, "content", "") or ""
    if isinstance(meta, dict) and meta:
        return dump_frontmatter(meta, body)
    return body
