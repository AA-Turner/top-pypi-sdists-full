"""Whether a width ``__init__`` records on ``self`` is read again, in
``__init__`` or a method it can run: a recorded width read elsewhere is shared."""

from __future__ import annotations

import ast
from collections.abc import Mapping

from tracebloc.convert.owncode.source_tree import dotted
from tracebloc.convert.owncode.stored import HIDDEN_WRITES, has_hook


def _foreign_receiver(body: ast.FunctionDef) -> bool:
    """Whether an instance method names its receiver other than ``self`` (``this``,
    ``me``): its reads of a recorded width go through a name nothing here follows."""
    receiver = body.args.posonlyargs + body.args.args
    bound_to_class = any(
        (dotted(d) or [""])[-1] in ("staticmethod", "classmethod") for d in body.decorator_list
    )
    return bool(receiver) and receiver[0].arg != "self" and not bound_to_class


def _called_methods(
    init: ast.FunctionDef, methods: Mapping[str, ast.FunctionDef]
) -> list[ast.FunctionDef]:
    """``__init__`` and every method of the class it names through ``self``,
    directly or through another such method: called (``self._init()``), passed
    (``self.apply(self._init)``) or saved on a name, it can run. Through
    ``super().<name>``, every definition of ``<name>`` the class has can run
    (``<name>@<base>`` in :func:`~tracebloc.convert.owncode.repo.class_methods`)."""
    found: dict[str, ast.FunctionDef] = {}
    pending: list[ast.FunctionDef] = [init]
    while pending:
        for node in ast.walk(pending.pop()):
            if not isinstance(node, ast.Attribute):
                continue
            owner = node.value
            if isinstance(owner, ast.Name) and owner.id == "self":
                names = [node.attr]
            elif isinstance(owner, ast.Call) and dotted(owner.func) == ["super"]:
                names = [k for k in methods if k.split("@")[0] == node.attr]
            else:
                continue
            for called in names:
                if called in methods and called not in found:
                    found[called] = methods[called]
                    pending.append(methods[called])
    return [init, *found.values()]


def _is_base_class_init(parts: list[str] | None) -> bool:
    """``Base.__init__``, ``_Base.__init__`` or ``pkg.Base.__init__``: a class-named
    receiver (leading underscores aside) that does not start at ``self``. An instance
    (``self.sub.__init__``) or a bare function named ``__init__`` is an ordinary call."""
    return (
        parts is not None
        and len(parts) >= 2
        and parts[-1] == "__init__"
        and parts[0] != "self"
        and parts[-2].lstrip("_")[:1].isupper()
    )


def _super_proxy(func: ast.expr) -> ast.Call | None:
    """The ``super(...)`` call of ``super(...).__init__``: the proxy is used only to
    reach the base initialiser, so it cannot be stored or passed on to read a
    recorded value."""
    if (
        isinstance(func, ast.Attribute)
        and func.attr == "__init__"
        and isinstance(func.value, ast.Call)
        and dotted(func.value.func) == ["super"]
    ):
        return func.value
    return None


def _base_init_selves(body: ast.AST) -> set[int]:
    """The ``self`` names that only hand the instance to a base initialiser:
    ``super(Cls, self)`` and ``Base.__init__(self, ...)``. They read nothing."""
    found: set[int] = set()
    for node in ast.walk(body):
        if not isinstance(node, ast.Call):
            continue
        parts = dotted(node.func)
        proxy = _super_proxy(node.func)
        if proxy is not None:
            found.update(id(a) for a in proxy.args if isinstance(a, ast.Name) and a.id == "self")
        elif _is_base_class_init(parts):
            found.update(id(a) for a in node.args[:1] if isinstance(a, ast.Name) and a.id == "self")
    return found


def reads_recording(
    init: ast.FunctionDef,
    recorded: set[tuple[str, ...]],
    methods: Mapping[str, ast.FunctionDef],
    exempt: set[int] | None = None,
) -> bool:
    """Whether a recorded ``self.<path>`` is read again, in ``__init__`` or a
    method it calls: the path or an owner of it loaded outside an assignment
    target (``cfg = self.cfg; cfg.n`` reads it), or ``self`` itself passed or
    aliased, where nothing can be told."""
    if getattr(methods, "opaque", False) or has_hook(methods):
        return True  # a helper the class body binds, or a hook that reads on access, cannot be read
    owners = {path[:k] for path in recorded for k in range(2, len(path) + 1)}
    for body in _called_methods(init, methods):
        if _foreign_receiver(body):
            return True
        stored = {
            id(n)
            for node in ast.walk(body)
            if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign))
            for t in (node.targets if isinstance(node, ast.Assign) else [node.target])
            for n in ast.walk(t)
        }
        attributed = {
            id(n.value)
            for n in ast.walk(body)
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)
        } | _base_init_selves(body)
        for node in ast.walk(body):
            if id(node) in stored or id(node) in (exempt or set()):
                continue
            if isinstance(node, ast.Attribute) and tuple(dotted(node) or ()) in owners:
                return True
            if isinstance(node, ast.Attribute) and node.attr in HIDDEN_WRITES:
                return True  # ``self.__setattr__("n", 2)`` changes a recording unseen
            if isinstance(node, ast.Name) and node.id == "self" and id(node) not in attributed:
                return True
    return False
