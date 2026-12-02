"""Source-bundle collisions that must fail before authored bytes can change."""

from __future__ import annotations

import zipfile
from io import BytesIO

import pytest

from cmpnd import authored


def test_optimize_preserves_an_unreserved_authored_include(tmp_path, monkeypatch):
    source = tmp_path / "optimize.py"
    included = tmp_path / "assets" / "prompt.bin"
    source.write_bytes(b"# the child imports this exact file\n")
    included.parent.mkdir()
    authored_bytes = b"\x00keep\r\nthese\xffbytes"
    included.write_bytes(authored_bytes)

    monkeypatch.setattr(
        authored,
        "_run_check",
        lambda *_args, **_kwargs: (
            {
                "optimize": {
                    "metric_entrypoint": "metric",
                    "trainset_rows": 1,
                    "valset_rows": 1,
                }
            },
            {
                authored.TRAINSET_MEMBER: b'{"question":"two"}\n',
                authored.VALSET_MEMBER: b'{"question":"three"}\n',
            },
        ),
    )

    prepared = authored.prepare_optimize_file(source, optimizer="gepa", includes=[included.parent])

    with zipfile.ZipFile(BytesIO(prepared.optimization_bundle)) as archive:
        assert archive.read("assets/prompt.bin") == authored_bytes


@pytest.mark.parametrize("reserved", [authored.TRAINSET_MEMBER, authored.VALSET_MEMBER])
def test_optimize_refuses_a_generated_dataset_name_before_running_the_child(tmp_path, monkeypatch, reserved):
    source = tmp_path / "optimize.py"
    collision = tmp_path / reserved
    source.write_bytes(b"# the child must not import this\n")
    collision_bytes = b"\x00author data\r\n"
    collision.write_bytes(collision_bytes)
    monkeypatch.setattr(
        authored,
        "_run_check",
        lambda *_args, **_kwargs: pytest.fail("the import child ran before the refusal"),
    )

    with pytest.raises(ValueError, match=reserved):
        authored.prepare_optimize_file(source, optimizer="gepa", includes=[collision])

    assert collision.read_bytes() == collision_bytes
