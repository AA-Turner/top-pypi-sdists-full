"""The strict ONNX reader and writer, against files the onnx package writes."""

from pathlib import Path
from typing import Any

import pytest

from lazaret_ml.formats import onnx_file
from lazaret_ml.formats.onnx_file import OnnxError, Span

onnx = pytest.importorskip("onnx")
np = pytest.importorskip("numpy")
helper = onnx.helper
numpy_helper = onnx.numpy_helper


def graph(
    nodes: list[Any] | None = None,
    initializers: list[Any] | None = None,
    inputs: tuple[str, ...] = ("x",),
) -> Any:
    nodes = nodes if nodes is not None else [helper.make_node("Add", ["x", "w"], ["y"])]
    initializers = (
        initializers
        if initializers is not None
        else [numpy_helper.from_array(np.arange(4, dtype=np.float32), "w")]
    )
    return helper.make_graph(
        nodes,
        "g",
        [helper.make_tensor_value_info(name, onnx.TensorProto.FLOAT, [4]) for name in inputs],
        [helper.make_tensor_value_info("y", onnx.TensorProto.FLOAT, [4])],
        initializers,
    )


def model(g: Any = None, opsets: list[tuple[str, int]] | None = None, **kw: Any) -> Any:
    imports = [helper.make_opsetid(d, v) for d, v in (opsets or [("", 17)])]
    return helper.make_model(g if g is not None else graph(), opset_imports=imports, **kw)


def write(tmp_path: Path, proto: Any, name: str = "model.onnx") -> Path:
    path = tmp_path / name
    if path.exists():  # a mapped file cannot be replaced on Windows
        path = tmp_path / f"{len(list(tmp_path.iterdir()))}" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(proto.SerializeToString() if not isinstance(proto, bytes) else proto)
    return path


def check(path: Path, files: dict[str, int] | None = None, name: str = "model.onnx"):  # type: ignore[no-untyped-def]
    parsed = onnx_file.parse(path)
    return parsed, onnx_file.inspect(parsed, name, files or {name: path.stat().st_size})


def test_onnx_report_counts_errors_beyond_its_display_limit(tmp_path: Path) -> None:
    nodes = [
        helper.make_node("NotAnOperator", ["x"], [f"value_{i}"])
        for i in range(onnx_file.MAX_ERRORS + 3)
    ]
    _, report = check(write(tmp_path, model(graph(nodes, initializers=[]))))
    assert len(report.errors) == onnx_file.MAX_ERRORS + 1
    assert report.errors[-1] == "+3 more errors"


def test_clean_model_passes_and_round_trips(tmp_path: Path) -> None:
    proto = model(doc_string="a model")
    parsed, report = check(write(tmp_path, proto))
    assert report.errors == [] and report.warnings == []
    [tensor] = report.tensors
    assert (tensor.name, tensor.dims, tensor.nbytes) == ("w", (4,), 16)
    assert parsed.data(tensor.raw) == np.arange(4, dtype=np.float32).tobytes()
    again = onnx.load_from_string(onnx_file.encode("ModelProto", parsed.proto, parsed.data))
    assert again == proto


def test_round_trip_keeps_every_field(tmp_path: Path) -> None:
    inner = helper.make_graph(
        [helper.make_node("Identity", ["x"], ["z"])],
        "then",
        [],
        [helper.make_tensor_value_info("z", onnx.TensorProto.FLOAT, None)],
    )
    nodes = [
        helper.make_node("Constant", [], ["c"], value_floats=[1.5, -2.0]),
        helper.make_node("Constant", [], ["cond"], value=helper.make_tensor("b", 9, [], [1])),
        helper.make_node("If", ["cond"], ["y"], then_branch=inner, else_branch=inner),
        helper.make_node("Cast", ["x"], ["k"], to=7, name="cast"),
    ]
    proto = model(graph(nodes, initializers=[]), producer_name="tests", model_version=-3)
    helper.set_model_props(proto, {"key": "value"})
    parsed, report = check(write(tmp_path, proto))
    assert report.errors == []
    again = onnx.load_from_string(onnx_file.encode("ModelProto", parsed.proto, parsed.data))
    assert again == proto


