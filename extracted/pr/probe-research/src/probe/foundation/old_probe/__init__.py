"""old_probe: an old pip-installed `probe` that comes first on PATH (stdlib only, vendored to the hooks)."""

from .old_probe import HANDS_OVER_SINCE, find_old_probe, get_old_probe_line

__all__ = ["HANDS_OVER_SINCE", "find_old_probe", "get_old_probe_line"]
