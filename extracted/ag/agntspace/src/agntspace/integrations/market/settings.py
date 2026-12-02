"""Turn a provider on or off by editing ONE line of the user's YAML.

The obvious implementation — `yaml.safe_load`, mutate, `yaml.safe_dump` — is
the wrong one, and not for style reasons. `providers.yaml` is a **teaching
document**: it carries the copy-pasteable REST profile, the note that the close
field is literally `4. close`, the warning that enabling a vendor tells it which
symbols you hold, and the record of what was verified against a live response
versus merely documented. A round-trip through `safe_dump` deletes every one of
those comments, silently, the first time a user clicks a toggle. They would
never get them back, and nothing would report the loss.

So this does what the contract-drift approver does to CONTRACT.md: finds the
one line that must change and rewrites just that line. Everything else in the
file — including anything a future session adds — is untouched by construction.

The mutation is deliberately tiny in scope. Credentials never come near this
file (Rule 7: they go to the encrypted store, and the YAML carries only the
NAME). Chains are not written either — with a chain left empty the registry
already falls back to "every enabled provider that declares support", so
enabling a provider is enough to put it to work, and an ordering editor can
arrive when someone genuinely has two providers competing for one capability.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

log = logging.getLogger(__name__)

__all__ = ["ProviderToggleError", "set_auto_refresh", "set_provider_enabled"]

# `  name:` at exactly two spaces of indent — the depth every provider sits at
# under `providers:`. Anchored so a key of the same name nested deeper (inside
# `options.endpoints`, say) can never be mistaken for a provider.
_PROVIDER_KEY = "^  (?P<name>[A-Za-z0-9_.-]+):\\s*$"
_ENABLED_LINE = re.compile(r"^(?P<indent>\s+)enabled:\s*(?P<value>\S+)\s*$")


class ProviderToggleError(ValueError):
    """The file did not have the shape the edit assumes. Nothing was written."""


def set_provider_enabled(path: Path, provider: str, enabled: bool) -> bool:
    """Flip one provider's ``enabled:`` line. Returns True if the file changed.

    Raises rather than writing when the provider or its ``enabled:`` line
    cannot be found. A toggle that silently no-ops is worse than an error: the
    UI would report success, the provider would stay off, and the user would
    be left debugging a vendor that was never asked anything.
    """
    if not path.is_file():
        raise ProviderToggleError(f"{path} does not exist")

    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    key = re.compile(_PROVIDER_KEY)

    start = None
    for index, line in enumerate(lines):
        match = key.match(line.rstrip("\n"))
        if match and match.group("name") == provider:
            start = index
            break
    if start is None:
        raise ProviderToggleError(
            f"no provider named {provider!r} at the top level of {path.name}"
        )

    # Scan forward to the next provider key, so we can only ever touch a line
    # belonging to THIS provider's block.
    end = len(lines)
    for index in range(start + 1, len(lines)):
        stripped = lines[index].rstrip("\n")
        if key.match(stripped) or (stripped and not stripped[0].isspace()):
            end = index
            break

    for index in range(start + 1, end):
        match = _ENABLED_LINE.match(lines[index].rstrip("\n"))
        if not match:
            continue
        current = match.group("value").lower() in {"true", "yes", "on"}
        if current == enabled:
            return False
        newline = "\n" if lines[index].endswith("\n") else ""
        lines[index] = f"{match.group('indent')}enabled: {str(enabled).lower()}{newline}"
        path.write_text("".join(lines), encoding="utf-8")
        log.info("market-data: provider %r enabled=%s", provider, enabled)
        return True

    raise ProviderToggleError(
        f"provider {provider!r} has no `enabled:` line to set in {path.name}"
    )


# A top-level block key, at column 0 — `refresh:`, `providers:`, `chains:`.
_TOP_KEY = re.compile(r"^(?P<name>[A-Za-z0-9_-]+):\s*$")


def set_auto_refresh(path: Path, enabled: bool) -> bool:
    """Flip `refresh.auto`. Same one-line surgery, same reason.

    Scoped to the `refresh:` block rather than searching the file for `auto:`,
    because a provider profile is free to contain a key of that name and a
    global search would eventually write to the wrong one — silently, since
    both are valid YAML and neither the parser nor the UI would notice.
    """
    if not path.is_file():
        raise ProviderToggleError(f"{path} does not exist")

    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)

    start = None
    for index, line in enumerate(lines):
        match = _TOP_KEY.match(line.rstrip("\n"))
        if match and match.group("name") == "refresh":
            start = index
            break
    if start is None:
        raise ProviderToggleError(f"no `refresh:` block in {path.name}")

    end = len(lines)
    for index in range(start + 1, len(lines)):
        stripped = lines[index].rstrip("\n")
        if stripped and not stripped[0].isspace():
            end = index
            break

    pattern = re.compile(r"^(?P<indent>\s+)auto:\s*(?P<value>\S+)\s*$")
    for index in range(start + 1, end):
        match = pattern.match(lines[index].rstrip("\n"))
        if not match:
            continue
        current = match.group("value").lower() in {"true", "yes", "on"}
        if current == enabled:
            return False
        newline = "\n" if lines[index].endswith("\n") else ""
        lines[index] = f"{match.group('indent')}auto: {str(enabled).lower()}{newline}"
        path.write_text("".join(lines), encoding="utf-8")
        log.info("market-data: auto refresh=%s", enabled)
        return True

    raise ProviderToggleError(
        f"the `refresh:` block in {path.name} has no `auto:` line to set"
    )