def test_external_data(tmp_path: Path) -> None:
    proto = model()
    onnx.save_model(
        proto,
        str(tmp_path / "model.onnx"),
        save_as_external_data=True,
        location="model.onnx_data",
        size_threshold=0,
    )
    data = tmp_path / "model.onnx_data"
    files = {"model.onnx": 1, "model.onnx_data": data.stat().st_size}
    _, report = check(tmp_path / "model.onnx", files)
    assert report.errors == []
    [tensor] = report.tensors
    assert tensor.external == ("model.onnx_data", 0, 16)
    assert report.hidden == {}


def external_model(tmp_path: Path, entries: dict[str, str], size: int = 16) -> Path:
    tensor = onnx.TensorProto(name="w", data_type=1, dims=[4])
    tensor.data_location = onnx.TensorProto.EXTERNAL
    for key, value in entries.items():
        tensor.external_data.add(key=key, value=value)
    return write(tmp_path, model(graph(initializers=[tensor])), "sub/model.onnx")


@pytest.mark.parametrize(
    ("entries", "error"),
    [
        ({"location": "../secret.onnx_data"}, "unsafe external data location"),
        ({"location": "/etc/passwd"}, "unsafe external data location"),
        ({"location": "C:/w.onnx_data"}, "unsafe external data location"),
        ({"location": "a\\b.onnx_data"}, "unsafe external data location"),
        ({"location": "weights.bin"}, "must end in .onnx_data or .onnx.data"),
        ({"location": "other.onnx_data"}, "is not part of the model"),
        ({"location": "w.onnx_data", "offset": "8"}, "runs past the end"),
        ({"location": "w.onnx_data", "length": "8"}, "its shape needs 16"),
        ({"location": "w.onnx_data", "offset": "x"}, "not a number"),
        ({"location": "w.onnx_data", "url": "http://x"}, "unknown external_data key"),
    ],
)
def test_bad_external_data_fails(tmp_path: Path, entries: dict[str, str], error: str) -> None:
    path = external_model(tmp_path, entries)
    files = {"sub/model.onnx": 1, "sub/w.onnx_data": 16}
    _, report = check(path, files, "sub/model.onnx")
    assert any(error in e for e in report.errors), report.errors


def test_overlapping_and_unused_external_bytes(tmp_path: Path) -> None:
    tensors = []
    for name, offset in (("a", "0"), ("b", "8")):
        t = onnx.TensorProto(name=name, data_type=1, dims=[4])
        t.data_location = onnx.TensorProto.EXTERNAL
        t.external_data.add(key="location", value="w.onnx_data")
        t.external_data.add(key="offset", value=offset)
        tensors.append(t)
    nodes = [helper.make_node("Add", ["a", "b"], ["y"])]
    path = write(tmp_path, model(graph(nodes, tensors)))
    _, report = check(path, {"model.onnx": 1, "w.onnx_data": 64})
    assert any("overlaps another tensor" in e for e in report.errors)

    tensors[1].external_data[1].value = "32"
    path = write(tmp_path, model(graph(nodes, tensors)))
    _, report = check(path, {"model.onnx": 1, "w.onnx_data": 64})
    assert report.errors == []
    assert report.hidden == {"w.onnx_data": 32}
    assert any("32 byte(s) no tensor uses" in w for w in report.warnings)


def test_custom_op_domains(tmp_path: Path) -> None:
    custom = model(
        graph([helper.make_node("Evil", ["x"], ["y"], domain="evil.ops")], []),
        [("", 17), ("evil.ops", 1)],
    )
    _, report = check(write(tmp_path, custom))
    assert any("custom op domain 'evil.ops'" in e for e in report.errors)

    contrib = model(
        graph([helper.make_node("FastGelu", ["x"], ["y"], domain="com.microsoft")], []),
        [("", 17), ("com.microsoft", 1)],
    )
    _, report = check(write(tmp_path, contrib))
    assert report.errors == []
    assert report.warnings == ["uses onnxruntime contrib ops (com.microsoft): FastGelu"]

    unimported = model(graph([helper.make_node("Relu", ["x"], ["y"], domain="ai.onnx.ml")], []))
    _, report = check(write(tmp_path, unimported))
    assert any("not imported" in e for e in report.errors)


