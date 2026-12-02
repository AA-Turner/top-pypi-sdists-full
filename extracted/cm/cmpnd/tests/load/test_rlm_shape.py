"""The payload knobs must deliver the bytes they name.

Every number either rig reports is read against an x-axis this generator sets —
spans per trace, bytes per span, how fast retained history grows. A knob that
silently lands somewhere else than it says turns a load test into a story, so the
knobs are asserted here rather than trusted.

The truncation cases are the ones worth the most: closing a span caps
`inputs`, `outputs` and the RLM `repl_history` attribute at 64 KiB each by
default. A generator that asked for a 1 MB span through `inputs` would get a
64 KiB one plus a `_truncated` marker and report the 1 MB it asked for.
"""

from __future__ import annotations

import gzip
import json

import pytest

from cmpnd.trace_lifecycle import ClosedSpan
from cmpnd_ingest.bodies import span_body
from tests.load import rlm_shape


def _wire_bytes(span: ClosedSpan) -> int:
    return len(json.dumps(span_body(span)))


def _spans(shape: rlm_shape.RlmShape) -> list[ClosedSpan]:
    return rlm_shape.spans_for(shape, rlm_shape.trace_for())


def test_span_count_and_single_root():
    shape = rlm_shape.RlmShape(spans=37, turns=4)
    trace = rlm_shape.trace_for()
    spans = rlm_shape.spans_for(shape, trace)

    assert len(spans) == 37
    roots = [s for s in spans if s.parent_span_id is None]
    assert len(roots) == 1
    assert all(s.trace_id == trace.trace_id for s in spans)


def test_the_root_is_emitted_last():
    """Faithful to RLM, where the parent is exported after its children.

    serve's AppendSpans carries a branch for exactly this (a root landing after
    Finalize re-derives the trace's status), so a rig that emitted the root first
    would never reach the path the real producer takes.
    """
    spans = _spans(rlm_shape.RlmShape(spans=20, turns=3))
    assert spans[-1].parent_span_id is None
    assert all(s.parent_span_id is not None for s in spans[:-1])


def test_every_parent_is_a_span_in_the_same_trace():
    spans = _spans(rlm_shape.RlmShape(spans=50, turns=5))
    ids = {s.span_id for s in spans}
    for s in spans:
        if s.parent_span_id is not None:
            assert s.parent_span_id in ids


@pytest.mark.parametrize("field_bytes", [512, 4096, 65536])
def test_per_span_wire_size_hits_the_requested_target(field_bytes):
    """Within 5%, and never under — an undersized span understates the load."""
    shape = rlm_shape.RlmShape(spans=12, turns=2, field_bytes=field_bytes)
    for span in _spans(shape):
        actual = _wire_bytes(span)
        assert actual >= field_bytes
        assert actual <= field_bytes * 1.05 + 2048


def test_payload_survives_truncation_intact():
    """No `_truncated` marker anywhere: the bytes asked for are the bytes sent."""
    shape = rlm_shape.RlmShape(spans=6, turns=2, field_bytes=60_000)
    for span in _spans(shape):
        wire = json.dumps(span_body(span))
        assert "_truncated" not in wire


def test_a_field_target_past_the_cap_is_refused():
    """Rather than silently delivering 64 KiB while reporting the ask.

    Past the cap the honest way to a bigger trace is more spans, or retained
    history spread over more turns — which is what RLM actually does.
    """
    with pytest.raises(ValueError, match="64 KiB"):
        _spans(rlm_shape.RlmShape(spans=2, turns=1, field_bytes=400_000))


