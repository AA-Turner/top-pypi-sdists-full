"""`cmpnd credentials` — the keys your deployed programs are run with.

Two kinds of key, one command, because both answer the same question: what does the
platform spend on your behalf when a program of yours runs?

    cmpnd credentials create --name luna-exec --preset lunaroute       # a model provider
    cmpnd credentials create --kind mcp --server URL --name n …         # an MCP tool server
    cmpnd credentials list --text
    cmpnd credentials protocols luna-exec --add system_one
    cmpnd credentials default luna-exec
    cmpnd credentials delete --name luna-exec --force

`--kind` defaults to `lm` and every existing invocation keeps working untouched — the
CLI ships to users we do not control, and a flag they never typed must not change what
their scripts do. `--target` keeps sealing and deleting as it always did: the platform
reads it as the name, and as the preset when a preset by that name exists.

**`--kind lm`** is a named credential a deployed program's model calls spend. `--name`
is how deploys and runs refer to it, such as `openai` or `luna-exec`. `--preset` fills
a provider's endpoint and the protocols its host does not imply (`openai`, `anthropic`,
`lunaroute`, `typesafe`, …; the platform holds the table). `--api-base` is where the
key is spent, and wins over the preset; `bedrock` needs one, because its URL carries
the AWS region. `--protocol` states the protocols the endpoint serves
(`chat_completions`, `responses`, `converse`, `system_one`), and wins over the preset; with none,
the host implies them. `cmpnd credentials protocols` changes them later without the
key, because a protocol only picks a path under the credential's address.

**Every member of your organization sees the scheme and host of a credential's
`api_base`**, so the key belongs in the key prompt and never in the address. Sealing
under a name already in use moves every deployment and run that recorded the name to
the new credential on its next call.

**`--kind mcp`** is a key for one MCP tool server. `--server` is the server's
credential-free URL, `--name` is which of your keys for it this is (rotate a key by
running `create` again with the same `--server` and `--name`), and `--placement` says
how the server wants it — the three the platform's credentialed egress can compose:

    --placement bearer                     # an Authorization header
    --placement query_param  --query-param-name exaApiKey
    --placement oauth_client_credentials  --oauth-token-url URL --oauth-client-id ID
                                          [--oauth-scope S]

THE SECRET DOES NOT GO IN ARGV. There is deliberately no `--api-key` flag and no
`--client-secret` flag: a secret on a command line lands in shell history, in `ps`
output, and in any CI log that echoes the command. So it is read from the terminal when
there is one, and from stdin when there is not —

    cmpnd credentials create --name openai --preset openai < key.txt
    op read 'op://vault/openai/key' | cmpnd credentials create --name openai --preset openai

**Deleting a credential stops calls immediately, mid-run.** It is the "stop this now"
lever, and it differs from removing a tool from a server's allow-list, which only bites
at the next dispatch: the platform resolves a credential per call and carries it in no
grant, so a run already in flight starts failing the moment the credential is gone. The
`--force` flag exists so nobody presses that by accident, and the confirmation says
which of the two things is about to happen.

Every member reads the org's credentials with `list`, `protocols NAME` and `default`.
Every write needs the authority to decide what your organization spends: you are an org
owner, or your key was granted the `credentials:write` permission (which is how a CI
principal gets it — no key has it by default). Anything else gets a 403 saying so; ask
an owner to run it, or to enter the key on the providers page.
"""

from __future__ import annotations

import getpass
import re
import sys
import urllib.parse
from argparse import ArgumentParser, _SubParsersAction
from typing import Any

from ... import _provider_types
from .. import api_client, deprecation, views

#: The placements the platform's credentialed egress can compose a credential into.
#: Closed set, and the same three strings `cmpnd.mcp_tools`'s auth shapes record.
PLACEMENTS = ("bearer", "oauth_client_credentials", "query_param")

#: The protocols a model credential may serve. Closed set, spelled as the platform
#: spells them.
PROTOCOLS = ("chat_completions", "responses", "converse", "system_one")

_ROOT = "/api/v1/org/credentials"

