"""`cmpnd providers`: the model providers your deployed programs spend.

    cmpnd providers add openai
    cmpnd providers add my-vllm --type openai-compatible --base-url https://inference.example.com/v1
    cmpnd providers add bedrock-east --type bedrock --region us-east-1
    cmpnd providers list --text
    cmpnd providers default openai
    cmpnd providers models openai --text
    cmpnd providers rotate openai
    cmpnd providers remove openai

`add` asks for what the providers page asks for: a name, a provider type and the
fields that type needs. `--type` defaults to the name when a type has that name, so
`cmpnd providers add openai` needs nothing else. `cmpnd.Client` has the same commands
as methods, and `cmpnd._provider_types` holds the types for both.

THE KEY DOES NOT GO IN ARGV. A key on a command line lands in shell history, in `ps`
output and in CI logs, so the command reads it from the terminal, or from stdin when
there is no terminal:

    op read 'op://vault/openai/key' | cmpnd providers add openai

Every member reads the providers with `list` and `default`. Every write needs an org
owner, or a key with the `credentials:write` permission. Anything else gets a 403.

`cmpnd credentials` is the older spelling of these commands and keeps working. It also
holds the keys for MCP tool servers, under `--kind mcp`.
"""

from __future__ import annotations

import argparse
import difflib
import sys
import typing
import urllib.parse

from ... import _provider_types, _provider_writes
from .. import api_client, views
from . import provider_credentials, top

_ROOT = "/api/v1/org/credentials"

_TYPES_HELP = ", ".join(_provider_types.names())

_BASE_URL_NOTICE = (
    "Every member of your organization sees the scheme and host of a provider's base URL, so never put a key in it."
)


