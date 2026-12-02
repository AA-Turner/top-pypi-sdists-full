import ast
from pathlib import Path

from adp_operator.c2c.operator_frontend import extract_operator_frontend


class _OperatorBaseTransformer(ast.NodeTransformer):
    def __init__(self, operator_name: str, operator_base: str) -> None:
        self.operator_name = operator_name
        self.operator_base = operator_base
        self.replaced = False

    def visit_ClassDef(self, node: ast.ClassDef):
        self.generic_visit(node)
        if node.name != self.operator_name:
            return node
        for index, base in enumerate(node.bases):
            if isinstance(base, ast.Name) and base.id == "OperatorABC":
                node.bases[index] = ast.Name(id=self.operator_base, ctx=ast.Load())
                self.replaced = True
                break
        return node


def prepare_operator_source(
    source: Path,
    target: Path,
    operator_name: str,
    operator_base: str,
) -> None:
    """复制算子源码，并在临时副本中替换目标算子的 C2C 父类。"""
    text = source.read_text(encoding="utf-8")
    tree = ast.parse(text, filename=str(source))
    transformer = _OperatorBaseTransformer(operator_name, operator_base)
    tree = transformer.visit(tree)
    if transformer.replaced:
        import_node = ast.ImportFrom(
            module="adp_operator.c2c.operator",
            names=[ast.alias(name=operator_base)],
            level=0,
        )
        insert_at = 0
        if (
            tree.body
            and isinstance(tree.body[0], ast.Expr)
            and isinstance(tree.body[0].value, ast.Constant)
            and isinstance(tree.body[0].value.value, str)
        ):
            insert_at = 1
        while (
            insert_at < len(tree.body)
            and isinstance(tree.body[insert_at], ast.ImportFrom)
            and tree.body[insert_at].module == "__future__"
        ):
            insert_at += 1
        tree.body.insert(insert_at, import_node)
        ast.fix_missing_locations(tree)
        text = ast.unparse(tree) + "\n"
    target.write_text(text, encoding="utf-8")
    extract_operator_frontend(source, target.parent, operator_name)
