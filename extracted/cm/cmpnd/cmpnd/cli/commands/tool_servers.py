"""`cmpnd tool-servers` — the MCP servers your org's programs may call tools on.

A program declares its tools in its own source, through `cmpnd.mcp_tools(url)` and
`dspy.ReAct(tools=…)`. This group is the other half: what your *organization* has
agreed those declarations may reach. A server here carries the credential it is called
with, and the allow-list of tools on it a deploy is permitted to name.

    cmpnd tool-servers create --url https://mcp.exa.ai/mcp --credential exa-prod
    cmpnd tool-servers list --text
    cmpnd tool-servers show <server_id> --text
    cmpnd tool-servers allow <server_id> web_search_exa
    cmpnd tool-servers deny <server_id> --all
    cmpnd tool-servers refresh <server_id>
    cmpnd tool-servers delete <server_id> --force

**Registering a server grants nothing.** `create` records what a server offers; `allow`
is a person saying which of it may be paid for with the org's credential, and until
somebody runs it a deploy naming any of those tools is refused. A program *declares* the
tools it wants, an owner *grants* what may be called, and a deploy is the intersection —
so nobody widens their own access by editing the code that names the tool.

`allow --all` is a standing grant over the whole server, including tools the vendor has
not published yet. `deny --all` takes it back and clears the individual grants with it,
because an owner revoking everything means everything.

`create` asks the platform to list the server's tools — the platform dials it, never this
CLI and never the app that holds your sessions and org tables.
`refresh` re-reads that listing after the vendor has changed something, so drift shows
up as a diff you approve rather than as a tool that has quietly changed shape.

`--credential` names one of the keys sealed with `cmpnd credentials create --kind mcp
--server <url>`; omit it for a server that wants none. `show` prints the environment
variable a run outside Cmpnd reads that credential from (`mcp_servers.credential_variable`).
`--name` is a label for humans, and defaults to something derived from the URL.

**Deleting a server does both destructive things at once**, and the confirmation says
so: new dispatches naming its tools are refused, AND calls from runs already in flight
start failing immediately, because the credential goes with it. `deny` is the narrower
lever: the server keeps working and one tool stops being callable.

Registering a server, and granting on one, are org-owner actions whether a browser or a CLI is asking; the
authorization sits on the API route, so a non-owner gets a 403 rather than a command
that was never there.
"""

from __future__ import annotations

import json
from argparse import ArgumentParser, _SubParsersAction
from typing import Any

from ... import mcp_servers
from .. import api_client, views
from . import provider_credentials

_ROOT = "/api/v1/org/tool-servers"


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser("tool-servers", help="Manage the MCP tool servers your org's programs may call")
    sub = parser.add_subparsers(dest="action")

    create = sub.add_parser("create", help="Register an MCP tool server and list its tools (owner only)")
    create.add_argument("--url", required=True, help="The server's credential-free URL")
    create.add_argument("--credential", default="", help="The name of a sealed credential for this server")
    create.add_argument("--name", default="", help="A label for humans (defaults to one derived from the URL)")
    create.add_argument("--json", action="store_true", help="Emit the raw JSON instead of the rendering")
    create.set_defaults(func=handle_create)

    listing = sub.add_parser("list", help="Show the tool servers your org has registered")
    views.add_text_flag(listing)
    listing.set_defaults(func=handle_list)

    show = sub.add_parser("show", help="Show one server, its credential, and its tools")
    show.add_argument("server_id", help="Server id (from `tool-servers list`)")
    show.add_argument(
        "--schemas",
        action="store_true",
        help="With --text, also print each tool's reduced argument schema — the shape the platform will enforce",
    )
    views.add_text_flag(show)
    show.set_defaults(func=handle_show)

    for verb, effect in (
        ("allow", "Permit tools on this server to be called (owner only)"),
        ("deny", "Stop tools on this server from being called (owner only)"),
    ):
        grant = sub.add_parser(verb, help=effect)
        grant.add_argument("server_id", help="Server id (from `tool-servers list`)")
        grant.add_argument("tools", nargs="*", help="Tool names, as `tool-servers show` lists them")
        # --all IS A FLAG AND NOT A LITERAL `*` ARGUMENT. An unquoted `*` globs against
        # the working directory, so `cmpnd tool-servers allow ts_x *` would send the
        # caller's filenames — and a CLI that does something surprising when the shell
        # expands an argument is a bad CLI, whatever the docs say about quoting.
        grant.add_argument(
            "--all",
            action="store_true",
            help=(
                "Every tool on the server, as a standing grant that covers tools it has not listed yet"
                if verb == "allow"
                else "Clear the standing grant AND every individual one"
            ),
        )
        grant.add_argument("--json", action="store_true", help="Emit the raw JSON instead of the rendering")
        grant.set_defaults(func=handle_allow if verb == "allow" else handle_deny)

    refresh = sub.add_parser("refresh", help="Re-read the server's tool listing and show what changed")
    refresh.add_argument("server_id", help="Server id (from `tool-servers list`)")
    refresh.add_argument("--json", action="store_true", help="Emit the raw JSON instead of the rendering")
    refresh.set_defaults(func=handle_refresh)

    delete = sub.add_parser(
        "delete",
        help="Remove a server. Refuses new dispatches AND fails calls from runs already in flight.",
    )
    delete.add_argument("server_id", help="Server id (from `tool-servers list`)")
    delete.add_argument("--force", action="store_true", help="Skip the confirmation (required when not on a terminal)")
    delete.set_defaults(func=handle_delete)


