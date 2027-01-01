"""Reading PyTorch checkpoints with the restricted unpickler, and writing safetensors."""

import hashlib
import pickle
import struct
import zipfile
from pathlib import Path

import pytest

from lazaret_ml.formats.headers import MAX_DIMS, validate_file
from lazaret_ml.formats.tensors import (
    TensorError,
    TensorHash,
    read_safetensors,
    read_torch,
    write_safetensors_from,
)
from weightfiles import (
    LITTLE,
    call,
    f32,
    glob,
    legacy_checkpoint,
    legacy_storage,
    num,
    safetensors,
    simple_checkpoint,
    simple_legacy_checkpoint,
    state_dict,
    storage,
    tensor,
    text,
    torch_zip,
    tup,
)


def convert(source: Path, target: Path) -> dict[str, TensorHash]:
    layout, data, _ = read_torch(source)
    return dict(write_safetensors_from(target, layout, data(), {"format": "pt"}))


def test_checkpoint_becomes_safetensors_with_views_made_contiguous(tmp_path: Path) -> None:
    hashes = convert(
        simple_checkpoint(tmp_path / "pytorch_model.bin"), tmp_path / "out.safetensors"
    )
    metadata, items = read_safetensors(tmp_path / "out.safetensors")
    found = {name: (dtype, shape, data) for name, dtype, shape, data in items}
    assert metadata == {"format": "pt"}
    assert found["w"] == ("F32", (2, 3), f32(1, 2, 3, 4, 5, 6))
    assert found["w_t"] == ("F32", (3, 2), f32(1, 4, 2, 5, 3, 6))
    assert found["b"] == ("F16", (2,), struct.pack("<2e", 2.0, 3.0))
    assert set(hashes) == {"w", "w_t", "b"}
    assert hashes["w"].sha256 == hashlib.sha256(f32(1, 2, 3, 4, 5, 6)).hexdigest()


def test_written_file_is_sorted_and_packed(tmp_path: Path) -> None:
    convert(simple_checkpoint(tmp_path / "a.bin"), tmp_path / "out.safetensors")
    raw = (tmp_path / "out.safetensors").read_bytes()
    (length,) = struct.unpack("<Q", raw[:8])
    assert (8 + length) % 8 == 0
    header = raw[8 : 8 + length].decode()
    assert header.index('"b"') < header.index('"w"') < header.index('"w_t"')


def test_os_system_is_never_called(tmp_path: Path) -> None:
    pickled = b"\x80\x02" + glob("os", "system") + tup(text("echo pwned")) + b"R."
    path = torch_zip(tmp_path / "evil.bin", pickled, {})
    with pytest.raises(TensorError, match=r"os\.system, which is not allowed"):
        read_torch(path)


def test_build_cannot_change_a_checked_tensor(tmp_path: Path) -> None:
    store = storage("FloatStorage", "0", 2)
    built = tensor(store, 0, (2,), (1,)) + b"}" + text("offset") + num(5) + b"sb"
    path = torch_zip(tmp_path / "a.bin", state_dict([("w", built)]), {"0": f32(1, 2)})
    with pytest.raises(TensorError, match=r"change an object.s state"):
        read_torch(path)


@pytest.mark.parametrize(
    ("offset", "shape", "stride", "message"),
    [
        (1, (2,), (1,), "past the end of its storage"),
        (0, (2, 2), (2, 1), "past the end of its storage"),
        (0, (2,), (5,), "past the end of its storage"),
    ],
)
def test_views_outside_the_storage_fail(
    tmp_path: Path, offset: int, shape: tuple[int, ...], stride: tuple[int, ...], message: str
) -> None:
    pickled = state_dict([("w", tensor(storage("FloatStorage", "0", 2), offset, shape, stride))])
    path = torch_zip(tmp_path / "a.bin", pickled, {"0": f32(1, 2)})
    with pytest.raises(TensorError, match=message):
        read_torch(path)


