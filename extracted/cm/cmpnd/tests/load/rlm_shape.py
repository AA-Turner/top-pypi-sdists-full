"""One synthetic RLM trace, in the shape that saturated the real run.

Both rigs generate their workload here, so the client-side drain rate and the
server-side append latency are measured against the same thing and can be read
as one result. No LM and no DSPy: the rig builds the trace through
`cmpnd.trace_lifecycle` directly, whose records are what the exporter queues anyway.

What "the shape that saturated it" means concretely, from the 2026-08-19 report:

- **Many small-to-middling spans per trace, not a few giant ones.** RLM streams
  module, LM, adapter, tool and interpreter events individually, so the record
  rate is a multiple of the LM call rate. `spans` is that count.
- **A root exported after its children.** serve carries a branch for a root that
  lands after Finalize; a rig that emitted the root first would never reach it.
- **Retained interpreter history, growing per turn.** RLM carries prior
  interpreter output into the next turn's trajectory, so tracing a later turn
  re-serializes earlier material. `history_growth_bytes` is that slope, and it
  rides `repl_history` because that is where the real thing rides.

The 64 KiB cap and why the knobs are split the way they are: closing a span runs
`inputs` and `outputs` through `truncate_field`, capping each at 64 KiB of JSON by
default, and bounds the `repl_history` attribute by the same output limit. So
`field_bytes` is refused past the cap rather than quietly delivering 64 KiB, and
the honest route to a bigger trace is more spans, or retained history spread over
more turns.
"""

from __future__ import annotations

import json
import random
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from cmpnd.models import SpanType
from cmpnd.trace_lifecycle import ClosedSpan, CompletedTrace, OpenSpan, StartedTrace, TraceDraft
from cmpnd_ingest.bodies import span_start_body

# `truncate_field`'s whole-payload cap, per field, from cmpnd.models. Named here
# rather than imported because the rig has to refuse a target the cap would eat,
# and the refusal should not start passing silently if the private constant moves.
FIELD_CAP_BYTES = 65536

# Room for the key and the JSON punctuation around the filler string, so a
# field's serialized payload lands under the cap rather than on it.
_FIELD_MARGIN_BYTES = 256

# Filler is drawn from a word corpus rather than a repeating alphabet, and the
# reason is that gzip is on the path being measured. The exporter compresses every
# body it sends, so what reaches the wire is the *compressed* size — and a
# repeating alphabet compresses about a hundredfold, which would let a rig claim
# a 4 KiB span while putting 40 bytes on the wire. Sampled English-ish text lands
# around 3x, which is what real trace payloads (prose inputs, JSON outputs,
# interpreter transcripts) actually do. `test_rlm_shape` asserts the achieved
# ratio stays in that band, so the realism is checked rather than asserted here.
#
# Words are alphanumeric and space-separated, so a string of length n still
# serializes to exactly n + 2 bytes — the size solve below stays a solve.
_FILLER_WORDS = (
    "the model returns a trajectory of interpreter outputs which the optimizer reads back when it "
    "scores each candidate against the held out examples and then proposes a revised instruction "
    "block for the component that produced the weakest rollout on this minibatch of questions "
    "search results were truncated because the tool budget for this turn had already been spent "
    "reflection notes the executor answered from memory rather than consulting the retrieved page "
    "answer confidence low evidence conflicting between two sources published in different years "
    "candidate program compiled from run history with demonstrations selected by score descending "
    "token usage prompt completion cached cost latency milliseconds provider region attempt retry"
).split()

# Built once and sliced at a rotating offset, so two spans in one request carry
# different bytes — spans filled with identical text would let gzip dedupe across
# them and understate the wire size again, this time per request rather than per
# field.
_CORPUS_TARGET_BYTES = 1 << 21
_corpus: str = ""
_corpus_offset = 0
_corpus_lock = threading.Lock()


@dataclass(frozen=True)
class RlmShape:
    """The workload's x-axes. Every rig number is read against these."""

    # Spans in one trace, root included. The record-rate axis.
    spans: int = 200
    # RLM interpreter turns the non-root spans are spread across. The axis
    # retained history grows along.
    turns: int = 8
    # Target wire bytes for one span's `to_api_dict()` JSON, before any retained
    # history. Refused past 2 x FIELD_CAP_BYTES — see the module docstring.
    field_bytes: int = 4096
    # Per-turn growth of the retained interpreter history carried on that turn's
    # interpreter span. 0 (the default) is the flat control workload.
    history_growth_bytes: int = 0
    # How many of the trace's spans are emitted as parentless spans carrying a
    # module name. The server keeps a partial index restricted to exactly that
    # shape, so this is the axis its write-path cost is read against: 1 is a
    # real trace (one entry per trace, whatever its span count), `spans` makes
    # every row eligible and bounds the cost from above.
    #
    # It defaults to 1 rather than 0 because the generated root did not carry a
    # module name and so matched nothing — a rig loading that index with zero
    # entries measures the predicate's evaluation cost and reports it as the
    # index's total cost.
    indexable_roots: int = 1

    def __post_init__(self) -> None:
        if self.spans < 2:
            raise ValueError("a trace needs a root and at least one child span")
        if self.turns < 1:
            raise ValueError("turns must be at least 1")
        if self.field_bytes < 0 or self.history_growth_bytes < 0:
            raise ValueError("byte targets cannot be negative")
        if not 0 <= self.indexable_roots <= self.spans:
            raise ValueError(f"indexable_roots must be between 0 and spans={self.spans}")

    @property
    def max_span_bytes(self) -> int:
        """The cap `field_bytes` is refused past: both capped fields, full."""
        return 2 * (FIELD_CAP_BYTES - _FIELD_MARGIN_BYTES)