def one_op(op: str, opsets: list[tuple[str, int]] | None = None, domain: str = "") -> Any:
    return model(graph([helper.make_node(op, ["x"], ["y"], domain=domain)], []), opsets)


def test_standard_domain_ops_must_exist(tmp_path: Path) -> None:
    _, report = check(write(tmp_path, one_op("Relu")))
    assert report.errors == [] and report.warnings == []

    _, report = check(write(tmp_path, one_op("NoSuchOp")))
    assert report.errors == [
        "graph/node[0]: op 'NoSuchOp' does not exist in domain 'ai.onnx' at opset 17"
    ]

    # Gelu joined the standard at opset 20: at 17 it is unknown, not a standard op.
    _, report = check(write(tmp_path, one_op("Gelu")))
    assert any("'Gelu' does not exist" in e for e in report.errors)
    _, report = check(write(tmp_path, one_op("Gelu", [("", 20)])))
    assert report.errors == []

    ml = one_op("Normalizer", [("", 17), ("ai.onnx.ml", 1)], domain="ai.onnx.ml")
    _, report = check(write(tmp_path, ml))
    assert report.errors == []


def test_onnxruntime_ops_in_the_standard_domain_are_a_warning(tmp_path: Path) -> None:
    # onnxruntime's exporters write these in the standard domain; only onnxruntime runs them.
    _, report = check(write(tmp_path, one_op("SimplifiedLayerNormalization", [("", 14)])))
    assert report.errors == []
    assert report.warnings == [
        "uses ops only onnxruntime defines in the standard domain: SimplifiedLayerNormalization"
    ]
    # LayerNormalization is onnxruntime's own below opset 17 and standard from 17.
    _, report = check(write(tmp_path, one_op("LayerNormalization", [("", 14)])))
    assert report.warnings == [
        "uses ops only onnxruntime defines in the standard domain: LayerNormalization"
    ]
    _, report = check(write(tmp_path, one_op("LayerNormalization", [("", 17)])))
    assert report.warnings == []


def test_opset_newer_than_the_table_fails(tmp_path: Path) -> None:
    newest = onnx_file.op_table().max_opset[""]
    _, report = check(write(tmp_path, one_op("Relu", [("", newest + 1)])))
    assert any(f"opset {newest + 1} is newer than the {newest}" in e for e in report.errors)


def test_op_table_matches_the_pinned_onnx() -> None:
    table = onnx_file.op_table()
    assert table.max_opset[""] == onnx.defs.onnx_opset_version()
    for schema in onnx.defs.get_all_schemas_with_history():
        if schema.domain in ("", "ai.onnx.ml"):
            assert table.standard[schema.domain][schema.name] <= schema.since_version


def test_local_functions_are_allowed(tmp_path: Path) -> None:
    fn = helper.make_function(
        "local",
        "Double",
        ["a"],
        ["b"],
        [helper.make_node("Add", ["a", "a"], ["b"])],
        [helper.make_opsetid("", 17)],
    )
    proto = model(
        graph([helper.make_node("Double", ["x"], ["y"], domain="local")], []),
        [("", 17), ("local", 1)],
        functions=[fn],
    )
    parsed, report = check(write(tmp_path, proto))
    assert report.errors == []
    again = onnx.load_from_string(onnx_file.encode("ModelProto", parsed.proto, parsed.data))
    assert again == proto


def test_unused_initializer_is_reported(tmp_path: Path) -> None:
    extra = numpy_helper.from_array(np.zeros(3, dtype=np.int8), "hidden")
    w = numpy_helper.from_array(np.arange(4, dtype=np.float32), "w")
    _, report = check(write(tmp_path, model(graph(initializers=[w, extra]))))
    assert report.unused == ["graph:hidden"]
    assert any("no node reads: graph:hidden" in w for w in report.warnings)