#: What `create --help` says about the address, where the address is typed.
API_BASE_NOTICE = (
    "Every member of your organization sees the scheme and host of a credential's api_base, so "
    "the key belongs in the key prompt and never in the address. Sealing under a name already in "
    "use moves every deployment and run that recorded the name to the new credential on its next "
    "call."
)

#: The serve release a refusal from an older server names.
_SERVE_RELEASE = "a cmpnd server release that accepts credential names and protocols"


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser("credentials", help="Manage the keys your deployed programs are run with")
    sub = parser.add_subparsers(dest="action")

    def _identity_args(p: ArgumentParser) -> None:
        """The flags that say WHICH credential, shared by create and delete.

        Neither `--name` nor `--target` is `required=True`: argparse cannot express
        "one of these two, for this value of --kind", and `--kind mcp` names a server.
        The handler enforces it and names the flag.
        """
        p.add_argument("--kind", choices=("lm", "mcp"), default="lm", help="lm: a model provider. mcp: a tool server.")
        p.add_argument(
            "--name",
            help="[lm] The credential's name, as deploys and runs refer to it (e.g. luna-exec). "
            "[mcp] Which of your keys for that server this is (e.g. exa-prod)",
        )
        p.add_argument(
            "--target",
            help="[lm] The credential's name, as earlier releases spelled it; the platform also "
            "reads it as the preset when a preset by that name exists",
        )
        p.add_argument("--server", help="[mcp] The tool server's credential-free URL")

    def _seal_args(p: ArgumentParser) -> None:
        _identity_args(p)
        p.add_argument(
            "--preset",
            default="",
            help="[lm] Fill the endpoint and the protocols its host does not imply from a provider's "
            "preset (openai, anthropic, lunaroute, typesafe, …)",
        )
        p.add_argument(
            "--api-base",
            default="",
            help="[lm] Where the key is spent. Optional with a preset. Give one for bedrock, whose URL "
            "carries the AWS region. " + API_BASE_NOTICE,
        )
        p.add_argument(
            "--protocol",
            dest="protocols",
            action="append",
            choices=PROTOCOLS,
            help="[lm] A protocol the endpoint serves; repeat for several. Without one, the preset or the host decides",
        )
        p.add_argument(
            "--model-list-protocol",
            dest="model_list_protocol",
            choices=_provider_types.MODEL_LIST_PROTOCOLS,
            default=None,
            help="[lm] The shape of the provider's model list, which `cmpnd providers models` reads. Without "
            "one, the preset or the host decides",
        )
        p.add_argument("--placement", choices=PLACEMENTS, help="[mcp] How the server wants its credential")
        p.add_argument("--query-param-name", default="", help="[mcp, query_param] The parameter's name, not its value")
        p.add_argument("--oauth-token-url", default="", help="[mcp, oauth_client_credentials] The token endpoint")
        p.add_argument("--oauth-client-id", default="", help="[mcp, oauth_client_credentials] The client id")
        p.add_argument("--oauth-scope", default="", help="[mcp, oauth_client_credentials] Optional scope")

    create = sub.add_parser(
        "create",
        help="Seal a key for your org, or rotate one by naming the same credential again (owner only)",
        description="Seal a key under a name, or rotate one by naming it again. " + API_BASE_NOTICE,
    )
    _seal_args(create)
    create.set_defaults(func=handle_create)

    deprecation.alias(sub, "add", "create", func=handle_create, configure=_seal_args)

    listing = sub.add_parser("list", help="Show your org's credentials, their protocols and the default")
    views.add_text_flag(listing)
    listing.set_defaults(func=handle_list)

    protocols = sub.add_parser(
        "protocols",
        help="Show a credential's protocols, or change them without its key (changes are owner only)",
        description="With no flag, show the credential's protocols and whether its host implies them. "
        "--add and --remove start from those protocols; --set replaces them. A protocol only picks a "
        "path under the credential's api_base, so a change cannot send the key anywhere new.",
    )
    protocols.add_argument("name", help="The credential's name")
    protocols.add_argument("--add", nargs="+", choices=PROTOCOLS, default=None, help="Protocols to add")
    protocols.add_argument("--remove", nargs="+", choices=PROTOCOLS, default=None, help="Protocols to remove")
    protocols.add_argument("--set", nargs="+", choices=PROTOCOLS, default=None, help="The whole set")
    protocols.set_defaults(func=handle_protocols)

    model_list = sub.add_parser(
        "model-list-protocol",
        help="Show a credential's model list protocol, or set it without its key (setting is owner only)",
        description="With no flag, show the shape of the provider's model list the credential states. --set "
        "states it, and `cmpnd providers models` then reads that list. none means the platform does not "
        "read the provider's list.",
    )
    model_list.add_argument("name", help="The credential's name")
    model_list.add_argument(
        "--set",
        dest="set",
        choices=_provider_types.MODEL_LIST_PROTOCOLS,
        default=None,
        help="The model list protocol to state",
    )
    model_list.set_defaults(func=handle_model_list_protocol)

    default = sub.add_parser(
        "default",
        help="Show the org's default credential, or set or clear it (setting is owner only)",
        description="The default is the credential a deploy or run spends when it names none.",
    )
    default.add_argument("name", nargs="?", default=None, help="The credential to make the default")
    default.add_argument("--clear", action="store_true", help="Remove the default")
    default.set_defaults(func=handle_default)

    delete = sub.add_parser(
        "delete",
        help="Remove a sealed key. Calls using it start failing IMMEDIATELY, mid-run — this is the "
        "'stop it now' lever, not the 'stop it going forward' one.",
    )
    _identity_args(delete)
    delete.add_argument("--force", action="store_true", help="Skip the confirmation (required when not on a terminal)")
    delete.set_defaults(func=handle_delete)


