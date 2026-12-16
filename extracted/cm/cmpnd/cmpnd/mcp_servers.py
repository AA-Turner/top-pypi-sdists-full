"""`cmpnd.mcp_tools` — MCP tool servers, declared rather than guessed at.

DSPy converts a live MCP tool into a `dspy.Tool` by closing over a client session, and
neither the server URL nor the credential remains recoverable from that closure. A
deploy that inferred those facts would be guessing which key it may spend. This
constructor records the server URL on every tool, and deploy reads that record::

    import cmpnd, dspy

    tools = cmpnd.mcp_tools("https://mcp.exa.ai/mcp")
    react = dspy.ReAct(MySignature, tools=tools)

The constructor learns a server's facts from two sources, in order. The first is
`mcp_servers.json`, at the path in `CMPND_MCP_SERVERS_FILE` or in the current
directory. A program's download includes that file. The second is the configured
organization's tool-server registry. Either source names the credential the server
spends, how the server takes it, and the tools the organization pinned.

A CREDENTIAL'S VALUE IS READ FROM ONE ENVIRONMENT VARIABLE, the one named after the
credential: its name upper-cased, with every character outside `A-Z` and `0-9` as `_`.
The credential `exa-prod` is read from `EXA_PROD`. `credential_variable` states the rule
once. With the variable set, the tools hold a live session that offers only the pinned
tools. With it unset, they describe themselves without dialing the server, and calling
one raises an error that names the variable. No other variable is read, so no
`EXA_API_KEY` or keyring is ever consulted on a hunch. The SDK must never guess which
key to spend, and it does not: the organization chose the credential's name, and the
file or the registry states it. A source that names a credential but not how the
server takes it leaves the tools describing themselves.

For a server no file or registry knows, an explicit credential keeps the notebook path
available by dialing it directly. The three auth shapes mirror the placements the
platform's credentialed egress supports: `Bearer`, `OAuthClientCredentials` and
`QueryParam`.

THE SECRET IS NEVER RECORDED ON THE TOOL. Only the placement's non-secret fields are —
a query parameter's *name*, an OAuth token URL and client id. A `dspy.Tool` is
serialized into prompts, saved into program state and handed to optimizers, so a
credential attached to one would travel everywhere a program does. A secret a local run
spends, whether read from the environment or passed as `auth=`, is also redacted from the
request logs of `httpx`, `httpcore` and the MCP client, and from the error a failed
connection raises.

Two refusals live here, both deliberate:

* **A URL carrying its own query string is refused**, naming `QueryParam` as the form
  to use instead. A server's identity is its credential-free URL; if a key rode inside
  it, "same server, different key" would stop being distinguishable from "different
  server", and the org's named credentials and its tool allow-list are both keyed on
  that distinction.
* **A tool built with bare `from_mcp_tool` fails deploy**, in `cmpnd.packaging`, with a
  message naming this constructor. `is_bare_mcp_tool` below is how that is detected.

This module is `cmpnd.mcp_servers` and not `cmpnd.mcp`, for one mechanical reason: it
lazily imports the top-level `mcp` client library, and a sibling module of that name
makes that import ambiguous to every reader and to at least one type checker.
"""

from __future__ import annotations

import asyncio
import atexit
import inspect
import json
import keyword
import logging
import os
import re
import threading
from collections.abc import AsyncGenerator, Callable, Coroutine, Mapping
from contextlib import AsyncExitStack, asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, Literal, NoReturn
from urllib.parse import parse_qsl, quote, quote_plus, urlencode, urlsplit, urlunsplit

import httpx

if TYPE_CHECKING:
    import dspy

# --------------------------------------------------------------------------
# Auth placements
# --------------------------------------------------------------------------

# The wire spellings the platform stores a credential under. They are the same three
# strings the CLI's `--placement` takes and the same three the seal route reads, so a
# rename here is a wire change, not a local one.
PLACEMENT_BEARER = "bearer"
PLACEMENT_OAUTH_CLIENT_CREDENTIALS = "oauth_client_credentials"
PLACEMENT_QUERY_PARAM = "query_param"


@dataclass(frozen=True)
class _Auth:
    """Base for the three placements. Not part of the public surface — the three
    concrete shapes are, because a placement is a closed set and a user picking one
    should be picking from a list rather than filling in a `placement=` string."""

    placement: ClassVar[str] = ""

    def registry_fields(self) -> dict[str, str]:
        """The placement's NON-SECRET fields, as the registry stores them.

        Whatever this returns is recorded on the tool and travels with the program, so
        a secret returned here is a secret leaked. Each override says what it omits.
        """
        raise NotImplementedError

    def _local_headers(self, _timeout_s: float) -> dict[str, str]:
        """Headers for the LOCAL run's own connection to the server.

        Local only: a deployed program never carries a credential, because the
        platform's credentialed egress resolves and composes it per call.
        """
        return {}

    def _local_query(self) -> dict[str, str]:
        """Query parameters for the LOCAL run's own connection to the server."""
        return {}

    def _secret(self) -> str:
        """The secret half, which the local run keeps out of every log and error."""
        raise NotImplementedError


@dataclass(frozen=True)
class Bearer(_Auth):
    """A token sent as `Authorization: Bearer …`."""

    token: str
    placement: ClassVar[str] = PLACEMENT_BEARER

    def registry_fields(self) -> dict[str, str]:
        # A bearer credential is all secret; there is no non-secret half to record.
        return {}

    def _local_headers(self, timeout_s: float) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}

    def _secret(self) -> str:
        return self.token


@dataclass(frozen=True)
class OAuthClientCredentials(_Auth):
    """An OAuth 2.1 client-credentials grant exchanged for an access token."""

    token_url: str
    client_id: str
    client_secret: str
    scope: str = ""
    placement: ClassVar[str] = PLACEMENT_OAUTH_CLIENT_CREDENTIALS

    def registry_fields(self) -> dict[str, str]:
        # `client_secret` is the secret and is deliberately absent.
        return {
            "oauth_token_url": self.token_url,
            "oauth_client_id": self.client_id,
            "oauth_scope": self.scope,
        }

    def _local_headers(self, timeout_s: float) -> dict[str, str]:
        return {"Authorization": f"Bearer {_exchange_client_credentials(self, timeout_s)}"}

    def _secret(self) -> str:
        return self.client_secret


