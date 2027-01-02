import ast
import re
from typing import TYPE_CHECKING, ClassVar, Final, final, override

from sarj_python_lint.rule_base import (
    AutofixPolicy,
    Diagnostic,
    ExampleOutcome,
    Rule,
    RuleCategory,
    RuleDocumentation,
    RuleExample,
    Severity,
)
from sarj_python_lint.rules._ast_names import is_none
from sarj_python_lint.rules._uvicorn_server import (
    CONFIG_TARGETS,
    UvicornInvocation,
    is_inactive_branch,
    public_uvicorn_invocations,
    resolve_import_expr,
)


if TYPE_CHECKING:
    from collections.abc import Mapping

    from sarj_python_lint._file_context import PythonFileContext
    from sarj_python_lint.rules._binding_inventory import BindingInventory


_OPTION: Final = "log_config"
_CONFIG_LOG_CONFIG_INDEX: Final = 16
_LOGGING_CONFIG_CALLS: Final = frozenset(
    {
        "logging.basicConfig",
        "logging.config.dictConfig",
        "logging.config.fileConfig",
    }
)
_LOGURU_LOGGER_SYMBOL: Final = "loguru.logger"
_LOGURU_CONFIG_METHODS: Final = frozenset({"add", "remove", "configure"})
_GET_LOGGER_CALLS: Final = frozenset({"logging.getLogger"})
_ROOT_LOGGER_SYMBOLS: Final = frozenset({"logging.root"})
_IMPORT_MODULE_CALLS: Final = frozenset({"importlib.import_module"})
_DEFAULT_LOG_CONFIG_SYMBOLS: Final = frozenset({"uvicorn.config.LOGGING_CONFIG"})
_LOGGING_SETUP_NAME: Final = re.compile(r"^_?(?:configure|setup|init|install)_(?:[a-z0-9]+_)*log(?:ger|ging)$")
_HANDLER_LIST_MUTATIONS: Final = frozenset({"append", "clear", "extend", "insert", "pop", "remove"})
_CONTAINER_MUTATIONS: Final = frozenset(
    {"append", "clear", "extend", "insert", "pop", "popitem", "remove", "setdefault", "update"}
)
_MESSAGE: Final = (
    "Uvicorn's default log_config runs dictConfig with propagate=False and plain-text handlers, "
    "bypassing this module's logging setup; pass log_config=None or a custom log_config."
)
_REJECTED: Final = """\
import logging
import uvicorn

logging.basicConfig(level=logging.INFO, force=True)
uvicorn.run("app.web:app", host="0.0.0.0", port=8080)
"""
_ACCEPTED: Final = """\
import logging
import uvicorn

logging.basicConfig(level=logging.INFO, force=True)
uvicorn.run("app.web:app", host="0.0.0.0", port=8080, log_config=None)
"""


