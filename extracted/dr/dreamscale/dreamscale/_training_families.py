"""Training descriptors supplied with this client installation."""

from importlib.metadata import entry_points

from dreamscale_core.training_families import REGISTRY as public


def _registered():
    """Use the installed registry, ignoring stale registrations but not broken dependencies."""
    for entry in entry_points(group="dreamscale.training_families", name="families"):
        try:
            return entry.load()
        except ModuleNotFoundError as error:
            if not f"{entry.module}.".startswith(f"{error.name}."):
                raise
    return public


families = _registered()