@dataclass(frozen=True)
class QueryParam(_Auth):
    """A key composed into the URL's query string under a fixed parameter name.

    Unsound and unavoidable: several hosted servers, Exa's among them, take their key
    this way, so a design with nowhere to put one does not fit the first server most
    users reach for. A URL-borne key lands in the server's access logs and in every
    intermediary, and nothing on our side fixes that. What the structured form buys is
    that the *name* is routing metadata and the *value* is a secret, told apart by
    construction rather than by a string splice.
    """

    name: str
    value: str
    placement: ClassVar[str] = PLACEMENT_QUERY_PARAM

    def registry_fields(self) -> dict[str, str]:
        # `value` is the secret and is deliberately absent.
        return {"query_param_name": self.name}

    def _local_query(self) -> dict[str, str]:
        return {self.name: self.value}

    def _secret(self) -> str:
        return self.value


def _exchange_client_credentials(auth: OAuthClientCredentials, timeout_s: float) -> str:
    """Trade the client secret for an access token, for the local run only.

    Separate function rather than an inline call so a test can stand in for the one
    piece of this module that talks to an authorization server.
    """
    import httpx

    form = {
        "grant_type": "client_credentials",
        "client_id": auth.client_id,
        "client_secret": auth.client_secret,
    }
    if auth.scope:
        form["scope"] = auth.scope
    response = httpx.post(auth.token_url, data=form, timeout=timeout_s)
    response.raise_for_status()
    token = response.json().get("access_token")
    if not token:
        # Named without the body: a token endpoint's error payload can echo the client
        # secret back, and this message is the kind of thing that ends up in a log.
        raise RuntimeError(f"the token endpoint at {auth.token_url} returned no access_token")
    return str(token)


# --------------------------------------------------------------------------
# What a tool records about where it came from
# --------------------------------------------------------------------------

#: The attribute each returned tool carries its reference under. Named, because the
#: attribute must be read in exactly one place — `mcp_tool_reference` below — and
#: `cmpnd.packaging` reads that instead of reaching for a string.
MCP_REFERENCE_ATTR = "_cmpnd_mcp_reference"


@dataclass(frozen=True)
class McpToolReference:
    """Where a tool came from, in the terms the org's tool-server registry uses.

    Serializable by construction: strings only, no secret, no live object. This is what
    a deploy sends and what a settings page renders.
    """

    server_url: str
    tool_name: str
    credential_name: str | None = None
    placement: str | None = None
    placement_fields: Mapping[str, str] = field(default_factory=dict)
    result_mode: Literal["text", "structured"] = field(default="text", compare=False)


def mcp_tool_reference(tool: object) -> McpToolReference | None:
    """The reference `mcp_tools` recorded on `tool`, or None if it recorded none."""
    reference = getattr(tool, MCP_REFERENCE_ATTR, None)
    return reference if isinstance(reference, McpToolReference) else None


# --------------------------------------------------------------------------
# What the org's registry pinned, and the Python signature synthesized from it
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class PinnedTool:
    """One tool as the org's tool-server registry holds it.

    A reference (above) is what a *program* declares; this is what the *platform* agreed
    that declaration means. The two are resolved against each other at deploy time, and
    the reduced schema here — self-contained, `$ref`-free, `type` always an array — is
    the document the platform will validate every call against. It is deliberately the
    platform's copy and not the raw schema the live session handed the SDK: a bundle
    built from the raw one would declare a shape nothing downstream enforces.
    """

    server_url: str
    tool_name: str
    schema_hash: str
    input_schema: Mapping[str, Any]
    description: str = ""


@dataclass(frozen=True)
class ToolParameter:
    """One parameter of a synthesized signature."""

    name: str
    annotation: str | None
    """Rendered Python annotation text, or None when the schema said nothing mappable."""
    required: bool
    """Required parameters carry no default; the rest default to None."""


@dataclass(frozen=True)
class ToolSignature:
    """A deployable MCP tool's Python signature, synthesized from its pinned schema."""

    name: str
    parameters: tuple[ToolParameter, ...]

    @property
    def parameter_names(self) -> list[str]:
        """The parameter names, in order. This is the list the bundle declares."""
        return [parameter.name for parameter in self.parameters]

    @property
    def rendered(self) -> str:
        """The text between the `def`'s parentheses."""
        parts: list[str] = []
        for parameter in self.parameters:
            part = parameter.name
            if parameter.annotation is not None:
                part += f": {parameter.annotation}"
            if not parameter.required:
                part += " = None"
            parts.append(part)
        return ", ".join(parts)


#: The reduced profile's `type` names, mapped to the Python annotation each becomes.
#: Closed on purpose — a name outside this table annotates nothing at all rather than
#: annotating wrongly, because a wrong annotation is what the model reads and believes.
_JSON_TYPE_TO_PYTHON = {
    "string": "str",
    "integer": "int",
    "number": "float",
    "boolean": "bool",
    "array": "list",
    "object": "dict",
    "null": "None",
}


def synthesized_signature(pinned: PinnedTool) -> ToolSignature:
    """Derive a deployed MCP tool's Python signature from its pinned reduced schema.

    **This is the single implementation of that rule**, and two things consume its
    output, so neither can be changed without the other:

    * the generated stub `cmpnd.packaging` emits into the bundle, whose `def` this is;
    * the worker's positional binding of an interpreter call against the `parameters`
      list the bundle declares, which serve forwards verbatim.

    The rule:

    * **Order** is the reduced document's `required` list, in the order it lists them,
      then every remaining key of `properties` in the order the document lists them.
      The reduced document is canonical JSON — object keys sorted — so a `properties`
      bag has one deterministic order and this is reproducible from the hash alone.
      Required parameters carry no default; the rest default to None.
    * **Annotations** come from the reduced `type`, which the profile always writes as an
      array of type names. Each name maps through [_JSON_TYPE_TO_PYTHON]; an optional
      parameter gains `| None`; a name the table does not carry produces no annotation
      rather than a wrong one.
    * **A name that cannot be a Python parameter refuses the deploy**, naming the tool,
      the property and the reason. It is never mangled — the name has to reach the MCP
      server unchanged, so renaming it here would send the server an argument it never
      declared and call it the user's fault.

    Synthesizing rather than emitting `*args, **kwargs`: `dspy.RLM` builds each callable
    stub and each prompt entry from `inspect.signature(tool.func)`, so a tool the model
    cannot see a signature for is a tool it cannot call. (A local run has no better
    source — DSPy's own MCP conversion gives its closure a bare `(*args, **kwargs)` — so
    the deployed program's signature is strictly more informative than the local one's.)
    """
    _refuse_a_name_that_is_not_a_python_identifier(pinned, pinned.tool_name, "tool")

    properties = pinned.input_schema.get("properties")
    properties = properties if isinstance(properties, Mapping) else {}

    ordered: list[str] = []
    required: set[str] = set()
    for name in _string_list(pinned.input_schema.get("required")):
        if name in required:
            # `required` is a list and nothing upstream dedupes it. A repeated name
            # would emit a `def` with the same parameter twice, which does not parse.
            continue
        required.add(name)
        ordered.append(name)
    ordered.extend(name for name in properties if name not in required)

    parameters: list[ToolParameter] = []
    for name in ordered:
        _refuse_a_name_that_is_not_a_python_identifier(pinned, name, "property")
        schema = properties.get(name)
        declared = schema.get("type") if isinstance(schema, Mapping) else None
        parameters.append(
            ToolParameter(
                name=name,
                annotation=_annotation(declared, required=name in required),
                required=name in required,
            )
        )
    return ToolSignature(name=pinned.tool_name, parameters=tuple(parameters))


