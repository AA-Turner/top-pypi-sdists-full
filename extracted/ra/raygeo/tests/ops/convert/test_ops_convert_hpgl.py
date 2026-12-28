"""Tests for the HPGL plotter/cutter encoder."""

import json

import pytest

from raygeo.ops import Ops
from raygeo.ops.convert import Encoder, HpglSpec


def _ctx(**overrides) -> dict:
    ctx = {
        "units_per_mm": 40.0,
        "max_vs": 10,
        "speed_reference_mm_min": 1000.0,
        "default_head_uid": "h0",
        "heads": [
            {"uid": "h0", "tool_number": 0, "max_power": 100.0},
            {"uid": "h1", "tool_number": 1, "max_power": 100.0},
        ],
        "tool_profiles": [
            {"tool_number": 0, "pen": 1, "force": 250},
            {"tool_number": 1, "pen": 2, "force": 350},
        ],
    }
    ctx.update(overrides)
    return ctx


def _encode(ops: Ops, ctx: dict | None = None):
    return ops.encode(Encoder(HpglSpec(json.dumps(ctx or _ctx()))))


def _text(out) -> str:
    assert out.text is not None
    return out.text


def test_hpgl_vector_job_emits_pen_moves_and_reset():
    ops = Ops()
    ops.job_start()
    ops.move_to(0.0, 0.0, 0.0)
    ops.line_to(10.0, 0.0, 0.0)
    ops.line_to(10.0, 10.0, 0.0)
    ops.job_end()

    out = _encode(ops)
    text = _text(out)

    assert text.splitlines() == [
        "IN;",
        "PU;",
        "SP1;",
        "FS250;",
        "VS5;",
        "PA0,0;",
        "PD;",
        "PA400,0;",
        "PA400,400;",
        "PU;",
        "SP0;",
        "IN;",
    ]
    assert out.op_to_machine_code is not None
    assert len(out.op_to_machine_code) == len(ops) * 8
    assert out.machine_code_to_op is not None
    assert len(out.machine_code_to_op) == len(text.splitlines()) * 4


def test_hpgl_tool_change_uses_head_profile():
    ops = Ops()
    ops.job_start()
    ops.move_to(0.0, 0.0, 0.0)
    ops.line_to(1.0, 0.0, 0.0)
    ops.set_head("h1")
    ops.move_to(2.0, 2.0, 0.0)
    ops.line_to(3.0, 2.0, 0.0)
    ops.job_end()

    text = _text(_encode(ops))

    assert "SP1;" in text
    assert "FS250;" in text
    assert "VS5;" in text
    assert "SP2;" in text
    assert "FS350;" in text
    assert "VS5;" in text
    assert text.index("SP1;") < text.index("PA40,0;")
    assert text.index("PA40,0;") < text.index("SP2;")
    assert text.index("SP2;") < text.index("PA80,80;")
    assert "PD;" in text


def test_hpgl_linearizes_arcs():
    ops = Ops()
    ops.move_to(0.0, 0.0, 0.0)
    ops.arc_to(10.0, 0.0, 5.0, 0.0, clockwise=True)

    text = _text(_encode(ops))

    assert text.count("PA") >= 3
    assert "PD;" in text
    assert "PA400,0;" in text


def test_hpgl_scale_and_origin_are_applied():
    ctx = _ctx(
        units_per_mm=10.0,
        origin_x_mm=1.0,
        origin_y_mm=-2.0,
        tool_profiles=[],
    )
    ops = Ops()
    ops.move_to(0.0, 0.0, 0.0)
    ops.line_to(2.0, 3.0, 0.0)

    text = _text(_encode(ops, ctx))

    assert "SP1;" in text
    assert "FS" not in text
    assert "VS5;" in text
    assert "PA10,-20;" in text
    assert "PD;" in text
    assert "PA30,10;" in text


def test_hpgl_maps_feed_rate_to_vs():
    ops = Ops()
    ops.set_feed_rate(500.0)
    ops.move_to(0.0, 0.0, 0.0)
    ops.line_to(10.0, 0.0, 0.0)
    ops.set_feed_rate(1000.0)
    ops.line_to(20.0, 0.0, 0.0)

    text = _text(_encode(ops))

    assert "VS5;" in text
    assert "VS10;" in text
    assert text.index("VS5;") < text.index("PA400,0;")
    assert text.index("PA400,0;") < text.index("VS10;")
    assert text.index("VS10;") < text.index("PA800,0;")


def test_hpgl_rejects_invalid_speed_calibration():
    ops = Ops()
    ops.move_to(0.0, 0.0, 0.0)

    with pytest.raises(Exception):
        _encode(ops, _ctx(max_vs=0))


def test_hpgl_rejects_non_positive_scale():
    ops = Ops()
    ops.move_to(0.0, 0.0, 0.0)

    with pytest.raises(Exception):
        _encode(ops, _ctx(units_per_mm=0.0))