def _read_secret(prompt: str) -> str:
    """The secret, from the terminal or from stdin — never from argv.

    `getpass` when there is a terminal, so it is not echoed to the screen and not
    captured by the shell's history. A pipe or a redirect otherwise, which is what makes
    this usable from a secret manager and from CI without ever naming the secret in a
    command.
    """
    if sys.stdin.isatty():
        return getpass.getpass(f"{prompt} (not echoed): ").strip()
    return sys.stdin.read().strip()


def _kind(args: Any) -> str:
    # `getattr` rather than `args.kind`: the REPL calls handlers directly with whatever
    # namespace it built, and an absent kind has to keep meaning `lm` there too.
    return getattr(args, "kind", "lm") or "lm"


def _reject_flags_from_the_other_kind(args: Any, kind: str) -> None:
    """Refuse a flag that belongs to the kind not being asked for.

    Silently ignoring it is the failure mode worth avoiding: `--kind mcp --target openai`
    would seal an MCP credential and leave someone believing they had touched their
    provider key.
    """
    wrong = {
        "lm": [("--server", getattr(args, "server", None))],
        "mcp": [
            ("--target", getattr(args, "target", None)),
            ("--api-base", getattr(args, "api_base", None)),
            ("--preset", getattr(args, "preset", None)),
            ("--protocol", getattr(args, "protocols", None)),
            ("--model-list-protocol", getattr(args, "model_list_protocol", None)),
        ],
    }[kind]
    named = [flag for flag, value in wrong if value]
    if named:
        raise api_client.CliError(f"{', '.join(named)} {'is' if len(named) == 1 else 'are'} not a --kind {kind} flag.")


def _lm_name(args: Any) -> tuple[str, str]:
    """The credential's name, and the wire field that carries it: `name`, or `target` for an
    invocation written before names, which keeps posting exactly the body it always did."""
    name = getattr(args, "name", None)
    target = getattr(args, "target", None)
    if name and target and name != target:
        raise api_client.CliError("--name and --target both name the credential and disagree; use --name alone.")
    if name:
        return name, "name"
    if target:
        return target, "target"
    raise api_client.CliError(
        "--name is required for a provider credential (e.g. --name openai --preset openai); "
        "--target still works as the name."
    )


