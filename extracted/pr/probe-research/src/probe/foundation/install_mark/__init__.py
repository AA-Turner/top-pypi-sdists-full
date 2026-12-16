"""install_mark: each Probe process marks the CLI version folder it runs from, for every host's prune (audit F12)."""

from probe.foundation.install_mark.install_mark import (
    REFRESH_S,
    USED_FRESH_S,
    USED_PREFIX,
    InstallMark,
    get_version_folder,
    is_folder_marked,
    list_marks,
    mark_current_process,
    refresh_host_marks,
    retire_current_process,
    start_refresher,
)

__all__ = [
    "REFRESH_S",
    "USED_FRESH_S",
    "USED_PREFIX",
    "InstallMark",
    "get_version_folder",
    "is_folder_marked",
    "list_marks",
    "mark_current_process",
    "refresh_host_marks",
    "retire_current_process",
    "start_refresher",
]
