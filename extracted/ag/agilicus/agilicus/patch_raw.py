"""``patch-raw``: apply an RFC 6902 JSON Patch document to any collection object."""

import json
import re

import click
import requests

from . import context, input_helpers, response
from .output.console import output_formatted

VALID_OPS = ("add", "remove", "replace", "move", "copy", "test")

#: Collection names whose API path is not ``/v1/<collection>``.
COLLECTION_PATHS = {
    "users": "/users",
    "applications": "/v2/applications",
    "application_services": "/v2/application_services",
    "issuer_extensions": "/v1/issuers/issuer_extensions",
    "issuer_roots": "/v1/issuers/issuer_roots",
    "authentication_policies": "/v1/issuers/authentication_policies",
    "agent_connector_proxies": "/v1/agent_connectors/proxies",
}

_UNESCAPED_DOT_RE = re.compile(r"(?<!\\)\.")


def build_object_path(collection: str, object_id: str) -> str:
    """Build the API path for *object_id* within *collection*."""
    collection = (collection or "").strip()
    object_id = (object_id or "").strip().strip("/")
    if not collection:
        raise click.UsageError("Collection cannot be empty.")
    if not object_id:
        raise click.UsageError("ID cannot be empty.")

    if collection.startswith("/") or collection.startswith(("v1/", "v2/")):
        prefix = "/" + collection.strip("/")
    else:
        normalized = collection.replace("-", "_")
        prefix = (
            COLLECTION_PATHS.get(collection)
            or COLLECTION_PATHS.get(normalized)
            or f"/v1/{normalized}"
        )

    return f"{prefix}/{object_id}"


def dot_path_to_json_pointer(path: str) -> str:
    """Convert a dot-separated path (e.g. ``spec.name``) to an RFC 6901 JSON Pointer."""
    if not path:
        raise click.UsageError("Patch path cannot be empty.")
    if path.startswith("/"):
        return path

    raw_segments = _UNESCAPED_DOT_RE.split(path)
    escaped = []
    for seg in raw_segments:
        unescaped = seg.replace("\\.", ".")
        escaped.append(unescaped.replace("~", "~0").replace("/", "~1"))
    return "/" + "/".join(escaped)


def parse_patch_value(raw_value: str):
    """Parse a CLI value as JSON if valid, otherwise keep it as a plain string."""
    try:
        return json.loads(raw_value)
    except json.JSONDecodeError:
        return raw_value


def build_patch_operation(
    op: str,
    path: str,
    value=None,
    has_value: bool = False,
    from_path: str = None,
) -> dict:
    """Construct and validate a single RFC 6902 JSON Patch operation dict."""
    if op not in VALID_OPS:
        raise click.UsageError(
            f"Invalid operation '{op}'. Must be one of: {', '.join(VALID_OPS)}."
        )

    operation = {
        "op": op,
        "path": dot_path_to_json_pointer(path),
    }

    if op in ("add", "replace", "test"):
        if from_path:
            raise click.UsageError(
                f"Operation '{op}' does not accept a source path (--from)."
            )
        if not has_value:
            raise click.UsageError(f"Operation '{op}' requires a value.")
        operation["value"] = value
    elif op == "remove":
        if from_path:
            raise click.UsageError(
                "Operation 'remove' does not accept a source path (--from)."
            )
        if has_value:
            raise click.UsageError("Operation 'remove' does not take a value.")
    elif op in ("move", "copy"):
        if has_value:
            raise click.UsageError(
                f"Operation '{op}' does not take a value; provide a source path."
            )
        if not from_path:
            raise click.UsageError(f"Operation '{op}' requires a source path (--from).")
        operation["from"] = dot_path_to_json_pointer(from_path)

    return operation