def _annotation(declared: Any, *, required: bool) -> str | None:
    """The annotation text for one property's `type`, or None to annotate nothing.

    A bare string is read as the one-member list it means: the reduced profile always
    writes an array, so that branch is for a document that did not come from the
    reducer — a hand-written fixture, or a profile that widens later.
    """
    if isinstance(declared, str):
        names = [declared]
    elif isinstance(declared, list):
        names = [item for item in declared if isinstance(item, str)]
        if len(names) != len(declared):
            return None
    else:
        return None

    rendered: list[str] = []
    for name in names:
        python = _JSON_TYPE_TO_PYTHON.get(name)
        if python is None:
            # One unreadable member makes the whole union unreadable: narrowing it to
            # the members we did recognize would annotate away a value the server
            # accepts, and the model reads the annotation as the truth.
            return None
        if python not in rendered:
            rendered.append(python)
    if not rendered:
        return None

    if not required and "None" not in rendered:
        rendered.append("None")
    # `None` last whatever order the document used, because `str | None` is the shape
    # every Python reader — and every model trained on Python — expects to see.
    rendered.sort(key=lambda text: text == "None")
    return " | ".join(rendered)


def _string_list(value: Any) -> list[str]:
    """The strings in `value`, if it is a list. Anything else reads as an empty list."""
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


#: The clause naming what was refused and what the generated program needed it for. Two
#: entries, because a tool becomes a `def` and its arguments become that `def`'s
#: parameters — and a reader whose deploy was refused is asking which of the two they are
#: looking at.
_NAME_ROLES = {
    "tool": "its name {name!r} is {reason}, and a deployed MCP tool becomes a Python function of that name",
    "property": "the argument {name!r} its server declares is {reason}, and each argument becomes "
    "a parameter of the Python function a deployed MCP tool becomes",
}


def _refuse_a_name_that_is_not_a_python_identifier(pinned: PinnedTool, name: str, role: str) -> None:
    """Refuse a deploy whose generated source could not name `name`.

    Soft keywords (`match`, `case`, `type`, `_`) are deliberately allowed: they are
    ordinary identifiers everywhere a parameter or a function name can appear, and
    refusing them would refuse tools that work.
    """
    if name.isidentifier() and not keyword.iskeyword(name):
        return
    reason = "a Python keyword" if name.isidentifier() else "not a Python identifier"
    clause = _NAME_ROLES[role].format(name=name, reason=reason)
    raise ValueError(
        f"the tool {pinned.tool_name!r} on {pinned.server_url} cannot be deployed: {clause}. "
        "Renaming it here is not an option — the name has to reach the server unchanged — so "
        "leave this tool out of the program's tools, or rename it on the server."
    )


#: How a bare `dspy.Tool.from_mcp_tool` tool is told apart from every other kind: DSPy's
#: `convert_mcp_tool` returns a `Tool` whose `func` is a closure defined inside it, over
#: `session` and `tool`. `tests/test_mcp_tools.py::TestBareToolDetection` pins that
#: shape, so a change in DSPy turns into a red test rather than into a deploy that
#: packages DSPy's own closure body as the user's tool.
DSPY_MCP_CONVERTER_MODULE = "dspy.utils.mcp"
DSPY_MCP_CONVERTER_QUALNAME_PREFIX = "convert_mcp_tool.<locals>."


def is_bare_mcp_tool(tool: object) -> bool:
    """True for a tool built with `dspy.Tool.from_mcp_tool` and not with `mcp_tools`."""
    if mcp_tool_reference(tool) is not None:
        return False
    func = getattr(tool, "func", None)
    if func is None:
        return False
    return getattr(func, "__module__", "") == DSPY_MCP_CONVERTER_MODULE and getattr(
        func, "__qualname__", ""
    ).startswith(DSPY_MCP_CONVERTER_QUALNAME_PREFIX)


# --------------------------------------------------------------------------
# The session host
# --------------------------------------------------------------------------


class _SessionHost:
    """One long-lived thread and event loop that owns every MCP session this
    process opens, and marshals every tool call back onto it.

    Why it exists: an MCP client session binds to the event loop it was opened on, and
    `dspy.Tool.__call__` runs an async tool body with `asyncio.run` — a *fresh* loop —
    whenever no loop is already running. A session opened on a loop that has since
    closed is dead by the time ReAct reaches for the tool. `mcp_tools` is synchronous
    precisely so the notebook flow in the module docstring works, which leaves nothing
    else to own the session's loop.

    The alternative DSPy documents — everything inside one `async with` — is still
    available to anyone who wants it, and it is the reason this class stays small: it
    manages a lifetime, and no protocol.
    """

    _lock: ClassVar[threading.Lock] = threading.Lock()
    _instance: ClassVar[_SessionHost | None] = None

    def __init__(self) -> None:
        self._loop = asyncio.new_event_loop()
        self._stacks: list[AsyncExitStack] = []
        self._thread = threading.Thread(target=self._serve, name="cmpnd-mcp-sessions", daemon=True)
        self._thread.start()

    @classmethod
    def shared(cls) -> _SessionHost:
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls()
                atexit.register(cls._instance.close)
            return cls._instance

    def _serve(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def run(self, coro: Coroutine[Any, Any, Any]) -> Any:
        """Run `coro` on the host loop from a synchronous caller, and wait."""
        return asyncio.run_coroutine_threadsafe(coro, self._loop).result()

    def marshalled(self, func: Callable[..., Any]) -> Callable[..., Any]:
        """Wrap an async tool body so calling it from any loop reaches the host loop."""
        loop = self._loop

        async def _cmpnd_mcp_call(*args: Any, **kwargs: Any) -> Any:
            if asyncio.get_running_loop() is loop:
                return await func(*args, **kwargs)
            return await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(func(*args, **kwargs), loop))

        return _cmpnd_mcp_call

    def adopt(self, stack: AsyncExitStack) -> None:
        self._stacks.append(stack)

    def close(self) -> None:
        """Close every session, then stop the loop. Registered with `atexit`."""
        # The MCP client library logs a warning when its DELETE of the session fails,
        # and at interpreter shutdown that failure is expected: the loop is stopping and
        # the server will expire the session on its own. Printed after the command's
        # last line, it reads as a fault in whatever the user just ran. Raised here
        # rather than globally so a termination failure during real work still surfaces.
        logging.getLogger("mcp.client.streamable_http").setLevel(logging.ERROR)

        async def _close_all() -> None:
            while self._stacks:
                await self._stacks.pop().aclose()

        try:
            self.run(_close_all())
        except Exception:
            # Interpreter shutdown: a transport whose socket is already gone raises on
            # close, and there is nothing useful left to do about it. Stopping the loop
            # below is what actually matters.
            pass
        self._loop.call_soon_threadsafe(self._loop.stop)


