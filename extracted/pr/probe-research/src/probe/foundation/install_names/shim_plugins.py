"""Every frozen hook shim's plugin name of an install-names `Identity`, read safely mid-update (N-D15).

Its own file, which no release before shipped, imported by its own path (not the front door): an older Probe process
mid-update holds `install_names.py` and its front door from its own release, whose `Identity` lacks `shim_plugins`
(tests/test_midswap_imports.py, shared/harness/hook_migration/DESIGN.md "Mid-update imports").
"""

from __future__ import annotations

#: The shim roles an older release's `Identity` may have, oldest generation first.
_OLDER_ROLES = ("shim_plugin", "shim2_plugin")


def get_shim_plugins(identity: object) -> tuple[str, ...]:
    """`identity.shim_plugins`, or the shim roles an older release's held `Identity` has."""
    found = getattr(identity, "shim_plugins", None)
    if found is not None:
        return tuple(found)
    return tuple(filter(None, (getattr(identity, role, "") for role in _OLDER_ROLES)))