def parse_patch_spec(spec: str) -> dict:
    """Parse a ``--patch`` entry (``op:path=value``, ``remove:path``, or JSON)."""
    stripped = spec.strip()
    if stripped.startswith("{"):
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise click.UsageError(f"Invalid JSON patch operation: {exc}") from exc
        if (
            not isinstance(obj, dict)
            or not isinstance(obj.get("op"), str)
            or not isinstance(obj.get("path"), str)
            or ("from" in obj and not isinstance(obj.get("from"), str))
        ):
            raise click.UsageError(
                "JSON patch operation must be an object with string 'op' and 'path'."
            )
        op = obj["op"]
        has_value = "value" in obj
        return build_patch_operation(
            op=op,
            path=obj["path"],
            value=obj.get("value"),
            has_value=has_value,
            from_path=obj.get("from"),
        )

    if ":" not in spec:
        raise click.UsageError(
            f"Invalid patch '{spec}'. Expected 'op:path=value', 'remove:path', or JSON."
        )

    op, rest = spec.split(":", 1)
    if "=" in rest:
        path, rhs = rest.split("=", 1)
        if op in ("move", "copy"):
            return build_patch_operation(op=op, path=path, from_path=rhs)
        return build_patch_operation(
            op=op,
            path=path,
            value=parse_patch_value(rhs),
            has_value=True,
        )

    return build_patch_operation(op=op, path=rest, has_value=False)


def patch_raw(
    ctx,
    collection: str,
    object_id: str,
    patches: list,
    org_id: str = None,
    user_id: str = None,
    dry_run: bool = False,
):
    """Apply *patches* (an RFC 6902 JSON Patch document) to *collection*/*object_id*."""
    resolved_org_id = input_helpers.get_org_from_input_or_ctx(ctx, org_id=org_id)
    resolved_user_id = user_id or None

    object_path = build_object_path(collection, object_id)
    params = {}
    if resolved_org_id:
        params["org_id"] = resolved_org_id
    if resolved_user_id:
        params["user_id"] = resolved_user_id

    api_base = context.get_api(ctx).rstrip("/")
    url = f"{api_base}{object_path}"
    patch_doc = list(patches)

    if dry_run:
        return {
            "method": "PATCH",
            "url": url,
            "params": params,
            "body": patch_doc,
        }

    token = context.get_token(ctx)
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json-patch+json",
        "Accept": "application/json",
    }
    resp = requests.patch(
        url,
        headers=headers,
        params=params,
        json=patch_doc,
        verify=context.get_cacert(ctx),
        timeout=60,
    )
    response.validate(resp)
    if not resp.content:
        return None
    try:
        return resp.json()
    except ValueError:
        return resp.text


@click.command(name="patch-raw")
@click.argument("collection")
@click.argument("object_id", metavar="ID")
@click.option(
    "--op",
    type=click.Choice(VALID_OPS),
    default=None,
    help="JSON Patch operation.",
)
@click.option(
    "--path",
    "dot_path",
    default=None,
    help="Dot-separated path to patch (e.g. spec.name).",
)
@click.option(
    "--value",
    default=None,
    help="Value for add/replace/test (parsed as JSON, falling back to string).",
)
@click.option(
    "--from",
    "from_path",
    default=None,
    help="Source dot-separated path for move/copy.",
)
@click.option(
    "-p",
    "--patch",
    "patch_specs",
    multiple=True,
    help=(
        "Patch operation as 'op:path=value', 'remove:path', 'move:dest=src', "
        "or a JSON object. Repeat for multiple patches."
    ),
)
@click.option(
    "--org-id",
    default=None,
    help="Organisation ID (inferred from token/context by default).",
)
@click.option(
    "--user-id",
    default=None,
    help="User ID query parameter (omitted by default).",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Output the constructed PATCH request without sending it.",
)
@click.pass_context
def patch_raw_cmd(
    ctx,
    collection,
    object_id,
    op,
    dot_path,
    value,
    from_path,
    patch_specs,
    org_id,
    user_id,
    dry_run,
):
    """Apply an RFC 6902 JSON Patch document to a raw collection endpoint."""
    operations = []
    if (
        op is not None
        or dot_path is not None
        or value is not None
        or from_path is not None
    ):
        if op is None or dot_path is None:
            raise click.UsageError("Both --op and --path are required together.")
        operations.append(
            build_patch_operation(
                op=op,
                path=dot_path,
                value=parse_patch_value(value) if value is not None else None,
                has_value=value is not None,
                from_path=from_path,
            )
        )

    for spec in patch_specs:
        operations.append(parse_patch_spec(spec))

    if not operations:
        raise click.UsageError(
            "Provide at least one patch via --op/--path or -p/--patch."
        )

    result = patch_raw(
        ctx,
        collection=collection,
        object_id=object_id,
        patches=operations,
        org_id=org_id,
        user_id=user_id,
        dry_run=dry_run,
    )
    if result is not None:
        output_formatted(ctx, result)


def add_commands(cli):
    cli.add_command(patch_raw_cmd)