_MCP_IS_NOT_INSTALLED = (
    "cmpnd.mcp_tools needs the MCP client library, which is an optional extra. "
    "Install it with `pip install 'cmpnd[mcp]'` (or `uv add 'cmpnd[mcp]'`)."
)

# How long a tool call may take to be answered on the server-sent stream. The stream
# is meant to idle between messages, and the older client took this as a separate
# `sse_read_timeout` argument that cmpnd left at its default. The newer client folds
# every timeout into one httpx client, so cmpnd has to name it to keep `timeout_s`
# from cutting a long-running tool call short. It is NOT what bounds discovery —
# `_connect` holds the caller's `timeout_s` over initialize and the tool listing,
# because a budget that governs only the connect phase is no budget at all.
_TOOL_CALL_READ_TIMEOUT_S = 300.0


def _installed_mcp_version() -> str:
    """The installed MCP client library's version, for a message that has to name it."""
    from importlib import metadata

    try:
        return metadata.version("mcp")
    except Exception:
        return "unknown version"


@asynccontextmanager
async def _streamable_http_streams(
    url: str, headers: Mapping[str, str], timeout_s: float
) -> AsyncGenerator[tuple[Any, Any]]:
    """Yield the read and write streams of a streamable-HTTP session to `url`.

    Two generations of the MCP client library reach the same transport by different
    shapes, and this is where the difference stops: `streamable_http_client` takes a
    prebuilt httpx client, `streamablehttp_client` takes `headers` and `timeout`, and
    the older one yields a third value (a session-id getter) that nothing here reads.
    Which spelling exists is not a reliable guide to which shape it has — a client
    library carrying both names yields three values from either — so the streams are
    taken by position rather than unpacked.

    Raises `ImportError` naming what to install when the library is absent, and a
    different one naming the installed version when it is present but exposes neither
    transport.
    """
    try:
        import mcp.client.streamable_http as transport  # pyright: ignore[reportMissingImports]
    except ImportError as exc:
        raise ImportError(_MCP_IS_NOT_INSTALLED) from exc

    with_prebuilt_client = getattr(transport, "streamable_http_client", None)
    if with_prebuilt_client is not None:
        httpx_module = getattr(transport, "httpx2", None) or getattr(transport, "httpx", None)
        timeout: Any = timeout_s
        if httpx_module is not None:
            timeout = httpx_module.Timeout(timeout_s, read=_TOOL_CALL_READ_TIMEOUT_S)
        http_client = transport.create_mcp_http_client(headers=dict(headers), timeout=timeout)
        # A client the transport did not create is a client the transport does not
        # close, so it is closed here — after the session that uses it.
        async with http_client, with_prebuilt_client(url, http_client=http_client) as streams:
            yield streams[0], streams[1]
        return

    with_headers = getattr(transport, "streamablehttp_client", None)
    if with_headers is None:
        raise ImportError(
            f"cmpnd.mcp_tools cannot drive the installed MCP client library "
            f"({_installed_mcp_version()}): mcp.client.streamable_http exposes neither "
            "`streamable_http_client` nor `streamablehttp_client`, the two streamable-HTTP "
            "transports cmpnd speaks. Install a version that has one of them."
        )

    async with with_headers(url, headers=dict(headers), timeout=timeout_s) as streams:
        yield streams[0], streams[1]


def _connect(url: str, headers: Mapping[str, str], timeout_s: float) -> tuple[Any, list[Any]]:
    """Open a session to `url` on the shared host loop and list the server's tools.

    The one function in this module that dials a network, kept separate so everything
    around it — the refusals, the conversion, the recording — is testable without one.

    `timeout_s` bounds the whole of that: connecting, the initialize handshake and the
    tool listing. It is held here rather than left to the transport because neither
    client generation bounds those two calls by it — the modern one reads them on a
    stream whose budget is a tool call's, and a caller asking for five seconds is
    asking about the server answering at all, not about one socket read.
    """
    host = _SessionHost.shared()

    async def _open() -> tuple[Any, list[Any]]:
        try:
            from mcp import ClientSession  # pyright: ignore[reportMissingImports]
        except ImportError as exc:
            raise ImportError(_MCP_IS_NOT_INSTALLED) from exc

        async def _discover() -> tuple[Any, list[Any], AsyncExitStack]:
            # The stack is opened and, on any failure, closed inside this coroutine:
            # the transport's cancel scopes must be exited by the task that entered
            # them, and on timeout that task is this one rather than its caller.
            stack = AsyncExitStack()
            try:
                read, write = await stack.enter_async_context(_streamable_http_streams(url, headers, timeout_s))
                session = await stack.enter_async_context(ClientSession(read, write))
                await session.initialize()
                listing = await session.list_tools()
            except BaseException:
                await stack.aclose()
                raise
            return session, list(listing.tools), stack

        try:
            session, tools, stack = await asyncio.wait_for(_discover(), timeout_s)
        except asyncio.TimeoutError as exc:
            raise TimeoutError(
                f"the MCP server at {url} did not finish listing its tools within {timeout_s}s. "
                "cmpnd.mcp_tools connects, initializes and reads the listing within the timeout you "
                "pass it, so that a server which never answers costs you that and no more. Raise "
                "timeout_s if the server is simply slow to start."
            ) from exc
        host.adopt(stack)
        return session, tools

    return host.run(_open())


# --------------------------------------------------------------------------
# What the SDK knows about a server, and where it learns it
# --------------------------------------------------------------------------

#: The file `mcp_tools` reads a server's facts from before it asks the registry. A
#: program's download includes it.
MCP_SERVERS_FILE = "mcp_servers.json"