def _lm_body(args: Any) -> dict[str, Any]:
    name, field = _lm_name(args)
    body: dict[str, Any] = {field: name}
    # Each field is sent only when there is one. The platform fills an omitted
    # destination from the preset, where an empty string is not a destination — it
    # would be refused as a malformed URL rather than defaulted.
    if getattr(args, "preset", ""):
        body["preset"] = args.preset
    if getattr(args, "api_base", ""):
        body["api_base"] = args.api_base
    if getattr(args, "protocols", None):
        body["protocols"] = list(dict.fromkeys(args.protocols))
    if getattr(args, "model_list_protocol", None):
        body["model_list_protocol"] = args.model_list_protocol
    return body


def _older_server(err: api_client.ApiError, what: str) -> api_client.ApiError:
    """Name the serve release a refusal from an older server needs, or return the error.

    An older server's decoder refuses a field it does not know with a 400 naming the
    field, and it has no route for the protocol and default verbs, which its mux answers
    with a bare 404. Upgrading the server is the fix for both, so the error says so.
    """
    message = str(err)
    if err.status_code == 400 and 'unknown field "model_list_protocol"' in message:
        return api_client.CliError(
            "this cmpnd server predates model list protocols, so it refused `model_list_protocol`. Leave out "
            "--model-list-protocol, or upgrade the server."
        )
    unknown = re.search(r'unknown field "(name|preset|protocols)"', message)
    if err.status_code == 400 and unknown:
        return api_client.CliError(
            f"this cmpnd server predates credential names, presets and protocols, so it refused "
            f"`{unknown.group(1)}`. It needs {_SERVE_RELEASE}. Until then, seal with "
            f"`--target <provider>` and `--api-base`."
        )
    if err.status_code in (404, 405) and ("404 page not found" in message or "Method Not Allowed" in message):
        return api_client.CliError(f"this cmpnd server has no route to {what}. It needs {_SERVE_RELEASE}.")
    return err


def _mcp_body(args: Any) -> dict[str, str]:
    server = getattr(args, "server", None)
    if not server:
        raise api_client.CliError("--server is required for an MCP credential (the tool server's URL).")
    body = {"kind": "mcp", "server": server}
    # Optional on purpose: a server with exactly one credential resolves without anyone
    # typing a name, and a server with two makes the deploy name one or be refused.
    if getattr(args, "name", None):
        body["name"] = args.name
    return body


def _mcp_placement(args: Any, body: dict[str, str]) -> None:
    placement = getattr(args, "placement", None)
    if not placement:
        raise api_client.CliError(f"--placement is required for an MCP credential; one of {', '.join(PLACEMENTS)}.")
    body["placement"] = placement

    # Each placement takes exactly its own fields. A field belonging to another one is
    # refused rather than dropped, so `--placement bearer --query-param-name k` cannot
    # look like it did something.
    fields = {
        "query_param": {"query_param_name": getattr(args, "query_param_name", "")},
        "oauth_client_credentials": {
            "oauth_token_url": getattr(args, "oauth_token_url", ""),
            "oauth_client_id": getattr(args, "oauth_client_id", ""),
            "oauth_scope": getattr(args, "oauth_scope", ""),
        },
        "bearer": {},
    }
    required = {
        "query_param": ("query_param_name",),
        "oauth_client_credentials": ("oauth_token_url", "oauth_client_id"),
        "bearer": (),
    }[placement]
    for wire_name in required:
        if not fields[placement][wire_name]:
            raise api_client.CliError(f"--{wire_name.replace('_', '-')} is required for --placement {placement}.")

    strays = [
        f"--{name.replace('_', '-')}"
        for other, group in fields.items()
        if other != placement
        for name, value in group.items()
        if value
    ]
    if strays:
        raise api_client.CliError(f"{', '.join(strays)} does not belong to --placement {placement}.")

    body.update({name: value for name, value in fields[placement].items() if value})


_SECRET_PROMPT = {
    "bearer": "MCP server token",
    "query_param": "MCP server key",
    "oauth_client_credentials": "OAuth client secret",
}


