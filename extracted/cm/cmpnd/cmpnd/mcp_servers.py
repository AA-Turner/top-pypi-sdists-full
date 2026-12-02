"""`cmpnd.mcp_tools` — MCP tool servers, declared rather than guessed at.

DSPy converts a live MCP tool into a `dspy.Tool` by closing over a client session, and
neither the server URL nor the credential remains recoverable from that closure. A
deploy that inferred those facts would be guessing which key it may spend. This
constructor reads the configured organization's pinned, allowed declarations first.
Without local auth it builds declaration-only `dspy.Tool` values without dialing the
MCP server. With explicit local auth it keeps a live session and exposes only the
registered, allowed tools. It records the server URL on every tool, and deploy reads
that record::

    import cmpnd, dspy

    tools = cmpnd.mcp_tools("https://mcp.exa.ai/mcp")
    react = dspy.ReAct(MySignature, tools=tools)

When no configured registry knows the server, an explicit local credential keeps the
notebook path available by dialing it directly. The three auth shapes mirror the
placements the platform's credentialed egress supports: `Bearer`,
`OAuthClientCredentials` and `QueryParam`.

THE SECRET IS NEVER RECORDED ON THE TOOL. Only the placement's non-secret fields are —
a query parameter's *name*, an OAuth token URL and client id. A `dspy.Tool` is
serialized into prompts, saved into program state and handed to optimizers, so a
credential attached to one would travel everywhere a program does.

NOTHING IS EVER READ OUT OF THE ENVIRONMENT. No `EXA_API_KEY`, no keyring, no
`os.environ` fallback lives in this module. The platform supplies the registered
credential at run time. A caller who explicitly chooses the direct local fallback must
pass its credential, for example `cmpnd.Bearer(os.environ["EXA_API_KEY"])`.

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
import keyword
import logging
import threading
from collections.abc import AsyncGenerator, Callable, Coroutine, Mapping
from contextlib import AsyncExitStack, asynccontextmanager
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, ClassVar
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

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
# The constructor
# --------------------------------------------------------------------------

_NO_PLATFORM_REGISTRY = object()


def _registered_tools(url: str, timeout_s: float) -> list[PinnedTool] | None | object:
    """Read the configured org's pinned tools for ``url``.

    ``_NO_PLATFORM_REGISTRY`` means cmpnd is unconfigured or the server predates
    the registry route, so notebook use keeps its existing direct connection.
    ``None`` means the configured registry answered and does not know this server.
    """
    from . import _http, configuration

    config = configuration.get_config()
    if config is None:
        return _NO_PLATFORM_REGISTRY

    headers = {"X-API-Key": config.api_key}
    with _http.new_client(timeout=timeout_s) as client:
        listing = client.get(f"{config.endpoint}/api/v1/org/tool-servers", headers=headers)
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
        detail = client.get(f"{config.endpoint}/api/v1/org/tool-servers/{server['id']}", headers=headers)
        detail.raise_for_status()
    return [
        PinnedTool(
            server_url=url,
            tool_name=str(tool.get("name", "")),
            schema_hash=str(tool.get("schema_hash", "")),
            input_schema=registry_schema(tool),
            description=str(tool.get("description", "")),
        )
        for tool in (detail.json() or {}).get("tools") or []
        if tool.get("allow_listed") is True
    ]


def registry_schema(tool: Mapping[str, Any]) -> Mapping[str, Any]:
    """Require the registry's pinned schema before constructing a callable declaration."""
    schema = tool.get("input_schema")
    if not isinstance(schema, dict):
        raise ValueError(
            f"the registry could not supply the pinned schema for tool {tool.get('name')!r}; "
            "restore the tool registry and refresh the server before deploying"
        )
    return schema


def _tool_from_pinned(pinned: PinnedTool, reference: McpToolReference) -> dspy.Tool:
    """Build the local declaration DSPy needs without a live MCP session."""
    import dspy

    signature = synthesized_signature(pinned)
    namespace: dict[str, Any] = {}
    exec(
        f"def {signature.name}({signature.rendered}):\n"
        "    raise RuntimeError('this MCP tool is available when the deployed program runs')\n",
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


def mcp_tools(
    url: str,
    auth: Bearer | OAuthClientCredentials | QueryParam | None = None,
    *,
    credential_name: str | None = None,
    timeout_s: float = 30.0,
) -> list[dspy.Tool]:
    """Connect to an MCP server and return its tools, ready for `dspy.ReAct`.

    Args:
        url: The server's credential-free URL. A URL carrying a query string or
            embedded userinfo is refused — see the module docstring.
        auth: How the server wants its credential, or None for a server that wants
            none. One of `Bearer`, `OAuthClientCredentials`, `QueryParam`.
        credential_name: Which registered credential the explicit local auth represents.
            Optional. When supplied, deploy verifies that the organization's registered
            server binding uses the same name. Serve resolves the deployed credential
            from that binding and never from this client field.
        timeout_s: How long to wait for the server to answer — connecting,
            initializing and listing its tools — and, for OAuth, on the token
            endpoint. A tool call the returned tools make later is answered on the
            session's own stream, which keeps a longer budget of its own.

    Returns:
        A list of `dspy.Tool`, each carrying an `McpToolReference` readable with
        `mcp_tool_reference`.
    """
    import dspy

    base_url = _refuse_a_credential_in_the_url(url)

    def reference(tool_name: str) -> McpToolReference:
        return McpToolReference(
            server_url=base_url,
            tool_name=tool_name,
            credential_name=credential_name,
            placement=auth.placement if auth is not None else None,
            placement_fields=auth.registry_fields() if auth is not None else {},
        )

    try:
        registered = _registered_tools(base_url, timeout_s)
    except httpx.HTTPError:
        # An explicit local credential keeps the notebook path usable while the
        # configured platform is unavailable. Authored deployment performs its
        # own authoritative registry resolution before upload.
        if auth is None:
            raise
        registered = None
    if isinstance(registered, list) and auth is None:
        return [_tool_from_pinned(tool, reference(tool.tool_name)) for tool in registered]
    if registered is None and auth is None:
        raise ValueError(
            f"the configured platform has no registered MCP server at {base_url}. "
            "Register it before this program deploys:\n"
            f"    cmpnd tool-servers create --url {base_url} --credential <name>"
        )

    headers = auth._local_headers(timeout_s) if auth is not None else {}
    query = auth._local_query() if auth is not None else {}
    session, server_tools = _connect(_with_query(base_url, query), headers, timeout_s)

    host = _SessionHost.shared()
    tools: list[dspy.Tool] = []
    registered_names = {tool.tool_name for tool in registered} if isinstance(registered, list) else None
    for server_tool in server_tools:
        if registered_names is not None and str(server_tool.name) not in registered_names:
            continue
        # DSPy's own conversion, not ours: it owns the JSON-schema-to-`args` mapping and
        # the result mapping, and a second implementation here would be a second thing
        # to keep in step with the MCP specification.
        tool = dspy.Tool.from_mcp_tool(session, server_tool)
        tool.func = host.marshalled(tool.func)
        setattr(
            tool,
            MCP_REFERENCE_ATTR,
            reference(str(tool.name)),
        )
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