#: The environment variable that gives the file's path, for a program run from a
#: directory other than the one that holds the file.
MCP_SERVERS_FILE_VARIABLE = "CMPND_MCP_SERVERS_FILE"

#: Each placement's non-secret fields, as (required, optional). The names are the ones
#: the credential's seal route takes and `registry_fields` returns. The empty placement
#: is a server that takes no credential.
_PLACEMENT_FIELDS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "": ((), ()),
    PLACEMENT_BEARER: ((), ()),
    PLACEMENT_QUERY_PARAM: (("query_param_name",), ()),
    PLACEMENT_OAUTH_CLIENT_CREDENTIALS: (("oauth_token_url", "oauth_client_id"), ("oauth_scope",)),
}
_ALL_PLACEMENT_FIELDS = ("query_param_name", "oauth_token_url", "oauth_client_id", "oauth_scope")
_SERVER_FIELDS = frozenset({"url", "credential_name", "placement", "tools", *_ALL_PLACEMENT_FIELDS})
_TOOL_FIELDS = frozenset({"name", "description", "input_schema", "schema_hash"})


def credential_variable(credential_name: str) -> str:
    """The environment variable a run outside Cmpnd reads the credential `credential_name` from.

    The credential's name upper-cased, with every character outside `A-Z` and `0-9`
    replaced by `_`: the credential `exa-prod` is read from `EXA_PROD`. This function is
    the one statement of that rule. `mcp_tools`, its errors and `cmpnd tool-servers show`
    all call it.
    """
    return re.sub(r"[^A-Z0-9]", "_", credential_name.upper())


@dataclass(frozen=True)
class McpServer:
    """One MCP server as `mcp_tools` learns it, from `mcp_servers.json` or the registry.

    Strings and pinned tools only, and no secret: the credential's value lives in the
    environment variable `credential_variable(credential_name)` names.
    """

    url: str
    credential_name: str
    """The credential the server spends, or empty for a server that takes none."""
    placement: str | None
    """`bearer`, `query_param`, `oauth_client_credentials`, empty for no credential, or
    None when the source did not state it."""
    placement_fields: Mapping[str, str]
    """The placement's non-secret fields, keyed as `registry_fields` keys them."""
    tools: tuple[PinnedTool, ...]
    source: str
    """Where these facts came from, for a message that has to say so."""


def mcp_servers_file() -> Path | None:
    """The `mcp_servers.json` this process reads, or None when there is none.

    The path in `CMPND_MCP_SERVERS_FILE` when that is set, and otherwise
    `mcp_servers.json` in the current working directory. A path the variable names
    must exist, because a person who set it meant a file.
    """
    named = os.environ.get(MCP_SERVERS_FILE_VARIABLE)
    if named:
        path = Path(named)
        if not path.is_file():
            raise FileNotFoundError(
                f"{MCP_SERVERS_FILE_VARIABLE} is set to {named}, and there is no file there. "
                f"Set it to the path of the program's {MCP_SERVERS_FILE}, or unset it to read "
                f"{MCP_SERVERS_FILE} from the current directory."
            )
        return path
    path = Path.cwd() / MCP_SERVERS_FILE
    return path if path.is_file() else None


def read_mcp_servers_file(path: Path) -> list[McpServer]:
    """Read every server `path` lists, refusing a malformed file by naming the field.

    The file is one JSON object::

        {"servers": [{
            "url": "https://mcp.exa.ai/mcp",
            "credential_name": "exa-prod",
            "placement": "query_param",
            "query_param_name": "exaApiKey",
            "tools": [{"name": "web_search_exa", "description": "…",
                       "schema_hash": "sha256:…", "input_schema": {…}}]
        }]}

    `placement` is `bearer`, `query_param`, `oauth_client_credentials`, or empty for a
    server that takes no credential, and `credential_name` is empty exactly when
    `placement` is. `query_param` requires `query_param_name`.
    `oauth_client_credentials` requires `oauth_token_url` and `oauth_client_id`, and
    takes an optional `oauth_scope`. A server lists only its own placement's fields.
    Each tool is pinned as the registry pins it: `input_schema` is the reduced schema
    and `schema_hash` its hash. No other field is accepted, at any level.
    """
    where = str(path)
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise ValueError(f"{where} is not valid JSON: {exc}") from None
    return _servers_from_document(document, where)


def _servers_from_document(document: Any, where: str) -> list[McpServer]:
    def refuse(field: str, problem: str) -> NoReturn:
        raise ValueError(f"{where} is malformed: {field} {problem}.")

    if not isinstance(document, dict):
        refuse("servers", "must be the one field of a JSON object")
    for unknown in sorted(set(document) - {"servers"}):
        refuse(unknown, "is not a field of this file")
    if "servers" not in document:
        refuse("servers", "is missing")
    entries = document["servers"]
    if not isinstance(entries, list):
        refuse("servers", "must be a list")

    servers: list[McpServer] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        at = f"servers[{index}]"
        if not isinstance(entry, dict):
            refuse(at, "must be an object")
        for unknown in sorted(set(entry) - _SERVER_FIELDS):
            refuse(f"{at}.{unknown}", "is not a field of a server")

        def string(field: str, *, at: str = at, entry: dict[str, Any] = entry, nonempty: bool = False) -> str:
            if field not in entry:
                refuse(f"{at}.{field}", "is missing")
            value = entry[field]
            if not isinstance(value, str):
                refuse(f"{at}.{field}", "must be a string")
            if nonempty and not value:
                refuse(f"{at}.{field}", "must not be empty")
            return value

        url = string("url", nonempty=True)
        try:
            _refuse_a_credential_in_the_url(url)
        except ValueError:
            refuse(f"{at}.url", "must be a credential-free http or https URL, with no query string")
        if url.removesuffix("/") in seen:
            refuse(f"{at}.url", "names a server an earlier entry names")
        seen.add(url.removesuffix("/"))

        credential_name = string("credential_name")
        placement = string("placement")
        if placement not in _PLACEMENT_FIELDS:
            refuse(f"{at}.placement", "must be bearer, query_param, oauth_client_credentials, or empty")
        if credential_name and not placement:
            refuse(f"{at}.placement", "is empty, but credential_name names a credential")
        if placement and not credential_name:
            refuse(f"{at}.credential_name", f"is empty, but placement is {placement}")

        required, optional = _PLACEMENT_FIELDS[placement]
        fields: dict[str, str] = {}
        for name in _ALL_PLACEMENT_FIELDS:
            if name in required:
                fields[name] = string(name, nonempty=True)
            elif name in entry:
                if name not in optional:
                    refuse(f"{at}.{name}", f"does not belong to the placement {placement or '(none)'}")
                fields[name] = string(name)

        if "tools" not in entry:
            refuse(f"{at}.tools", "is missing")
        if not isinstance(entry["tools"], list):
            refuse(f"{at}.tools", "must be a list")
        tools: list[PinnedTool] = []
        for tool_index, tool in enumerate(entry["tools"]):
            tool_at = f"{at}.tools[{tool_index}]"
            if not isinstance(tool, dict):
                refuse(tool_at, "must be an object")
            for unknown in sorted(set(tool) - _TOOL_FIELDS):
                refuse(f"{tool_at}.{unknown}", "is not a field of a tool")
            if "input_schema" not in tool:
                refuse(f"{tool_at}.input_schema", "is missing")
            if not isinstance(tool["input_schema"], dict):
                refuse(f"{tool_at}.input_schema", "must be an object")
            tools.append(
                PinnedTool(
                    server_url=url,
                    tool_name=string("name", at=tool_at, entry=tool, nonempty=True),
                    schema_hash=string("schema_hash", at=tool_at, entry=tool, nonempty=True),
                    input_schema=tool["input_schema"],
                    description=string("description", at=tool_at, entry=tool),
                )
            )

        servers.append(
            McpServer(
                url=url,
                credential_name=credential_name,
                placement=placement,
                placement_fields=fields,
                tools=tuple(tools),
                source=where,
            )
        )
    return servers


