"""A real code-executing DSPy program records its execution, end to end.

The whole-path proof for the interpreter-callback instrumentation: a *real*
program running code in DSPy's *real* interpreter must land an
``interpreter_execute`` span — carrying the cell's code and its output — in a
trace the platform serves back. Two programs cover it: ``dspy.RLM`` (a streaming,
multi-turn REPL) and ``dspy.Flex`` (a non-RLM module that runs its own source in
the interpreter, with a batched trace). Both reach the interpreter through
``_create_interpreter``, so a span landing for each proves the instrumentation is
interpreter-level, not coupled to RLM. The LM is the in-process scripted fake
(``fake_lm``), so the runs are deterministic and free and belong in the per-PR
e2e lane rather than the nightly stress twins; the interpreter and the ingest are
real.

Needs Deno on PATH (DSPy's interpreter spawns it) and DSPy >= 3.3.1 (which
decorates ``PythonInterpreter.execute`` / ``invoke_tool`` with
``@with_callbacks`` — the hooks this feature answers), on top of the e2e suite's
own live-server requirement. Skips cleanly without the interpreter, so it is
inert in a lane that cannot run one. The ``Flex`` test needs DSPy >= 3.5, the first
release with ``dspy.Flex``, which the e2e lane installs.
"""

from __future__ import annotations

import shutil

import pytest

pytest.importorskip("dspy")

import dspy
from dspy.utils.callback import BaseCallback

import cmpnd
from tests.e2e import fake_lm
from tests.e2e.conftest import flush_and_wait, spans_ready

requires_real_interpreter = pytest.mark.skipif(
    shutil.which("deno") is None or not hasattr(BaseCallback, "on_interpreter_execute_start"),
    reason="needs Deno on PATH and DSPy>=3.3.1 (CodeInterpreter callbacks)",
)


class QA(dspy.Signature):
    """Answer the question."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


@requires_real_interpreter
def test_rlm_records_each_repl_cell_as_an_interpreter_execute_span(server_client):
    # Script the RLM's code trajectory: one cell that prints, then SUBMIT.
    fake_lm.register(fake_lm.rlm_responder(cells=["print('hello from cell 1')"], answer="4"))
    try:
        result = dspy.RLM(QA, max_iters=5)(question="What is 2+2?")
    finally:
        fake_lm.register()  # restore the default responder for sibling tests

    # The harness itself ran: the scripted SUBMIT terminated the loop with the answer.
    assert result.answer == "4"

    trace_id = cmpnd.trace_id(result)
    assert trace_id, "the RLM prediction carries no cmpnd trace id"

    flush_and_wait()
    # The run executes two cells, the scripted print and the SUBMIT. Serve admits
    # spans page by page in arrival order, so wait for both before reading either.
    spans = server_client.get_trace(trace_id, ready=spans_ready({"interpreter_execute": 2}))["spans"]

    saw = sorted({s.get("span_type") for s in spans})
    execs = [s for s in spans if s.get("span_type") == "interpreter_execute"]
    assert execs, f"served trace has no interpreter_execute span for a real RLM code run; saw {saw}"

    # The executed cell's code and its captured stdout ride on its span.
    blobs = [str(s) for s in execs]
    assert any("print(" in b and "hello from cell 1" in b for b in blobs), (
        f"no interpreter_execute span carries the printed cell's code and stdout: {execs!r}"
    )


class Math(dspy.Signature):
    """Answer with a number."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


@requires_real_interpreter
def test_flex_records_its_module_source_as_an_interpreter_execute_span(server_client):
    """The instrumentation is module-independent, proven end to end on a non-RLM module.

    ``Flex`` reaches the interpreter through ``_create_interpreter`` just like
    ``RLM``, but it is not RLM, so its trace batches rather than streams. It runs
    its ``module_src`` in the interpreter, and that source's ``Predict`` calls the
    LM back on the host. If an ``interpreter_execute`` span carrying the source
    lands here too, the feature is interpreter-level, not coupled to RLM.
    """
    fake_lm.register(fake_lm.flex_responder(answer="4"))
    try:
        flex = dspy.Flex(Math)
        result = flex(question="What is 2+2?")
    finally:
        fake_lm.register()  # restore the default responder for sibling tests

    # The sandboxed source ran and its Predict reached the scripted LM.
    assert result.answer == "4"

    trace_id = cmpnd.trace_id(result)
    assert trace_id, "the Flex prediction carries no cmpnd trace id"

    flush_and_wait()
    spans = server_client.get_trace(trace_id, ready=spans_ready({"interpreter_execute": 1}))["spans"]

    saw = sorted({s.get("span_type") for s in spans})
    execs = [s for s in spans if s.get("span_type") == "interpreter_execute"]
    assert execs, f"served trace has no interpreter_execute span for a Flex code run; saw {saw}"

    # The cell that defines the module carries the module's source.
    assert flex.module_src and "class MathModule(dspy.Module)" in flex.module_src
    assert any("class MathModule(dspy.Module)" in str(s) for s in execs), (
        f"Flex module source missing from every interpreter_execute span: {execs!r}"
    )
