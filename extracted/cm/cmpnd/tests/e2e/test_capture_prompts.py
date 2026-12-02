"""E2E tests for capture_prompts toggle — verify prompt data flows to server when enabled."""

from __future__ import annotations

import json

import dspy
import pytest

import cmpnd
from cmpnd.callback import CmpndCallback
from tests.e2e.conftest import (
    CMPND_E2E_API_KEY,
    E2E_ENDPOINT,
    ServerClient,
    flush_and_wait,
)

pytestmark = pytest.mark.e2e


def _is_empty(value) -> bool:
    """Return True if the value is None, empty dict, empty string dict, or missing."""
    return value is None or value == {} or value == "{}" or value == ""


class TestCapturePromptsDisabled:
    def test_lm_call_inputs_empty_when_disabled(self, server_client: ServerClient, trace_capture):
        """With capture_prompts=False: LM_CALL inputs should be empty."""
        from cmpnd.exporter import ensure_exporter_started, shutdown_exporter

        # Shut down old exporter before reconfiguring to avoid race
        shutdown_exporter()

        cmpnd.configure(
            api_key=CMPND_E2E_API_KEY or "",
            endpoint=E2E_ENDPOINT,
            project="e2e-tests",
            flush_interval_seconds=1,
            capture_prompts=False,
        )

        # Start fresh exporter with new config
        ensure_exporter_started()

        cb = CmpndCallback(capture_prompts=False)
        current_callbacks = dspy.settings.get("callbacks", [])
        new_callbacks = [c for c in current_callbacks if not isinstance(c, CmpndCallback)]
        new_callbacks.append(cb)
        dspy.configure(callbacks=new_callbacks)

        predict = dspy.Predict("question -> answer")
        predict(question="What is the tallest mountain in Antarctica?")

        flush_and_wait()

        trace_id = trace_capture.last_trace_id
        assert trace_id is not None
        data = server_client.get_trace(
            trace_id,
            ready=lambda detail: (
                detail["trace"]["status"] == "ok"
                and any(
                    span.get("span_type") == "lm_call" and not _is_empty(span.get("outputs"))
                    for span in detail["spans"]
                )
            ),
        )
        spans = data["spans"]

        lm_spans = [s for s in spans if s.get("span_type") == "lm_call"]
        assert len(lm_spans) > 0

        for span in lm_spans:
            assert _is_empty(span.get("inputs")), (
                f"lm_call inputs should be empty with capture_prompts=False, got: {str(span.get('inputs'))[:200]}"
            )
            assert not _is_empty(span.get("outputs")), "lm_call outputs should still be present"

        # Predict spans should still have inputs
        predict_spans = [s for s in spans if s.get("span_type") == "predict"]
        for span in predict_spans:
            assert not _is_empty(span.get("inputs")), "predict inputs should be present regardless"


class TestCapturePromptsEnabled:
    def test_lm_call_inputs_present_when_enabled(self, server_client: ServerClient, trace_capture):
        """With capture_prompts=True: LM_CALL inputs should contain the formatted prompt."""
        # Reconfigure with capture_prompts=True
        cmpnd.configure(
            api_key=CMPND_E2E_API_KEY or "",
            endpoint=E2E_ENDPOINT,
            project="e2e-tests",
            flush_interval_seconds=1,
            capture_prompts=True,
        )
        # Replace the callback with one that has capture_prompts=True
        cb = CmpndCallback(capture_prompts=True)
        current_callbacks = dspy.settings.get("callbacks", [])
        new_callbacks = [c for c in current_callbacks if not isinstance(c, CmpndCallback)]
        new_callbacks.append(cb)
        dspy.configure(callbacks=new_callbacks)

        try:
            predict = dspy.Predict("question -> answer")
            predict(question="What is the deepest point in the Pacific Ocean?")

            flush_and_wait()

            trace_id = trace_capture.last_trace_id
            assert trace_id is not None
            data = server_client.get_trace(
                trace_id,
                ready=lambda detail: (
                    detail["trace"]["status"] == "ok"
                    and any(
                        span.get("span_type") == "lm_call"
                        and not _is_empty(span.get("inputs"))
                        and not _is_empty(span.get("outputs"))
                        for span in detail["spans"]
                    )
                ),
            )
            spans = data["spans"]

            lm_spans = [s for s in spans if s.get("span_type") == "lm_call"]
            assert len(lm_spans) > 0

            for span in lm_spans:
                inputs = span.get("inputs")
                assert not _is_empty(inputs), "lm_call inputs should contain the prompt when capture_prompts=True"
                # The inputs should be a dict (or JSON string of a dict)
                if isinstance(inputs, str):
                    inputs = json.loads(inputs)
                assert isinstance(inputs, dict), f"inputs should be a dict, got {type(inputs)}"

            assert not _is_empty(span.get("outputs")), "lm_call outputs should still be present"
        finally:
            # Restore default config (capture_prompts=False)
            cmpnd.configure(
                api_key=CMPND_E2E_API_KEY or "",
                endpoint=E2E_ENDPOINT,
                project="e2e-tests",
                flush_interval_seconds=1,
                capture_prompts=False,
            )
            cb_default = CmpndCallback(capture_prompts=False)
            restore_cbs = [c for c in dspy.settings.get("callbacks", []) if not isinstance(c, CmpndCallback)]
            restore_cbs.append(cb_default)
            dspy.configure(callbacks=restore_cbs)