def handle_create(client: api_client.ApiClient, args: Any) -> Any:
    kind = _kind(args)
    _reject_flags_from_the_other_kind(args, kind)

    # Everything that can be decided from the flags is decided BEFORE the prompt, so a
    # missing flag does not make someone type a secret only to be told the command was
    # malformed.
    name = ""
    if kind == "lm":
        body = _lm_body(args)
        name = str(body.get("name") or body["target"])
        prompt = "Provider API key"
    else:
        body = _mcp_body(args)
        _mcp_placement(args, body)
        prompt = _SECRET_PROMPT[body["placement"]]

    secret = _read_secret(prompt)
    if not secret:
        # Told apart from a server refusal on purpose: empty stdin is a pipeline that
        # produced nothing — a secret-manager read that failed, an empty file — and
        # saying so here saves a round trip that would refuse it anyway.
        raise api_client.CliError(
            "no secret was given. Type it at the prompt, or pipe it in: `cmpnd credentials create … < key.txt`"
        )
    body["api_key"] = secret

    try:
        answer = client.post(_ROOT, json=body)
    except api_client.ApiError as err:
        raise _older_server(err, "seal a credential by name") from None
    # The confirmation names what a reader wants to check, and nothing that could carry
    # the secret: the server's answer, which never holds the key.
    if kind == "lm":
        sealed: dict[str, Any] = {"sealed": name}
        if isinstance(answer, dict):
            sealed["api_base"] = answer.get("api_base") or body.get("api_base", "")
            if answer.get("protocols"):
                sealed["protocols"] = answer["protocols"]
            if answer.get("model_list_protocol"):
                sealed["model_list_protocol"] = answer["model_list_protocol"]
                if answer.get("model_list_protocol_source"):
                    sealed["model_list_protocol_source"] = answer["model_list_protocol_source"]
        line = _provider_types.confirmation(f"Created credential {name}", answer, body)
        if line:
            print(line, file=sys.stderr)
        return sealed
    return {
        "sealed": body["server"],
        "name": body.get("name", "the server's only credential"),
        "placement": body["placement"],
    }


def handle_list(client: api_client.ApiClient, args: Any) -> Any:
    # Metadata only: the platform's projection carries no key material, not even its
    # length, so there is nothing here to redact.
    payload = client.get(_ROOT)
    if not getattr(args, "text", False) or not isinstance(payload, dict):
        return payload
    credentials = [c for c in payload.get("credentials") or [] if isinstance(c, dict)]
    default = payload.get("default")
    if not credentials:
        print("No credentials. Seal one with `cmpnd credentials create --name NAME --preset PROVIDER`.")
        return None
    rows = []
    for c in credentials:
        name = str(c.get("name") or c.get("target") or "")
        marker = "*" if default and name == default and c.get("kind") == "lm" else " "
        protocols = ", ".join(c.get("protocols") or [])
        if protocols and c.get("protocols_source") == "derived":
            protocols += " (implied by the host)"
        rows.append((marker + name, str(c.get("kind") or ""), protocols or "-", str(c.get("api_base") or "")))
    widths = [max(len(r[i]) for r in rows) for i in range(3)]
    for row in rows:
        print("  ".join(cell.ljust(widths[i]) for i, cell in enumerate(row[:3])) + "  " + row[3])
    if "default" in payload:
        if default:
            print(f"* {default} is the default: a deploy or run that names no credential spends it.")
        else:
            print(
                "No default credential: a deploy or run that names none is refused. "
                "Set one with `cmpnd credentials default NAME`."
            )
    return None


def _listed(client: api_client.ApiClient, name: str) -> dict[str, Any]:
    """The org's model credential under name, from the member listing."""
    payload = client.get(_ROOT)
    credentials = [c for c in (payload or {}).get("credentials") or [] if isinstance(c, dict)]
    lm = [c for c in credentials if c.get("kind") == "lm"]
    for c in lm:
        if (c.get("name") or c.get("target")) == name:
            return c
    names = ", ".join(str(c.get("name") or c.get("target")) for c in lm) or "none"
    raise api_client.CliError(f"your organization holds no model credential named {name!r}; it holds {names}.")


