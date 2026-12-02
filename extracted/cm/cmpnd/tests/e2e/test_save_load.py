"""E2E tests for DSPy save/load round-trip.

Verify that saving a program with save_program=True and loading it back
with dspy.load() preserves program identity (the program id the generated
program name resolves to, and component_signatures) and produces correct traces.

This is distinct from test_deploy_execute.py which tests the deploy/
platform's serialization path — these tests exercise the standard DSPy
save/load that users would use locally.
"""

from __future__ import annotations

import json
import shutil
import tempfile

import dspy
import pytest

from tests.e2e.conftest import ServerClient, flush_and_wait, generated_program_id

pytestmark = pytest.mark.e2e


def _program_ready(data: dict, expected_program: str) -> bool:
    return (
        data["trace"].get("status") == "ok"
        and bool(data["spans"])
        and data["trace"].get("program_id") == expected_program
    )


def _components_ready(data: dict) -> bool:
    components = data["trace"].get("component_signatures")
    if isinstance(components, str):
        components = json.loads(components) if components else []
    return bool(components)


# ---------------------------------------------------------------------------
# 1. Simple Predict — save_program=True round-trip
# ---------------------------------------------------------------------------


class TestPredictSaveLoad:
    """A saved-and-loaded Predict should produce identical traces."""

    def test_program_preserved(self, server_client: ServerClient, trace_capture):
        """The trace's program must be identical before and after save/load."""
        original = dspy.Predict("question -> answer")
        expected_original_program = generated_program_id(original)

        # Run the original and capture its trace
        original(question="What color is the sky?")
        flush_and_wait()

        original_trace_id = trace_capture.last_trace_id
        assert original_trace_id is not None
        original_data = server_client.get_trace(
            original_trace_id, ready=lambda data: _program_ready(data, expected_original_program)
        )
        original_program = original_data["trace"]["program_id"]
        assert original_program == expected_original_program

        # Save and reload
        save_dir = tempfile.mkdtemp(prefix="cmpnd_test_predict_")
        try:
            original.save(save_dir, save_program=True)
            loaded = dspy.load(save_dir, allow_pickle=True)
            expected_loaded_program = generated_program_id(loaded)

            # Run the loaded program
            loaded(question="What shape is the Earth?")
            flush_and_wait()

            loaded_trace_id = trace_capture.last_trace_id
            assert loaded_trace_id is not None
            loaded_data = server_client.get_trace(
                loaded_trace_id, ready=lambda data: _program_ready(data, expected_loaded_program)
            )
            loaded_program = loaded_data["trace"]["program_id"]
            assert loaded_program == expected_loaded_program

            assert loaded_program == original_program, (
                f"program changed after save/load: {original_program} -> {loaded_program}"
            )
        finally:
            shutil.rmtree(save_dir, ignore_errors=True)

    def test_loaded_predict_produces_valid_trace(self, server_client: ServerClient, trace_capture):
        """A loaded Predict should produce spans with correct types and fields."""
        predict = dspy.Predict("city -> country")

        save_dir = tempfile.mkdtemp(prefix="cmpnd_test_predict_trace_")
        try:
            predict.save(save_dir, save_program=True)
            loaded = dspy.load(save_dir, allow_pickle=True)

            loaded(city="Tokyo")
            flush_and_wait()

            trace_id = trace_capture.last_trace_id
            assert trace_id is not None

            def ready(data: dict) -> bool:
                trace = data["trace"]
                spans = data["spans"]
                span_types = {span["span_type"] for span in spans}
                predict_spans = [span for span in spans if span["span_type"] in ("predict", "module")]
                return (
                    trace["status"] == "ok"
                    and (trace.get("total_tokens") or 0) > 0
                    and bool(span_types & {"predict", "module"})
                    and "lm_call" in span_types
                    and bool(predict_spans)
                    and "city" in (predict_spans[0].get("signature_input_fields") or [])
                    and "country" in (predict_spans[0].get("signature_output_fields") or [])
                )

            data = server_client.get_trace(trace_id, ready=ready)
            trace = data["trace"]
            spans = data["spans"]

            assert trace["status"] == "ok"
            assert trace.get("total_tokens", 0) > 0

            span_types = {s["span_type"] for s in spans}
            assert span_types & {"predict", "module"}
            assert "lm_call" in span_types

            predict_spans = [s for s in spans if s["span_type"] in ("predict", "module")]
            assert len(predict_spans) >= 1
            assert "city" in (predict_spans[0].get("signature_input_fields") or [])
            assert "country" in (predict_spans[0].get("signature_output_fields") or [])
        finally:
            shutil.rmtree(save_dir, ignore_errors=True)


# ---------------------------------------------------------------------------
# 2. Composed Module — save_program=True round-trip
# ---------------------------------------------------------------------------


class _Summarizer(dspy.Module):
    """Two-step module: summarize context, then answer a question."""

    def __init__(self):
        super().__init__()
        self.summarize = dspy.Predict("context -> summary")
        self.answer = dspy.Predict("summary, question -> answer")

    def forward(self, context: str, question: str):
        summary = self.summarize(context=context)
        return self.answer(summary=summary.summary, question=question)