# --------------------------------------------------------------------------
# Rendering
#
# This group renders for a person by default, unlike its sibling resource groups,
# because its whole job is to let someone read an allow-list and decide about it. A
# 40-tool server as pretty-printed JSON is a scroll, not an answer. `--json` is there
# for everything that is not a person.
# --------------------------------------------------------------------------


def _render_server(payload: dict[str, Any], *, schemas: bool = False) -> None:
    """Render one server and its tools out of the envelope the platform sends.

    The platform answers `{"server": {…}, "tools": [{…}]}` — the server's own fields and
    its tools as two things rather than one nested object, because the two come from
    different places: the registry here holds the server, the allow-list and the pinned
    descriptions, and `mcp-tools` holds the reduced schemas. This reads that shape rather
    than a flattened one, so a field the platform renames breaks a rendering here instead
    of quietly showing a blank.
    """
    server = payload.get("server") or {}
    print(f"{server.get('name') or server.get('id', '')}  {server.get('url', '')}")
    print(f"  id          {server.get('id', '')}")
    print(f"  credential  {_credential_line(str(server.get('credential_name') or ''))}")
    _render_diff(payload)
    _render_tools(payload.get("tools") or [], schemas=schemas, wildcard=bool(server.get("all_tools_allowed")))


def _credential_line(credential_name: str) -> str:
    """The credential's name, and the variable a run outside Cmpnd reads it from."""
    if not credential_name:
        return "(none)"
    return f"{credential_name}  (outside Cmpnd, set {mcp_servers.credential_variable(credential_name)})"


def _render_diff(payload: dict[str, Any]) -> None:
    """What a refresh found, when the answer carries one.

    Only `refresh` sends these, and an empty diff is the common answer — so the lines
    appear when there is something to read and not otherwise. Drift is the whole reason
    that verb exists: a tool whose description changed under an allow-list entry is a
    behaviour change wearing the same name, because the description is what a model reads
    to decide what the tool does.
    """
    for label, key in (("appeared", "added"), ("disappeared", "removed"), ("changed", "changed")):
        entries = payload.get(key)
        if entries:
            print(f"  {label.ljust(11)} {', '.join(str(e) for e in entries)}")


def _render_tools(tools: list[dict[str, Any]], *, schemas: bool = False, wildcard: bool = False) -> None:
    """Each tool, whether it may be called, and — the part that is not obvious — WHY.

    A server under `allow --all` and a server whose tools were each granted by hand send
    the same `allow_listed: true` on every row, and they revoke completely differently:
    one `deny --all` undoes the first, and the second needs every name. So the wildcard
    is announced as itself, and the rows under it are marked `all` rather than `allowed`,
    instead of being flattened into thirty identical-looking decisions nobody made.
    """
    if not tools:
        if wildcard:
            print("  ALL TOOLS ALLOWED — a standing grant, covering tools this server has not listed yet")
        print("  no tools listed")
        return
    if wildcard:
        print(f"  tools (ALL {len(tools)} allowed by a standing grant — `deny --all` to take it back)")
    else:
        allow_listed = sum(1 for t in tools if t.get("allow_listed"))
        print(f"  tools ({allow_listed} of {len(tools)} allow-listed)")
    width = max(len(str(tool.get("name", ""))) for tool in tools)
    for tool in tools:
        # The allow-list mark comes first because it is the column a reader is scanning
        # for: it is what decides whether a deploy naming this tool is refused.
        mark = "allowed" if tool.get("allow_listed") else "  --   "
        if wildcard:
            mark = "  all  "
        summary = _one_line(tool.get("description") or "")
        print(f"    [{mark}] {str(tool.get('name', '')).ljust(width)}  {summary}")
        if schemas:
            # `input_schema`, the reduced document: self-contained and $ref-free, which
            # is what makes it printable at all. A tool the platform pinned without one
            # renders as `{}` rather than as a missing line.
            print(f"        {json.dumps(tool.get('input_schema') or {}, sort_keys=True)}")


def _one_line(text: str) -> str:
    """A tool description's first line, trimmed. MCP descriptions run to paragraphs."""
    first = text.strip().splitlines()[0] if text.strip() else ""
    return first if len(first) <= 88 else first[:87] + "…"