def _server_from_file(url: str) -> McpServer | None:
    """The server at `url` as `mcp_servers.json` states it, or None when the file does not."""
    path = mcp_servers_file()
    if path is None:
        return None
    wanted = url.removesuffix("/")
    return next((server for server in read_mcp_servers_file(path) if server.url.removesuffix("/") == wanted), None)


_NO_PLATFORM_REGISTRY = object()

_REGISTRY_SOURCE = "your organization's tool-server registry"


def _registered_server(url: str, timeout_s: float) -> McpServer | None | object:
    """Read the configured org's registry entry and allow-listed pinned tools for ``url``.

    ``_NO_PLATFORM_REGISTRY`` means cmpnd is unconfigured or the server predates
    the registry route, so notebook use keeps its existing direct connection.
    ``None`` means the configured registry answered and does not know this server.

    The registry states the credential's name. Its placement and the placement's fields
    are read from the server's entry when the entry states them, and `placement` is None
    when it does not.
    """
    from . import _http, configuration

    config = configuration.get_config()
    if config is None:
        return _NO_PLATFORM_REGISTRY

    headers = {"X-API-Key": config.api_key}
    with _http.new_client(timeout=timeout_s) as client:
        listing = client.get(config.endpoints.url("GET", "/api/v1/org/tool-servers"), headers=headers)
        if listing.status_code == 404:
            return _NO_PLATFORM_REGISTRY
        listing.raise_for_status()
        servers = (listing.json() or {}).get("tool_servers") or []
        server = next(
            (item for item in servers if str(item.get("url", "")).removesuffix("/") == url.removesuffix("/")),
            None,
        )
        if server is None:
            return None
        detail = client.get(config.endpoints.url("GET", f"/api/v1/org/tool-servers/{server['id']}"), headers=headers)
        detail.raise_for_status()
    answer = detail.json() or {}
    stated = answer.get("server") or server
    placement = stated.get("placement")
    if placement is not None and placement not in _PLACEMENT_FIELDS:
        raise ValueError(f"{_REGISTRY_SOURCE} states the placement {placement!r} for {url}, which this SDK cannot use")
    return McpServer(
        url=url,
        credential_name=str(stated.get("credential_name") or ""),
        placement=placement,
        placement_fields={
            name: stated[name] for name in _ALL_PLACEMENT_FIELDS if isinstance(stated.get(name), str) and stated[name]
        },
        tools=tuple(
            PinnedTool(
                server_url=url,
                tool_name=str(tool.get("name", "")),
                schema_hash=str(tool.get("schema_hash", "")),
                input_schema=registry_schema(tool),
                description=str(tool.get("description", "")),
            )
            for tool in answer.get("tools") or []
            if tool.get("allow_listed") is True
        ),
        source=_REGISTRY_SOURCE,
    )


def registry_schema(tool: Mapping[str, Any]) -> Mapping[str, Any]:
    """Require the registry's pinned schema before constructing a callable declaration."""
    schema = tool.get("input_schema")
    if not isinstance(schema, dict):
        raise ValueError(
            f"the registry could not supply the pinned schema for tool {tool.get('name')!r}; "
            "restore the tool registry and refresh the server before deploying"
        )
    return schema


# --------------------------------------------------------------------------
# The credential, from the environment
# --------------------------------------------------------------------------


def _auth_from_environment(server: McpServer) -> tuple[_Auth | None, str | None]:
    """The auth a local run spends on `server`, or the reason it has none.

    Answers `(auth, None)` when the variable is set, `(None, None)` for a server that
    takes no credential, and `(None, reason)` when the tools can only describe
    themselves. `reason` holds `{tool}` where the tool's name goes, and never the
    secret.
    """
    if server.placement is None:
        named = f"the credential {server.credential_name!r}" if server.credential_name else "no credential"
        return None, (
            f"{{tool}} can't run here. {server.source[0].upper()}{server.source[1:]} names {named} for "
            f"{server.url}, but not how the server takes it. Run the program beside the {MCP_SERVERS_FILE} "
            "its download includes, or pass auth= to cmpnd.mcp_tools."
        )
    if not server.placement:
        return None, None

    variable = credential_variable(server.credential_name)
    secret = os.environ.get(variable)
    if not secret:
        return None, (
            f"{{tool}} can't run here. Its MCP server {server.url} takes the credential "
            f"{server.credential_name!r}, and the environment variable {variable} is not set. "
            f"Set {variable} to that credential and run the program again."
        )
    fields = server.placement_fields
    if server.placement == PLACEMENT_BEARER:
        return Bearer(secret), None
    if server.placement == PLACEMENT_QUERY_PARAM:
        return QueryParam(fields["query_param_name"], secret), None
    return (
        OAuthClientCredentials(
            token_url=fields["oauth_token_url"],
            client_id=fields["oauth_client_id"],
            client_secret=secret,
            scope=fields.get("oauth_scope", ""),
        ),
        None,
    )