def _filler(n: int) -> str:
    """Exactly n escape-free characters, of realistic compressibility.

    Deterministic given the corpus, but not identical call to call: the offset
    rotates, so two spans in one request differ. See the corpus comment above for
    why that matters to a gzipped payload.
    """
    if n <= 0:
        return ""
    corpus = _ensure_corpus()
    global _corpus_offset
    with _corpus_lock:
        start = _corpus_offset % len(corpus)
        _corpus_offset = start + n
    # Wrap by doubling rather than modular slicing: a request for more than the
    # corpus holds still gets exactly n characters.
    if start + n <= len(corpus):
        return corpus[start : start + n]
    reps = (start + n) // len(corpus) + 1
    return (corpus * reps)[start : start + n]


def _ensure_corpus() -> str:
    global _corpus
    with _corpus_lock:
        if _corpus:
            return _corpus
        rng = random.Random(20260820)
        words: list[str] = []
        size = 0
        while size < _CORPUS_TARGET_BYTES:
            # Every eighth token is a high-entropy one. Real trace payloads are
            # not pure prose — they carry ids, hashes, timestamps and numbers,
            # which is what keeps their gzip ratio near 3x rather than the ~5x a
            # small prose vocabulary alone reaches. Without these the rig would
            # put noticeably fewer bytes on the wire than the workload it claims.
            token = f"{rng.getrandbits(32):08x}" if len(words) % 8 == 7 else rng.choice(_FILLER_WORDS)
            words.append(token)
            size += len(token) + 1
        _corpus = " ".join(words)
        return _corpus


def _wire_bytes(span: OpenSpan) -> int:
    return len(json.dumps(span_start_body(span.content())))


def _grow_to_target(span: OpenSpan, target: int) -> None:
    """Pad `span`'s inputs/outputs until its wire size reaches `target`.

    A solve rather than an estimate, and it converges in two passes: the filler
    is escape-free, so the encoder is linear in its length with slope 1. The loop
    exists to absorb the constant (key names, the punctuation, the first
    non-empty field) without hard-coding it per span kind — span names and
    attribute sets differ, so a single hard-coded constant would leave some kinds
    under target, and an undersized span understates the load.
    """
    if target <= 0:
        return
    # Mandatory evidence can already exceed a small target. Keep a distinct
    # payload in that case too, so LM spans do not all compress as empty input.
    span.inputs = {"question": str(span.span_id)}
    span.outputs = {"answer": _filler(32)}
    filler = 0
    for _ in range(4):
        size = _wire_bytes(span)
        if size >= target:
            return
        filler += target - size
        half = filler // 2 + filler % 2
        span.inputs = {"question": _filler(min(half, FIELD_CAP_BYTES - _FIELD_MARGIN_BYTES))}
        span.outputs = {"answer": _filler(min(filler - half, FIELD_CAP_BYTES - _FIELD_MARGIN_BYTES))}


