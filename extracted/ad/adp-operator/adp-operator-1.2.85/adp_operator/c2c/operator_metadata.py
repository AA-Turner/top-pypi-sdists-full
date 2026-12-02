import ast
import inspect
from pathlib import Path
from typing import Any

from adp_operator.c2c.operator import (
    ActiveOperator,
    ADPOperator,
    PermanentOperator,
)


def extract_call_methods(operator_class: type) -> dict[str, Any]:
    methods = {}
    for name, definition in vars(operator_class).items():
        if name.startswith("_") or name == "get_desc" or not inspect.isfunction(definition):
            continue
        parameters = {}
        for parameter in inspect.signature(definition).parameters.values():
            if parameter.name in ("self", "storage"):
                continue
            item = {"required": parameter.default is inspect.Parameter.empty}
            if parameter.default is not inspect.Parameter.empty:
                item["default"] = parameter.default
            if parameter.annotation is not inspect.Parameter.empty:
                item["type"] = str(parameter.annotation)
            parameters[parameter.name] = item
        methods[name] = {"parameters": parameters}
    return methods


def extract_http_routes(operator_class: type) -> list[dict[str, str]]:
    routes = getattr(operator_class, "http_routes", ())
    if not isinstance(routes, (list, tuple)):
        raise TypeError("http_routes 必须是数组")
    result = []
    for route in routes:
        if not isinstance(route, dict):
            raise TypeError("http_routes 的每一项必须是对象")
        method = route.get("method")
        path = route.get("path")
        handler = route.get("handler")
        channel = route.get("channel")
        if not isinstance(method, str) or not method:
            raise ValueError("HTTP 路由 method 必须是非空字符串")
        if not isinstance(path, str) or not path.startswith("/"):
            raise ValueError("HTTP 路由 path 必须以 / 开头")
        if channel is None:
            if (
                not isinstance(handler, str)
                or not handler
                or handler.startswith("_")
                or not inspect.isfunction(vars(operator_class).get(handler))
            ):
                raise ValueError(f"HTTP 路由处理方法无效: {handler}")
        elif not isinstance(channel, str) or not channel:
            raise ValueError("HTTP 路由 channel 必须是非空字符串")
        item = {
            "method": method.upper(),
            "path": path,
        }
        if handler is not None:
            item["handler"] = handler
        if channel is not None:
            item["channel"] = channel
        result.append(item)
    return result


def extract_operator_info(operator_class: type) -> dict[str, Any]:
    description = ""
    get_desc = getattr(operator_class, "get_desc", None)
    if callable(get_desc):
        description = get_desc()
    return {
        "name": operator_class.__name__,
        "weight": getattr(operator_class, "weight", "medium"),
        "operator_base": next(
            (
                base.__name__
                for base in (ActiveOperator, ADPOperator, PermanentOperator)
                if issubclass(operator_class, base)
            ),
            operator_class.__bases__[0].__name__,
        ),
        "description": description,
        "call_methods": extract_call_methods(operator_class),
        "http_routes": extract_http_routes(operator_class),
    }


def _literal(node, default=None):
    try:
        return ast.literal_eval(node)
    except (ValueError, TypeError):
        return default


def extract_operator_source_info(
    source: str | Path,
    operator_name: str,
    weight: str = "medium",
) -> dict[str, Any]:
    """只解析源码，不导入业务模块，也不执行类方法。"""
    path = Path(source)
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    definition = next((
        node for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == operator_name
    ), None)
    if definition is None:
        raise ValueError(f"源码中不存在算子类: {operator_name}")

    bases = [
        base.id if isinstance(base, ast.Name)
        else base.attr if isinstance(base, ast.Attribute)
        else ""
        for base in definition.bases
    ]
    operator_base = next((
        base for base in bases
        if base in {"ActiveOperator", "ADPOperator", "PermanentOperator"}
    ), bases[0] if bases else "C2COperatorBase")
    if operator_base not in {
        "ActiveOperator",
        "ADPOperator",
        "PermanentOperator",
        "OperatorABC",
        "C2COperatorBase",
    }:
        raise TypeError(
            f"{operator_name} 必须继承 C2COperatorBase 体系，当前基类: {operator_base}"
        )
    description = ""
    http_routes = []
    methods = {}
    for item in definition.body:
        if isinstance(item, (ast.Assign, ast.AnnAssign)):
            target = (
                item.targets[0] if isinstance(item, ast.Assign) and len(item.targets) == 1
                else item.target if isinstance(item, ast.AnnAssign)
                else None
            )
            value = item.value
            if isinstance(target, ast.Name) and target.id == "http_routes":
                routes = _literal(value, [])
                if isinstance(routes, (list, tuple)):
                    http_routes = [dict(route) for route in routes if isinstance(route, dict)]
        if not isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if item.name == "get_desc":
            returned = next((
                statement.value for statement in item.body
                if isinstance(statement, ast.Return)
            ), None)
            static_description = _literal(returned, "") if returned is not None else ""
            if isinstance(static_description, str):
                description = static_description
            continue
        if item.name.startswith("_"):
            continue
        parameters = {}
        positional = [*item.args.posonlyargs, *item.args.args]
        defaults = [None] * (len(positional) - len(item.args.defaults)) + list(item.args.defaults)
        for argument, default in zip(positional, defaults):
            if argument.arg in {"self", "cls", "storage"}:
                continue
            parameter = {"required": default is None}
            if default is not None:
                parameter["default"] = _literal(default)
            if argument.annotation is not None:
                parameter["type"] = ast.unparse(argument.annotation)
            parameters[argument.arg] = parameter
        for argument, default in zip(item.args.kwonlyargs, item.args.kw_defaults):
            parameter = {"required": default is None}
            if default is not None:
                parameter["default"] = _literal(default)
            if argument.annotation is not None:
                parameter["type"] = ast.unparse(argument.annotation)
            parameters[argument.arg] = parameter
        methods[item.name] = {"parameters": parameters}
    return {
        "name": operator_name,
        "weight": weight,
        "operator_base": operator_base,
        "description": description,
        "call_methods": methods,
        "http_routes": http_routes,
    }

