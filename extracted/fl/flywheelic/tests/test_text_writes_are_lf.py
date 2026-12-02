"""Guard: every text write in the package pins ``newline="\\n"``.

Python's text mode translates ``\\n`` to ``os.linesep`` on write, so a writer that
omits ``newline=`` produces CRLF working copies on Windows. This walks the package
source with ``ast`` so a new unpinned writer fails here, naming file and line.
"""

from __future__ import annotations

import ast
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[1] / "src" / "methodology_framework"


def _has_lf_newline(call: ast.Call) -> bool:
    return any(
        kw.arg == "newline" and isinstance(kw.value, ast.Constant) and kw.value.value == "\n"
        for kw in call.keywords
    )


def _open_mode(call: ast.Call) -> str | None:
    """Return the constant mode of an ``open(...)`` / ``<expr>.open(...)`` call, if any."""
    for kw in call.keywords:
        if kw.arg == "mode":
            node: ast.expr | None = kw.value
            break
    else:
        index = 1 if isinstance(call.func, ast.Name) else 0
        node = call.args[index] if len(call.args) > index else None
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _violations(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    rel = path.relative_to(PACKAGE_ROOT.parents[1]).as_posix()
    found: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        where = f"{rel}:{node.lineno}"
        if isinstance(func, ast.Attribute) and func.attr == "write_text":
            if not _has_lf_newline(node):
                found.append(f'{where}: write_text(...) without newline="\\n"')
        is_open = (isinstance(func, ast.Name) and func.id == "open") or (
            isinstance(func, ast.Attribute) and func.attr == "open"
        )
        if is_open:
            mode = _open_mode(node)
            if mode is not None and "w" in mode and "b" not in mode and not _has_lf_newline(node):
                found.append(f'{where}: open(..., {mode!r}) without newline="\\n"')
        if (
            isinstance(func, ast.Attribute)
            and func.attr == "dump"
            and isinstance(func.value, ast.Name)
            and func.value.id == "frontmatter"
        ):
            found.append(
                f"{where}: frontmatter.dump(...) — use "
                'path.write_text(frontmatter.dumps(post), encoding="utf-8", newline="\\n")'
            )
    return found


def test_package_sources_are_discovered() -> None:
    assert len(list(PACKAGE_ROOT.rglob("*.py"))) > 10


def test_every_text_write_in_the_package_is_lf() -> None:
    violations = [v for path in sorted(PACKAGE_ROOT.rglob("*.py")) for v in _violations(path)]
    assert not violations, 'Text writes without newline="\\n":\n' + "\n".join(violations)