def handle_protocols(client: api_client.ApiClient, args: Any) -> Any:
    name = args.name
    add, remove, replace = getattr(args, "add", None), getattr(args, "remove", None), getattr(args, "set", None)
    if replace is not None and (add or remove):
        raise api_client.CliError("--set replaces the protocols; use it alone, or use --add and --remove.")
    if replace is None and not add and not remove:
        credential = _listed(client, name)
        if "protocols" not in credential:
            raise api_client.CliError(
                "this organization's credential service does not report protocols yet; every credential "
                "serves what its host implies."
            )
        return {
            "name": name,
            "protocols": credential["protocols"],
            "protocols_source": credential.get("protocols_source"),
        }
    body: dict[str, Any] = {"set": list(replace)} if replace is not None else {}
    if add:
        body["add"] = list(add)
    if remove:
        body["remove"] = list(remove)
    try:
        return client.put(f"{_ROOT}/{name}/protocols", json=body)
    except api_client.ApiError as err:
        raise _older_server(err, "change a credential's protocols") from None


def handle_model_list_protocol(client: api_client.ApiClient, args: Any) -> Any:
    name = args.name
    chosen = getattr(args, "set", None)
    if not chosen:
        credential = _listed(client, name)
        if "model_list_protocol" not in credential:
            raise api_client.CliError("this cmpnd server does not report model list protocols yet.")
        return {"name": name, "model_list_protocol": credential["model_list_protocol"]}
    try:
        return client.put(
            f"{_ROOT}/{urllib.parse.quote(name, safe='')}/model-list-protocol", json={"model_list_protocol": chosen}
        )
    except api_client.ApiError as err:
        raise _older_server(err, "set a credential's model list protocol") from None


def handle_default(client: api_client.ApiClient, args: Any) -> Any:
    name = getattr(args, "name", None)
    if getattr(args, "clear", False):
        if name:
            raise api_client.CliError("--clear takes no name.")
        try:
            return client.delete(f"{_ROOT}/default")
        except api_client.ApiError as err:
            raise _older_server(err, "clear the default credential") from None
    if not name:
        payload = client.get(_ROOT)
        if not isinstance(payload, dict) or "default" not in payload:
            raise api_client.CliError(f"this cmpnd server has no default credential. It needs {_SERVE_RELEASE}.")
        return {"default": payload["default"]}
    try:
        return client.put(f"{_ROOT}/default", json={"name": name})
    except api_client.ApiError as err:
        raise _older_server(err, "set the default credential") from None


def handle_delete(client: api_client.ApiClient, args: Any) -> Any:
    kind = _kind(args)
    _reject_flags_from_the_other_kind(args, kind)

    if kind == "lm":
        name, field = _lm_name(args)
        body = {"kind": "lm", field: name}
        if field == "name":
            # `target` too, so a server that predates names revokes the same credential:
            # it reads `target`, and a server that has names accepts the two when they agree.
            body["target"] = name
        subject = f"the {name} credential"
    else:
        server = getattr(args, "server", None)
        name = getattr(args, "name", None)
        if not server or not name:
            raise api_client.CliError(
                "--server and --name are both required to delete an MCP credential — a server can hold "
                "more than one, and deleting the wrong one stops calls immediately."
            )
        body = {"kind": "mcp", "server": server, "name": name}
        subject = f"the credential {name!r} for {server}"

    confirm(
        args,
        subject,
        "Programs stop being able to call it IMMEDIATELY, mid-run: the platform resolves a credential "
        "per call and carries it in no grant, so runs already in flight start failing too. Removing a "
        "tool from a server's allow-list is the other lever — that one only bites at the next dispatch.",
    )
    client.delete(_ROOT, json=body)
    return {"deleted": subject, "effect": "calls using it fail from now on, including runs already in flight"}


def confirm(args: Any, subject: str, consequence: str) -> None:
    """Refuse a destructive action unless `--force`, or unless a human agrees at a terminal.

    Shared with `cmpnd tool-servers delete`, because the two destructive verbs differ in
    exactly one thing — what they break — and that difference belongs in the sentence
    the caller passes, not in two copies of this ladder.
    """
    if getattr(args, "force", False):
        return
    if not sys.stdin.isatty():
        raise api_client.CliError(f"this would delete {subject}. {consequence}\nRe-run with --force to do it.")
    print(f"About to delete {subject}.\n{consequence}")
    if input("Type 'yes' to continue: ").strip().lower() != "yes":
        raise api_client.CliError("cancelled.")