def register(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("providers", help="Manage the model providers your deployed programs spend")
    sub = parser.add_subparsers(dest="action")

    add = sub.add_parser(
        "add",
        help="Add a model provider and its key (owner only)",
        description="Add a model provider. The key is read from the terminal, or from stdin when there is no "
        "terminal. Replacing an existing name requires --force. " + _BASE_URL_NOTICE,
    )
    add.add_argument("name", help="How your code names this provider, such as openai or my-vllm")
    add.add_argument("--force", action="store_true", help="Replace an existing provider's key, type and base URL")
    add.add_argument(
        "--type",
        dest="provider_type",
        metavar="TYPE",
        default=None,
        help=f"The provider type. Defaults to the name when a type has that name. One of {_TYPES_HELP}",
    )
    add.add_argument(
        "--base-url",
        metavar="URL",
        default=None,
        help="Your endpoint's URL, up to /v1; the platform adds /chat/completions. Needed for "
        f"{_provider_types.OPENAI_COMPATIBLE} and azure, and optional for the others",
    )
    add.add_argument("--region", default=None, help="[bedrock] The AWS region, such as us-east-1")
    add.add_argument(
        "--model-list-protocol",
        dest="model_list_protocol",
        choices=_provider_types.MODEL_LIST_PROTOCOLS,
        default=None,
        help="The shape of the provider's model list, which `cmpnd providers models` reads. Without it, the "
        "type or the base URL's host sets it, and openai-compatible sets openai",
    )
    # Hidden: the type and the base URL set the protocols. A gateway that serves more
    # than one API is the one case that needs it.
    add.add_argument(
        "--protocol",
        dest="protocols",
        action="append",
        choices=_provider_types.PROTOCOLS,
        help=argparse.SUPPRESS,
    )
    add.set_defaults(func=handle_add)

    listing = sub.add_parser("list", help="Show your org's model providers and the default")
    views.add_text_flag(listing)
    listing.set_defaults(func=handle_list)

    models = sub.add_parser(
        "models",
        help="List the models a provider's key can call",
        description="List the models a provider's key can call, as the provider reports them. The JSON states "
        "the listing's outcome. --text prints one line per model.",
    )
    models.add_argument("name", help="The provider to list")
    views.add_text_flag(models)
    models.set_defaults(func=handle_models)

    default = sub.add_parser(
        "default",
        help="Show the default provider, or set or clear it (setting is owner only)",
        description="The default provider is the one a deploy or run spends when its code names none.",
    )
    default.add_argument("name", nargs="?", default=None, help="The provider to make the default")
    default.add_argument("--clear", action="store_true", help="Remove the default")
    default.set_defaults(func=handle_default)

    rotate = sub.add_parser(
        "rotate",
        help="Replace a provider's key, and keep its base URL (owner only)",
        description="Replace a provider's key. The provider keeps its base URL and protocols. Deploys and "
        "runs that use it move to the new key on their next call.",
    )
    rotate.add_argument("name", help="The provider whose key to replace")
    rotate.set_defaults(func=handle_rotate)

    remove = sub.add_parser(
        "remove",
        help="Remove a provider and its key. Calls that use it fail at once, also in runs already in "
        "progress (owner only)",
    )
    remove.add_argument("name", help="The provider to remove")
    remove.add_argument("--force", action="store_true", help="Skip the confirmation (required when not on a terminal)")
    remove.set_defaults(func=handle_remove)


def _type_error(err: _provider_types.ProviderTypeError) -> api_client.CliError:
    return api_client.CliError(str(err))


def _read_key() -> str:
    key = provider_credentials._read_secret("Provider API key")
    if not key:
        raise api_client.CliError(
            "no key was given. Type it at the prompt, or pipe it in: `cmpnd providers add NAME < key.txt`"
        )
    return key


def _summary(verb: str, name: str, answer: typing.Any, body: dict[str, typing.Any]) -> dict[str, typing.Any]:
    """What a write confirms: the name, the provider and the address, and never the key."""
    answer = answer if isinstance(answer, dict) else {}
    api_base = answer.get("api_base") or body.get("api_base", "")
    protocols = answer.get("protocols") or body.get("protocols") or []
    # The platform answers protocols only when they are stated. Otherwise the host
    # implies them: Chat Completions everywhere but Bedrock, whose label comes from
    # its host.
    out: dict[str, typing.Any] = {
        verb: name,
        "provider": _provider_types.label(api_base, protocols or ["chat_completions"]),
        "api_base": api_base,
    }
    if protocols:
        out["protocols"] = protocols
    if answer.get("model_list_protocol"):
        out["model_list_protocol"] = answer["model_list_protocol"]
        if answer.get("model_list_protocol_source"):
            out["model_list_protocol_source"] = answer["model_list_protocol_source"]
    return out


def handle_add(client: api_client.ApiClient, args: typing.Any) -> typing.Any:
    # Every check that needs only the flags runs before the prompt, so nobody types a
    # key only to learn that the command was malformed.
    try:
        body = _provider_types.seal_body(
            args.name,
            type_name=getattr(args, "provider_type", None),
            base_url=getattr(args, "base_url", None),
            region=getattr(args, "region", None),
            protocols=getattr(args, "protocols", None),
            model_list_protocol=getattr(args, "model_list_protocol", None),
            spelling=_provider_types.CLI_SPELLING,
        )
    except _provider_types.ProviderTypeError as err:
        raise _type_error(err) from None
    chosen = _provider_types.resolve(args.name, getattr(args, "provider_type", None), _provider_types.CLI_SPELLING)
    if chosen not in _provider_types.names():
        raise api_client.CliError(f"unknown --type {chosen!r}. Choose one of {_TYPES_HELP}.")
    if not getattr(args, "force", False):
        held = _providers(client.get(_ROOT))
        if any(_name(item) == body["name"] for item in held):
            raise api_client.CliError(
                f"provider {body['name']!r} already exists. Use --force to replace it, "
                "or `cmpnd providers rotate` to change its key."
            )
    if not getattr(args, "force", False):
        body["create_only"] = True
    implied = not getattr(args, "model_list_protocol", None) and "model_list_protocol" in body
    body["api_key"] = _read_key()
    try:
        answer = _provider_writes.post_seal(client, body, implied=implied)
    except api_client.ApiError as err:
        raise provider_credentials._older_server(err, "add a provider by name") from None
    line = _provider_types.confirmation(f"Added provider {body['name']}", answer, body)
    if line:
        print(line, file=sys.stderr)
    return _summary("added", body["name"], answer, body)


def _providers(payload: typing.Any) -> list[dict[str, typing.Any]]:
    items = payload.get("credentials") if isinstance(payload, dict) else None
    return [c for c in items or [] if isinstance(c, dict) and c.get("kind", "lm") == "lm"]


def _name(item: dict[str, typing.Any]) -> str:
    return str(item.get("name") or item.get("target") or "")


def handle_list(client: api_client.ApiClient, args: typing.Any) -> typing.Any:
    payload = client.get(_ROOT)
    providers = _providers(payload)
    default = payload.get("default") if isinstance(payload, dict) else None
    if not getattr(args, "text", False):
        return {"providers": providers, "default": default}
    if not providers:
        print("No providers. Add one with `cmpnd providers add NAME`, such as `cmpnd providers add openai`.")
        return None
    header = ("NAME", "PROVIDER", "BASE URL", "ADDED", "DEFAULT")
    rows: list[tuple[str, ...]] = [header]
    for p in providers:
        added = str(p.get("created_at") or p.get("sealed_at") or "")[:10]
        rows.append(
            (
                _name(p),
                _provider_types.label(p.get("api_base"), p.get("protocols")),
                str(p.get("api_base") or ""),
                added,
                "yes" if default and _name(p) == default else "",
            )
        )
    widths = [max(len(row[i]) for row in rows) for i in range(len(header))]
    for row in rows:
        print("  ".join(cell.ljust(widths[i]) for i, cell in enumerate(row)).rstrip())
    if not default:
        print(
            "\nNo default provider: a deploy or run whose code names none is refused. Set one with "
            "`cmpnd providers default NAME`."
        )
    return None


def handle_models(client: api_client.ApiClient, args: typing.Any) -> typing.Any:
    name = args.name
    try:
        listing = client.get(f"{_ROOT}/{urllib.parse.quote(name, safe='')}/models")
    except api_client.ApiError as err:
        if err.status_code == 404:
            listed(client, name)
        raise
    if not getattr(args, "text", False):
        return listing
    outcome = listing.get("outcome")
    if outcome != "complete":
        message = listing.get("message")
        if not message and outcome == "not_listed" and listing.get("model_list_protocol") == "":
            message = (
                f"The provider {name} states no model list protocol. Set one with "
                f"`{top.hint_credentials('model-list-protocol', name, '--set', 'openai')}`."
            )
        print(f"outcome: {outcome}. {message}" if message else f"outcome: {outcome}")
    for model in listing.get("models") or []:
        dated = model.get("dated") or {}
        date = f"{str(dated['at'])[:10]} ({dated.get('means', '')})" if dated.get("at") else "-"
        window = model.get("context_window")
        print("  ".join((str(model.get("id")), str(model.get("kind") or "-"), str(window) if window else "-", date)))
    return None


def handle_default(client: api_client.ApiClient, args: typing.Any) -> typing.Any:
    name = getattr(args, "name", None)
    if getattr(args, "clear", False):
        if name:
            raise api_client.CliError("--clear takes no name.")
        try:
            client.delete(f"{_ROOT}/default")
        except api_client.ApiError as err:
            raise provider_credentials._older_server(err, "clear the default provider") from None
        return {"default": None}
    if not name:
        payload = client.get(_ROOT)
        if not isinstance(payload, dict) or "default" not in payload:
            raise api_client.CliError(
                f"this cmpnd server has no default provider. It needs {provider_credentials._SERVE_RELEASE}."
            )
        return {"default": payload["default"]}
    listed(client, name)
    try:
        client.put(f"{_ROOT}/default", json={"name": name})
    except api_client.ApiError as err:
        raise provider_credentials._older_server(err, "set the default provider") from None
    return {"default": name}


def listed(client: api_client.ApiClient, name: str) -> dict[str, typing.Any]:
    """The org's provider named ``name``, from the listing, or a refusal naming the ones it holds."""
    providers = _providers(client.get(_ROOT))
    for p in providers:
        if _name(p) == name:
            return p
    held = ", ".join(_name(p) for p in providers) or "none"
    close = difflib.get_close_matches(name, [_name(p) for p in providers], n=1, cutoff=0.5)
    suggestion = f" Did you mean {close[0]!r}?" if close else ""
    raise api_client.CliError(f"your organization holds no provider named {name!r}.{suggestion} It holds: {held}.")


def handle_rotate(client: api_client.ApiClient, args: typing.Any) -> typing.Any:
    # The provider is read before the prompt, so a mistyped name is refused before
    # anyone types a key.
    held = listed(client, args.name)
    body = _provider_types.rotation_body(args.name)
    body["api_key"] = _read_key()
    answer = client.post(_ROOT, json=body)
    # The rotation keeps the provider's protocols, and the answer names none, so the
    # summary labels the provider from the listing read above.
    return _summary("rotated", body["name"], answer, {"protocols": held.get("protocols") or []})


#: What `remove` says before it removes a provider.
REMOVE_CONSEQUENCE = (
    "Calls that use it fail at once, also in runs already in progress: the platform reads the key "
    "on each call, so no run holds a copy."
)


def handle_remove(client: api_client.ApiClient, args: typing.Any) -> typing.Any:
    name = args.name
    provider_credentials.confirm(args, f"the provider {name}", REMOVE_CONSEQUENCE)
    # `target` too, so a server that predates names removes the same provider.
    client.delete(_ROOT, json={"kind": "lm", "name": name, "target": name})
    return {"removed": name, "effect": "calls that use it fail from now on, also in runs already in progress"}
