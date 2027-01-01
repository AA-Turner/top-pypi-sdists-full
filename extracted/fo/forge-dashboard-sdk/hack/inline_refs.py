"""Rewrite an OpenAPI document so openapi-python-client can read it.

The generator follows a $ref that names a whole component
("#/components/schemas/Tag") but not one that points inside a schema
("#/components/schemas/Dashboard/properties/count"). forge-dashboard's
BoardFacts schema is built from the second kind, so the generator drops it,
and the response that uses it, with only a warning. inline_property_refs()
replaces each such pointer with a copy of the node it names. The pinned spec
stays untouched; only the generator's input changes.

    python hack/inline_refs.py IN OUT
"""

import sys
from pathlib import Path
from typing import Any

import yaml

_COMPONENTS = "#/components/"


class InlineError(ValueError):
    """A $ref could not be inlined."""


class CycleError(InlineError):
    """A $ref leads back to itself."""


class MissingError(InlineError):
    """A $ref points at something that is not in the document."""


class NotSchemaError(InlineError):
    """A $ref points at something that is not an object."""


def inline_property_refs(doc: str) -> str:
    """Return doc with every $ref that points below a component replaced by a copy of its target.

    Keys written next to the $ref win over the copied ones. Refs to a whole
    component are kept, and the output is stable across repeated runs.
    """
    root = yaml.safe_load(doc)
    result = _walk(root, root, ())
    return yaml.dump(result, Dumper=_PlainDumper, sort_keys=False, allow_unicode=True)


class _PlainDumper(yaml.SafeDumper):
    """Never emits anchors or aliases, even for nodes that are the same object."""

    def ignore_aliases(self, data: Any) -> bool:
        return True


def _walk(root: Any, node: Any, chain: tuple[str, ...]) -> Any:
    """Resolve deep refs in node. chain holds the pointers in flight, so a loop is reported."""
    if isinstance(node, list):
        return [_walk(root, item, chain) for item in node]
    if not isinstance(node, dict):
        return node
    ptr = _deep_ref(node)
    if ptr is None:
        return {key: _walk(root, value, chain) for key, value in node.items()}
    if ptr in chain:
        raise CycleError(f"$ref cycle through {ptr}")
    target = _walk(root, _resolve(root, ptr), (*chain, ptr))
    if not isinstance(target, dict):
        raise NotSchemaError(f"$ref target is not a schema object: {ptr}")
    for key, value in node.items():
        if key != "$ref":
            target[key] = _walk(root, value, chain)
    return target


def _deep_ref(node: dict[str, Any]) -> str | None:
    """The node's $ref when it points below a component, else None."""
    ref = node.get("$ref")
    if isinstance(ref, str) and ref.startswith(_COMPONENTS) and len(ref.removeprefix(_COMPONENTS).split("/")) > 2:
        return ref
    return None


def _resolve(root: Any, ptr: str) -> Any:
    """Follow a "#/a/b/c" pointer from the document root."""
    cur = root
    for raw in ptr.removeprefix("#/").split("/"):
        seg = raw.replace("~1", "/").replace("~0", "~")
        if not isinstance(cur, dict) or seg not in cur:
            raise MissingError(f"$ref target not found: {ptr} (no {seg!r})")
        cur = cur[seg]
    return cur


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: inline_refs.py IN OUT", file=sys.stderr)
        return 2
    src, dst = Path(argv[0]), Path(argv[1])
    try:
        out = inline_property_refs(src.read_text())
    except (InlineError, yaml.YAMLError, OSError) as err:
        print(f"inline_refs: {err}", file=sys.stderr)
        return 1
    dst.write_text(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