def _history(nbytes: int) -> list[dict[str, Any]]:
    """A retained-interpreter-history payload of about `nbytes` on the wire.

    Shaped as REPL turns rather than one blob because that is what the real
    `repl_history` holds, and because a list of many entries is what makes the
    attribute expensive to serialize — the cost the drain thread pays.
    """
    if nbytes <= 0:
        return []
    entries = max(1, nbytes // 4096)
    per_entry = max(1, nbytes // entries - 96)
    return [{"role": "interpreter", "turn": i, "output": _filler(per_entry)} for i in range(entries)]


# The per-turn span kinds, cycled after the interpreter span that opens each
# turn. Deliberately the mix the report names — module, LM, adapter, tool — so
# the payload is not uniformly one kind that a server-side index might favour.
_CHILD_KINDS: tuple[tuple[str, SpanType], ...] = (
    ("lm_call", SpanType.LM_CALL),
    ("adapter_format", SpanType.ADAPTER_FORMAT),
    ("search_traces", SpanType.TOOL),
    ("adapter_parse", SpanType.ADAPTER_PARSE),
    ("predict", SpanType.PREDICT),
)


def _new_span(
    trace: StartedTrace, parent: OpenSpan | None, name: str, span_type: SpanType, started: datetime
) -> OpenSpan:
    span = trace.open_span(name, span_type, parent=parent, at=started)
    span.signature_name = "BrowseCompQA"
    span.signature_input_fields = ["question"]
    span.signature_output_fields = ["answer"]
    span.signature_input_field_types = ["str"]
    span.signature_output_field_types = ["str"]
    span.model_name = "openai/gpt-5-nano"
    span.model_provider = "openai"
    span.prompt_tokens = 1200
    span.completion_tokens = 180
    span.total_tokens = 1380
    span.cost = 0.0004
    return span


def spans_for(shape: RlmShape, trace: StartedTrace) -> list[ClosedSpan]:
    """The trace's spans, closed in the order the producer emits them — root last.

    Raises ValueError if `field_bytes` is past what the two capped fields can
    carry, instead of returning spans that are smaller than the caller asked for.
    """
    if shape.field_bytes > shape.max_span_bytes:
        raise ValueError(
            f"field_bytes={shape.field_bytes} is past what one span can carry: `inputs` and `outputs` "
            f"are each capped at 64 KiB by cmpnd.models.truncate_field, so the ceiling is "
            f"{shape.max_span_bytes} wire bytes. Ask for more spans, or grow the trace through "
            f"history_growth_bytes over more turns."
        )

    at = trace.start_time
    root = _new_span(trace, None, "RLM.forward", SpanType.RLM, at)
    if shape.indexable_roots >= 1:
        # Before the size solve, so the byte target still holds.
        root.module_name = "RLM"
    _grow_to_target(root, shape.field_bytes)

    children: list[OpenSpan] = []
    per_turn = _spans_per_turn(shape)
    offset = 1
    for turn, count in enumerate(per_turn, start=1):
        if count <= 0:
            continue
        interp = _new_span(trace, root, "interpreter.execute", SpanType.MODULE, at + timedelta(milliseconds=offset))
        interp.module_type = "Interpreter"
        interp.module_name = f"turn_{turn}"
        interp.attributes["rlm.turn"] = str(turn)
        _grow_to_target(interp, shape.field_bytes)
        # After the size solve, not before: the history is the amplifier under
        # study, so it must sit on top of the per-span target rather than be
        # absorbed into it.
        interp.repl_history = _history(turn * shape.history_growth_bytes)
        children.append(interp)
        offset += 1

        for i in range(count - 1):
            name, kind = _CHILD_KINDS[i % len(_CHILD_KINDS)]
            child = _new_span(trace, interp, name, kind, at + timedelta(milliseconds=offset))
            child.attributes["rlm.turn"] = str(turn)
            _grow_to_target(child, shape.field_bytes)
            children.append(child)
            offset += 1

    # Promote children until the trace carries the asked-for number of eligible
    # spans, the root included. Deterministic (the earliest children), so two
    # arms of one comparison load the identical trace apart from this axis.
    for child in children[: max(0, shape.indexable_roots - 1)]:
        child.parent_span_id = None
        child.module_name = child.module_name or "promoted"

    return [span.close(at=span.start_time + timedelta(milliseconds=120)) for span in [*children, root]]


def _spans_per_turn(shape: RlmShape) -> list[int]:
    """Spread `spans - 1` children over `turns`, remainder on the early turns."""
    children = shape.spans - 1
    base, extra = divmod(children, shape.turns)
    return [base + (1 if t < extra else 0) for t in range(shape.turns)]


def trace_for(*, trace_id: UUID | None = None, started: datetime | None = None) -> StartedTrace:
    """The started trace its spans belong to."""
    draft = TraceDraft(
        module_class="BrowseCompRLM",
        signature_name="BrowseCompQA",
        signature_input_fields=["question"],
        signature_output_fields=["answer"],
        signature_input_field_types=["str"],
        signature_output_field_types=["str"],
        signature_summary="question -> answer",
        root_span_type="rlm",
        streaming=True,
        # Explicit, not inherited: a draft defaults its projects from the ambient
        # configuration, which would make a rig payload depend on whether the
        # process happened to call cmpnd.configure first.
        project_tags=["loadtest"],
        tags={"suite": "loadtest"},
    )
    if trace_id is not None:
        draft.trace_id = trace_id
    return draft.start(at=started or datetime.now(timezone.utc))


def end_of(trace: StartedTrace, spans: list[ClosedSpan]) -> CompletedTrace:
    """The trace ended four seconds after it started, with ``spans``."""
    return trace.end(spans, at=trace.start_time + timedelta(seconds=4))
