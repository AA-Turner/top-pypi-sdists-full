"""A deployment's runtime logs: the wire models, one page read, and making their text safe to print.

`logs` (for `agents logs`) and `deploy_logs` (for a failed `agents deploy`) both read a managed worker's
runtime logs through this module, so the request and the response shape live in one place. They are read
from the Workflows API's deployment logs, by deployment name: that route is public wherever the Workflows
API is, a self-hosted install included.
"""

from __future__ import annotations

import re
import shlex
from datetime import datetime
from http import HTTPMethod
from typing import Literal
from urllib.parse import quote

import httpx
from pydantic import BaseModel, ConfigDict

from mistralai.vibe_agents._http import _InternalHTTPClient

# The output is printed to the user's terminal, so no escape sequence may reach it: colors, but also OSC
# (e.g. OSC 52 writes the clipboard), DCS/PM/APC strings and cursor movement. Strings run to BEL or ST.
_TERMINAL_ESCAPE = re.compile(
    r"\x1b(?:"
    r"\[[0-?]*[ -/]*[@-~]"  # CSI, including private parameters
    r"|[\]PX^_][^\x07\x1b]*(?:\x07|\x1b\\)?"  # OSC, DCS, SOS, PM, APC
    r"|[ -/]*[0-~]"  # any other escape
    r")?"
    r"|\x9b[0-?]*[ -/]*[@-~]"  # 8-bit CSI
    r"|[\x9d\x90\x98\x9e\x9f][^\x07\x1b\x9c]*(?:\x07|\x1b\\|\x9c)?"  # 8-bit OSC, DCS, SOS, PM, APC
)
# Remaining C0/C1 controls (carriage return, backspace, ...) could overwrite what was already printed.
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x08\x0a-\x1f\x7f-\x9f]")
# The same, keeping line feeds: multi-line text such as an agent's reply.
_CONTROL_CHARACTERS_BUT_NEWLINE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")


# The two orders the logs route reads in.
type LogOrder = Literal["asc", "desc"]

# The largest page the logs route serves.
MAX_PAGE = 100


class LogEntry(BaseModel):
    model_config = ConfigDict(extra="ignore")

    body: str
    timestamp: datetime | None = None
    # The platform's labels, such as the stream the line was printed on.
    log_attributes: dict[str, str] = {}

    @property
    def stream(self) -> str | None:
        return self.log_attributes.get("stream")


class LogsPage(BaseModel):
    model_config = ConfigDict(extra="ignore")

    results: list[LogEntry]
    # The cursor for the next page, in the order the first page was read. It repeats no entry of this page.
    # Null when the read reached the end of the window.
    next_cursor: str | None = None


def client(
    *,
    deployments_url: str,
    api_key: str,
    timeout_seconds: float,
    transport: httpx.AsyncBaseTransport | None = None,
) -> _InternalHTTPClient:
    return _InternalHTTPClient(
        base_url=deployments_url,
        api_key=api_key,
        timeout_seconds=timeout_seconds,
        transport=transport,
    )


async def read_page(
    http: _InternalHTTPClient,
    deployment_name: str,
    *,
    order: LogOrder,
    limit: int,
    after: datetime | None = None,
    cursor: str | None = None,
    retries: int | None = None,
) -> LogsPage:
    """One page of a deployment's runtime logs. Raises httpx errors and ValidationError for the caller to word.

    ``after`` starts a read at that time. ``cursor`` goes on with a read: it carries the read's window and
    order, so ``after`` is not sent with it.
    """
    params: dict[str, str | int] = {"log_type": "runtime", "order": order, "limit": limit}
    if cursor is not None:
        params["cursor"] = cursor
    elif after is not None:
        params["after"] = after.isoformat()
    response = await http.make_request(
        HTTPMethod.GET, f"/{quote(deployment_name, safe='')}/logs", params=params, retries=retries
    )
    response.raise_for_status()
    return LogsPage.model_validate_json(response.content)


def logs_command(deployments_url: str, deployment_name: str) -> str:
    """The equivalent request, for a user to run when the CLI could not.

    The user pastes it in a shell, and the deployment name comes from the control plane's answer and the URL
    from the environment: the name is encoded as `read_page` sends it, and the URL single-quoted, so neither
    can run a command (`$(...)`, backticks, `"`). Only the key's variable is left for the shell to expand.
    """
    url = (
        f"{deployments_url.rstrip('/')}/{quote(deployment_name, safe='')}/logs"
        f"?log_type=runtime&order=asc&limit={MAX_PAGE}"
    )
    return f'curl -s {shlex.quote(terminal_safe(url))} -H "Authorization: Bearer $MISTRAL_API_KEY"'


def terminal_safe(text: str, *, keep_newlines: bool = False) -> str:
    """Drop every escape sequence and control character from text read off the network."""
    controls = _CONTROL_CHARACTERS_BUT_NEWLINE if keep_newlines else _CONTROL_CHARACTERS
    return controls.sub("", _TERMINAL_ESCAPE.sub("", text))