@final
class NoUvicornDefaultLogConfig(Rule):
    id = "no-uvicorn-default-log-config"
    code = "SARJ895"
    documentation: ClassVar[RuleDocumentation | None] = RuleDocumentation(
        default_level=Severity.WARNING,
        summary="Override Uvicorn's default log_config when the module configures logging.",
        rationale=(
            "When `log_config` is omitted or left at `uvicorn.config.LOGGING_CONFIG`, Uvicorn calls "
            "`logging.config.dictConfig(LOGGING_CONFIG)` on startup and installs plain-text stream handlers on "
            "`uvicorn` and `uvicorn.access` with `propagate=False`. That overwrites the service's root logging "
            "adapter or `InterceptHandler`, emitting unstructured text and unredacted tracebacks instead of "
            "structured JSON logs."
        ),
        remediation=(
            "Pass `log_config=None` to keep Uvicorn loggers propagating to the configured root handler or "
            "`InterceptHandler`, or pass an explicit custom `log_config` dictionary or file path."
        ),
        category=RuleCategory.CORRECTNESS,
        autofix=AutofixPolicy.NONE,
        limitations=(
            (
                "Checks public `uvicorn.run`, `uvicorn.Config`, calls through a parameter or class attribute whose "
                "default is `uvicorn.run`, scoped `import uvicorn`, and single-assigned local dict-literal "
                "`**config` unpackings in modules that also configure the stdlib root or `uvicorn*` loggers, "
                "Loguru sinks, or call a `configure_logging`/`setup_logging`-style helper."
            ),
            (
                "Reports when `log_config` is omitted or bound directly to unmodified "
                "`uvicorn.config.LOGGING_CONFIG`. `log_config=None`, custom dicts, copied or mutated configs, and "
                "file paths are accepted."
            ),
            (
                "Servers on loopback addresses, calls with unconditional literal `reload=True`, calls unpacking "
                "positional `*args` or non-literal `**kwargs`, modules whose logging is configured solely in "
                "another imported module, Uvicorn CLI/Dockerfile invocations, and tests are not reported."
            ),
        ),
        examples={
            "default-log-config-after-logging-setup": RuleExample(
                title="Default Uvicorn log_config bypasses the module's logging setup",
                outcome=ExampleOutcome.MATCH,
                files={"app/main.py": _REJECTED},
                focus_path="app/main.py",
                expected_count=1,
                public=True,
            ),
            "log-config-none-preserves-logging-setup": RuleExample(
                title="log_config=None keeps Uvicorn on the configured logging adapter",
                outcome=ExampleOutcome.NO_MATCH,
                files={"app/main.py": _ACCEPTED},
                focus_path="app/main.py",
                expected_count=0,
                public=True,
            ),
        },
    )
    description = documentation.summary

    @override
    def check_context(self, context: PythonFileContext) -> list[Diagnostic]:
        if context.tree is None:
            return []
        invocations = public_uvicorn_invocations(context)
        if not invocations:
            return []
        inventory = context.binding_inventory
        if not _module_configures_logging(context, inventory):
            return []
        default_config_mutated = _default_log_config_mutated(context, inventory)
        diagnostics: list[Diagnostic] = []
        for invocation in invocations:
            call = invocation.call
            if context.suppressions.is_suppressed(call.lineno, self.code):
                continue
            values = _log_config_values(invocation)
            if not values:
                uses_default = True
            elif default_config_mutated:
                uses_default = False
            else:
                uses_default = all(_value_uses_default_log_config(value, inventory) for value in values)
            if uses_default:
                diagnostics.append(
                    Diagnostic(
                        path=context.path,
                        line=call.lineno,
                        col=call.col_offset + 1,
                        code=self.code,
                        message=_MESSAGE,
                        severity=Severity.WARNING,
                    )
                )
        return diagnostics


def _module_configures_logging(
    context: PythonFileContext,
    inventory: BindingInventory,
) -> bool:
    if any(_call_configures_logging(call, context, inventory) for call in context.nodes(ast.Call)):
        return True
    return any(
        _stmt_configures_logging(stmt, context, inventory)
        for stmt in context.nodes(ast.Assign, ast.AugAssign, ast.Delete)
    )


def _call_configures_logging(
    call: ast.Call,
    context: PythonFileContext,
    inventory: BindingInventory,
) -> bool:
    if is_inactive_branch(call, context.parents, inventory):
        return False
    if resolve_import_expr(call.func, call, inventory) in _LOGGING_CONFIG_CALLS:
        return True
    return _call_target_configures_logging(call.func, inventory)


def _call_target_configures_logging(
    func: ast.expr,
    inventory: BindingInventory,
) -> bool:
    match func:
        case ast.Name(id=name) if _LOGGING_SETUP_NAME.fullmatch(name):
            return True
        case ast.Attribute(value=receiver, attr=method) if _is_loguru_config_call(receiver, method, inventory):
            return True
        case ast.Attribute(value=receiver, attr="addHandler"):
            return _is_root_or_uvicorn_logger(receiver, inventory)
        case ast.Attribute(value=ast.Attribute(value=receiver, attr="handlers"), attr=method) if (
            method in _HANDLER_LIST_MUTATIONS
        ):
            return _is_root_or_uvicorn_logger(receiver, inventory)
        case ast.Attribute(value=receiver, attr=attr) if _LOGGING_SETUP_NAME.fullmatch(attr):
            return _is_module_setup_call(func, receiver, inventory)
        case _:
            return False


