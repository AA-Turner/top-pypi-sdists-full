"""Current client contracts, and the deployment adapters a service installation registers."""

from importlib.metadata import entry_points

from dreamscale_core import families as public


def _registered():
    """The family manifest a service installation registers, so its families with an SDK
    adapter of their own (``sdk_module``) run here too; else Core's, a client installation's.
    A registration whose module won't import (metadata an uninstall left, or a client
    installation simulated by hiding the service's package) counts as a client installation;
    one whose module is there but misses a dependency is a broken service installation."""
    for entry in entry_points(group="dreamscale.deployment_families", name="families"):
        try:
            return entry.load()
        except ModuleNotFoundError as error:
            if not f"{entry.module}.".startswith(f"{error.name}."):
                raise
    return public.FAMILIES


# Core's descriptor stands for every family it has, those whose clients ship before their release
# (CLIENT_ONLY) included, and a client installation runs those too.
_public = {family.id: family for family in (*public.FAMILIES, *public.CLIENT_ONLY)}
_entries = _registered()
_ids = {entry.id for entry in _entries}
FAMILIES = tuple(
    entry if getattr(entry, "sdk_module", None) else _public.get(entry.id, entry)
    for entry in (*_entries, *(family for family in public.CLIENT_ONLY if family.id not in _ids))
)
_by_id = {entry.id: entry for entry in FAMILIES}


def family(family_id: str):
    return _by_id[family_id]
