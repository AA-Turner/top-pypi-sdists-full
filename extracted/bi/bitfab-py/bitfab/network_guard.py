from __future__ import annotations

import asyncio.base_events
import contextvars
import functools
import http.client
import os
import re
import socket
import subprocess
import threading
from collections.abc import Callable, Iterable
from typing import Any

from urllib3.connectionpool import HTTPConnectionPool

from bitfab import service_calls, slack_calls
from bitfab.child_commands import shell_words, writes_to_github
from bitfab.github_sandbox import GITHUB_SANDBOX_NAME
from bitfab.gmail_sandbox import GMAIL_SANDBOX_NAME
from bitfab.jira_sandbox import (
    GATEWAY_HOST,
    JIRA_SANDBOX_NAME,
    held_back_by_jira,
    jira_host,
)
from bitfab.linear_sandbox import LINEAR_SANDBOX_NAME
from bitfab.notion_sandbox import NOTION_SANDBOX_NAME
from bitfab.slack_sandbox import SLACK_SANDBOX_NAME

MARKER = "_bitfab_network_guard"
GITHUB_HOSTS = frozenset({"api.github.com", "uploads.github.com"})
HOST_NAME = re.compile(
    r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+\.?"
)


def _domain(name: str) -> Callable[[str], bool]:
    return lambda host: host == name or host.endswith(f".{name}")


GUARDED_HOSTS: tuple[tuple[str, Callable[[str], bool]], ...] = (
    (SLACK_SANDBOX_NAME, _domain("slack.com")),
    (GITHUB_SANDBOX_NAME, lambda host: host in GITHUB_HOSTS),
    (GMAIL_SANDBOX_NAME, lambda host: host == "gmail.googleapis.com"),
    (LINEAR_SANDBOX_NAME, _domain("linear.app")),
    (NOTION_SANDBOX_NAME, lambda host: host == "api.notion.com"),
)
GUARDED_SANDBOXES = frozenset(
    [*(name for name, _owns in GUARDED_HOSTS), JIRA_SANDBOX_NAME]
)
ADDRESS = re.compile(
    rf"({HOST_NAME.pattern})(?::\d+)?(/[^\s\"'`?#,;)\]}}>]*)?", re.IGNORECASE
)

_lock = threading.Lock()


def _held_back(names: Iterable[str]) -> str | None:
    if service_calls.sends_own_call():
        return None
    return next((name for name in names if service_calls.sandbox_on(name)), None)


def _owners(host: str) -> list[str]:
    return [name for name, owns in GUARDED_HOSTS if owns(host)]


def _refused(what: str, name: str) -> service_calls.ServiceCallHeldBackError:
    return service_calls.refuse(
        service_calls.ServiceCallHeldBackError(
            f"{what} was held back during a scenario run so it never reaches {name}: the "
            f"{name} sandbox is on, and the call came from a client Bitfab does not "
            "answer for. Send it with a client the sandbox covers, or mock the "
            "function that makes it."
        )
    )


def _host_text(host: Any) -> str | None:
    if isinstance(host, bytes):
        host = host.decode("ascii", "replace")
    return service_calls.normal_host(host) if isinstance(host, str) else None


def _guarded_lookup(original: Any) -> Any:
    @functools.wraps(original)
    def getaddrinfo(host: Any, *args: Any, **kwargs: Any) -> Any:
        text = _host_text(host)
        if text is None or service_calls.may_connect_to(text):
            return original(host, *args, **kwargs)
        name = _held_back(_owners(text))
        if name is not None:
            raise _refused(f"A connection to {text}", name)
        return original(host, *args, **kwargs)

    setattr(getaddrinfo, MARKER, True)
    return getaddrinfo


def _connect_for_downloads(original: Any) -> Any:
    @functools.wraps(original)
    def connect(self: Any, *args: Any, **kwargs: Any) -> Any:
        if not slack_calls.downloads_from(self.host):
            return original(self, *args, **kwargs)
        with service_calls.connecting_to(self.host):
            return original(self, *args, **kwargs)

    setattr(connect, MARKER, True)
    return connect


def _urlopen_for_downloads(original: Any) -> Any:
    @functools.wraps(original)
    def urlopen(self: Any, method: str, url: str, *args: Any, **kwargs: Any) -> Any:
        if not slack_calls.downloads(self.host, method, url):
            return original(self, method, url, *args, **kwargs)
        with service_calls.connecting_to(self.host):
            return original(self, method, url, *args, **kwargs)

    setattr(urlopen, MARKER, True)
    return urlopen