class _RedactSecrets(logging.Filter):
    """Replace each secret a local run of this process spends in a log record.

    `httpx` logs every request's URL, and a `query_param` credential is part of it.
    """

    def __init__(self) -> None:
        super().__init__()
        self.secrets: set[str] = set()

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:
            return True
        redacted = message
        for secret in self.secrets:
            redacted = redacted.replace(secret, "[redacted]")
        if redacted != message:
            record.msg, record.args = redacted, None
        return True


_REDACT = _RedactSecrets()

#: The loggers that see a request's URL or headers. A filter applies only to records a
#: logger creates itself, so each is named rather than a common parent.
_LOGGERS_THAT_SEE_REQUESTS = ("httpx", "httpcore.http11", "httpcore.connection", "mcp.client.streamable_http")


def _redact_in_logs(secret: str) -> None:
    _REDACT.secrets.update(_secret_forms(secret))
    for name in _LOGGERS_THAT_SEE_REQUESTS:
        logger = logging.getLogger(name)
        if _REDACT not in logger.filters:
            logger.addFilter(_REDACT)


def _described(exc: BaseException) -> str:
    """`exc` as `Type: message`, with an exception group read down to its leaves."""
    if isinstance(exc, BaseExceptionGroup):
        return "; ".join(_described(inner) for inner in exc.exceptions)
    return f"{type(exc).__name__}: {exc}"


def _described_chain(exc: BaseException) -> str:
    """`exc` and every exception a traceback of it would print, described in turn."""
    seen: list[str] = []
    current: BaseException | None = exc
    visited: set[int] = set()
    while current is not None and id(current) not in visited:
        visited.add(id(current))
        seen.append(_described(current))
        current = current.__cause__ or (None if current.__suppress_context__ else current.__context__)
    return " <- ".join(seen)


def _secret_forms(secret: str) -> tuple[str, ...]:
    """`secret` as it can appear in text: raw, and percent-encoded as a query value."""
    return tuple(dict.fromkeys((secret, quote_plus(secret), quote(secret, safe=""))))


# --------------------------------------------------------------------------
# The constructor
# --------------------------------------------------------------------------


def _tool_from_pinned(pinned: PinnedTool, reference: McpToolReference, unavailable: str) -> dspy.Tool:
    """Build the local declaration DSPy needs without a live MCP session.

    Calling it raises `unavailable`, which says why this run has no session.
    """
    import dspy

    signature = synthesized_signature(pinned)
    namespace: dict[str, Any] = {"_unavailable": unavailable.replace("{tool}", pinned.tool_name)}
    exec(
        f"def {signature.name}({signature.rendered}):\n    raise RuntimeError(_unavailable)\n",
        namespace,
    )
    tool = dspy.Tool(
        namespace[signature.name],
        name=signature.name,
        desc=pinned.description,
        args=dict(pinned.input_schema.get("properties") or {}),
    )
    setattr(tool, MCP_REFERENCE_ATTR, reference)
    return tool


def mcp_tool(
    url: str,
    name: str,
    auth: Bearer | OAuthClientCredentials | QueryParam | None = None,
    *,
    credential_name: str | None = None,
    timeout_s: float = 30.0,
    result_mode: Literal["text", "structured"] = "text",
) -> dspy.Tool:
    """Select exactly one tool by name from the tools `mcp_tools` makes available."""
    tools = mcp_tools(url, auth, credential_name=credential_name, timeout_s=timeout_s, result_mode=result_mode)
    matches = [tool for tool in tools if tool.name == name]
    if not matches:
        raise ValueError(f"no MCP tool named {name!r} is available at {url}")
    if len(matches) > 1:
        raise ValueError(f"ambiguous MCP tool name {name!r} at {url}")
    return matches[0]


def mcp_tools(
    url: str,
    auth: Bearer | OAuthClientCredentials | QueryParam | None = None,
    *,
    credential_name: str | None = None,
    timeout_s: float = 30.0,
    result_mode: Literal["text", "structured"] = "text",
) -> list[dspy.Tool]:
    """Connect to an MCP server and return its tools, ready for `dspy.ReAct`.

    Without `auth`, the server's facts come from `mcp_servers.json` (the path in
    `CMPND_MCP_SERVERS_FILE`, or the file in the current directory), and when the file
    does not list the server, from the configured organization's tool-server registry.
    Those facts name the credential the server spends and how it takes it. The
    credential's value is read from the environment variable named after it: the name
    upper-cased, with every character outside `A-Z` and `0-9` as `_`, so `exa-prod` is
    read from `EXA_PROD` (`credential_variable`). With the variable set, the tools call
    the server. With it unset, they describe themselves, and calling one raises an error
    that names the variable. On Cmpnd the platform supplies the credential, and nothing
    is read from the environment.

    Args:
        url: The server's credential-free URL. A URL carrying a query string or
            embedded userinfo is refused — see the module docstring.
        auth: A credential passed directly, for a server no file or registry knows.
            One of `Bearer`, `OAuthClientCredentials`, `QueryParam`. When given, no
            environment variable is read.
        credential_name: Which registered credential the explicit local auth represents.
            Optional. When supplied, deploy verifies that the organization's registered
            server binding uses the same name. Serve resolves the deployed credential
            from that binding and never from this client field.
        result_mode: Use DSPy's text conversion or prefer structured content when present.
        timeout_s: How long to wait for the server to answer — connecting,
            initializing and listing its tools — and, for OAuth, on the token
            endpoint. A tool call the returned tools make later is answered on the
            session's own stream, which keeps a longer budget of its own.

    Returns:
        A list of `dspy.Tool`, each carrying an `McpToolReference` readable with
        `mcp_tool_reference`. When the file or the registry pins the server's tools,
        the list holds only those.

    Example, with `mcp_servers.json` naming the credential `exa-prod`::

        $ export EXA_PROD=…
        >>> tools = cmpnd.mcp_tools("https://mcp.exa.ai/mcp")
    """
    if result_mode not in {"text", "structured"}:
        raise ValueError(f"Unsupported MCP result mode: {result_mode!r}")
    base_url = _refuse_a_credential_in_the_url(url)

    server = _server_from_file(base_url)
    registry_unconfigured = False
    if server is None:
        try:
            registered = _registered_server(base_url, timeout_s)
        except httpx.HTTPError:
            # An explicit local credential keeps the notebook path usable while the
            # configured platform is unavailable. Authored deployment performs its
            # own authoritative registry resolution before upload.
            if auth is None:
                raise
            registered = None
        if registered is None and auth is None:
            raise ValueError(
                f"the configured platform has no registered MCP server at {base_url}, and no "
                f"{MCP_SERVERS_FILE} lists it. Register it before this program deploys:\n"
                f"    cmpnd tool-servers create --url {base_url} --credential <name>"
            )
        registry_unconfigured = registered is _NO_PLATFORM_REGISTRY
        server = registered if isinstance(registered, McpServer) else None

    pinned = {tool.tool_name for tool in server.tools} if server is not None else None

    if auth is not None:

        def explicit(tool_name: str) -> McpToolReference:
            return McpToolReference(
                server_url=base_url,
                tool_name=tool_name,
                credential_name=credential_name,
                placement=auth.placement,
                placement_fields=auth.registry_fields(),
                result_mode=result_mode,
            )

        return _live_tools(base_url, auth, pinned, explicit, timeout_s)

    if server is None:
        # Neither a file nor a configured platform knows the server, so it is dialled
        # as one that takes no credential.
        assert registry_unconfigured

        def bare(tool_name: str) -> McpToolReference:
            return McpToolReference(
                server_url=base_url, tool_name=tool_name, credential_name=credential_name, result_mode=result_mode
            )

        return _live_tools(base_url, None, None, bare, timeout_s)

    stated = server

    def reference(tool_name: str) -> McpToolReference:
        return McpToolReference(
            server_url=base_url,
            tool_name=tool_name,
            credential_name=credential_name if credential_name is not None else (stated.credential_name or None),
            placement=stated.placement or None,
            placement_fields=dict(stated.placement_fields),
            result_mode=result_mode,
        )

    found, unavailable = _auth_from_environment(stated)
    if unavailable is not None:
        return [_tool_from_pinned(tool, reference(tool.tool_name), unavailable) for tool in stated.tools]
    return _live_tools(base_url, found, pinned, reference, timeout_s)


