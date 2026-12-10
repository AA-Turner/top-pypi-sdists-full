"""retired_mark: Probe refused this machine's login for good; the service stays down until a new sign-in."""

from .retired_mark import RetiredMark, clear_retired_mark, get_fingerprint, load_retired_mark, save_retired_mark

__all__ = ["RetiredMark", "clear_retired_mark", "get_fingerprint", "load_retired_mark", "save_retired_mark"]
