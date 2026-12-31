"""What a run's providers answered reaches its user in serve's words."""

from __future__ import annotations

import pytest

import cmpnd
from cmpnd import deployment_runs, optimization, provider_failures

NOT_FOUND = {
    "code": "provider_model_unknown",
    "message": "The provider does not know this model name for this account. Check the model name.",
}


def test_each_failed_status_gets_a_line_with_serves_cause():
    answer = {
        "lm_calls": [
            {
                "binding": "default-lm",
                "model": "fireworks_ai/gpt-oss-120b",
                "calls": 340,
                "failed": [{"provider_status": 404, "calls": 21, "cause": NOT_FOUND}],
            },
            {"binding": "default-lm", "model": "fireworks_ai/glm-5p3-flash", "calls": 340},
            {"binding": "reflection-lm", "model": "anthropic/claude", "calls": 4, "failed": [{"calls": 1}]},
        ]
    }
    assert provider_failures.failed_call_lines(answer) == [
        "21 of 340 calls to fireworks_ai/gpt-oss-120b failed. The provider answered 404. " + NOT_FOUND["message"],
        "1 of 4 calls to anthropic/claude (reflection-lm) failed. The provider did not answer.",
    ]


def test_a_failure_serve_marks_resolved_has_no_line():
    answer = {
        "lm_calls": [
            {
                "binding": "reflection-lm",
                "model": "openai/gpt",
                "calls": 5,
                "failed": [{"provider_status": 401, "calls": 1, "resolved": True}, {"calls": 1}],
            }
        ]
    }
    assert provider_failures.failed_call_lines(answer) == [
        "1 of 5 calls to openai/gpt (reflection-lm) failed. The provider did not answer."
    ]


@pytest.mark.parametrize("answer", [None, {}, {"lm_calls": "bad"}, {"lm_calls": [{"calls": 1}]}])
def test_an_answer_with_no_failed_calls_has_no_lines(answer):
    assert provider_failures.failed_call_lines(answer) == []


def test_a_failed_runs_summary_ends_with_serves_cause():
    run = {
        "deployment_run_id": "dr_1",
        "error_code": "ProviderRefused",
        "result": {
            "error": {"type": "ProviderRefused", "message": "the provider answered 404"},
            "failure": {"domain": "provider", "upstream_status": 404},
            "provider_cause": NOT_FOUND,
        },
    }
    assert deployment_runs.failure_summary(run) == (
        "Deployment run dr_1 failed: ProviderRefused: the provider answered 404 (provider status 404). "
        + NOT_FOUND["message"]
    )


def test_a_paused_run_names_serves_cause():
    paused = optimization.OptimizationPaused(
        "op_1", "provider_refused", {"error": "model not found", "provider_status": 404, "provider_cause": NOT_FOUND}
    )
    assert "is paused (provider_refused): model not found. " + NOT_FOUND["message"] in str(paused)


def test_a_failed_optimization_names_serves_cause():
    failed = cmpnd.OptimizeFailed("did not answer (404)", optimization_id="op_1", cause=NOT_FOUND["message"])
    assert str(failed) == f"Optimization op_1 failed: did not answer (404). {NOT_FOUND['message']}"
    assert failed.cause == NOT_FOUND["message"]
