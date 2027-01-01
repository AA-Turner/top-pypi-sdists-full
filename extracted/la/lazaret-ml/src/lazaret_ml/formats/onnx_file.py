"""Strict ONNX reader and writer. Runs inside the sandbox: it parses untrusted bytes.

An ONNX file is a protobuf ``ModelProto``. This module decodes it against a fixed copy
of the ONNX schema, written out below, without the ``onnx`` or ``protobuf`` packages,
and refuses anything it does not understand:

- a field number the schema does not list, a wrong wire type, a truncated value, a
  non-repeated field given twice (protobuf keeps the last one, so two readers could
  disagree), or two members of a ``oneof`` set at once;
- features Lazaret does not handle yet: training info, sparse initializers and sparse
  tensor attributes, device configurations, chunked tensor segments;
- an IR version newer than :data:`MAX_IR_VERSION`, or nesting deeper than
  :data:`MAX_DEPTH`.

:func:`inspect` then checks what the model asks a runtime to do:

- operator domains: the standard ones (``""``, ``ai.onnx``, ``ai.onnx.ml``) pass;
  ``com.microsoft`` (onnxruntime's built-in contrib ops) is a warning; anything else is
  refused unless it names a function defined by the model. A call to a local function
  can use its declared domain without a matching model import. The function body is
  checked using its own imported opsets. Other nodes must use imported domains;
- operators in a standard domain: each must exist in the ONNX standard at the opset the
  model imports, from a fixed table (``data/onnx_ops.json``, built from the pinned onnx
  by ``scripts/onnx-ops.py``). An operator onnxruntime runs in the standard domain
  though the standard does not define it there (``SimplifiedLayerNormalization``, or
  ``LayerNormalization`` before opset 17) is a warning, like contrib ops. Any other
  operator fails, and so does an opset newer than the table;
- every tensor: a known data type, non-negative dims, and data that is exactly the size
  its shape says, in exactly one place;
- external data: ``location`` must be a plain relative path that stays inside the model
  folder and names a ``.onnx_data`` or ``.onnx.data`` file pinned with the model, and the
  byte range must lie inside that file. Ranges may not overlap; bytes no tensor uses are
  reported as hidden bytes;
- initializers nothing reads are reported, since they can carry data a runtime never
  touches.

:func:`encode` writes a message back in canonical form: fields in field-number order,
repeated numbers packed. The rebuild uses it to write models Lazaret has checked.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import math
import mmap
import posixpath
import struct
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from functools import cache
from importlib.resources import files as package_files
from pathlib import Path
from typing import Any

MAX_FILE_BYTES = 2**31 - 1  # protobuf's own limit
MAX_DEPTH = 64  # message nesting, subgraphs included
MAX_GRAPH_DEPTH = 16  # graphs inside node attributes (If, Loop, Scan)
MAX_NODES = 2_000_000
FLOAT_DTYPES = {1: "F32", 10: "F16", 11: "F64", 16: "BF16"}
MAX_TYPED_ELEMENTS = 65_536  # larger tensors must use raw or external data
MAX_ERRORS = 20
MIN_IR_VERSION = 3
MAX_IR_VERSION = 14
STANDARD_DOMAINS = frozenset({"", "ai.onnx", "ai.onnx.ml"})
CONTRIB_DOMAINS = frozenset({"com.microsoft"})
EXTERNAL_SUFFIXES = (".onnx_data", ".onnx.data")
EXTERNAL_KEYS = frozenset({"location", "offset", "length", "checksum"})
SHOWN = 5

R = True  # repeated


@dataclass(frozen=True)
class OpTable:
    """Operators by domain, from ``data/onnx_ops.json``."""

    max_opset: Mapping[str, int]
    standard: Mapping[str, Mapping[str, int]]  # domain -> op -> first opset version
    runtime: Mapping[str, tuple[int, int | None]]  # onnxruntime op -> opset range

    def kind(self, domain: str, op: str, version: int) -> str:
        """``standard``, ``runtime`` (onnxruntime only) or ``unknown``."""
        since = self.standard.get(domain, {}).get(op)
        if since is not None and since <= version:
            return "standard"
        span = self.runtime.get(op) if domain == "" else None
        if span is not None and span[0] <= version and (span[1] is None or version <= span[1]):
            return "runtime"
        return "unknown"


@cache
def op_table() -> OpTable:
    data = json.loads(package_files("lazaret_ml.data").joinpath("onnx_ops.json").read_text())
    return OpTable(
        max_opset=data["max_opset"],
        standard=data["standard"],
        runtime={op: (span[0], span[1]) for op, span in data["runtime"].items()},
    )


# The ONNX schema (onnx-ml.proto, IR version 14, onnx 1.23): field number -> (name, type, repeated).
# A type is a scalar ("int64", "int32", "uint64", "enum", "float", "double", "string",
# "bytes", "span"), a message name, or None for a field Lazaret refuses.
SCHEMA: dict[str, dict[int, tuple[str, str | None, bool]]] = {
    "ModelProto": {
        1: ("ir_version", "int64", False),
        8: ("opset_import", "OperatorSetIdProto", R),
        2: ("producer_name", "string", False),
        3: ("producer_version", "string", False),
        4: ("domain", "string", False),
        5: ("model_version", "int64", False),
        6: ("doc_string", "string", False),
        7: ("graph", "GraphProto", False),
        14: ("metadata_props", "StringStringEntryProto", R),
        20: ("training_info", None, R),
        25: ("functions", "FunctionProto", R),
        26: ("configuration", None, R),
    },
    "OperatorSetIdProto": {
        1: ("domain", "string", False),
        2: ("version", "int64", False),
    },
    "StringStringEntryProto": {
        1: ("key", "string", False),
        2: ("value", "string", False),
    },
    "GraphProto": {
        1: ("node", "NodeProto", R),
        2: ("name", "string", False),
        5: ("initializer", "TensorProto", R),
        15: ("sparse_initializer", None, R),
        10: ("doc_string", "string", False),
        11: ("input", "ValueInfoProto", R),
        12: ("output", "ValueInfoProto", R),
        13: ("value_info", "ValueInfoProto", R),
        14: ("quantization_annotation", "TensorAnnotation", R),
        16: ("metadata_props", "StringStringEntryProto", R),
    },
    "NodeProto": {
        1: ("input", "string", R),
        2: ("output", "string", R),
        3: ("name", "string", False),
        4: ("op_type", "string", False),
        7: ("domain", "string", False),
        8: ("overload", "string", False),
        5: ("attribute", "AttributeProto", R),
        6: ("doc_string", "string", False),
        9: ("metadata_props", "StringStringEntryProto", R),
        10: ("device_configurations", None, R),
    },
    "AttributeProto": {
        1: ("name", "string", False),
        21: ("ref_attr_name", "string", False),
        13: ("doc_string", "string", False),
        20: ("type", "enum", False),
        2: ("f", "float", False),
        3: ("i", "int64", False),
        4: ("s", "bytes", False),
        5: ("t", "TensorProto", False),
        6: ("g", "GraphProto", False),
        22: ("sparse_tensor", None, False),
        14: ("tp", "TypeProto", False),
        7: ("floats", "float", R),
        8: ("ints", "int64", R),
        9: ("strings", "bytes", R),
        10: ("tensors", "TensorProto", R),
        11: ("graphs", "GraphProto", R),
        23: ("sparse_tensors", None, R),
        15: ("type_protos", "TypeProto", R),
    },
    "ValueInfoProto": {
        1: ("name", "string", False),
        2: ("type", "TypeProto", False),
        3: ("doc_string", "string", False),
        4: ("metadata_props", "StringStringEntryProto", R),
    },
    "TensorAnnotation": {
        1: ("tensor_name", "string", False),
        2: ("quant_parameter_tensor_names", "StringStringEntryProto", R),
    },
    "TensorProto": {
        1: ("dims", "int64", R),
        2: ("data_type", "int32", False),
        3: ("segment", None, False),
        4: ("float_data", "float", R),
        5: ("int32_data", "int32", R),
        6: ("string_data", "bytes", R),
        7: ("int64_data", "int64", R),
        8: ("name", "string", False),
        12: ("doc_string", "string", False),
        9: ("raw_data", "span", False),
        13: ("external_data", "StringStringEntryProto", R),
        14: ("data_location", "enum", False),
        10: ("double_data", "double", R),
        11: ("uint64_data", "uint64", R),
        16: ("metadata_props", "StringStringEntryProto", R),
    },
    "TypeProto": {
        1: ("tensor_type", "TypeTensor", False),
        4: ("sequence_type", "TypeSequence", False),
        5: ("map_type", "TypeMap", False),
        9: ("optional_type", "TypeOptional", False),
        8: ("sparse_tensor_type", "TypeSparseTensor", False),
        7: ("opaque_type", "TypeOpaque", False),
        6: ("denotation", "string", False),
    },
    "TypeTensor": {1: ("elem_type", "int32", False), 2: ("shape", "TensorShapeProto", False)},
    "TypeSequence": {1: ("elem_type", "TypeProto", False)},
    "TypeMap": {1: ("key_type", "int32", False), 2: ("value_type", "TypeProto", False)},
    "TypeOptional": {1: ("elem_type", "TypeProto", False)},
    "TypeSparseTensor": {
        1: ("elem_type", "int32", False),
        2: ("shape", "TensorShapeProto", False),
    },
    "TypeOpaque": {1: ("domain", "string", False), 2: ("name", "string", False)},
    "TensorShapeProto": {1: ("dim", "Dimension", R)},
    "Dimension": {
        1: ("dim_value", "int64", False),
        2: ("dim_param", "string", False),
        3: ("denotation", "string", False),
    },
    "FunctionProto": {
        1: ("name", "string", False),
        4: ("input", "string", R),
        5: ("output", "string", R),
        6: ("attribute", "string", R),
        11: ("attribute_proto", "AttributeProto", R),
        7: ("node", "NodeProto", R),
        8: ("doc_string", "string", False),
        9: ("opset_import", "OperatorSetIdProto", R),
        10: ("domain", "string", False),
        13: ("overload", "string", False),
        12: ("value_info", "ValueInfoProto", R),
        14: ("metadata_props", "StringStringEntryProto", R),
    },
}
ONEOF = {
    "TypeProto": frozenset(
        {
            "tensor_type",
            "sequence_type",
            "map_type",
            "optional_type",
            "sparse_tensor_type",
            "opaque_type",
        }
    ),
    "Dimension": frozenset({"dim_value", "dim_param"}),
}
NUMBERS = frozenset({"int64", "int32", "uint64", "enum", "float", "double"})
WIRE = {
    "int64": 0,
    "int32": 0,
    "uint64": 0,
    "enum": 0,
    "double": 1,
    "float": 5,
    "string": 2,
    "bytes": 2,
    "span": 2,
}

# TensorProto.DataType -> bits per element. STRING (8) has no fixed size. The 6-bit
# floats (27, 28) are not listed: how they are packed is not settled, so they fail.
DTYPE_BITS = {
    1: 32,  # FLOAT
    2: 8,  # UINT8
    3: 8,  # INT8
    4: 16,  # UINT16
    5: 16,  # INT16
    6: 32,  # INT32
    7: 64,  # INT64
    9: 8,  # BOOL
    10: 16,  # FLOAT16
    11: 64,  # DOUBLE
    12: 32,  # UINT32
    13: 64,  # UINT64
    14: 64,  # COMPLEX64
    15: 128,  # COMPLEX128
    16: 16,  # BFLOAT16
    17: 8,  # FLOAT8E4M3FN
    18: 8,  # FLOAT8E4M3FNUZ
    19: 8,  # FLOAT8E5M2
    20: 8,  # FLOAT8E5M2FNUZ
    21: 4,  # UINT4
    22: 4,  # INT4
    23: 4,  # FLOAT4E2M1
    24: 8,  # FLOAT8E8M0
    25: 2,  # UINT2
    26: 2,  # INT2
}
STRING = 8
# Which typed field may hold a tensor's data, by data type.
TYPED_FIELD = {
    1: "float_data",
    14: "float_data",
    7: "int64_data",
    11: "double_data",
    15: "double_data",
    12: "uint64_data",
    13: "uint64_data",
    STRING: "string_data",
    **{t: "int32_data" for t in (2, 3, 4, 5, 6, 9, 10, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26)},
}
TYPED_FIELDS = frozenset(TYPED_FIELD.values())
EXTERNAL = 1  # TensorProto.DataLocation


class OnnxError(Exception):
    """The file is not ONNX Lazaret accepts."""


@dataclass(frozen=True)
class Span:
    """Bytes of the model file, kept by position so large tensors are never copied."""

    offset: int
    length: int


Message = dict[str, Any]


# Decoding


def _varint(buf: memoryview, pos: int, end: int) -> tuple[int, int]:
    result = 0
    shift = 0
    while True:
        if pos >= end:
            raise OnnxError("truncated varint")
        byte = buf[pos]
        pos += 1
        result |= (byte & 0x7F) << shift
        if not byte & 0x80:
            break
        shift += 7
        if shift >= 70:
            raise OnnxError("varint too long")
    if result >= 1 << 64:
        raise OnnxError("varint too large")
    return result, pos


def _signed(value: int) -> int:
    return value - (1 << 64) if value >= 1 << 63 else value


def _scalar(kind: str, raw: int) -> int:
    if kind == "uint64":
        return raw
    value = _signed(raw)
    if kind in {"int32", "enum"} and not -(2**31) <= value < 2**31:
        raise OnnxError(f"{kind} out of range: {value}")
    return value


def _fields(buf: memoryview, pos: int, end: int) -> Iterator[tuple[int, int, Any, int]]:
    """Yield (field number, wire type, value, start) for each field in buf[pos:end].

    A length-delimited value is a Span; numbers are ints (fixed32 and fixed64 as raw bytes).
    """
    while pos < end:
        key, pos = _varint(buf, pos, end)
        number, wire = key >> 3, key & 7
        if number == 0:
            raise OnnxError("field number 0")
        start = pos
        value: int | bytes | Span
        if wire == 0:
            value, pos = _varint(buf, pos, end)
        elif wire == 1:
            if pos + 8 > end:
                raise OnnxError("truncated fixed64")
            value, pos = bytes(buf[pos : pos + 8]), pos + 8
        elif wire == 5:
            if pos + 4 > end:
                raise OnnxError("truncated fixed32")
            value, pos = bytes(buf[pos : pos + 4]), pos + 4
        elif wire == 2:
            length, pos = _varint(buf, pos, end)
            if length > end - pos:
                raise OnnxError("length-delimited field runs past its message")
            value, pos = Span(pos, length), pos + length
        else:
            raise OnnxError(f"unsupported wire type {wire} (field {number})")
        yield number, wire, value, start


def _number(kind: str, value: int | bytes) -> int | float:
    if isinstance(value, bytes):
        return float(struct.unpack("<f" if kind == "float" else "<d", value)[0])
    return _scalar(kind, value)


def _packed(buf: memoryview, kind: str, span: Span) -> list[int | float]:
    pos, end = span.offset, span.offset + span.length
    out: list[int | float] = []
    if kind in {"float", "double"}:
        size = 4 if kind == "float" else 8
        if span.length % size:
            raise OnnxError(f"packed {kind} field is not a whole number of values")
        fmt = f"<{span.length // size}{'f' if kind == 'float' else 'd'}"
        return [float(x) for x in struct.unpack(fmt, buf[pos:end])]
    while pos < end:
        raw, pos = _varint(buf, pos, end)
        out.append(_scalar(kind, raw))
    return out


def _text(buf: memoryview, span: Span, what: str) -> str:
    try:
        text = bytes(buf[span.offset : span.offset + span.length]).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise OnnxError(f"{what} is not UTF-8") from exc
    if "\x00" in text:
        raise OnnxError(f"{what} holds a NUL character")
    return text


def decode(buf: memoryview, name: str, span: Span | None = None, depth: int = 0) -> Message:
    """Decode one message of type ``name`` from ``buf`` (the whole buffer by default)."""
    if depth > MAX_DEPTH:
        raise OnnxError(f"messages nested deeper than {MAX_DEPTH}")
    schema = SCHEMA[name]
    span = span or Span(0, len(buf))
    msg: Message = {}
    for number, wire, value, _ in _fields(buf, span.offset, span.offset + span.length):
        if number not in schema:
            raise OnnxError(f"unknown field {number} in {name}")
        field_name, kind, repeated = schema[number]
        if kind is None:
            raise OnnxError(f"{name}.{field_name} is not supported yet")
        if not repeated and field_name in msg:
            raise OnnxError(f"{name}.{field_name} is set twice")
        if repeated and kind in NUMBERS and wire == 2:
            msg.setdefault(field_name, []).extend(_packed(buf, kind, value))
            continue
        expected = WIRE.get(kind, 2)
        if wire != expected:
            raise OnnxError(f"{name}.{field_name} has wire type {wire}, expected {expected}")
        item: Any
        if kind in NUMBERS:
            item = _number(kind, value)
        elif kind == "string":
            item = _text(buf, value, f"{name}.{field_name}")
        elif kind == "bytes":
            item = bytes(buf[value.offset : value.offset + value.length])
        elif kind == "span":
            item = value
        else:
            item = decode(buf, kind, value, depth + 1)
        if repeated:
            msg.setdefault(field_name, []).append(item)
        else:
            msg[field_name] = item
    oneof = ONEOF.get(name)
    if oneof and len(oneof & msg.keys()) > 1:
        raise OnnxError(f"{name} sets more than one of {', '.join(sorted(oneof & msg.keys()))}")
    return msg


@dataclass
class Model:
    """A decoded model and the open file its spans point into."""

    proto: Message
    buf: memoryview
    size: int

    mapped: mmap.mmap | None = None

    def data(self, span: Span) -> bytes:
        return bytes(self.buf[span.offset : span.offset + span.length])

    def close(self) -> None:
        """Release the mapped file. Spans can no longer be read after this."""
        self.buf.release()
        if self.mapped is not None:
            self.mapped.close()


def parse(path: Path) -> Model:
    """Decode an ONNX file. The returned model keeps the file mapped for its spans."""
    size = path.stat().st_size
    if size == 0:
        raise OnnxError("empty file")
    if size > MAX_FILE_BYTES:
        raise OnnxError(f"file is larger than {MAX_FILE_BYTES} bytes")
    with path.open("rb") as handle:
        mapped = mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ)
    model = Model({}, memoryview(mapped), size, mapped)
    try:
        model.proto = decode(model.buf, "ModelProto")
        ir = model.proto.get("ir_version")
        if not isinstance(ir, int) or not MIN_IR_VERSION <= ir <= MAX_IR_VERSION:
            raise OnnxError(
                f"IR version {ir} is not supported (expected {MIN_IR_VERSION} to {MAX_IR_VERSION})"
            )
        if "graph" not in model.proto:
            raise OnnxError("no graph")
    except BaseException:
        model.close()
        raise
    return model


# Checking


@dataclass
class Tensor:
    """A tensor with data: an initializer or a tensor attribute."""

    where: str  # e.g. graph/initializer[2] or graph/node[5]/attribute value
    name: str
    data_type: int
    dims: tuple[int, ...]
    nbytes: int  # for raw and external data; 0 for typed fields
    raw: Span | None = None
    external: tuple[str, int, int] | None = None  # repo path, offset, length
    typed: str | None = None  # the typed field holding the data
    proto: Message = field(default_factory=dict, repr=False, compare=False)  # the TensorProto

    @property
    def key(self) -> str:
        return f"{self.where}:{self.name}"


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    tensors: list[Tensor] = field(default_factory=list)
    contrib_ops: set[str] = field(default_factory=set)
    runtime_ops: set[str] = field(default_factory=set)
    unused: list[str] = field(default_factory=list)
    hidden: dict[str, int] = field(default_factory=dict)  # external file -> unused bytes
    nodes: int = 0
    omitted_errors: int = 0

    def error(self, text: str) -> None:
        if len(self.errors) < MAX_ERRORS:
            self.errors.append(text)
        else:
            self.omitted_errors += 1


def _elements(dims: list[int]) -> int:
    count = 1
    for dim in dims:
        count *= dim
        if count > 2**48:
            raise OnnxError("tensor has too many elements")
    return count


def safe_location(location: str) -> bool:
    """A plain relative path: no root, drive, backslash, control character or dot part."""
    if not location or len(location) > 512 or "\\" in location or ":" in location:
        return False
    if location.startswith("/") or any(ord(ch) < 32 or ord(ch) == 127 for ch in location):
        return False
    return all(part not in {"", ".", ".."} for part in location.split("/"))


class _Checker:
    def __init__(self, model: Model, model_path: str, files: Mapping[str, int]) -> None:
        self.model = model
        self.folder = posixpath.dirname(model_path)
        self.files = files
        self.report = Report()
        self.functions: set[tuple[str, str]] = set()
        self.referenced: set[str] = set()
        self.initializers: list[tuple[str, str]] = []  # (where, name)
        self.ranges: dict[str, list[tuple[int, int, str]]] = {}

    def run(self) -> Report:
        proto = self.model.proto
        for function in proto.get("functions", []):
            self.functions.add((function.get("domain", ""), function.get("name", "")))
        local_domains = {domain for domain, _ in self.functions}
        imported = self._opsets(proto.get("opset_import", []), "model", local_domains)
        self._graph(proto["graph"], "graph", imported, 0)
        for i, function in enumerate(proto.get("functions", [])):
            where = f"function[{i}] {function.get('domain', '')}.{function.get('name', '')}"
            fn_imported = self._opsets(function.get("opset_import", []), where, local_domains)
            for j, attr in enumerate(function.get("attribute_proto", [])):
                self._attribute(attr, f"{where}/attribute[{j}]", fn_imported, 0)
            self._nodes(function.get("node", []), where, fn_imported, 0)
            self.referenced.update(function.get("output", []))
        self._external_ranges()
        unused = [f"{w}:{n}" for w, n in self.initializers if n not in self.referenced]
        self.report.unused = unused
        if unused:
            self.report.warnings.append(
                f"{len(unused)} initializer(s) no node reads: {', '.join(unused[:SHOWN])}"
            )
        if self.report.contrib_ops:
            ops = sorted(self.report.contrib_ops)
            self.report.warnings.append(
                f"uses onnxruntime contrib ops (com.microsoft): {', '.join(ops[:SHOWN])}"
                + (f" and {len(ops) - SHOWN} more" if len(ops) > SHOWN else "")
            )
        if self.report.runtime_ops:
            ops = sorted(self.report.runtime_ops)
            self.report.warnings.append(
                "uses ops only onnxruntime defines in the standard domain: "
                + ", ".join(ops[:SHOWN])
                + (f" and {len(ops) - SHOWN} more" if len(ops) > SHOWN else "")
            )
        return self.report

    def _opsets(self, opsets: list[Message], where: str, local: set[str]) -> dict[str, int]:
        seen: dict[str, int] = {}
        table = op_table()
        for opset in opsets:
            domain = opset.get("domain", "")
            version = opset.get("version")
            if (
                domain in seen
                or (domain == "ai.onnx" and "" in seen)
                or (domain == "" and "ai.onnx" in seen)
            ):
                self.report.error(f"{where}: domain {domain or 'ai.onnx'!r} imported twice")
            if not isinstance(version, int) or version < 1:
                self.report.error(f"{where}: domain {domain!r} has no valid opset version")
                version = 0
            seen[domain] = version
            if domain in local:
                continue
            if domain not in STANDARD_DOMAINS | CONTRIB_DOMAINS:
                self.report.error(f"{where}: custom op domain {domain!r} needs a native op library")
            newest = table.max_opset.get("" if domain == "ai.onnx" else domain)
            if newest is not None and version > newest:
                self.report.error(
                    f"{where}: domain {domain or 'ai.onnx'!r} opset {version} is newer than "
                    f"the {newest} Lazaret knows"
                )
        for alias, other in (("", "ai.onnx"), ("ai.onnx", "")):
            if alias in seen and other not in seen:
                seen[other] = seen[alias]
        return seen

    def _graph(self, graph: Message, where: str, imported: dict[str, int], depth: int) -> None:
        if depth > MAX_GRAPH_DEPTH:
            raise OnnxError(f"graphs nested deeper than {MAX_GRAPH_DEPTH}")
        if not graph.get("output"):
            self.report.error(f"{where}: graph has no outputs")
        for i, tensor in enumerate(graph.get("initializer", [])):
            name = tensor.get("name", "")
            if not name:
                self.report.error(f"{where}/initializer[{i}]: initializer has no name")
            self._tensor(tensor, f"{where}/initializer[{i}]")
            self.initializers.append((where, name))
        for out in graph.get("output", []):
            self.referenced.add(out.get("name", ""))
        self._nodes(graph.get("node", []), where, imported, depth)

    def _nodes(
        self, nodes: list[Message], where: str, imported: dict[str, int], depth: int
    ) -> None:
        outputs: set[str] = set()
        for i, node in enumerate(nodes):
            self.report.nodes += 1
            if self.report.nodes > MAX_NODES:
                raise OnnxError(f"more than {MAX_NODES} nodes")
            here = f"{where}/node[{i}]"
            op = node.get("op_type", "")
            domain = node.get("domain", "")
            if not op:
                self.report.error(f"{here}: node has no op_type")
            if (domain, op) in self.functions:
                pass
            elif domain not in imported:
                self.report.error(f"{here}: op {op!r} is in domain {domain!r}, not imported")
            elif domain in CONTRIB_DOMAINS:
                self.report.contrib_ops.add(op)
            elif domain in STANDARD_DOMAINS and op:
                self._standard_op(op, domain, imported[domain], here)
            self.referenced.update(node.get("input", []))
            for name in node.get("output", []):
                if name and name in outputs:
                    self.report.error(f"{here}: output {name!r} is produced twice")
                outputs.add(name)
            for attr in node.get("attribute", []):
                self._attribute(attr, f"{here}/attribute {attr.get('name', '')}", imported, depth)

    def _standard_op(self, op: str, domain: str, version: int, here: str) -> None:
        kind = op_table().kind("" if domain == "ai.onnx" else domain, op, version)
        if kind == "runtime":
            self.report.runtime_ops.add(op)
        elif kind == "unknown":
            self.report.error(
                f"{here}: op {op!r} does not exist in domain {domain or 'ai.onnx'!r} "
                f"at opset {version}"
            )

    def _attribute(self, attr: Message, where: str, imported: dict[str, int], depth: int) -> None:
        if "t" in attr:
            self._tensor(attr["t"], where)
        for i, tensor in enumerate(attr.get("tensors", [])):
            self._tensor(tensor, f"{where}[{i}]")
        if "g" in attr:
            self._graph(attr["g"], f"{where}/graph", imported, depth + 1)
        for i, graph in enumerate(attr.get("graphs", [])):
            self._graph(graph, f"{where}/graph[{i}]", imported, depth + 1)

    def _tensor(self, tensor: Message, where: str) -> None:
        name = tensor.get("name", "")
        label = f"{where} ({name})" if name else where
        data_type = tensor.get("data_type", 0)
        dims = tensor.get("dims", [])
        if any(d < 0 for d in dims):
            self.report.error(f"{label}: negative dimension")
            return
        if data_type != STRING and data_type not in DTYPE_BITS:
            self.report.error(f"{label}: data type {data_type} is not supported")
            return
        count = _elements(dims)
        typed = [f for f in TYPED_FIELDS if tensor.get(f)]
        raw = tensor.get("raw_data")
        external = tensor.get("external_data")
        location = tensor.get("data_location", 0)
        if location not in {0, EXTERNAL}:
            self.report.error(f"{label}: unknown data location {location}")
            return
        places = len(typed) + (raw is not None) + bool(external)
        if places > 1:
            self.report.error(f"{label}: data is stored in more than one place")
            return
        if (location == EXTERNAL) != bool(external):
            self.report.error(f"{label}: data_location and external_data disagree")
            return
        if data_type == STRING:
            if raw is not None or external:
                self.report.error(f"{label}: string tensors cannot use raw or external data")
            elif len(tensor.get("string_data", [])) != count:
                self.report.error(f"{label}: has the wrong number of strings for its shape")
            else:
                self.report.tensors.append(
                    Tensor(
                        where, name, data_type, tuple(dims), 0, typed="string_data", proto=tensor
                    )
                )
            return
        nbytes = math.ceil(count * DTYPE_BITS[data_type] / 8)
        if typed:
            if typed[0] != TYPED_FIELD[data_type]:
                self.report.error(f"{label}: data in {typed[0]}, which does not fit its data type")
                return
            if len(tensor[typed[0]]) > MAX_TYPED_ELEMENTS:
                self.report.error(f"{label}: large tensor not stored as raw or external data")
                return
            self.report.tensors.append(
                Tensor(where, name, data_type, tuple(dims), 0, typed=typed[0], proto=tensor)
            )
            return
        if raw is not None:
            if raw.length != nbytes:
                self.report.error(
                    f"{label}: raw data is {raw.length} bytes, its shape needs {nbytes}"
                )
                return
            self.report.tensors.append(
                Tensor(where, name, data_type, tuple(dims), nbytes, raw=raw, proto=tensor)
            )
            return
        if external:
            ref = self._external(external, label, nbytes)
            if ref is not None:
                self.report.tensors.append(
                    Tensor(where, name, data_type, tuple(dims), nbytes, external=ref, proto=tensor)
                )
            return
        if count:
            self.report.error(f"{label}: tensor has no data")
        else:
            self.report.tensors.append(Tensor(where, name, data_type, tuple(dims), 0, proto=tensor))

    def _external(
        self, entries: list[Message], label: str, nbytes: int
    ) -> tuple[str, int, int] | None:
        values: dict[str, str] = {}
        for entry in entries:
            key = entry.get("key", "")
            if key not in EXTERNAL_KEYS:
                self.report.error(f"{label}: unknown external_data key {key!r}")
                return None
            if key in values:
                self.report.error(f"{label}: external_data key {key!r} given twice")
                return None
            values[key] = entry.get("value", "")
        location = values.get("location", "")
        if not safe_location(location):
            self.report.error(f"{label}: unsafe external data location {location!r}")
            return None
        path = posixpath.join(self.folder, location) if self.folder else location
        if not path.endswith(EXTERNAL_SUFFIXES):
            self.report.error(
                f"{label}: external data file {location!r} must end in "
                + " or ".join(EXTERNAL_SUFFIXES)
            )
            return None
        if path not in self.files:
            self.report.error(f"{label}: external data file {path!r} is not part of the model")
            return None
        try:
            offset = int(values.get("offset", "0"))
            length = int(values["length"]) if "length" in values else nbytes
        except ValueError:
            self.report.error(f"{label}: external data offset or length is not a number")
            return None
        if offset < 0 or length != nbytes:
            self.report.error(f"{label}: external data length {length}, its shape needs {nbytes}")
            return None
        if offset + length > self.files[path]:
            self.report.error(f"{label}: external data runs past the end of {path}")
            return None
        self.ranges.setdefault(path, []).append((offset, length, label))
        return path, offset, length

    def _external_ranges(self) -> None:
        for path, ranges in sorted(self.ranges.items()):
            end = 0
            used = 0
            for offset, length, label in sorted(ranges):
                if offset < end:
                    self.report.error(f"{label}: external data overlaps another tensor in {path}")
                    break
                end = offset + length
                used += length
            hidden = self.files[path] - used
            if hidden > 0:
                self.report.hidden[path] = hidden
                self.report.warnings.append(f"{path}: {hidden} byte(s) no tensor uses")


def inspect(model: Model, model_path: str, files: Mapping[str, int]) -> Report:
    """Check a decoded model. ``files`` maps each repo path pinned with the model to its
    size; external data may only point at those."""
    try:
        report = _Checker(model, model_path, files).run()
        if report.omitted_errors:
            report.errors.append(f"+{report.omitted_errors} more errors")
        return report
    except OnnxError as exc:
        report = Report()
        report.error(str(exc))
        return report


# Encoding


def _key(number: int, wire: int) -> bytes:
    return _varint_bytes(number << 3 | wire)


def _varint_bytes(value: int) -> bytes:
    if value < 0:
        value += 1 << 64
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


def _number_bytes(kind: str, value: int | float) -> bytes:
    if kind == "float":
        return struct.pack("<f", value)
    if kind == "double":
        return struct.pack("<d", value)
    return _varint_bytes(int(value))


def encode(name: str, msg: Message, data: Callable[[Span], bytes] | None = None) -> bytes:
    """Write ``msg`` in canonical form. ``data`` reads a Span (raw tensor data)."""
    schema = SCHEMA[name]
    by_name = {
        field_name: (number, kind, rep) for number, (field_name, kind, rep) in schema.items()
    }
    unknown = set(msg) - set(by_name)
    if unknown:
        raise OnnxError(f"cannot write unknown {name} field(s): {', '.join(sorted(unknown))}")
    out = bytearray()
    for field_name, (number, kind, repeated) in sorted(by_name.items(), key=lambda x: x[1][0]):
        if field_name not in msg:
            continue
        if kind is None:
            raise OnnxError(f"cannot write {name}.{field_name}")
        values = msg[field_name] if repeated else [msg[field_name]]
        if repeated and kind in NUMBERS:
            if values:
                body = b"".join(_number_bytes(kind, v) for v in values)
                out += _key(number, 2) + _varint_bytes(len(body)) + body
            continue
        for value in values:
            if kind in NUMBERS:
                out += _key(number, WIRE[kind]) + _number_bytes(kind, value)
                continue
            if kind == "string":
                body = value.encode("utf-8")
            elif kind == "bytes":
                body = bytes(value)
            elif kind == "span":
                if isinstance(value, Span):
                    if data is None:
                        raise OnnxError("raw data given by position, but no way to read it")
                    body = data(value)
                else:
                    body = bytes(value)
            else:
                body = encode(kind, value, data)
            out += _key(number, 2) + _varint_bytes(len(body)) + body
    return bytes(out)


# Hashing, scanning and rebuilding (all in the worker)

DATA_THRESHOLD = 1024  # tensors at least this big go to external data, if the model uses it


def tensor_bytes(model: Model, tensor: Tensor, root: Path) -> bytes:
    """A tensor's data: raw or external bytes, or its typed field written canonically.
    ``root`` is the folder external data paths are relative to."""
    if tensor.raw is not None:
        return model.data(tensor.raw)
    if tensor.external is not None:
        path, offset, length = tensor.external
        with (root / path).open("rb") as handle:
            handle.seek(offset)
            data = handle.read(length)
        if len(data) != length:
            raise OnnxError(f"{path}: external data is shorter than recorded")
        return data
    if tensor.typed is not None:
        return encode("TensorProto", {tensor.typed: tensor.proto[tensor.typed]})
    return b""


def hash_entry(tensor: Tensor, data: bytes) -> list[Any]:
    """[dtype, shape, sha256], the form the rebuild compares before and after."""
    return [f"onnx-{tensor.data_type}", list(tensor.dims), hashlib.sha256(data).hexdigest()]


def _sizes(root: Path, paths: list[str]) -> dict[str, int]:
    base = root.resolve()
    sizes = {}
    for rel in paths:
        path = (root / rel).resolve()
        if base not in path.parents:
            raise OnnxError(f"{rel[:100]} leaves its folder")
        sizes[rel] = path.stat().st_size
    return sizes


def validate(root: Path, paths: list[str]) -> dict[str, Any]:
    """Check every ``.onnx`` file among ``paths``; external data may only be one of
    ``paths``. Data files no model reads are reported."""
    sizes = _sizes(root, paths)
    files: list[dict[str, Any]] = []
    used: set[str] = set()
    for rel in (p for p in paths if p.endswith(".onnx")):
        item: dict[str, Any] = {"path": rel, "ok": False, "errors": [], "warnings": []}
        item.update(tensors=0, external=[])
        files.append(item)
        try:
            model = parse(root / rel)
        except (OnnxError, OSError, ValueError) as exc:
            item["errors"] = [str(exc)[:300]]
            continue
        try:
            report = inspect(model, rel, sizes)
        finally:
            model.close()
        external = sorted({t.external[0] for t in report.tensors if t.external})
        used.update(external)
        item.update(
            ok=not report.errors,
            errors=[e[:300] for e in report.errors],
            warnings=[w[:300] for w in report.warnings],
            tensors=len(report.tensors),
            nonempty_floats=sum(
                t.data_type in FLOAT_DTYPES and 0 not in t.dims for t in report.tensors
            ),
            external=external,
            runtime_ops=sorted(report.runtime_ops)[:SHOWN],
        )
    unused = sorted(p for p in paths if p.endswith(EXTERNAL_SUFFIXES) and p not in used)
    return {"files": files, "unused_data": unused, "ok": all(f["ok"] for f in files)}


def _strip_docs(value: Any) -> int:  # noqa: ANN401 - walks any decoded message
    count = 0
    if isinstance(value, dict):
        if value.pop("doc_string", None) is not None:
            count += 1
        for item in value.values():
            count += _strip_docs(item)
    elif isinstance(value, list):
        for item in value:
            count += _strip_docs(item)
    return count


# Where a tensor's bytes are kept, and comments: the rebuild may change these and nothing
# else. Everything left is the graph: nodes, attributes, inputs, outputs, opsets, metadata,
# tensor names, types and shapes.
_PAYLOAD_KEYS = frozenset({"doc_string", "raw_data", "external_data", "data_location"})


def _structure(value: Any, model: Model) -> Any:  # noqa: ANN401 - walks any decoded message
    if isinstance(value, dict):
        return {k: _structure(v, model) for k, v in sorted(value.items()) if k not in _PAYLOAD_KEYS}
    if isinstance(value, list):
        return [_structure(v, model) for v in value]
    if isinstance(value, Span):
        return "sha256:" + hashlib.sha256(model.data(value)).hexdigest()
    if isinstance(value, bytes | bytearray | memoryview):
        return "sha256:" + hashlib.sha256(bytes(value)).hexdigest()
    if isinstance(value, float) and not math.isfinite(value):
        return repr(value)
    return value


def structure_digest(model: Model) -> str:
    """A digest of everything in the model except where tensor bytes are kept and doc
    strings: the same digest before and after the rebuild means the same graph. Tensor
    values are compared separately, by their hashes."""
    shape = _structure(model.proto, model)
    return hashlib.sha256(json.dumps(shape, sort_keys=True).encode()).hexdigest()


def write_canonical(
    model: Model, rel: str, root: Path, files: Mapping[str, int], dst: Path, data_dst: Path
) -> tuple[dict[str, list[Any]], dict[str, int], str]:
    """Write ``model`` (repo path ``rel`` under ``root``) again in canonical form.

    Doc strings are dropped. If the model keeps data outside the file, every tensor of at
    least :data:`DATA_THRESHOLD` bytes goes into one new file, ``data_dst``, packed in the
    order the model lists them; smaller ones go inline. Returns the hash of every tensor
    read, what was cleaned up, and the source's :func:`structure_digest`."""
    report = inspect(model, rel, files)
    if report.errors:
        raise OnnxError(report.errors[0])
    structure = structure_digest(model)
    external = any(t.external for t in report.tensors)
    hashes: dict[str, list[Any]] = {}
    offset = 0
    with data_dst.open("wb") if external else contextlib.nullcontext() as out:
        for tensor in report.tensors:
            data = tensor_bytes(model, tensor, root)
            hashes[tensor.key] = hash_entry(tensor, data)
            if tensor.raw is None and tensor.external is None:
                continue  # typed fields and empty tensors are written as they are
            proto = tensor.proto
            for key in ("raw_data", "external_data", "data_location"):
                proto.pop(key, None)
            if out is not None and len(data) >= DATA_THRESHOLD:
                out.write(data)
                proto["data_location"] = EXTERNAL
                proto["external_data"] = [
                    {"key": "location", "value": data_dst.name},
                    {"key": "offset", "value": str(offset)},
                    {"key": "length", "value": str(len(data))},
                ]
                offset += len(data)
            else:
                proto["raw_data"] = data
    docs = _strip_docs(model.proto)
    body = encode("ModelProto", model.proto, model.data)
    if len(body) > MAX_FILE_BYTES:
        raise OnnxError("the rebuilt model is larger than protobuf allows")
    dst.write_bytes(body)
    cleanup = {
        "doc_strings": docs,
        "hidden_bytes": sum(report.hidden.values()),
        "unused_initializers": len(report.unused),
    }
    return hashes, cleanup, structure


def verify_canonical(
    path: Path, rel: str, root: Path, files: Mapping[str, int]
) -> tuple[dict[str, list[Any]], list[str], str]:
    """Read a rebuilt model back strictly. Returns its tensor hashes, any way it is not
    canonical, and its :func:`structure_digest`."""
    model = parse(path)
    try:
        report = inspect(model, rel, files)
        problems = list(report.errors)
        if report.hidden:
            problems.append("external data holds bytes no tensor uses")
        docs = _strip_docs(model.proto)
        if docs:
            problems.append(f"{docs} doc string(s) left in")
        hashes = {t.key: hash_entry(t, tensor_bytes(model, t, root)) for t in report.tensors}
        structure = structure_digest(model)
    finally:
        model.close()
    return hashes, problems, structure
