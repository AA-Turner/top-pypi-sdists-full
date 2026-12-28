"""Hold generated model files to the platform's upload check before upload.

The upload check refuses a model file for what it imports and reaches. Running
the same tables (:mod:`.gate_rules`) here turns that late refusal into one
message naming the peer's own file and line. The platform's check stays the
authority: this one only moves its verdict before the upload.
"""

from __future__ import annotations

import ast
import sys
from dataclasses import dataclass
from typing import Callable, Iterable

from tracebloc.convert.interfaces import ConversionRefusedError, RefusalCause
from tracebloc.convert.owncode.gate_rules import (
    ALLOWED_IMPORTS,
    BANNED_CALL_PREFIXES,
    BANNED_CALLS,
    BANNED_NAMESPACE_KEYS,
    DISTINCT_NAMESAKES,
    DYNAMIC_ATTRIBUTE_CALLS,
    ENVIRONMENT_NAMES,
    EXTRA_MEMBER_PATHS,
    LIBRARY_ESCAPE_NAMES,
    MEMBER_ALLOWED,
    MODULE_REACH_NAMES,
    NAMESPACE_BUILTINS,
    NATIVE_CODE_LOADERS,
    NATIVE_CODE_MODULES,
    STDLIB_ESCAPE_NAMES,
)
from tracebloc.convert.owncode.source_tree import dotted

#: Names refused wherever they appear as an attribute or import segment.
BANNED_NAMES = (
    frozenset(entry.split(".")[0] for entry in BANNED_CALLS if "." in entry)
    | frozenset(prefix.split(".")[0] for prefix in BANNED_CALL_PREFIXES)
    | MODULE_REACH_NAMES
    | ENVIRONMENT_NAMES
    | STDLIB_ESCAPE_NAMES
    | LIBRARY_ESCAPE_NAMES
)

#: Names refused wherever they appear as a bare name, in any position.
BANNED_BARE_NAMES = MODULE_REACH_NAMES | NAMESPACE_BUILTINS

#: Every full path admitted under a member-restricted module.
MEMBER_PATHS = (
    frozenset(
        f"{root}.{m}" for root, members in MEMBER_ALLOWED.items() for m in members
    )
    | EXTRA_MEMBER_PATHS
)

#: Libraries that need compiled GPU code, which no training image can run.
COMPILED_PACKAGES = frozenset(
    {"mamba_ssm", "causal_conv1d", "triton", "flash_attn", "xformers", "apex"}
)

#: Frameworks whose models exist only once a registry has run.
REGISTRY_PACKAGES = frozenset(
    {
        "mmdet",
        "mmcv",
        "mmengine",
        "mmseg",
        "mmpretrain",
        "mmcls",
        "mmpose",
        "detectron2",
    }
)

#: Where the packages each task may import are listed.
IMPORTS_PAGE = "https://docs.tracebloc.io/join-use-case/model-imports"


@dataclass(frozen=True)
class Finding:
    """One thing the upload check would refuse, where the peer wrote it."""

    cause: RefusalCause
    line: int
    what: str
    why: str


