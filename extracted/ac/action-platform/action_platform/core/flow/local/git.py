"""What every git call shares: safe ref and URL checks, the per-request credentials, the protocol policy. Commands themselves live on `Repository`."""

from __future__ import annotations

import os
import re
from contextvars import ContextVar
from urllib.parse import urlsplit

from action_platform.core.security import renewal
from action_platform.core.security.destination import (
    DestinationError,
    network_policy,
)
from action_platform.core.security.origin import Origin
from action_platform.runtime.options import GitConfig

AUTH_ENV: ContextVar[dict[str, str] | None] = ContextVar("git_auth_env", default=None)
AUTH_ORIGIN: ContextVar[Origin | None] = ContextVar("git_auth_origin", default=None)

LOW_SPEED_BYTES = "1000"
LOW_SPEED_SECONDS = "120"


def credential_helper(origin: Origin, helper: str) -> dict[str, str]:
    """GIT_CONFIG_* entries that drop every inherited credential helper and answer with `helper` for `origin` alone; git asks no helper for any other scheme, host or port, redirects included."""
    return {
        "GIT_CONFIG_COUNT": "2",
        "GIT_CONFIG_KEY_0": "credential.helper",
        "GIT_CONFIG_VALUE_0": "",
        "GIT_CONFIG_KEY_1": f"credential.{origin.url}.helper",
        "GIT_CONFIG_VALUE_1": helper,
    }


def credential_scope_problem(url: str) -> str | None:
    """Why the request's credentials were not offered to `url`, or None when they were (or there are none)."""
    origin = AUTH_ORIGIN.get()
    target = Origin.parse(url)

    if origin is None or target is None or target == origin:
        return None

    return f"the connected host's credentials are scoped to {origin.url} and are not sent to {target.url}"


class UnsafeUrl(ValueError):
    pass


class BadRef(ValueError):
    pass


REF_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]*$")


def check_ref(name: str) -> str:
    """A branch or tag name that is safe to hand to git as an argument: no leading dash, no path tricks."""
    if (
        not name
        or not REF_RE.match(name)
        or ".." in name
        or "@{" in name
        or name.endswith(".lock")
        or name.endswith("/")
        or "//" in name
    ):
        raise BadRef(f"invalid git ref: {name!r}")

    return name


def _policy(config: GitConfig | None) -> GitConfig:
    return GitConfig.from_env(os.environ) if config is None else config


def check_remote_url(url: str, config: GitConfig | None = None) -> str:
    """Only https (and http / file when the operator opted in) may be cloned or fetched on behalf of a user; ACTION_PLATFORM_GIT_HOSTS narrows the hosts further, and the network policy refuses an address it does not admit. `config` defaults to the process environment's."""
    parts = urlsplit(url)
    policy = _policy(config)
    allowed = (
        parts.scheme == "https"
        or (parts.scheme == "http" and policy.allow_insecure_http)
        or (parts.scheme == "file" and policy.allow_file_urls)
    )

    if not allowed:
        raise UnsafeUrl(f"unsupported git url: {url} (https:// only)")

    host = (parts.hostname or "").lower()

    if (
        parts.scheme != "file"
        and policy.hosts
        and not any(host == h or host.endswith("." + h) for h in policy.hosts)
    ):
        raise UnsafeUrl(
            f"git host {host} is not allowed (ACTION_PLATFORM_GIT_HOSTS: {', '.join(policy.hosts)})"
        )

    if parts.scheme != "file":
        try:
            network_policy().check(url)
        except DestinationError as e:
            raise UnsafeUrl(str(e)) from e

    return url


def git_env(config: GitConfig | None = None) -> dict[str, str]:
    """Environment for a git subprocess: the process environment, an abort of stalled http transfers, the credentials of the current request, and a protocol policy: https always, http only when opted in, ssh/git never, local paths only for direct commands (never from submodules). No HTTP redirect is followed, and maintenance never detaches: nothing outlives the command."""
    policy = _policy(config)
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    env.setdefault("GIT_HTTP_LOW_SPEED_LIMIT", LOW_SPEED_BYTES)
    env.setdefault("GIT_HTTP_LOW_SPEED_TIME", LOW_SPEED_SECONDS)
    env.setdefault("GIT_AUTHOR_NAME", policy.author_name)
    env.setdefault("GIT_AUTHOR_EMAIL", policy.author_email)
    env.setdefault("GIT_COMMITTER_NAME", policy.author_name)
    env.setdefault("GIT_COMMITTER_EMAIL", policy.author_email)
    extra = {**(AUTH_ENV.get() or {})}

    if token := extra.get("AP_GIT_TOKEN"):
        extra["AP_GIT_TOKEN"] = renewal.current(token)

    count = int(extra.get("GIT_CONFIG_COUNT", "0"))
    settings = {
        "gc.autoDetach": "false",
        "maintenance.autoDetach": "false",
        "http.followRedirects": "false",
        "protocol.allow": "never",
        "protocol.https.allow": "always",
        "protocol.http.allow": "always" if policy.allow_insecure_http else "never",
        "protocol.file.allow": "always" if policy.allow_file_urls else "user",
    }

    for key, value in settings.items():
        extra[f"GIT_CONFIG_KEY_{count}"] = key
        extra[f"GIT_CONFIG_VALUE_{count}"] = value
        count += 1

    extra["GIT_CONFIG_COUNT"] = str(count)
    env.update(extra)

    return env
