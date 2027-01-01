"""An app's configuration as text, and the checks on the repository names it holds."""

from action_platform.core.manifest.manifest import (
    OWNER_RE,
    REPO_RE,
    check_owner,
    check_repo,
    dump_toml,
    toml_str,
)

__all__ = [
    "OWNER_RE",
    "REPO_RE",
    "check_owner",
    "check_repo",
    "dump_toml",
    "toml_str",
]