def _lookup_in_context(original: Any) -> Any:
    @functools.wraps(original)
    async def getaddrinfo(
        self: Any,
        host: Any,
        port: Any,
        *,
        family: int = 0,
        type: int = 0,
        proto: int = 0,
        flags: int = 0,
    ) -> Any:
        lookup = self._getaddrinfo_debug if self._debug else socket.getaddrinfo
        return await self.run_in_executor(
            None,
            contextvars.copy_context().run,
            lookup,
            host,
            port,
            family,
            type,
            proto,
            flags,
        )

    setattr(getaddrinfo, MARKER, True)
    return getaddrinfo


def _text(value: Any) -> str:
    try:
        return os.fsdecode(os.fspath(value))
    except TypeError:
        return str(value)


def _words(args: Any, shell: bool = False) -> list[str]:
    if isinstance(args, (str, bytes, os.PathLike)):
        return shell_words(_text(args))
    try:
        words = [_text(arg) for arg in args]
    except TypeError:
        return [_text(args)]
    return [*shell_words(words[0]), *words[1:]] if shell and words else words


def _names_jira(text: str) -> bool:
    for host, path in ADDRESS.findall(text):
        host = host.lower().rstrip(".")
        if not jira_host(host):
            continue
        if path not in ("", "/"):
            if held_back_by_jira(host, path):
                return True
        elif host == GATEWAY_HOST:
            if "/ex/jira" in text:
                return True
        elif "/wiki" not in text:
            return True
    return False


def writes_to(args: Any, shell: bool = False) -> list[str]:
    words = _words(args, shell)
    hosts = HOST_NAME.findall(" ".join(words).lower())
    named = [name for host in hosts for name in _owners(host.rstrip("."))]
    started = [GITHUB_SANDBOX_NAME] if writes_to_github(words) else []
    jira = [JIRA_SANDBOX_NAME] if _names_jira(" ".join(words)) else []
    return list(dict.fromkeys([*started, *named, *jira]))


def _check_command(args: Any, shell: bool = False) -> None:
    name = _held_back(writes_to(args, shell))
    if name is not None:
        summary = " ".join(_words(args, shell))[:120]
        raise _refused(f"Starting the child process `{summary}`", name)


POPEN_SHELL_POSITION = 7


def _guarded_popen_init(original: Any) -> Any:
    @functools.wraps(original)
    def __init__(self: Any, args: Any, *rest: Any, **kwargs: Any) -> None:
        shell = kwargs.get("shell")
        if shell is None and len(rest) > POPEN_SHELL_POSITION:
            shell = rest[POPEN_SHELL_POSITION]
        _check_command(args, bool(shell))
        original(self, args, *rest, **kwargs)

    setattr(__init__, MARKER, True)
    return __init__


def _guarded_command(original: Any, at: int) -> Any:
    @functools.wraps(original)
    def run(*args: Any, **kwargs: Any) -> Any:
        if len(args) > at:
            _check_command(args[at])
        return original(*args, **kwargs)

    setattr(run, MARKER, True)
    return run


PROCESS_STARTERS: tuple[tuple[str, int], ...] = (
    ("system", 0),
    ("execv", 1),
    ("execve", 1),
    ("posix_spawn", 1),
    ("posix_spawnp", 1),
)


def _wrap_once(owner: Any, attribute: str, wrap: Callable[[Any], Any]) -> None:
    current = getattr(owner, attribute, None)
    if current is not None and not getattr(current, MARKER, False):
        setattr(owner, attribute, wrap(current))


def install() -> None:
    with _lock:
        _wrap_once(socket, "getaddrinfo", _guarded_lookup)
        _wrap_once(asyncio.base_events.BaseEventLoop, "getaddrinfo", _lookup_in_context)
        _wrap_once(http.client.HTTPConnection, "connect", _connect_for_downloads)
        _wrap_once(HTTPConnectionPool, "urlopen", _urlopen_for_downloads)
        _wrap_once(subprocess.Popen, "__init__", _guarded_popen_init)
        for attribute, at in PROCESS_STARTERS:
            _wrap_once(os, attribute, lambda run, at=at: _guarded_command(run, at))
