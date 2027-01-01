"""Verify the migrated Google AI report without credentials or remote calls."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

from healthcloud.connectors.google_ai.generated_requests import (
    GoogleAIEmbedRequest,
    GoogleAIGenerateRequest,
    GoogleAIInvokeA1cVisionCaptureRequest,
)


@pytest.fixture
def report(monkeypatch):
    monkeypatch.delenv("HC_GEMINI_A1C_IMAGE_URL", raising=False)
    monkeypatch.delenv("HC_GEMINI_UNRELATED_IMAGE_URL", raising=False)
    state = SimpleNamespace(calls=[], results=[], vision=[])

    class Client:
        def generate(self, request):
            assert isinstance(request, GoogleAIGenerateRequest)
            assert request.prompt == "Reply with exactly the word PONG."
            state.calls.append("generate")
            return SimpleNamespace(data={"candidates": [{"content": {"parts": [{"text": "PONG"}]}}]})

        def embed(self, request):
            assert isinstance(request, GoogleAIEmbedRequest)
            assert request.text == "hemoglobin a1c"
            state.calls.append("embed")
            return SimpleNamespace(data={"values": [0.1, 0.2]})

        def invoke_a1c_vision_capture(self, request):
            assert isinstance(request, GoogleAIInvokeA1cVisionCaptureRequest)
            state.calls.append(request.image_url)
            return SimpleNamespace(data=state.vision.pop(0))

    def run(results, name, callback):
        try:
            response = callback()
            results.append({"method": name, "status": "OK", "response": response})
        except Exception as exc:
            results.append({"method": name, "status": "EXCEPTION", "response": str(exc)})

    # Inject the harness before loading the report, so its dotenv/bootstrap
    # helpers cannot read local configuration or construct a real SDK client.
    harness = ModuleType("_runner")
    harness.should_skip = lambda vendor: False
    harness.sdk_client = lambda vendor: Client()
    harness.run = run
    harness.write_report = lambda results, vendor, extras: state.results.extend(results)
    monkeypatch.setitem(sys.modules, "_runner", harness)
    path = Path(__file__).parent / "integration/connectors/google-ai-test.py"
    spec = importlib.util.spec_from_file_location("google_ai_report_probe", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, state


def test_unconfigured_vision_is_skipped_without_calling_the_gateway(report):
    module, state = report
    assert module.main() == 0
    assert state.calls == ["generate", "embed"]
    assert [result["status"] for result in state.results] == ["OK", "OK", "SKIPPED", "SKIPPED"]


@pytest.mark.parametrize("positive", [6.5, {"value": 6.5}])
def test_configured_vision_uses_typed_requests_and_checks_the_values(report, monkeypatch, positive):
    module, state = report
    monkeypatch.setenv("HC_GEMINI_A1C_IMAGE_URL", "https://fixture-bucket.s3.us-west-1.amazonaws.com/kit.jpg")
    monkeypatch.setenv(
        "HC_GEMINI_UNRELATED_IMAGE_URL", "https://fixture-bucket.s3.us-west-1.amazonaws.com/unrelated.jpg"
    )
    state.vision = [positive, 0.0]
    assert module.main() == 0
    assert len(state.calls) == 4
    assert [result["status"] for result in state.results] == ["OK"] * 4


def test_missing_a1c_value_fails_the_report_instead_of_reporting_success(report, monkeypatch):
    module, state = report
    monkeypatch.setenv("HC_GEMINI_A1C_IMAGE_URL", "https://fixture-bucket.s3.us-west-1.amazonaws.com/kit.jpg")
    state.vision = [None]
    assert module.main() == 1
    assert state.results[2]["status"] == "EXCEPTION"