def test_retained_history_grows_per_turn_and_is_not_truncated():
    """Amplifier 2: RLM re-feeds prior interpreter output into the next turn.

    It rides `repl_history`, which closing a span caps at the output limit. This
    shape stays below it, so the growth has to show up on the wire in full, or
    the rig is not loading what saturated the real run.
    """
    shape = rlm_shape.RlmShape(spans=24, turns=6, field_bytes=1024, history_growth_bytes=8192)
    spans = _spans(shape)

    per_turn = {}
    for span in spans:
        turn = span.detail.attributes.get("rlm.turn")
        if turn is None or "repl_history" not in span.detail.attributes:
            continue
        per_turn.setdefault(int(turn), []).append(_wire_bytes(span))

    turns = sorted(per_turn)
    assert len(turns) >= 3, "history has to land on more than a couple of turns to show a slope"
    peaks = [max(per_turn[t]) for t in turns]
    assert peaks == sorted(peaks), f"retained history must not shrink across turns: {peaks}"
    assert peaks[-1] > peaks[0] + shape.history_growth_bytes

    wire = json.dumps([span_body(s) for s in spans])
    assert "_truncated" not in wire


def test_history_growth_is_off_by_default():
    """The flat workload is the control; a rig knob must not be on unasked."""
    # Use the normal payload target, above every span kind's mandatory envelope.
    # Small targets expose the LM evidence floor rather than history growth.
    flat = rlm_shape.RlmShape(spans=24, turns=6, field_bytes=4096)
    assert flat.history_growth_bytes == 0
    sizes = [_wire_bytes(s) for s in _spans(flat)]
    assert max(sizes) - min(sizes) < 1024


def test_trace_ends_with_the_spans_it_is_sent():
    shape = rlm_shape.RlmShape(spans=15, turns=3)
    trace = rlm_shape.trace_for()
    completed = rlm_shape.end_of(trace, rlm_shape.spans_for(shape, trace))
    assert len(completed.spans) == 15
    assert completed.started.root_span_type == "rlm"


def test_payload_compresses_like_real_trace_content():
    """Gzip is on the measured path, so the filler's compressibility is a number.

    The exporter compresses every body it sends. A repeating-alphabet filler
    would claim a 4 KiB span and put ~40 bytes on the wire, so the rig would
    report a payload axis it was not actually loading. Real trace content — prose
    inputs, JSON outputs, interpreter transcripts — lands around 3x, and this
    asserts the generator stays in that neighbourhood rather than at either
    extreme (incompressible overstates the load; a repeating pattern erases it).

    The band applies to payload-dominated spans. A request of many *small* spans
    is dominated by its repeated JSON keys instead and legitimately compresses far
    harder — see the test below, which pins that so nobody reads it as a defect.
    """
    for field_bytes in (4096, 32768):
        shape = rlm_shape.RlmShape(spans=60, turns=6, field_bytes=field_bytes)
        body = json.dumps([span_body(s) for s in _spans(shape)]).encode()
        ratio = len(body) / len(gzip.compress(body))
        assert 2.0 < ratio < 6.0, f"field_bytes={field_bytes}: gzip ratio {ratio:.1f} is not what real payloads do"


def test_small_spans_compress_harder_than_large_ones():
    """Real, not a rig artefact: at small span sizes the repeated JSON keys are
    the payload, and a request of near-identical span dicts crushes.

    Worth pinning because it means the wire-bytes axis is not linear in
    `field_bytes` — a rig run that halves the span size does not halve what
    crosses the network, and reading it as if it did would mis-attribute a
    throughput change to bandwidth.
    """

    def ratio(field_bytes: int) -> float:
        shape = rlm_shape.RlmShape(spans=60, turns=6, field_bytes=field_bytes)
        body = json.dumps([span_body(s) for s in _spans(shape)]).encode()
        return len(body) / len(gzip.compress(body))

    assert ratio(1024) > 2 * ratio(32768)


def test_spans_in_one_request_carry_different_bytes():
    """Identical filler across spans would let gzip dedupe the whole request."""
    spans = _spans(rlm_shape.RlmShape(spans=8, turns=2, field_bytes=2048))
    payloads = {json.dumps(span_body(s).get("inputs")) for s in spans}
    assert len(payloads) == len(spans)


def test_two_traces_from_one_shape_do_not_collide():
    shape = rlm_shape.RlmShape(spans=10, turns=2)
    a = _spans(shape)
    b = _spans(shape)
    assert {s.span_id for s in a}.isdisjoint({s.span_id for s in b})
