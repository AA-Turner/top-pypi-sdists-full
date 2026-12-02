"""Read-only inventory for optional, user-managed agent runtimes."""

from __future__ import annotations

import platform
import shutil
from pathlib import Path
from typing import Any

from agntspace.agent_execution.backends.claude_code_transport import (
    CLAUDE_CODE_READ_ONLY_PROFILE,
)
from agntspace.agent_execution.claude_code_isolation import (
    persisted_claude_code_qualification_matches,
)
from agntspace.agent_execution.isolation_qualification import (
    persisted_edit_qualification_matches,
    persisted_qualification_matches,
)


async def codex_runtime_inventory(
    account: Any | None,
    *,
    vault_dir: Path,
    codex_path: Path | None = None,
) -> dict[str, Any]:
    """Describe the actual host runtime without installing or modifying it."""
    discovered = shutil.which("codex") if codex_path is None else str(codex_path)
    executable = Path(discovered).resolve() if discovered else None
    installed = bool(executable is not None and executable.is_file())
    qualified = bool(
        account is not None
        and installed
        and persisted_qualification_matches(
            account,
            vault_dir=vault_dir,
            codex_path=executable,
        )
    )
    edit_qualified = bool(
        account is not None
        and qualified
        and persisted_edit_qualification_matches(
            account,
            vault_dir=vault_dir,
            codex_path=executable,
        )
    )
    recorded_version = str(getattr(account, "runtime_version", "") or "")
    return {
        "backend": "codex",
        "installed": installed,
        "executable": str(executable) if installed and executable else "",
        # Never execute an unqualified PATH binary during a status read. The
        # explicit hostile-canary flow records the version it actually ran.
        "version": recorded_version if qualified else "",
        "recorded_version": recorded_version,
        "machine": platform.node() or "this-computer",
        "platform": platform.platform(),
        "source": "external_user_managed",
        "bundled": False,
        "qualification": (
            "current"
            if qualified
            else "drifted"
            if account is not None and bool(getattr(account, "runtime_profile", ""))
            else "required"
        ),
        "read_isolation_qualified": qualified,
        "edit_isolation_qualified": edit_qualified,
        "install_action": "install_codex_cli_on_this_machine" if not installed else "",
    }


async def claude_code_runtime_inventory(
    account: Any | None,
    *,
    vault_dir: Path,
    probe_script: Path | None,
    claude_path: Path | None = None,
) -> dict[str, Any]:
    """Describe the user-managed Claude CLI without executing or authenticating it."""
    discovered = shutil.which("claude") if claude_path is None else str(claude_path)
    executable = Path(discovered).resolve() if discovered else None
    installed = bool(executable is not None and executable.is_file())
    recorded_version = str(getattr(account, "runtime_version", "") or "")
    profile = str(getattr(account, "runtime_profile", "") or "")
    qualified = bool(
        account is not None
        and installed
        and profile == CLAUDE_CODE_READ_ONLY_PROFILE
        and recorded_version
        and probe_script is not None
        and persisted_claude_code_qualification_matches(
            account,
            vault_dir=vault_dir,
            probe_script=probe_script,
            claude_path=executable,
        )
    )
    return {
        "backend": "claude_code",
        "installed": installed,
        "executable": str(executable) if installed and executable else "",
        # Status reads never execute a PATH binary or inspect its auth store.
        "version": recorded_version if qualified else "",
        "recorded_version": recorded_version,
        "machine": platform.node() or "this-computer",
        "platform": platform.platform(),
        "source": "external_user_managed",
        "bundled": False,
        "qualification": (
            "current"
            if qualified
            else "drifted"
            if account is not None and bool(profile)
            else "required"
        ),
        "read_isolation_qualified": qualified,
        "edit_isolation_qualified": False,
        "install_action": "install_claude_code_cli_on_this_machine" if not installed else "",
        "auth_action": "run_claude_auth_login_in_terminal" if installed and not qualified else "",
    }
