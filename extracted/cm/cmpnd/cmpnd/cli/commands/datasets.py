"""Datasets commands."""

from __future__ import annotations

import argparse
from argparse import ArgumentParser, _SubParsersAction
from typing import Any

from .. import api_client, pagination


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser("datasets", help="Manage datasets and their examples")
    sub = parser.add_subparsers(dest="action")

    ls = sub.add_parser("list", help="List datasets")
    pagination.add_args(ls, with_page_aliases=False, default_limit=50)
    ls.set_defaults(func=handle_list)

    show = sub.add_parser("show", help="Show dataset detail")
    show.add_argument("id", help="Dataset ID")
    show.add_argument(
        "--include",
        action="append",
        type=_sections,
        metavar="SECTION",
        help=(
            "Add a section to the answer: usages (the 20 newest runs that read the dataset) or "
            "compatible_datasets (up to 10 of the org's other datasets with the same fields). "
            "Repeat it, or separate sections with commas"
        ),
    )
    show.set_defaults(func=handle_show)

    create = sub.add_parser("create", help="Create an empty dataset")
    create.add_argument("name", help="Dataset name (unique within your org)")
    create.add_argument("--description", help="Human-readable description")
    create.add_argument(
        "--input",
        dest="inputs",
        action="append",
        help="An input field name (repeat for multiple)",
    )
    create.add_argument(
        "--output",
        dest="outputs",
        action="append",
        help="An expected-output field name (repeat for multiple)",
    )
    create.add_argument(
        "--dataset-hash",
        dest="dataset_hash",
        help="Content hash for pre-flight dedupe; usually set by the SDK",
    )
    create.set_defaults(func=handle_create)

    delete = sub.add_parser("delete", help="Delete a dataset")
    delete.add_argument("id", help="Dataset ID")
    delete.set_defaults(func=handle_delete)

    examples = sub.add_parser("examples", help="Read and append a dataset's examples")
    esub = examples.add_subparsers(dest="examples_action")

    examples_list = esub.add_parser("list", help="List a dataset's examples")
    examples_list.add_argument("id", help="Dataset ID")
    examples_list.add_argument("--version", type=int, help="Dataset version (defaults to the current one)")
    pagination.add_args(examples_list, with_page_aliases=False, default_limit=100)
    examples_list.set_defaults(func=handle_examples_list)

    suggestions = sub.add_parser(
        "suggestions",
        help="Review the org's pending suggestions to merge two datasets",
        description=(
            "Serve suggests merging two datasets when their examples overlap, and never "
            "merges on its own. With no action, list the pending suggestions."
        ),
    )
    suggestions.set_defaults(func=handle_suggestions_list)
    ssub = suggestions.add_subparsers(dest="suggestions_action")

    suggestions_list = ssub.add_parser("list", help="List the pending suggestions, newest first")
    suggestions_list.set_defaults(func=handle_suggestions_list)

    accept = ssub.add_parser(
        "accept",
        help="Merge the suggestion's source dataset into its target, and delete the source",
    )
    accept.add_argument("id", help="Suggestion ID, from `cmpnd datasets suggestions`")
    accept.set_defaults(func=handle_suggestions_accept)

    dismiss = ssub.add_parser("dismiss", help="Dismiss the suggestion and keep both datasets")
    dismiss.add_argument("id", help="Suggestion ID, from `cmpnd datasets suggestions`")
    dismiss.set_defaults(func=handle_suggestions_dismiss)

    # Appending is deliberately absent. The route lands new rows inside the
    # dataset's CURRENT version rather than bumping it, so the content changes
    # while the recorded hash — the key eval runs are grouped and compared by —
    # keeps describing what used to be there. That is a versioning question to
    # settle before a command puts it one word away.


def handle_list(client: api_client.ApiClient, args: Any) -> Any:
    params = pagination.wire(args, "limit_offset", as_str=True)
    return client.get("/api/v1/datasets", params=params)


#: The sections ``GET /api/v1/datasets/{id}`` answers on ``include=``
#: (``datasets.ParseSections`` in serve).
DATASET_SECTIONS: tuple[str, ...] = ("usages", "compatible_datasets")


def _sections(value: str) -> list[str]:
    """Parse one ``--include`` value, a comma-separated list of section names."""
    names = [name.strip() for name in value.split(",") if name.strip()]
    unknown = [name for name in names if name not in DATASET_SECTIONS]
    if unknown:
        raise argparse.ArgumentTypeError(f"unknown section {', '.join(unknown)}; name {' or '.join(DATASET_SECTIONS)}")
    return names


def handle_show(client: api_client.ApiClient, args: Any) -> Any:
    included: list[list[str]] = getattr(args, "include", None) or []
    sections = [name for group in included for name in group]
    if not sections:
        return client.get(f"/api/v1/datasets/{args.id}")
    return client.get(f"/api/v1/datasets/{args.id}", params={"include": ",".join(dict.fromkeys(sections))})


def handle_create(client: api_client.ApiClient, args: Any) -> Any:
    body: dict[str, Any] = {"name": args.name}
    # Send only what was asked for: the route treats every field but `name` as
    # optional, and an omitted key reads differently from an empty one.
    for attr, key in (
        ("description", "description"),
        ("inputs", "input_fields"),
        ("outputs", "output_fields"),
        ("dataset_hash", "dataset_hash"),
    ):
        value = getattr(args, attr, None)
        if value:
            body[key] = value
    return client.post("/api/v1/datasets", json=body)


def handle_delete(client: api_client.ApiClient, args: Any) -> Any:
    # The route answers 204, so there is no body to hand back; say what
    # happened rather than printing a bare `null`.
    client.delete(f"/api/v1/datasets/{args.id}")
    return {"deleted": args.id}


def handle_examples_list(client: api_client.ApiClient, args: Any) -> Any:
    params = pagination.wire(args, "limit_offset", as_str=True)
    version = getattr(args, "version", None)
    if version is not None:
        params["version"] = str(version)
    return client.get(f"/api/v1/datasets/{args.id}/examples", params=params)


def handle_suggestions_list(client: api_client.ApiClient, _args: Any) -> Any:
    return client.get("/api/v1/datasets/suggestions")


def handle_suggestions_accept(client: api_client.ApiClient, args: Any) -> Any:
    return client.post(f"/api/v1/datasets/suggestions/{args.id}/accept")


def handle_suggestions_dismiss(client: api_client.ApiClient, args: Any) -> Any:
    return client.post(f"/api/v1/datasets/suggestions/{args.id}/dismiss")