def test_storage_size_must_match(tmp_path: Path) -> None:
    pickled = state_dict([("w", tensor(storage("FloatStorage", "0", 3), 0, (2,), (1,)))])
    path = torch_zip(tmp_path / "a.bin", pickled, {"0": f32(1, 2)})
    with pytest.raises(TensorError, match="holds 8 bytes"):
        read_torch(path)


def test_storage_size_is_checked_again_during_read(tmp_path: Path) -> None:
    pickled = state_dict([("w", tensor(storage("FloatStorage", "0", 2), 0, (2,), (1,)))])
    path = torch_zip(tmp_path / "a.bin", pickled, {"0": f32(1, 2)})
    _, data, _ = read_torch(path)
    torch_zip(path, pickled, {"0": f32(1)})
    with pytest.raises(TensorError, match="changed size"):
        list(data())


@pytest.mark.parametrize("rank", [0, MAX_DIMS, MAX_DIMS + 1])
def test_safetensors_rank_limit(tmp_path: Path, rank: int) -> None:
    path = safetensors(tmp_path / "weights.safetensors", {"w": ("F32", [1] * rank, f32(1))})
    report = validate_file(path, path.name)
    if rank > MAX_DIMS:
        assert not report.ok
        with pytest.raises(TensorError, match=f"more than {MAX_DIMS} dimensions"):
            read_safetensors(path)
    else:
        assert report.ok
        _, items = read_safetensors(path)
        assert list(items) == [("w", "F32", (1,) * rank, f32(1))]


def test_missing_storage_fails(tmp_path: Path) -> None:
    pickled = state_dict([("w", tensor(storage("FloatStorage", "0", 2), 0, (2,), (1,)))])
    with pytest.raises(TensorError, match="missing from the archive"):
        read_torch(torch_zip(tmp_path / "a.bin", pickled, {}))


def test_unknown_storage_type_fails(tmp_path: Path) -> None:
    pickled = state_dict([("w", tensor(storage("QInt8Storage", "0", 2), 0, (2,), (1,)))])
    with pytest.raises(TensorError, match="not allowed"):
        read_torch(torch_zip(tmp_path / "a.bin", pickled, {"0": b"ab"}))


def test_only_a_flat_mapping_of_tensors_is_accepted(tmp_path: Path) -> None:
    nested = state_dict([("model", state_dict([])[2:-1])])
    with pytest.raises(TensorError, match="is not a tensor"):
        read_torch(torch_zip(tmp_path / "a.bin", nested, {}))
    a_list = b"\x80\x02" + tup(num(1)) + b"."
    with pytest.raises(TensorError, match="not a mapping"):
        read_torch(torch_zip(tmp_path / "b.bin", a_list, {}))


W = ("w", tensor(storage("FloatStorage", "0", 2), 0, (2,), (1,)))


def nested(*items: tuple[str, bytes]) -> bytes:
    """A state dict as a value inside another one."""
    return state_dict(list(items))[2:-1]


@pytest.mark.parametrize("legacy", [False, True])
def test_training_state_is_left_out_and_reported(tmp_path: Path, legacy: bool) -> None:
    make = legacy_storage if legacy else storage
    pickled = state_dict(
        [
            ("w", tensor(make("FloatStorage", "0", 2), 0, (2,), (1,))),
            ("optimizer", nested(("m", tensor(make("FloatStorage", "1", 1), 0, (1,), (1,))))),
            ("step", num(1000)),
        ]
    )
    path = tmp_path / "a.bin"
    if legacy:
        legacy_checkpoint(path, pickled, [("0", 2, f32(1, 2)), ("1", 1, f32(9))])
    else:
        torch_zip(path, pickled, {"0": f32(1, 2), "1": f32(9)})
    layout, data, extras = read_torch(path)
    assert [name for name, *_ in layout] == ["w"]
    assert list(data()) == [("w", "F32", (2,), f32(1, 2))]
    assert extras.names == ["optimizer", "step"]
    assert extras.tensors == 1
    assert extras.text == len("m")