def _live_tools(
    base_url: str,
    auth: _Auth | None,
    pinned: set[str] | None,
    reference: Callable[[str], McpToolReference],
    timeout_s: float,
) -> list[dspy.Tool]:
    """Open a session to `base_url` with `auth` and convert the tools `pinned` names.

    `pinned` None offers every tool the server lists. The credential in `auth`, passed
    directly or read from the environment, is kept out of every log and error this call
    produces.
    """
    import dspy

    if auth is None:
        session, server_tools = _connect(base_url, {}, timeout_s)
    else:
        secret = auth._secret()
        _redact_in_logs(secret)
        try:
            headers = auth._local_headers(timeout_s)
            session, server_tools = _connect(_with_query(base_url, auth._local_query()), headers, timeout_s)
        except Exception as exc:
            described = _described_chain(exc)
            forms = _secret_forms(secret)
            if not any(form in described for form in forms):
                raise
            # Raised without its cause: a transport error names the URL it dialled,
            # and a `query_param` credential is part of that URL.
            for form in forms:
                described = described.replace(form, "[redacted]")
            raise ConnectionError(f"cmpnd.mcp_tools could not open a session to {base_url}: {described}") from None

    host = _SessionHost.shared()

    class SessionTool(dspy.Tool):
        def __call__(self, **kwargs: Any) -> Any:
            # DSPy's acall owns argument parsing and callbacks. Run it on the session
            # loop without enabling async conversion for unrelated DSPy tools.
            return host.run(self.acall(**kwargs))

    tools: list[dspy.Tool] = []
    for server_tool in server_tools:
        if pinned is not None and str(server_tool.name) not in pinned:
            continue
        # DSPy's own conversion, not ours: it owns the JSON-schema-to-`args` mapping and
        # the result mapping, and a second implementation here would be a second thing
        # to keep in step with the MCP specification.
        ref = reference(str(server_tool.name))
        if ref.result_mode == "structured":
            if "result_mode" not in inspect.signature(dspy.Tool.from_mcp_tool).parameters:
                raise ValueError("Structured MCP results require DSPy 3.3.1 or later")
            converted = dspy.Tool.from_mcp_tool(session, server_tool, result_mode="structured")
        else:
            converted = dspy.Tool.from_mcp_tool(session, server_tool)
        tool = SessionTool.model_construct(**vars(converted))
        tool.func = host.marshalled(converted.func)
        setattr(tool, MCP_REFERENCE_ATTR, ref)
        tools.append(tool)
    return tools


def _with_query(url: str, query: Mapping[str, str]) -> str:
    """`url` plus `query`, percent-encoded. Local connections only.

    Encoded rather than concatenated because a value containing `&`, `#` or `/` would
    otherwise escape the query into the path or the authority.
    """
    if not query:
        return url
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(dict(query)), parts.fragment))


def _refuse_a_credential_in_the_url(url: str) -> str:
    """Return `url` unchanged, or raise naming the explicit form to use instead.

    Never echoes a value out of the URL: the whole reason for refusing is that one of
    them is a secret, and a refusal that prints it has published it to whatever reads
    the terminal. Parameter names are echoed, because they are routing metadata and
    because naming them is what makes the fix mechanical.
    """
    parts = urlsplit(url)

    if parts.scheme not in ("http", "https"):
        raise ValueError(
            f"cmpnd.mcp_tools needs an http or https MCP server URL, and {parts.scheme or url!r} is neither. "
            "A deployed program reaches its tool servers over the network through the platform's "
            "credentialed egress, which dials an https destination — a stdio or local-process server has "
            "no address it can be reached at, so a program using one could run locally and never deploy."
        )

    if "@" in parts.netloc:
        host = parts.netloc.rsplit("@", 1)[1]
        raise ValueError(
            f"the URL for {host} carries a credential in its authority. A tool server's identity is its "
            "credential-free URL, and everything the platform keys off it — your org's named credentials, "
            "the tool allow-list, the deduplication that tells 'same server, different key' from 'different "
            "server' — breaks when a secret is stored as part of the address. Pass the credential "
            f'explicitly instead: cmpnd.mcp_tools("{parts.scheme}://{host}{parts.path}", auth=cmpnd.Bearer(key)).'
        )

    if parts.query:
        base = urlunsplit((parts.scheme, parts.netloc, parts.path, "", parts.fragment))
        names = [name for name, _ in parse_qsl(parts.query, keep_blank_values=True)]
        first = names[0] if names else "apiKey"
        raise ValueError(
            f"the URL for {parts.netloc} carries a query string ({', '.join(names)}), and a tool server's "
            "identity is its credential-free URL. Posting this URL as the server's identity would store a "
            "key in the registry as routing metadata, and 'same server, different key' would stop being "
            "distinguishable from 'different server' — which is what your org's named credentials and its "
            "tool allow-list are both keyed on. Pass the key explicitly instead:\n"
            f'    cmpnd.mcp_tools("{base}", auth=cmpnd.QueryParam("{first}", key))'
        )

    return url