def test_subgraph_reads_count_as_used(tmp_path: Path) -> None:
    inner = helper.make_graph(
        [helper.make_node("Add", ["x", "w"], ["z"])],
        "then",
        [],
        [helper.make_tensor_value_info("z", onnx.TensorProto.FLOAT, None)],
    )
    nodes = [
        helper.make_node("Constant", [], ["cond"], value=helper.make_tensor("b", 9, [], [1])),
        helper.make_node("If", ["cond"], ["y"], then_branch=inner, else_branch=inner),
    ]
    _, report = check(write(tmp_path, model(graph(nodes))))
    assert report.errors == [] and report.unused == []


@pytest.mark.parametrize(
    ("tensor", "error"),
    [
        (onnx.TensorProto(name="w", data_type=1, dims=[4], raw_data=b"\0" * 12), "needs 16"),
        (onnx.TensorProto(name="w", data_type=1, dims=[-1]), "negative dimension"),
        (onnx.TensorProto(name="w", data_type=27, dims=[1], raw_data=b"\0"), "not supported"),
        (onnx.TensorProto(name="w", data_type=1, dims=[4]), "has no data"),
        (
            onnx.TensorProto(name="w", data_type=1, dims=[1], raw_data=b"\0" * 4, float_data=[1]),
            "more than one place",
        ),
        (onnx.TensorProto(name="w", data_type=1, dims=[1], int64_data=[1]), "does not fit"),
        (onnx.TensorProto(name="w", data_type=8, dims=[2], string_data=[b"a"]), "wrong number"),
        (
            onnx.TensorProto(name="w", data_type=1, dims=[70000], float_data=[0.0] * 70000),
            "large tensor",
        ),
    ],
)
def test_bad_tensors_fail(tmp_path: Path, tensor: Any, error: str) -> None:
    _, report = check(write(tmp_path, model(graph(initializers=[tensor]))))
    assert any(error in e for e in report.errors), report.errors


def test_typed_and_string_tensors_pass(tmp_path: Path) -> None:
    tensors = [
        onnx.TensorProto(name="w", data_type=1, dims=[4], float_data=[1, 2, 3, 4]),
        onnx.TensorProto(name="s", data_type=8, dims=[2], string_data=[b"a", b"b"]),
    ]
    nodes = [helper.make_node("Add", ["x", "w"], ["y"]), helper.make_node("Identity", ["s"], ["t"])]
    _, report = check(write(tmp_path, model(graph(nodes, tensors))))
    assert report.errors == []
    assert [t.typed for t in report.tensors] == ["float_data", "string_data"]


def test_unknown_field_fails(tmp_path: Path) -> None:
    data = model().SerializeToString() + bytes([15 << 3 | 0, 1])
    with pytest.raises(OnnxError, match="unknown field 15 in ModelProto"):
        onnx_file.parse(write(tmp_path, data))


def test_field_given_twice_fails(tmp_path: Path) -> None:
    data = model().SerializeToString() + bytes([1 << 3 | 0, 9])  # ir_version again
    with pytest.raises(OnnxError, match="ir_version is set twice"):
        onnx_file.parse(write(tmp_path, data))


def test_wrong_wire_type_fails(tmp_path: Path) -> None:
    data = model().SerializeToString() + bytes([5 << 3 | 2, 0])  # model_version as bytes
    with pytest.raises(OnnxError, match="wire type 2"):
        onnx_file.parse(write(tmp_path, data))


def test_unsupported_features_fail(tmp_path: Path) -> None:
    proto = model()
    proto.training_info.add()
    with pytest.raises(OnnxError, match="training_info is not supported"):
        onnx_file.parse(write(tmp_path, proto))
    sparse = model()
    sparse.graph.sparse_initializer.add()
    with pytest.raises(OnnxError, match="sparse_initializer is not supported"):
        onnx_file.parse(write(tmp_path, sparse))


def test_two_oneof_members_fail() -> None:
    both = b"\x08\x04\x12\x01n"  # dim_value 4 and dim_param "n"
    with pytest.raises(OnnxError, match="more than one of dim_param, dim_value"):
        onnx_file.decode(memoryview(both), "Dimension")


@pytest.mark.parametrize("cut", [1, 7, 40])
def test_truncated_file_fails(tmp_path: Path, cut: int) -> None:
    data = model().SerializeToString()
    with pytest.raises(OnnxError):
        onnx_file.parse(write(tmp_path, data[:-cut]))