def judge_import(module: str, local: Callable[[str], bool]) -> Finding | None:
    """What the upload check says of importing ``module``; ``None`` admits it.

    ``local`` says whether a name is one of the package's own files.
    """
    segments = module.split(".")
    top = segments[0]
    banned = [s for s in segments[1:] if s in BANNED_NAMES]
    if banned:
        return Finding(
            RefusalCause.STDLIB_REFUSED,
            0,
            f"imports `{module}`",
            f"`{banned[0]}` reaches files, processes or the interpreter, or runs strings as code",
        )
    if module in NATIVE_CODE_LOADERS or any(
        module == path or module.startswith(path + ".") for path in NATIVE_CODE_MODULES
    ):
        return Finding(
            RefusalCause.COMPILED_CODE,
            0,
            f"imports `{module}`",
            "it builds or loads compiled code, which cannot be uploaded or scanned",
        )
    if top in MEMBER_ALLOWED:
        return _member(module, f"imports `{module}`")
    if top in ALLOWED_IMPORTS or local(top):
        return None
    if top in COMPILED_PACKAGES:
        return Finding(
            RefusalCause.COMPILED_CODE,
            0,
            f"imports `{top}`",
            "it needs compiled GPU code, which training cannot run",
        )
    if top in REGISTRY_PACKAGES:
        return Finding(
            RefusalCause.REGISTRY_BUILDER,
            0,
            f"imports `{top}`",
            "its models exist only once a registry has run, which is not supported",
        )
    if top in sys.stdlib_module_names:
        return Finding(
            RefusalCause.STDLIB_REFUSED,
            0,
            f"imports `{top}`",
            "model code may use only plain modules such as typing, functools, "
            "math and collections, never file, process, network or code-loading "
            "ones",
        )
    return Finding(
        RefusalCause.IMPORT_NOT_ALLOWED,
        0,
        f"imports `{top}`",
        f"training does not provide it; the allowed packages are at {IMPORTS_PAGE}",
    )


def _member(path: str, what: str) -> Finding | None:
    segments = path.split(".")
    if len(segments) == 1 or path in MEMBER_PATHS:
        return None
    return Finding(
        RefusalCause.IMPORT_NOT_ALLOWED,
        0,
        what,
        f"only listed members of `{segments[0]}` may be used; see {IMPORTS_PAGE}",
    )


#: Modules a star import of which binds a native-code loader by a bare name.
NATIVE_CODE_LOADER_PARENTS = frozenset(
    path.rsplit(".", 1)[0] for path in NATIVE_CODE_LOADERS
)


def _star(module: str) -> Finding | None:
    """A star import binds names no later check can follow: refused from a
    member-restricted module, numpy, and a native-code loader's parent."""
    top = module.split(".")[0]
    if module in NATIVE_CODE_LOADER_PARENTS:
        cause = RefusalCause.COMPILED_CODE
    elif top in MEMBER_ALLOWED or top == "numpy":
        cause = RefusalCause.IMPORT_NOT_ALLOWED
    else:
        return None
    return Finding(
        cause,
        0,
        f"imports `*` from `{module}`",
        "the names it binds cannot be checked; import the ones the model uses",
    )