def _is_loguru_config_call(
    receiver: ast.expr,
    method: str,
    inventory: BindingInventory,
) -> bool:
    return (
        method in _LOGURU_CONFIG_METHODS and resolve_import_expr(receiver, receiver, inventory) == _LOGURU_LOGGER_SYMBOL
    )


def _is_module_setup_call(
    func: ast.Attribute,
    receiver: ast.expr,
    inventory: BindingInventory,
) -> bool:
    if resolve_import_expr(receiver, receiver, inventory) in CONFIG_TARGETS:
        return False
    if resolve_import_expr(func, func, inventory) is not None:
        return True
    if not isinstance(receiver, ast.Name):
        return False
    bindings = _resolve_scoped_bindings(receiver, receiver, inventory)
    return bool(bindings) and all(_binding_is_import_module(binding, inventory) for binding in bindings)


def _binding_is_import_module(
    binding: ast.AST,
    inventory: BindingInventory,
) -> bool:
    rhs = _binding_rhs(binding, inventory.parents)
    return isinstance(rhs, ast.Call) and resolve_import_expr(rhs.func, rhs, inventory) in _IMPORT_MODULE_CALLS


def _stmt_configures_logging(
    stmt: ast.Assign | ast.AugAssign | ast.Delete,
    context: PythonFileContext,
    inventory: BindingInventory,
) -> bool:
    if is_inactive_branch(stmt, context.parents, inventory):
        return False
    match stmt:
        case ast.Assign(targets=targets) | ast.Delete(targets=targets):
            return any(_targets_logger_handlers(target, inventory) for target in targets)
        case ast.AugAssign(target=target):
            return _targets_logger_handlers(target, inventory)


def _targets_logger_handlers(
    target: ast.expr,
    inventory: BindingInventory,
) -> bool:
    match target:
        case (
            ast.Attribute(value=receiver, attr="handlers")
            | ast.Subscript(value=ast.Attribute(value=receiver, attr="handlers"))
        ):
            return _is_root_or_uvicorn_logger(receiver, inventory)
        case _:
            return False


def _is_root_or_uvicorn_logger(
    expr: ast.expr,
    inventory: BindingInventory,
) -> bool:
    if resolve_import_expr(expr, expr, inventory) in _ROOT_LOGGER_SYMBOLS or _is_root_or_uvicorn_get_logger_call(
        expr, inventory
    ):
        return True
    if not isinstance(expr, ast.Name):
        return False
    bindings = _resolve_scoped_bindings(expr, expr, inventory)
    return bool(bindings) and all(_binding_is_root_or_uvicorn_logger(binding, inventory) for binding in bindings)


def _binding_is_root_or_uvicorn_logger(
    binding: ast.AST,
    inventory: BindingInventory,
) -> bool:
    if (rhs := _binding_rhs(binding, inventory.parents)) is None:
        return False
    return resolve_import_expr(rhs, rhs, inventory) in _ROOT_LOGGER_SYMBOLS or _is_root_or_uvicorn_get_logger_call(
        rhs, inventory
    )


def _is_root_or_uvicorn_get_logger_call(
    expr: ast.expr,
    inventory: BindingInventory,
) -> bool:
    if (
        not isinstance(expr, ast.Call)
        or resolve_import_expr(expr.func, expr, inventory) not in _GET_LOGGER_CALLS
        or any(isinstance(arg, ast.Starred) for arg in expr.args)
        or any(kw.arg is None for kw in expr.keywords)
    ):
        return False
    if not expr.args and not expr.keywords:
        return True
    arg = expr.args[0] if expr.args else next((kw.value for kw in expr.keywords if kw.arg == "name"), None)
    if arg is None or is_none(arg):
        return True
    match arg:
        case ast.Constant(value=str(name)):
            return name in {"", "uvicorn"} or name.startswith("uvicorn.")
        case _:
            return False


def _log_config_values(invocation: UvicornInvocation) -> tuple[ast.expr, ...]:
    if (values := invocation.options.get(_OPTION)) is not None:
        return values
    call = invocation.call
    if invocation.is_config and len(call.args) > _CONFIG_LOG_CONFIG_INDEX:
        return (call.args[_CONFIG_LOG_CONFIG_INDEX],)
    return ()