def test_a_tensor_with_a_training_name_is_kept(tmp_path: Path) -> None:
    pickled = state_dict([("step", W[1])])
    layout, _, extras = read_torch(torch_zip(tmp_path / "a.bin", pickled, {"0": f32(1, 2)}))
    assert [name for name, *_ in layout] == ["step"]
    assert extras.names == []


@pytest.mark.parametrize("name", ["model", "state_dict", "step2", "Optimizer"])
def test_other_names_must_hold_tensors(tmp_path: Path, name: str) -> None:
    for value in (nested(W), num(1)):
        pickled = state_dict([W, (name, value)])
        with pytest.raises(TensorError, match=f"{name}: is not a tensor"):
            read_torch(torch_zip(tmp_path / "a.bin", pickled, {"0": f32(1, 2)}))


def test_training_state_is_still_checked(tmp_path: Path) -> None:
    outside = tensor(storage("FloatStorage", "0", 2), 5, (2,), (1,))
    cases = {
        "os.system, which is not allowed": call(glob("os", "system"), text("true")),
        "not plain values|other than plain values": nested(("f", glob("torch", "FloatStorage"))),
        "past the end of its storage": nested(("m", outside)),
    }
    for message, value in cases.items():
        pickled = state_dict([W, ("optimizer", value)])
        with pytest.raises(TensorError, match=message):
            read_torch(torch_zip(tmp_path / "a.bin", pickled, {"0": f32(1, 2)}))


def test_training_state_alone_is_not_a_model(tmp_path: Path) -> None:
    with pytest.raises(TensorError, match="no weights"):
        read_torch(torch_zip(tmp_path / "a.bin", state_dict([("step", num(1))]), {}))


def test_missing_file_is_not_called_legacy(tmp_path: Path) -> None:
    with pytest.raises(OSError):
        read_torch(tmp_path / "missing.bin")


def test_odd_files_and_archives_fail(tmp_path: Path) -> None:
    cut = tmp_path / "cut.bin"
    cut.write_bytes(b"\x80\x02\x8a\x0al\xfc\x9cF\xf9 j\xa8P\x19.")
    with pytest.raises(TensorError, match="cannot read the protocol version"):
        read_torch(cut)
    text_file = tmp_path / "text.bin"
    text_file.write_bytes(b"hello")
    with pytest.raises(TensorError, match="not a PyTorch checkpoint"):
        read_torch(text_file)
    two = tmp_path / "two.bin"
    with zipfile.ZipFile(two, "w") as zf:
        zf.writestr("a/data.pkl", b".")
        zf.writestr("b/data.pkl", b".")
    with pytest.raises(TensorError, match="exactly one"):
        read_torch(two)
    with zipfile.ZipFile(tmp_path / "be.bin", "w") as zf:
        zf.writestr("archive/data.pkl", state_dict([]))
        zf.writestr("archive/byteorder", "big")
    with pytest.raises(TensorError, match="big-endian"):
        read_torch(tmp_path / "be.bin")


def test_safetensors_rewrite_sorts_and_drops_padding(tmp_path: Path) -> None:
    source = safetensors(
        tmp_path / "in.safetensors",
        {"a": ("F32", [2], f32(1, 2)), "b": ("F32", [1], f32(3))},
        pad=13,
    )
    metadata, items = read_safetensors(source)
    listed = list(items)
    assert [name for name, *_ in listed] == ["a", "b"]
    layout = [(n, d, s, len(b)) for n, d, s, b in listed]
    hashes = write_safetensors_from(tmp_path / "out.safetensors", layout, iter(listed), metadata)
    _, again = read_safetensors(tmp_path / "out.safetensors")
    assert [(n, d, s, b) for n, d, s, b in again] == listed
    assert hashes["a"].sha256 == hashlib.sha256(f32(1, 2)).hexdigest()


def test_writer_refuses_data_that_does_not_match_the_layout(tmp_path: Path) -> None:
    layout = [("a", "F32", (2,), 8)]
    with pytest.raises(TensorError, match="planned layout"):
        write_safetensors_from(
            tmp_path / "x.safetensors", layout, iter([("a", "F32", (2,), b"1234")])
        )