def _servers(payload: Any) -> list[dict[str, Any]]:
    """The server list out of whichever envelope the platform sent it in."""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("tool_servers", "servers", "items", "data"):
            value = payload.get(key)
            if isinstance(value, list):
                return value
    return []


# --------------------------------------------------------------------------
# Handlers
# --------------------------------------------------------------------------


def handle_create(client: api_client.ApiClient, args: Any) -> Any:
    body: dict[str, str] = {"url": args.url}
    if getattr(args, "credential", ""):
        body["credential_name"] = args.credential
    if getattr(args, "name", ""):
        body["name"] = args.name
    server = client.post(_ROOT, json=body)
    if getattr(args, "json", False):
        return server
    _render_server(server if isinstance(server, dict) else {})
    return None


def handle_list(client: api_client.ApiClient, args: Any) -> Any:
    payload = client.get(_ROOT)
    if not getattr(args, "text", False):
        return payload
    servers = _servers(payload)
    if not servers:
        print("No tool servers registered. Register one with `cmpnd tool-servers create --url …`.")
        return None
    for server in servers:
        # NO TOOL COUNT HERE, deliberately: the listing carries the servers and not their
        # tools, so a count rendered from this payload would be a confident zero on every
        # row. `show` is where the allow-list lives, and the line says so.
        print(
            f"{str(server.get('id', '')).ljust(14)} {str(server.get('name') or '').ljust(16)} "
            f"{server.get('url', '')}  [{server.get('credential_name') or 'no credential'}]"
        )
    print("Read one server's tools and its allow-list with `cmpnd tool-servers show <server_id> --text`.")
    return None


def handle_show(client: api_client.ApiClient, args: Any) -> Any:
    server = client.get(f"{_ROOT}/{args.server_id}")
    if not getattr(args, "text", False):
        return server
    _render_server(server if isinstance(server, dict) else {}, schemas=getattr(args, "schemas", False))
    return None


def handle_allow(client: api_client.ApiClient, args: Any) -> Any:
    return _grant(client, args, "allow")


def handle_deny(client: api_client.ApiClient, args: Any) -> Any:
    return _grant(client, args, "deny")


def _grant(client: api_client.ApiClient, args: Any, verb: str) -> Any:
    """Send one grant decision and render the server as it now stands.

    The both-or-neither refusal is caught HERE as well as on the route. The platform is
    the authority and refuses either way; catching it locally means the person gets the
    sentence about their own command rather than an HTTP error about a JSON body, and
    gets it without a round trip that changes nothing.
    """
    tools = list(getattr(args, "tools", None) or [])
    if getattr(args, "all", False) and tools:
        raise SystemExit(
            f"`tool-servers {verb}` takes tool names or --all, not both: they say different "
            f"things and this command will not pick one for you."
        )
    if not getattr(args, "all", False) and not tools:
        raise SystemExit(
            f"`tool-servers {verb}` needs at least one tool name, or --all. Run "
            f"`cmpnd tool-servers show {args.server_id} --text` to see what this server lists."
        )
    body: dict[str, Any] = {"all": True} if getattr(args, "all", False) else {"tools": tools}
    server = client.post(f"{_ROOT}/{args.server_id}/{verb}", json=body)
    if getattr(args, "json", False):
        return server
    _render_server(server if isinstance(server, dict) else {})
    return None


def handle_refresh(client: api_client.ApiClient, args: Any) -> Any:
    server = client.post(f"{_ROOT}/{args.server_id}/refresh")
    if getattr(args, "json", False):
        return server
    _render_server(server if isinstance(server, dict) else {})
    return None


def handle_delete(client: api_client.ApiClient, args: Any) -> Any:
    provider_credentials.confirm(
        args,
        f"tool server {args.server_id}",
        "This does BOTH destructive things at once: new dispatches naming its tools are refused, and "
        "calls from runs already in flight start failing immediately, because the server's credential "
        "goes with it. Removing one tool from the allow-list is the gentler lever and only bites at the "
        "next dispatch.",
    )
    removed = client.delete(f"{_ROOT}/{args.server_id}")
    # WHAT THE PLATFORM SAYS IT DID, not what this CLI assumed it would. The answer
    # reports how many sealed credential rows the revocation shadowed and how many pinned
    # tools went; an operator deleting a server during an incident needs to see that
    # something stopped, and a zero is the sentence they must not have to infer from
    # silence.
    revoked = (removed or {}).get("revoked_credentials") or [] if isinstance(removed, dict) else []
    return {
        "deleted": args.server_id,
        "revoked_credentials": revoked,
        "tools_forgotten": (removed or {}).get("tools_forgotten") if isinstance(removed, dict) else None,
        "effect": "new dispatches are refused, and calls from runs already in flight fail from now on",
    }