class TestCompositeModuleSaveLoad:
    """A saved-and-loaded composed Module should preserve identity and structure."""

    def test_program_preserved(self, server_client: ServerClient, trace_capture):
        original = _Summarizer()
        expected_original_program = generated_program_id(original)

        original(
            context="The Great Wall of China is over 13,000 miles long.",
            question="How long is the Great Wall?",
        )
        flush_and_wait()

        original_trace_id = trace_capture.last_trace_id
        assert original_trace_id is not None
        original_data = server_client.get_trace(
            original_trace_id, ready=lambda data: _program_ready(data, expected_original_program)
        )
        original_program = original_data["trace"]["program_id"]
        assert original_program == expected_original_program

        save_dir = tempfile.mkdtemp(prefix="cmpnd_test_module_")
        try:
            original.save(save_dir, save_program=True)
            loaded = dspy.load(save_dir, allow_pickle=True)
            expected_loaded_program = generated_program_id(loaded)

            loaded(
                context="Mount Everest is 29,032 feet tall.",
                question="How tall is Everest?",
            )
            flush_and_wait()

            loaded_trace_id = trace_capture.last_trace_id
            assert loaded_trace_id is not None
            loaded_data = server_client.get_trace(
                loaded_trace_id, ready=lambda data: _program_ready(data, expected_loaded_program)
            )
            loaded_program = loaded_data["trace"]["program_id"]
            assert loaded_program == expected_loaded_program

            assert loaded_program == original_program, (
                f"program changed after save/load: {original_program} -> {loaded_program}"
            )
        finally:
            shutil.rmtree(save_dir, ignore_errors=True)

    def test_component_signatures_preserved(self, server_client: ServerClient, trace_capture):
        """component_signatures should survive the save/load round-trip."""
        original = _Summarizer()

        original(
            context="The Amazon River is approximately 4,000 miles long.",
            question="How long is the Amazon River?",
        )
        flush_and_wait()

        original_trace_id = trace_capture.last_trace_id
        assert original_trace_id is not None
        original_data = server_client.get_trace(original_trace_id, ready=_components_ready)
        original_components = original_data["trace"].get("component_signatures")
        if isinstance(original_components, str):
            original_components = json.loads(original_components) if original_components else []

        save_dir = tempfile.mkdtemp(prefix="cmpnd_test_module_comp_")
        try:
            original.save(save_dir, save_program=True)
            loaded = dspy.load(save_dir, allow_pickle=True)

            loaded(
                context="Lake Baikal is the deepest lake in the world.",
                question="What is the deepest lake?",
            )
            flush_and_wait()

            loaded_trace_id = trace_capture.last_trace_id
            assert loaded_trace_id is not None
            loaded_data = server_client.get_trace(loaded_trace_id, ready=_components_ready)
            loaded_components = loaded_data["trace"].get("component_signatures")
            if isinstance(loaded_components, str):
                loaded_components = json.loads(loaded_components) if loaded_components else []

            # Same number of components
            assert len(loaded_components) == len(original_components), (
                f"component count changed: {len(original_components)} -> {len(loaded_components)}"
            )

            # Same component names
            original_names = sorted(c["name"] for c in original_components)
            loaded_names = sorted(c["name"] for c in loaded_components)
            assert loaded_names == original_names, f"component names changed: {original_names} -> {loaded_names}"
        finally:
            shutil.rmtree(save_dir, ignore_errors=True)

    def test_loaded_module_span_structure(self, server_client: ServerClient, trace_capture):
        """A loaded composed module should produce the same span hierarchy."""
        module = _Summarizer()

        save_dir = tempfile.mkdtemp(prefix="cmpnd_test_module_spans_")
        try:
            module.save(save_dir, save_program=True)
            loaded = dspy.load(save_dir, allow_pickle=True)

            loaded(
                context="The Sahara Desert covers most of North Africa.",
                question="Where is the Sahara Desert?",
            )
            flush_and_wait()

            trace_id = trace_capture.last_trace_id
            assert trace_id is not None

            def ready(data: dict) -> bool:
                spans = data["spans"]
                predict_spans = [span for span in spans if span["span_type"] in ("predict", "module")]
                lm_spans = [span for span in spans if span["span_type"] == "lm_call"]
                span_ids = {span["span_id"] for span in spans}
                return (
                    len(predict_spans) >= 2
                    and len(lm_spans) >= 2
                    and all(not span.get("parent_span_id") or span["parent_span_id"] in span_ids for span in spans)
                )

            data = server_client.get_trace(trace_id, ready=ready)
            spans = data["spans"]

            # Should have at least 2 predict spans (summarize + answer)
            predict_spans = [s for s in spans if s["span_type"] in ("predict", "module")]
            assert len(predict_spans) >= 2, (
                f"Expected at least 2 predict/module spans after load, got {len(predict_spans)}"
            )

            # Should have at least 2 lm_call spans
            lm_spans = [s for s in spans if s["span_type"] == "lm_call"]
            assert len(lm_spans) >= 2, f"Expected at least 2 lm_call spans after load, got {len(lm_spans)}"

            # All spans should have valid parent references
            span_ids = {s["span_id"] for s in spans}
            for span in spans:
                parent_id = span.get("parent_span_id")
                if parent_id:
                    assert parent_id in span_ids, f"Span {span['span_id']} references invalid parent {parent_id}"
        finally:
            shutil.rmtree(save_dir, ignore_errors=True)
