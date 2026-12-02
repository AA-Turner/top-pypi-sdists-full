"""启动内置节点，避免扫描时导入所有可选服务依赖。"""

import ast
import importlib
import runpy
import sys
from pathlib import Path


def serve_operator(name: str, arguments: list[str]) -> dict:
    root = Path(__file__).resolve().parents[2] / "operators"
    matches = []
    for path in sorted(root.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        if any(isinstance(node, ast.ClassDef) and node.name == name for node in tree.body):
            matches.append((path, tree))
    if not matches:
        raise ValueError(f"未找到内置节点 {name}（adp_operator.operators）")
    if len(matches) != 1:
        raise ValueError(f"内置节点名称重复: {name}")
    path, tree = matches[0]
    module_name = f"adp_operator.operators.{path.stem}"
    has_main = any(
        isinstance(node, ast.If)
        and isinstance(node.test, ast.Compare)
        and isinstance(node.test.left, ast.Name)
        and node.test.left.id == "__name__"
        and len(node.test.ops) == 1
        and isinstance(node.test.ops[0], ast.Eq)
        and any(isinstance(value, ast.Constant) and value.value == "__main__"
                for value in node.test.comparators)
        for node in tree.body
    )
    if has_main:
        previous = sys.argv
        try:
            sys.argv = [str(path), *arguments]
            # inspect.getsourcefile(class) resolves through sys.modules. Without
            # alter_sys it finds the extensionless `adp` launcher as __main__.
            runpy.run_module(module_name, run_name="__main__", alter_sys=True)
        finally:
            sys.argv = previous
    else:
        from adp_operator import serve
        from adp_operator.c2c.operator import C2COperatorBase

        operator = getattr(importlib.import_module(module_name), name)
        if not issubclass(operator, C2COperatorBase):
            raise ValueError(f"{name} 不是 C2C 节点")
        serve(operator, arguments, weight="high")
    return {"success": True}
