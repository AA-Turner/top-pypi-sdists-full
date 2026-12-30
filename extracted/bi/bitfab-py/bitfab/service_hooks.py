from __future__ import annotations

from collections.abc import Callable, Iterable

from bitfab import (
    github_calls,
    google_calls,
    linear_calls,
    network_guard,
    slack_calls,
    transports,
)
from bitfab.datetime_sandbox import install_for as install_clock_reads
from bitfab.github_sandbox import GITHUB_SANDBOX_NAME
from bitfab.gmail_sandbox import GMAIL_SANDBOX_NAME
from bitfab.jira_sandbox import JIRA_SANDBOX_NAME, install_jira_interception
from bitfab.linear_sandbox import LINEAR_SANDBOX_NAME
from bitfab.notion_sandbox import NOTION_SANDBOX_NAME, install_notion_interception
from bitfab.sandbox import DATETIME_SANDBOX_NAME, Sandbox, is_sandbox_off
from bitfab.slack_sandbox import SLACK_SANDBOX_NAME

INSTALLERS: dict[str, Callable[[], None]] = {
    "gmail": google_calls.install,
    "github": github_calls.install,
    "linear": linear_calls.install,
    "jira": install_jira_interception,
    "notion": install_notion_interception,
    "slack": slack_calls.install,
}
INTEGRATION_FOR_SANDBOX = {
    GMAIL_SANDBOX_NAME: "gmail",
    GITHUB_SANDBOX_NAME: "github",
    LINEAR_SANDBOX_NAME: "linear",
    JIRA_SANDBOX_NAME: "jira",
    NOTION_SANDBOX_NAME: "notion",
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
            transports.install_refusals(sandbox.name)
        if sandbox.name == DATETIME_SANDBOX_NAME and not is_sandbox_off(sandbox):
            install_clock_reads(sandbox)
        if sandbox.name in network_guard.GUARDED_SANDBOXES and not is_sandbox_off(
            sandbox
        ):
            network_guard.install()
