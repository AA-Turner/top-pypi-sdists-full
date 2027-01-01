"""Regenerates kite_sa/_generated.py from the API's committed OpenAPI spec.

The hand-written client covered nine endpoints and silently stayed that way as
the API grew to thirty-four: a Python caller reaching for `market.summary` got
an AttributeError, and nothing failed to say so. Generating the surface means
a new endpoint appears here the moment it appears in the spec, and
tests/test_generated.py fails until it does.

Stdlib only, like the package itself. Run:

    python packages/sdk-python/scripts/generate.py
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import textwrap
from typing import Any, Dict, List, Tuple

ROOT = pathlib.Path(__file__).resolve().parents[3]
SPEC = ROOT / "src" / "lib" / "api-v1" / "openapi.v1.json"
OUT = pathlib.Path(__file__).resolve().parents[1] / "kite_sa" / "_generated.py"

METHODS = ("get", "post", "put", "patch", "delete")


def spec_hash(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def wrap(text: str, indent: str) -> List[str]:
    """A docstring the way a person would write it, not one long line."""
    clean = " ".join((text or "").split())
    if not clean:
        return []
    lines = textwrap.wrap(clean, width=88 - len(indent))
    return [f"{indent}{line}" for line in lines]


def py_name(part: str) -> str:
    return part.replace("-", "_")


def collect() -> Tuple[Dict[str, Any], str]:
    raw = SPEC.read_text()
    spec = json.loads(raw)
    # operationId is `namespace.method` or `namespace.group.method`; the spec
    # already names things the way a client should, so nothing is invented here.
    tree: Dict[str, Any] = {}
    for path, item in spec["paths"].items():
        for method, op in item.items():
            if method not in METHODS:
                continue
            op_id = op.get("operationId")
            if not op_id:
                raise SystemExit(f"{method.upper()} {path} has no operationId")
            parts = [py_name(p) for p in op_id.split(".")]
            if len(parts) < 2:
                raise SystemExit(f"operationId {op_id!r} is not namespace.method")
            node = tree
            for part in parts[:-1]:
                node = node.setdefault(part, {})
            node[parts[-1]] = {
                "path": path,
                "method": method,
                "summary": op.get("summary") or "",
                "description": op.get("description") or "",
                "path_params": [
                    q["name"] for q in op.get("parameters", []) if q.get("in") == "path"
                ],
                "has_query": any(
                    q.get("in") == "query" for q in op.get("parameters", [])
                ),
                "has_body": bool(op.get("requestBody")),
                "idempotent": any(
                    q.get("in") == "header" and q.get("name") == "Idempotency-Key"
                    for q in op.get("parameters", [])
                ),
            }
    return tree, spec_hash(raw)


def render_method(name: str, op: Dict[str, Any]) -> List[str]:
    args = ["self"]
    for p in op["path_params"]:
        args.append(f"{py_name(p)}: Union[int, str]")
    # Keyword-only, like the JS SDK's idempotencyKey. Left out, request() makes
    # one per call and reuses it across retries.
    if op["idempotent"]:
        args.extend(["*", "idempotency_key: Optional[str] = None"])
    if op["has_query"]:
        args.append("**params: QueryValue")
    elif op["has_body"]:
        args.append("**body: Any")

    out = [f"    def {name}({', '.join(args)}) -> JSON:"]

    doc = op["summary"]
    # The first sentence of the description adds what the summary leaves out.
    extra = op["description"].split(". ")[0] if op["description"] else ""
    if extra and extra.lower() not in doc.lower():
        doc = f"{doc}. {extra}" if doc else extra
    body_doc = wrap(doc, "        ")
    if body_doc:
        if len(body_doc) == 1:
            out.append(f'        """{body_doc[0].strip()}"""')
        else:
            out.append('        """')
            out.extend(body_doc)
            out.append('        """')

    # Path parameters are interpolated and escaped; everything else is a query.
    if op["path_params"]:
        expr = op["path"]
        for p in op["path_params"]:
            expr = expr.replace("{" + p + "}", f"{{quote(str({py_name(p)}))}}")
        target = f'f"{expr}"'
    else:
        target = f'"{op["path"]}"'

    verb = op["method"].upper()
    extra_args = ", headers=_idempotency_headers(idempotency_key)" if op["idempotent"] else ""
    if op["has_query"]:
        out.append(f'        return self._c.request("{verb}", {target}, params{extra_args})')
    elif op["has_body"]:
        out.append(f'        return self._c.request("{verb}", {target}, body=body{extra_args})')
    else:
        out.append(f'        return self._c.request("{verb}", {target}{extra_args})')
    return out


def render_namespace(name: str, node: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """Returns (class source, nested class sources rendered first)."""
    nested: List[str] = []
    lines = [f"class _{name.title().replace('_', '')}:", "    def __init__(self, client: Any) -> None:", "        self._c = client"]
    for key, value in sorted(node.items()):
        if "path" in value:
            continue
        child_cls = f"_{(name + '_' + key).title().replace('_', '')}"
        sub_lines, sub_nested = render_namespace(f"{name}_{key}", value)
        nested.extend(sub_nested)
        nested.append("\n".join(sub_lines))
        lines.append(f"        self.{key} = {child_cls}(client)")
    lines.append("")
    ops = {k: v for k, v in node.items() if "path" in v}
    for key in sorted(ops):
        lines.extend(render_method(key, ops[key]))
        lines.append("")
    return lines, nested


def main() -> None:
    tree, digest = collect()
    chunks: List[str] = []
    attach: List[str] = []
    for name in sorted(tree):
        lines, nested = render_namespace(name, tree[name])
        chunks.extend(nested)
        chunks.append("\n".join(lines))
        cls = f"_{name.title().replace('_', '')}"
        attach.append(f"    client.{name} = {cls}(client)")

    header = (
        f"# Generated from src/lib/api-v1/openapi.v1.json (spec {digest}).\n"
        "# Do not edit: run `python packages/sdk-python/scripts/generate.py`.\n"
    )
    preamble = (
        "from __future__ import annotations\n\n"
        "from typing import Any, Dict, Optional, Union\n"
        "from urllib.parse import quote\n\n"
        "JSON = Any\n"
        "QueryValue = Any\n\n\n"
        "def _idempotency_headers(key: Optional[str]) -> Optional[Dict[str, str]]:\n"
        "    return {\"Idempotency-Key\": key} if key else None\n\n\n"
    )
    # A function, not a class: it attaches the namespaces to the client
    # itself. Setting them on a throwaway object would look right and do
    # nothing, which is the failure this whole file exists to prevent.
    footer = (
        "def attach(client: Any) -> None:\n"
        '    """Attaches every namespace in the spec to the client."""\n'
        + "\n".join(attach)
        + "\n"
    )
    OUT.write_text(header + preamble + "\n\n".join(chunks) + "\n\n" + footer)
    count = sum(1 for _ in json.loads(SPEC.read_text())["paths"])
    print(f"kite_sa/_generated.py written ({count} paths, spec {digest})")


if __name__ == "__main__":
    main()
