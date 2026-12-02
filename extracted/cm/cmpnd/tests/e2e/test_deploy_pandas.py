"""E2E: a deployed program uses pandas in the worker, to execute and to optimize.

The worker's kernel carries numpy and pandas as native extensions built for it.
These tests deploy a program whose ``forward`` builds a DataFrame from its input rows,
groups and aggregates it, and passes a text summary to a predictor. The first class
executes it and reads the trace back. The second runs a GEPA step whose metric also
uses pandas, which is the path an optimizer takes through the kernel on every rollout.

numpy rides along: pandas computes with it, so these are also the e2e coverage for
numpy in a deployed program. The LM is the session's deterministic fake, so the
predictor's answer is not asserted; the pandas results are, exactly.
"""

from __future__ import annotations

import os
import time

import dspy
import pandas
import pytest

from tests.e2e import fake_lm
from tests.e2e.conftest import spans_ready
from tests.e2e.helpers import named_program, platform_client, poll_until
from tests.e2e.target_capabilities import needs_an_optimizer

pytestmark = pytest.mark.e2e

traces_available = pytest.mark.skipif(
    not os.getenv("RAILS_HOST"),
    reason="the worker cannot reach localhost — set RAILS_HOST for trace tests",
)

ROWS = [
    {"city": "Oakland", "count": 4},
    {"city": "Berkeley", "count": 2},
    {"city": "Oakland", "count": 7},
]

# What pandas makes of ROWS, computed here on the client with the same library. The
# deployed program must produce exactly this text and total.
EXPECTED_SUMMARY = pandas.DataFrame.from_records(ROWS).groupby("city")["count"].sum().sort_index().to_string()


class CityTotals(dspy.Module):
    """Summarize rows with pandas, then hand the summary to a predictor."""

    def __init__(self):
        super().__init__()
        self.describe = dspy.Predict("summary -> answer")

    def forward(self, rows):
        frame = pandas.DataFrame.from_records(rows)
        totals = frame.groupby("city")["count"].sum().sort_index()
        summary = totals.to_string()
        described = self.describe(summary=summary)
        return dspy.Prediction(answer=described.answer, summary=summary, total=int(totals.sum()))


def pandas_feedback_metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    """gepa's 5-argument metric, scored with pandas: does the prediction's total match?"""
    scores = pandas.Series([float(gold.total == getattr(pred, "total", None))])
    score = float(scores.mean())
    return dspy.Prediction(score=score, feedback="total matches" if score == 1.0 else "total differs")


@pytest.fixture(scope="module")
def deployed():
    return platform_client().deploy_program(named_program("test_deploy_pandas", CityTotals()), timeout=180)


class TestDeployPandasProgram:
    def test_deployment_is_ready(self, server_client, deployed):
        assert server_client.get_deployment(deployed)["status"] == "ready"

    def test_execute_returns_the_pandas_results(self, deployed):
        result = platform_client().run_deployment(deployed, rows=ROWS)
        assert result.summary == EXPECTED_SUMMARY
        assert result.total == 13
        assert result.answer

    @traces_available
    def test_trace_carries_the_summary_the_predictor_saw(self, server_client, deployed):
        before = time.time()
        platform_client().run_deployment(deployed, rows=ROWS)
        start_from = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(before))

        def search():
            return server_client.search_traces(start_time_from=start_from, deployment_id=str(deployed)).get(
                "traces", []
            )

        traces = poll_until(search, timeout=60.0, interval=3.0)
        assert traces, "no trace arrived for the pandas program's execute"
        lm_call_present = spans_ready({"lm_call": 1})

        def ready(detail: dict) -> bool:
            return lm_call_present(detail) and any("Oakland" in str(s) and "11" in str(s) for s in detail["spans"])

        spans = server_client.get_trace(traces[0]["trace_id"], ready=ready)["spans"]
        assert any(s.get("span_type") == "lm_call" for s in spans), spans
        assert any("Oakland" in str(s) and "11" in str(s) for s in spans), (
            f"no span carries the pandas summary {EXPECTED_SUMMARY!r}"
        )


@needs_an_optimizer
class TestOptimizePandasProgram:
    def test_gepa_step_with_a_pandas_metric_completes(self, server_client, deployed):
        examples = [
            dspy.Example(rows=ROWS, total=13).with_inputs("rows"),
            dspy.Example(rows=ROWS[:2], total=6).with_inputs("rows"),
            dspy.Example(rows=ROWS[1:], total=9).with_inputs("rows"),
        ]
        result = platform_client().optimize_deployment(
            str(deployed),
            optimizer="gepa",
            trainset=examples,
            valset=examples,
            metric=pandas_feedback_metric,
            reflection_lm=fake_lm.FAKE_MODEL,
            max_metric_calls=12,
            poll_interval=2.0,
            timeout=300.0,
        )

        # The program computes `total` with pandas, so every rollout the metric scores is
        # a 1.0. A rollout whose program or metric fails is scored at GEPA's failure
        # score, 0.0, so a best score of 1.0 is the evidence both ran in the kernel.
        assert result.score == 1.0
        assert result.deployment_id
        assert server_client.get_deployment(result.deployment_id)["status"] == "ready"
        child = platform_client().run_deployment(result, rows=ROWS)
        assert child.total == 13
