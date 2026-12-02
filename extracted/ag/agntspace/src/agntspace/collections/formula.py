"""Safe formula evaluation for collection `formula` properties.

A formula is a USER-authored expression stored in the collection's
schema.yaml (``{"type": "formula", "expression": "price * quantity"}``)
and evaluated at READ time over an item's property values. It is data,
never code the system trusts: evaluation goes through an AST whitelist —
no attribute access, no subscripts, no lambdas/comprehensions, no
imports, no power operator (DoS via huge exponents), only the closed
function set below. Anything outside the whitelist is rejected at PARSE
time, which runs when the SCHEMA is written — a bad expression is a 400
on the schema write, never a latent read-time surprise.

Runtime semantics are deliberately forgiving (permissive-on-read, the
substrate's posture): a missing property reference resolves to ``None``,
and any runtime type error / division by zero yields ``None`` for that
item rather than failing the read.

Deterministic engine — no strategy here (Rule 12): the whitelist is a
security boundary, not a tunable vocabulary.
"""

from __future__ import annotations

import ast
from typing import Any

# arch:deterministic — closed security whitelist, not user-tunable policy.
MAX_EXPRESSION_LENGTH = 500
MAX_AST_NODES = 200

_ALLOWED_BINOPS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod)
_ALLOWED_UNARY = (ast.USub, ast.UAdd, ast.Not)
_ALLOWED_CMPOPS = (
    ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE,
)
_ALLOWED_CONST_TYPES = (str, int, float, bool, type(None))

# The closed callable set. Names resolve here FIRST — a property that
# shadows one of these is unreachable by name, which the schema-time
# validation reports.
_FUNCTIONS: dict[str, Any] = {
    "round": round,
    "min": min,
    "max": max,
    "abs": abs,
    "len": len,
    "concat": lambda *parts: "".join("" if p is None else str(p) for p in parts),
    "upper": lambda s: "" if s is None else str(s).upper(),
    "lower": lambda s: "" if s is None else str(s).lower(),
}


class FormulaError(ValueError):
    """Raised at parse/validation time with a user-readable message."""


def parse_formula(expression: str) -> ast.Expression:
    """Parse + whitelist-check an expression. Raises FormulaError."""
    text = str(expression or "").strip()
    if not text:
        raise FormulaError("formula expression must be non-empty")
    if len(text) > MAX_EXPRESSION_LENGTH:
        raise FormulaError(
            f"formula expression is {len(text)} chars — max {MAX_EXPRESSION_LENGTH}"
        )
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as exc:
        raise FormulaError(f"formula does not parse: {exc.msg}") from exc

    nodes = list(ast.walk(tree))
    if len(nodes) > MAX_AST_NODES:
        raise FormulaError("formula is too complex")

    for node in nodes:
        if isinstance(node, (ast.Expression, ast.Load)):
            continue
        elif isinstance(node, ast.Constant):
            if not isinstance(node.value, _ALLOWED_CONST_TYPES):
                raise FormulaError(
                    f"unsupported literal {type(node.value).__name__} in formula"
                )
        elif isinstance(node, ast.Name):
            continue  # property reference or function name — validated later
        elif isinstance(node, ast.BinOp):
            if not isinstance(node.op, _ALLOWED_BINOPS):
                raise FormulaError(
                    f"operator {type(node.op).__name__} is not allowed in formulas"
                )
        elif isinstance(node, ast.UnaryOp):
            if not isinstance(node.op, _ALLOWED_UNARY):
                raise FormulaError(
                    f"operator {type(node.op).__name__} is not allowed in formulas"
                )
        elif isinstance(node, ast.BoolOp):
            continue  # and / or
        elif isinstance(node, (ast.And, ast.Or)):
            continue
        elif isinstance(node, ast.Compare):
            for op in node.ops:
                if not isinstance(op, _ALLOWED_CMPOPS):
                    raise FormulaError(
                        f"comparison {type(op).__name__} is not allowed in formulas"
                    )
        elif isinstance(node, ast.IfExp):
            continue  # x if cond else y
        elif isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in _FUNCTIONS:
                raise FormulaError(
                    "only these functions are allowed in formulas: "
                    + ", ".join(sorted(_FUNCTIONS))
                )
            if node.keywords:
                raise FormulaError("keyword arguments are not allowed in formulas")
        elif isinstance(node, _ALLOWED_BINOPS + _ALLOWED_UNARY + _ALLOWED_CMPOPS):
            continue  # operator nodes themselves
        else:
            # Attribute, Subscript, Lambda, comprehensions, f-strings,
            # Starred, Pow, walrus, await … — everything else is out.
            raise FormulaError(
                f"{type(node).__name__} is not allowed in formulas"
            )
    return tree


def referenced_names(tree: ast.Expression) -> set[str]:
    """Property keys the expression reads (function names excluded)."""
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            continue  # the func Name is visited separately below
        if isinstance(node, ast.Name) and node.id not in _FUNCTIONS:
            out.add(node.id)
    return out


def evaluate(tree: ast.Expression, values: dict[str, Any]) -> Any:
    """Evaluate a parsed formula over an item's property values.

    Missing references → None. Runtime type errors / division by zero →
    None (permissive on read — one odd item never fails the whole page).
    """
    try:
        return _eval(tree.body, values)
    except ZeroDivisionError:
        return None
    except FormulaError:
        raise
    except Exception:  # noqa: BLE001 — permissive-on-read by contract
        return None


def _truthy(value: Any) -> bool:
    return bool(value)


def _eval(node: ast.AST, values: dict[str, Any]) -> Any:
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return values.get(node.id)
    if isinstance(node, ast.BinOp):
        left = _eval(node.left, values)
        right = _eval(node.right, values)
        if left is None or right is None:
            return None
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            return left / right
        if isinstance(node.op, ast.FloorDiv):
            return left // right
        if isinstance(node.op, ast.Mod):
            return left % right
        return None
    if isinstance(node, ast.UnaryOp):
        operand = _eval(node.operand, values)
        if isinstance(node.op, ast.Not):
            return not _truthy(operand)
        if operand is None:
            return None
        return -operand if isinstance(node.op, ast.USub) else +operand
    if isinstance(node, ast.BoolOp):
        if isinstance(node.op, ast.And):
            result: Any = True
            for part in node.values:
                result = _eval(part, values)
                if not _truthy(result):
                    return result
            return result
        result = False
        for part in node.values:
            result = _eval(part, values)
            if _truthy(result):
                return result
        return result
    if isinstance(node, ast.Compare):
        left = _eval(node.left, values)
        for op, comparator in zip(node.ops, node.comparators, strict=True):
            right = _eval(comparator, values)
            if isinstance(op, ast.Eq):
                ok = left == right
            elif isinstance(op, ast.NotEq):
                ok = left != right
            else:
                if left is None or right is None:
                    return None
                if isinstance(op, ast.Lt):
                    ok = left < right
                elif isinstance(op, ast.LtE):
                    ok = left <= right
                elif isinstance(op, ast.Gt):
                    ok = left > right
                else:
                    ok = left >= right
            if not ok:
                return False
            left = right
        return True
    if isinstance(node, ast.IfExp):
        return (
            _eval(node.body, values)
            if _truthy(_eval(node.test, values))
            else _eval(node.orelse, values)
        )
    if isinstance(node, ast.Call):
        func = _FUNCTIONS[node.func.id]  # parse guaranteed membership
        args = [_eval(a, values) for a in node.args]
        return func(*args)
    # parse_formula whitelists nodes, so this is unreachable — return
    # None rather than raise to keep reads permissive even under drift.
    return None
