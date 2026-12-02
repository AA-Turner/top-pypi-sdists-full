"""Valsets commands.

A valset is a program-owned validation set: a name, the field shape derived
from the owning program's signature, and its entries. Entries carry the
inputs and expected outputs of one validation example.
"""

from __future__ import annotations

import json
from argparse import ArgumentParser, _SubParsersAction
from typing import Any

from ... import _valsets
from .. import api_client, pagination


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser("valsets", help="Manage program-owned validation sets")
    sub = parser.add_subparsers(dest="action")

    create = sub.add_parser("create", help="Create a validation set owned by a program")
    create.add_argument("program", metavar="PROGRAM", help="Owning program: a program name or p_ id")
    create.add_argument(
        "--name",
        help="Validation-set name — a memory-aid label, need not be unique; auto-assigned from the date when omitted",
    )
    create.set_defaults(func=handle_create)

    ls = sub.add_parser("list", help="List a program's validation sets")
    ls.add_argument("program", metavar="PROGRAM", help="Program name or p_ id")
    pagination.add_args(ls, with_page_aliases=False, default_limit=50)
    ls.set_defaults(func=handle_list)

    show = sub.add_parser("show", help="Show a validation set")
    show.add_argument("id", help="Valset id")
    show.set_defaults(func=handle_show)

    entries = sub.add_parser("entries", help="Manage a validation set's entries")
    esub = entries.add_subparsers(dest="entries_action")

    elist = esub.add_parser("list", help="List a valset's active entries")
    elist.add_argument("valset_id", help="Valset id")
    pagination.add_args(elist, with_page_aliases=False, default_limit=50)
    elist.set_defaults(func=handle_entries_list)

    ecreate = esub.add_parser("create", help="Add an entry from an assessment or from JSON inputs")
    ecreate.add_argument("valset_id", help="Valset id")
    # The entry's input comes from exactly one source: an assessment's trace, or
    # a JSON inputs object supplied directly. The expected output is always the
    # caller's — the server never infers it.
    source = ecreate.add_mutually_exclusive_group(required=True)
    source.add_argument("--inputs", metavar="JSON", help="Inputs object; its keys are the valset's input fields")
    source.add_argument(
        "--from-assessment",
        dest="from_assessment",
        help="Source assessment id; its trace supplies the inputs and records the entry's provenance",
    )
    ecreate.add_argument(
        "--expected-outputs",
        dest="expected_outputs",
        required=True,
        metavar="JSON",
        help="Expected-outputs object; its keys are the valset's output fields",
    )
    ecreate.set_defaults(func=handle_entries_create)

    edelete = esub.add_parser("delete", help="Retire an entry (versioned, not a hard delete)")
    edelete.add_argument("entry_id", help="Entry id")
    edelete.set_defaults(func=handle_entries_delete)


def _program(client: api_client.ApiClient, ref: str) -> str:
    """The p_ id the valsets routes take for ``ref``, a program name or a p_ id.

    A name resolves to its p_ id without making a program.
    """
    from . import programs

    program_id, _ = programs.resolve(client, ref, old_server_remedy="Upgrade the server to name a program.")
    return program_id


def handle_create(client: api_client.ApiClient, args: Any) -> Any:
    # One generator (cmpnd._valsets.default_name) for both the CLI and the
    # Client, so the collision-avoiding suffix can't drift between them.
    name = args.name or _valsets.default_name()
    return client.post("/api/v1/valsets", json={"program": _program(client, args.program), "name": name})


def handle_list(client: api_client.ApiClient, args: Any) -> Any:
    params = {"program": _program(client, args.program), **pagination.wire(args, "limit_offset", as_str=True)}
    return client.get("/api/v1/valsets", params=params)


def handle_show(client: api_client.ApiClient, args: Any) -> Any:
    return client.get(f"/api/v1/valsets/{args.id}")


def handle_entries_list(client: api_client.ApiClient, args: Any) -> Any:
    params = pagination.wire(args, "limit_offset", as_str=True)
    return client.get(f"/api/v1/valsets/{args.valset_id}/entries", params=params)


def handle_entries_create(client: api_client.ApiClient, args: Any) -> Any:
    body: dict[str, Any] = {"expected_outputs": _parse_json_flag("--expected-outputs", args.expected_outputs)}
    if args.from_assessment:
        # The source assessment's trace supplies the inputs; the server derives them.
        body["from_assessment"] = args.from_assessment
    else:
        body["inputs"] = _parse_json_flag("--inputs", args.inputs)
    return client.post(f"/api/v1/valsets/{args.valset_id}/entries", json=body)


def handle_entries_delete(client: api_client.ApiClient, args: Any) -> Any:
    client.delete(f"/api/v1/valsets/entries/{args.entry_id}")
    # The route returns 204; echo a confirmation so the CLI does not print null.
    return {"deleted": args.entry_id}


def _parse_json_flag(flag: str, value: str) -> dict[str, Any]:
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise api_client.CliError(f"{flag} JSON is invalid: {exc}") from exc
    if not isinstance(parsed, dict):
        raise api_client.CliError(f"{flag} JSON must be an object")
    return parsed