class _Scan(ast.NodeVisitor):
    def __init__(self, local: Callable[[str], bool]):
        self.local = local
        self.aliases: dict[str, str] = {}
        self.findings: list[Finding] = []

    def add(self, node: ast.AST, finding: Finding | None) -> None:
        if finding is not None:
            line = getattr(node, "lineno", 0)
            self.findings.append(
                Finding(finding.cause, line, finding.what, finding.why)
            )

    def visit_Import(self, node: ast.Import) -> None:  # noqa: N802
        for alias in node.names:
            self.add(node, judge_import(alias.name, self.local))
            if alias.asname:
                self.aliases[alias.asname] = alias.name
            else:
                self.aliases[alias.name.split(".")[0]] = alias.name.split(".")[0]

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:  # noqa: N802
        if node.level:
            name = (node.module or "").split(".")[0] or "."
            self.add(
                node,
                Finding(
                    RefusalCause.IMPORT_NOT_ALLOWED,
                    0,
                    f"imports `{'.' * node.level}{node.module or ''}`",
                    "a model file is uploaded on its own, so it cannot import "
                    f"relative to a package (`{name}`)",
                ),
            )
            return
        if not node.module:
            return
        self.add(node, judge_import(node.module, self.local))
        for alias in node.names:
            if alias.name == "*":
                self.add(node, _star(node.module))
                continue
            full = f"{node.module}.{alias.name}"
            if (
                node.module.split(".")[0] in MEMBER_ALLOWED
                or alias.name in BANNED_NAMES
            ):
                self.add(node, judge_import(full, self.local))
            self.aliases[alias.asname or alias.name] = full

    def visit_Attribute(self, node: ast.Attribute) -> None:  # noqa: N802
        if node.attr in BANNED_NAMES:
            self.add(
                node,
                Finding(
                    RefusalCause.STDLIB_REFUSED,
                    0,
                    f"uses `.{node.attr}`",
                    "it reaches files, processes, the environment or the interpreter",
                ),
            )
        parts = dotted(node)
        if parts and parts[0] in self.aliases:
            self.add(node, self._reach(".".join([self.aliases[parts[0]], *parts[1:]])))
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:  # noqa: N802
        if node.id in BANNED_BARE_NAMES:
            self.add(
                node,
                Finding(
                    RefusalCause.STDLIB_REFUSED,
                    0,
                    f"uses `{node.id}`",
                    "it reaches the builtins, a namespace or the interpreter",
                ),
            )

    def visit_Constant(self, node: ast.Constant) -> None:  # noqa: N802
        if isinstance(node.value, str) and node.value in BANNED_NAMESPACE_KEYS:
            self.add(
                node,
                Finding(
                    RefusalCause.STDLIB_REFUSED,
                    0,
                    f"uses the key `{node.value}`",
                    "it reaches the builtins, a namespace or the interpreter",
                ),
            )

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        parts = dotted(node.func)
        name = ".".join(parts) if parts else None
        if parts and parts[0] in self.aliases:
            name = ".".join([self.aliases[parts[0]], *parts[1:]])
        if name in BANNED_CALLS or (name and name.startswith(BANNED_CALL_PREFIXES)):
            self.add(
                node,
                Finding(
                    RefusalCause.STDLIB_REFUSED,
                    0,
                    f"calls `{name}`",
                    "model code may not run code, open files or start processes",
                ),
            )
        if parts and parts[-1] in DYNAMIC_ATTRIBUTE_CALLS:
            self.add(node, self._dynamic(node, parts[-1]))
        self.generic_visit(node)

    def _dynamic(self, node: ast.Call, call: str) -> Finding | None:
        args = node.args
        name = args[1] if len(args) >= 2 else None
        literal = name.value if isinstance(name, ast.Constant) else None
        if any(isinstance(a, ast.Starred) for a in args) or (
            name is not None and not isinstance(literal, str)
        ):
            return Finding(
                RefusalCause.STDLIB_REFUSED,
                0,
                f"calls `{call}` with a computed name",
                "the attribute must be a string literal so it can be checked",
            )
        if isinstance(literal, str) and call == "getattr":
            if literal in BANNED_NAMES:
                return Finding(
                    RefusalCause.STDLIB_REFUSED,
                    0,
                    f"reaches `{literal}` through getattr",
                    "it reaches files, processes, the environment or the interpreter",
                )
            parts = dotted(args[0])
            if parts and parts[0] in self.aliases:
                path = ".".join([self.aliases[parts[0]], *parts[1:], literal])
                return self._reach(path)
        return None

    def _reach(self, path: str) -> Finding | None:
        if any(path == p or path.startswith(p + ".") for p in DISTINCT_NAMESAKES):
            return None
        if path in NATIVE_CODE_LOADERS or any(
            path == m or path.startswith(m + ".") for m in NATIVE_CODE_MODULES
        ):
            return Finding(
                RefusalCause.COMPILED_CODE,
                0,
                f"uses `{path}`",
                "it builds or loads compiled code, which cannot be uploaded or scanned",
            )
        if path.split(".")[0] in MEMBER_ALLOWED:
            return _member(path, f"uses `{path}`")
        return None


def scan(tree: ast.AST, local: Callable[[str], bool]) -> list[Finding]:
    """Everything in ``tree`` the upload check would refuse, in source order."""
    visitor = _Scan(local)
    visitor.visit(tree)
    return sorted(visitor.findings, key=lambda f: f.line)


def refuse_first(found: Iterable[tuple[str, Finding]]) -> None:
    """Raise one refusal for the first ``(where, finding)``; nothing if none."""
    found = list(found)
    if not found:
        return
    where, first = found[0]
    more = f" ({len(found) - 1} more like it)" if len(found) > 1 else ""
    raise ConversionRefusedError(
        first.cause, f"{where}:{first.line} {first.what}: {first.why}{more}."
    )
