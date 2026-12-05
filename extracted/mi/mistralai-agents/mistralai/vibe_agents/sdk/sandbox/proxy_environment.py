"""What a Sandbox Proxy integration runs in a sandbox, and the environment it leaves for later commands.

A sandbox driver runs `bootstrap_command` in an activity, then passes each later command through
`with_proxy_environment`. The credentials reach the sandbox only through the environment of the
bootstrap command, so they never enter Workflow history.
"""

import re
import shlex
from collections.abc import Sequence
from typing import Literal

from .bootstrap import SandboxBootstrapResult
from .proxy_env_file import (
    MISTRAL_API_PROXY_ENV_FILE,
    PROXY_RUNTIME_DIR,
    WORKSPACE_PROXY_ENV_FILE,
    write_env_file_command,
)
from .proxy_integrations import MistralApiProxyConfig, SandboxProxyIntegration, SecretInjectionProxyConfig

# The producer contract defined by sandbox_proxy_protocol.bootstrap._common.CA_BUNDLE_PATH.
PROXY_CA_BUNDLE_FILE = f"{PROXY_RUNTIME_DIR}/sandbox-proxy-ca-bundle.crt"
# What a Sandbox Proxy token in a command's output becomes.
PROXY_TOKEN_MASK = "********"  # noqa: S105 - the mask, not a secret
# A Sandbox Proxy token, as sandbox_proxy_protocol.tokens.SandboxProxyTokenSigner signs every one: its payload is
# base64url JSON whose sorted keys start with "exp", then come a dot and the 43 characters of its HMAC-SHA256. URL
# quoting leaves it unchanged, so it is also found inside an authenticated proxy URL. No boundary around it: a command
# can print it against other text. Its payload stops at the next "eyJleHAiO", which keeps the search linear on a long
# run of them: it runs on the worker's event loop, on output the sandbox chooses.
PROXY_TOKEN_PATTERN = r"eyJleHAiO(?:(?!eyJleHAiO)[\w-])+\.[\w-]{43}"  # noqa: S105 - the shape of a secret, not one
_PROXY_TOKEN = re.compile(PROXY_TOKEN_PATTERN, re.ASCII)


def bootstrap_command(
    integration: SandboxProxyIntegration,
    bootstrap: SandboxBootstrapResult,
    operation: Literal["setup", "renewal"],
) -> tuple[str, dict[str, str]]:
    """The command that sets up or renews ``integration`` in the sandbox, and the environment it runs with."""

    command = bootstrap.setup_command if operation == "setup" else bootstrap.renewal_command
    if operation == "renewal" and isinstance(integration, SecretInjectionProxyConfig):
        # A renewal can follow a setup that ran without secret injection and installed no proxy CA. Only then does it
        # run the setup: rewriting a CA in place races the commands that read it.
        bundle = shlex.quote(PROXY_CA_BUNDLE_FILE)
        command = f"if [ -s {bundle} ]; then\n{command}\nelse\n{bootstrap.setup_command}\nfi"
    if isinstance(integration, MistralApiProxyConfig):
        # A Sandbox Proxy that predates the provider-written file leaves the runtime environment to the
        # consumer, so the SDK writes the same file too. set -e keeps a failed provider command from
        # being reported as a success by the write that follows it.
        write_env = write_env_file_command(MISTRAL_API_PROXY_ENV_FILE, bootstrap.runtime_env)
        return f"set -eu\n{command}\n{write_env}", {**bootstrap.setup_env, **bootstrap.runtime_env}
    return command, bootstrap.setup_env


def with_proxy_environment(integrations: Sequence[SandboxProxyIntegration], command: str) -> str:
    """``command``, after it sources the environment that each of ``integrations`` left in the sandbox."""

    sources = "".join(
        f". {shlex.quote(env_file)} || exit $?\n"
        for integration in integrations
        if (env_file := _env_file(integration)) is not None
    )
    return f"{sources}{command}"


def mask_proxy_tokens(output: str) -> str:
    """``output``, a sandbox command's, with each Sandbox Proxy token in it masked.

    The sandbox keeps these tokens in its environment and files, where any command can print them, and Sandbox
    Proxy accepts one from any address until it expires. A driver masks a command's output in the activity that
    runs it, so no token the command prints as is reaches Workflow history, the Session's history or the model. A
    copy the command encodes is not found.
    """

    return _PROXY_TOKEN.sub(PROXY_TOKEN_MASK, output)


def _env_file(integration: SandboxProxyIntegration) -> str | None:
    if isinstance(integration, SecretInjectionProxyConfig):
        return WORKSPACE_PROXY_ENV_FILE
    if isinstance(integration, MistralApiProxyConfig):
        return MISTRAL_API_PROXY_ENV_FILE
    return None


__all__ = [
    "PROXY_TOKEN_MASK",
    "PROXY_TOKEN_PATTERN",
    "bootstrap_command",
    "mask_proxy_tokens",
    "with_proxy_environment",
]