@pytest.mark.parametrize("ir", [2, 99])
def test_ir_version_outside_range_fails(tmp_path: Path, ir: int) -> None:
    proto = model()
    proto.ir_version = ir
    with pytest.raises(OnnxError, match=f"IR version {ir}"):
        onnx_file.parse(write(tmp_path, proto))


def test_deep_nesting_fails(tmp_path: Path) -> None:
    leaf = graph([helper.make_node("Identity", ["x"], ["y"])], [])
    g = leaf
    for _ in range(onnx_file.MAX_GRAPH_DEPTH + 2):
        cond = helper.make_node("Constant", [], ["c"], value=helper.make_tensor("b", 9, [], [1]))
        g = graph([cond, helper.make_node("If", ["c"], ["y"], then_branch=g, else_branch=leaf)], [])
    _, report = check(write(tmp_path, model(g)))
    assert any("nested deeper" in e for e in report.errors)


def test_not_onnx_fails(tmp_path: Path) -> None:
    with pytest.raises(OnnxError):
        onnx_file.parse(write(tmp_path, b"\x89PNG\r\n\x1a\n" + b"\0" * 32))
    with pytest.raises(OnnxError, match="empty"):
        onnx_file.parse(write(tmp_path, b""))


def test_encode_packs_numbers_and_reads_spans() -> None:
    msg = {"dims": [2, 3], "data_type": 1, "name": "t", "raw_data": Span(0, 4)}
    out = onnx_file.encode("TensorProto", msg, lambda span: b"\x01\x02\x03\x04")
    tensor = onnx.TensorProto.FromString(out)
    assert list(tensor.dims) == [2, 3] and tensor.raw_data == b"\x01\x02\x03\x04"
    assert out.startswith(b"\x0a\x02\x02\x03")  # field 1, packed
    with pytest.raises(OnnxError, match="unknown TensorProto"):
        onnx_file.encode("TensorProto", {"bogus": 1})


def structure(tmp_path: Path, proto: Any) -> str:
    parsed = onnx_file.parse(write(tmp_path, proto))
    try:
        return onnx_file.structure_digest(parsed)
    finally:
        parsed.close()


def test_the_graph_digest_ignores_only_doc_strings_and_where_bytes_are(
    tmp_path: Path,
) -> None:
    plain = structure(tmp_path, model())
    assert structure(tmp_path, model(doc_string="notes")) == plain
    # The same tensor kept outside the file: the same graph.
    proto = model()
    (tmp_path / "ext").mkdir()
    onnx.save_model(
        proto,
        str(tmp_path / "ext" / "model.onnx"),
        save_as_external_data=True,
        location="model.onnx_data",
        size_threshold=0,
    )
    parsed = onnx_file.parse(tmp_path / "ext" / "model.onnx")
    try:
        assert onnx_file.structure_digest(parsed) == plain
    finally:
        parsed.close()


@pytest.mark.parametrize(
    "changed",
    [
        lambda: model(graph([helper.make_node("Sub", ["x", "w"], ["y"])])),
        lambda: model(graph([helper.make_node("Add", ["w", "x"], ["y"])])),
        lambda: model(opsets=[("", 18)]),
        lambda: model(graph(inputs=("x", "extra"))),
        lambda: model(producer_name="someone else"),
    ],
)
def test_any_graph_change_changes_the_digest(tmp_path: Path, changed: Any) -> None:
    assert structure(tmp_path, changed()) != structure(tmp_path, model())


def test_the_rebuild_keeps_the_graph(tmp_path: Path) -> None:
    proto = model(doc_string="dropped")
    src = write(tmp_path, proto)
    parsed = onnx_file.parse(src)
    out = tmp_path / "out"
    out.mkdir()
    try:
        files = {"model.onnx": src.stat().st_size}
        _, _, before = onnx_file.write_canonical(
            parsed, "model.onnx", tmp_path, files, out / "model.onnx", out / "model.onnx_data"
        )
    finally:
        parsed.close()
    files = {"model.onnx": (out / "model.onnx").stat().st_size}
    _, problems, after = onnx_file.verify_canonical(out / "model.onnx", "model.onnx", out, files)
    assert problems == [] and before == after == structure(tmp_path, model())