def _value_uses_default_log_config(
    value: ast.expr,
    inventory: BindingInventory,
) -> bool:
    if _is_default_log_config_expr(value, inventory):
        return True
    if isinstance(value, ast.Name):
        return _name_resolves_to_default_log_config(value, use_node=value, inventory=inventory)
    return False


def _is_default_log_config_expr(
    expr: ast.expr,
    inventory: BindingInventory,
) -> bool:
    return resolve_import_expr(expr, expr, inventory) in _DEFAULT_LOG_CONFIG_SYMBOLS


def _default_log_config_mutated(
    context: PythonFileContext,
    inventory: BindingInventory,
) -> bool:
    for stmt in context.nodes(ast.Assign, ast.AugAssign, ast.Delete):
        if is_inactive_branch(stmt, context.parents, inventory):
            continue
        if _stmt_mutates_default_log_config(stmt, inventory):
            return True
    for call in context.nodes(ast.Call):
        if is_inactive_branch(call, context.parents, inventory):
            continue
        if (
            isinstance(call.func, ast.Attribute)
            and call.func.attr in _CONTAINER_MUTATIONS
            and _expr_is_default_log_config_ref(_strip_subscripts(call.func.value), inventory)
        ):
            return True
    return False


def _stmt_mutates_default_log_config(
    stmt: ast.Assign | ast.AugAssign | ast.Delete,
    inventory: BindingInventory,
) -> bool:
    match stmt:
        case ast.Assign(targets=targets) | ast.Delete(targets=targets):
            return any(
                isinstance(target, ast.Subscript)
                and _expr_is_default_log_config_ref(_strip_subscripts(target.value), inventory)
                for target in targets
            )
        case ast.AugAssign(target=ast.Subscript(value=value)):
            return _expr_is_default_log_config_ref(_strip_subscripts(value), inventory)
        case _:
            return False


def _strip_subscripts(expr: ast.expr) -> ast.expr:
    current = expr
    while isinstance(current, ast.Subscript):
        current = current.value
    return current


def _expr_is_default_log_config_ref(
    expr: ast.expr,
    inventory: BindingInventory,
) -> bool:
    if _is_default_log_config_expr(expr, inventory):
        return True
    if not isinstance(expr, ast.Name):
        return False
    return _name_resolves_to_default_log_config(expr, use_node=expr, inventory=inventory)


def _name_resolves_to_default_log_config(
    value: ast.Name,
    *,
    use_node: ast.AST,
    inventory: BindingInventory,
) -> bool:
    bindings = _resolve_scoped_bindings(value, use_node, inventory)
    return bool(bindings) and all(_binding_is_default_log_config(binding, inventory) for binding in bindings)


def _resolve_scoped_bindings(
    value: ast.Name,
    use_node: ast.AST,
    inventory: BindingInventory,
) -> tuple[ast.AST, ...]:
    name = value.id
    if name in inventory.external_bindings:
        return ()
    immediate_scope = inventory.scope(use_node)
    scope = immediate_scope
    while scope is not None:
        if (not isinstance(scope, ast.ClassDef) or scope is immediate_scope) and name in inventory.bindings.get(
            scope, {}
        ):
            return inventory.bindings[scope][name]
        scope = inventory.scope(scope)
    return ()


def _binding_is_default_log_config(
    binding: ast.AST,
    inventory: BindingInventory,
) -> bool:
    rhs = _binding_rhs(binding, inventory.parents)
    return rhs is not None and _is_default_log_config_expr(rhs, inventory)


def _binding_rhs(binding: ast.AST, parents: Mapping[ast.AST, ast.AST]) -> ast.expr | None:
    if not isinstance(binding, ast.Name):
        return None
    match parents.get(binding):
        case ast.Assign(targets=[target], value=rhs) if target is binding:
            return rhs
        case ast.AnnAssign(target=target, value=rhs) if target is binding and rhs is not None:
            return rhs
        case _:
            return None
