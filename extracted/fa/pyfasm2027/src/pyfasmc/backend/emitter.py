"""Single centralized assembly emitter with sections, indentation, labels, and source map."""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from pyfasmc.errors import SourceSpan

SECTION_ORDER: tuple[str, ...] = (
    "header",
    "data",
    "bss",
    "text_head",
    "sdk",
    "text",
    "runtime",
    "idata",
    "rsrc",
)


@dataclass(frozen=True, slots=True)
class SourceMap:
    """Mapping from 1-based generated assembly line numbers to Python SourceSpans."""

    python_file: str
    asm_to_python: dict[int, SourceSpan]

    def lookup(self, asm_line: int) -> SourceSpan | None:
        return self.asm_to_python.get(asm_line)

    def to_json(self) -> str:
        payload = {
            "python_file": self.python_file,
            "mappings": {
                str(line): span.to_dict() for line, span in sorted(self.asm_to_python.items())
            },
        }
        return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"

    def write_json(self, path: Path) -> None:
        path.write_text(self.to_json(), encoding="utf-8")


@dataclass(frozen=True, slots=True)
class EmitLine:
    """Internal representation of a single emitted line."""

    text: str
    span: SourceSpan | None


@dataclass(frozen=True, slots=True)
class EmitResult:
    """Rendered assembly text paired with its line-level source map."""

    asm: str
    source_map: SourceMap


class AsmEmitter:
    """Centralized FASM assembly emitter.

    All instructions, directives, labels, comments, and data items go through this class.
    """

    def __init__(self, python_file: str = "<input>", indent_unit: str = "    ") -> None:
        self.python_file = python_file
        self._indent_unit = indent_unit
        self._sections: dict[str, list[EmitLine]] = {name: [] for name in SECTION_ORDER}
        self._current_section = "text"
        self._indent = 0
        self._current_span: SourceSpan | None = None
        self._label_counters: dict[str, int] = {}

    def section(self, name: str) -> None:
        if name not in self._sections:
            self._sections[name] = []
        self._current_section = name

    def section_lines(self, name: str) -> list[str]:
        return [item.text for item in self._sections.get(name, ())]

    @contextmanager
    def in_section(self, name: str) -> Iterator[None]:
        prev = self._current_section
        self.section(name)
        try:
            yield
        finally:
            self._current_section = prev

    @contextmanager
    def indented(self, levels: int = 1) -> Iterator[None]:
        self._indent += levels
        try:
            yield
        finally:
            self._indent = max(0, self._indent - levels)

    @contextmanager
    def span(self, source_span: SourceSpan | None) -> Iterator[None]:
        prev = self._current_span
        if source_span is not None and source_span.line > 0:
            self._current_span = source_span
        try:
            yield
        finally:
            self._current_span = prev

    def make_label(self, prefix: str) -> str:
        safe = "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in prefix)
        count = self._label_counters.get(safe, 0)
        self._label_counters[safe] = count + 1
        return f".L_{safe}_{count}"

    def _append(self, raw: str, *, apply_indent: bool = True) -> None:
        prefix = self._indent_unit * self._indent if (apply_indent and raw) else ""
        line = EmitLine(text=f"{prefix}{raw}", span=self._current_span)
        self._sections[self._current_section].append(line)

    def blank(self) -> None:
        self._append("", apply_indent=False)

    def directive(self, text: str) -> None:
        self._append(text, apply_indent=False)

    def label(self, name: str) -> None:
        self._append(f"{name}:", apply_indent=False)

    def comment(self, text: str) -> None:
        self._append(f"; {text}", apply_indent=True)

    def emit(self, opcode: str, *operands: str) -> None:
        rendered = f"{opcode:<7} {', '.join(operands)}" if operands else opcode
        self._append(rendered, apply_indent=True)

    def raw_line(self, text: str) -> None:
        self._append(text, apply_indent=True)

    def data(self, label: str, kind: str, value: str) -> None:
        self._append(f"{label} {kind} {value}", apply_indent=True)

    def data_bytes(self, label: str, payload: bytes, *, null_terminated: bool = True) -> None:
        chunks = [f"{b}" for b in payload]
        if null_terminated:
            chunks.append("0")
        if not chunks:
            self.data(label, "db", "0")
            return
        max_per_line = 16
        first = chunks[:max_per_line]
        self.data(label, "db", ", ".join(first))
        for start in range(max_per_line, len(chunks), max_per_line):
            part = ", ".join(chunks[start : start + max_per_line])
            self._append(f"db {part}", apply_indent=True)

    def peephole_section(self, name: str) -> None:
        """Apply conservative assembly-level peephole cleanup to a section."""
        lines = self._sections.get(name)
        if not lines:
            return
        cleaned: list[EmitLine] = []
        idx = 0
        while idx < len(lines):
            cur = lines[idx]
            nxt = lines[idx + 1] if idx + 1 < len(lines) else None
            stripped = cur.text.strip()
            nxt_stripped = nxt.text.strip() if nxt is not None else ""

            # Collapse unconditional jump directly to the immediately following label.
            op = stripped.split(maxsplit=1)[0] if stripped else ""
            if (
                op == "jmp"
                and nxt_stripped.endswith(":")
                and stripped.split(maxsplit=1)[1] == nxt_stripped[:-1]
            ):
                idx += 1
                continue

            # Replace `mov rax, 0` with shorter `xor eax, eax`.
            if op == "mov" and stripped.endswith(", 0"):
                parts = stripped.split(maxsplit=1)[1].split(",")
                if len(parts) == 2 and parts[0].strip() == "rax" and parts[1].strip() == "0":
                    indent = cur.text[: len(cur.text) - len(cur.text.lstrip())]
                    cleaned.append(EmitLine(text=f"{indent}xor     eax, eax", span=cur.span))
                    idx += 1
                    continue

            # Drop redundant store immediately reloaded into the same register:
            #   mov [rbp - N], rax
            #   mov rax, [rbp - N]
            nxt_op = nxt_stripped.split(maxsplit=1)[0] if nxt_stripped else ""
            if nxt is not None and op == "mov" and nxt_op == "mov":
                lhs = [p.strip() for p in stripped[3:].split(",", 1)]
                rhs = [p.strip() for p in nxt_stripped[3:].split(",", 1)]
                if len(lhs) == 2 and len(rhs) == 2 and lhs[0] == rhs[1] and lhs[1] == rhs[0]:
                    cleaned.append(cur)
                    idx += 2
                    continue

            cleaned.append(cur)
            idx += 1
        self._sections[name] = cleaned

    def render(self, *, peephole: bool = False) -> EmitResult:
        if peephole:
            self.peephole_section("text")
        ordered_names = [
            name for name in SECTION_ORDER if self._sections.get(name)
        ] + [
            name
            for name in self._sections
            if name not in SECTION_ORDER and self._sections[name]
        ]
        out_lines: list[str] = []
        mapping: dict[int, SourceSpan] = {}
        for sec_idx, sec_name in enumerate(ordered_names):
            if sec_idx > 0:
                out_lines.append("")
            for item in self._sections[sec_name]:
                line_no = len(out_lines) + 1
                out_lines.append(item.text)
                if item.span is not None:
                    mapping[line_no] = item.span
        asm = "\n".join(out_lines) + "\n"
        return EmitResult(
            asm=asm,
            source_map=SourceMap(python_file=self.python_file, asm_to_python=mapping),
        )
