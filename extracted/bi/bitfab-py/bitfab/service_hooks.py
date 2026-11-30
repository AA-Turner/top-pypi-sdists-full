from __future__ import annotations

from collections.abc import Callable, Iterable

from bitfab import github_calls, google_calls, linear_calls, slack_calls
from bitfab.github_sandbox import GITHUB_SANDBOX_NAME
from bitfab.gmail_sandbox import GMAIL_SANDBOX_NAME
from bitfab.linear_sandbox import LINEAR_SANDBOX_NAME
from bitfab.sandbox import Sandbox
from bitfab.slack_sandbox import SLACK_SANDBOX_NAME

INSTALLERS: dict[str, Callable[[], None]] = {
    "gmail": google_calls.install,
    "github": github_calls.install,
    "linear": linear_calls.install,
    "slack": slack_calls.install,
}
INTEGRATION_FOR_SANDBOX = {
    GMAIL_SANDBOX_NAME: "gmail",
    GITHUB_SANDBOX_NAME: "github",
    LINEAR_SANDBOX_NAME: "linear",
    SLACK_SANDBOX_NAME: "slack",
}


def install_recorded(disabled: Iterable[str]) -> None:
    off = set(disabled)
    for integration, install in INSTALLERS.items():
        if integration not in off:
            install()


def install_for_sandboxes(sandboxes: Iterable[Sandbox] | None) -> None:
    for sandbox in sandboxes or ():
        integration = INTEGRATION_FOR_SANDBOX.get(sandbox.name)
        if integration is not None:
            INSTALLERS[integration]()