# -- legacy (pre-1.6) checkpoints ------------------------------------------------------


def test_legacy_checkpoint_reads_like_the_zip_one(tmp_path: Path) -> None:
    zip_layout, zip_data, _ = read_torch(simple_checkpoint(tmp_path / "new.bin"))
    old_layout, old_data, _ = read_torch(simple_legacy_checkpoint(tmp_path / "old.bin"))
    assert old_layout == zip_layout
    assert list(old_data()) == list(zip_data())


def legacy_one(store: bytes) -> bytes:
    return state_dict([("w", tensor(store, 0, (2,), (1,)))])


def test_legacy_storage_views_fail(tmp_path: Path) -> None:
    view = tup(text("9"), num(0), num(2))
    pickled = legacy_one(legacy_storage("FloatStorage", "1", 2, view))
    with pytest.raises(TensorError, match="views are not supported"):
        read_torch(legacy_checkpoint(tmp_path / "a.bin", pickled, [("1", 2, f32(1, 2))]))


def test_legacy_trailing_bytes_fail(tmp_path: Path) -> None:
    pickled = legacy_one(legacy_storage("FloatStorage", "1", 2))
    path = legacy_checkpoint(tmp_path / "a.bin", pickled, [("1", 2, f32(1, 2))], trailing=b"x")
    with pytest.raises(TensorError, match="bytes after the last storage"):
        read_torch(path)


def test_legacy_storage_sizes_must_match(tmp_path: Path) -> None:
    pickled = legacy_one(legacy_storage("FloatStorage", "1", 2))
    with pytest.raises(TensorError, match="does not hold 2 items"):
        read_torch(legacy_checkpoint(tmp_path / "a.bin", pickled, [("1", 3, f32(1, 2, 3))]))
    with pytest.raises(TensorError, match="past the end"):
        read_torch(legacy_checkpoint(tmp_path / "b.bin", pickled, [("1", 2, f32(1))]))


def test_legacy_key_list_must_match(tmp_path: Path) -> None:
    pickled = legacy_one(legacy_storage("FloatStorage", "1", 2))
    for keys in (["2"], ["1", "1"], []):
        path = legacy_checkpoint(tmp_path / "a.bin", pickled, [("1", 2, f32(1, 2))], keys=keys)
        with pytest.raises(TensorError, match="key list does not match"):
            read_torch(path)


def test_legacy_big_endian_and_wrong_magic_fail(tmp_path: Path) -> None:
    pickled = legacy_one(legacy_storage("FloatStorage", "1", 2))
    big = {"protocol_version": 1001, "little_endian": False}
    with pytest.raises(TensorError, match="big-endian"):
        read_torch(legacy_checkpoint(tmp_path / "a.bin", pickled, [("1", 2, f32(1, 2))], big))
    wrong = tmp_path / "b.bin"
    wrong.write_bytes(pickle.dumps(12345, protocol=2))
    with pytest.raises(TensorError, match="wrong magic number"):
        read_torch(wrong)


def test_legacy_header_pickles_allow_no_globals(tmp_path: Path) -> None:
    pickled = legacy_one(legacy_storage("FloatStorage", "1", 2))
    path = legacy_checkpoint(tmp_path / "a.bin", pickled, [("1", 2, f32(1, 2))])
    data = path.read_bytes()
    info = pickle.dumps(LITTLE, protocol=2)
    evil = b"\x80\x02" + call(glob("os", "system"), text("echo hi")) + b"."
    path.write_bytes(data.replace(info, evil, 1))
    with pytest.raises(TensorError, match=r"header uses os\.system"):
        read_torch(path)


def test_legacy_state_dict_uses_the_restricted_unpickler(tmp_path: Path) -> None:
    pickled = b"\x80\x02" + call(glob("os", "system"), text("echo hi")) + b"."
    with pytest.raises(TensorError, match=r"os\.system, which is not allowed"):
        read_torch(legacy_checkpoint(tmp_path / "a.bin", pickled, []))
