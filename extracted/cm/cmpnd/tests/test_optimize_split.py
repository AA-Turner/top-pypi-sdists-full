"""Which fields of a row the program is called with: the split the user states.

Each bundle row carries its split as ``{"inputs": {...}, "labels": {...}}``. A row's
split is the ``with_inputs`` its ``dspy.Example`` states; else the ``input_fields``
argument; else the call is refused before anything reaches the network. The SDK never
reads the program to decide which fields are inputs.
"""

from __future__ import annotations

import io
import json
import zipfile

import dspy
import httpx
import pytest

import cmpnd
from cmpnd import _http, optimization


def feedback_metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    return dspy.Prediction(score=1.0, feedback="ok")


def _rows(blob: bytes, member: str) -> list[dict]:
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        return [json.loads(line) for line in archive.read(member).decode().splitlines() if line.strip()]


class TestSplitRows:
    def test_a_stated_split_becomes_the_rows_inputs_and_labels(self):
        rows = [dspy.Example(question="2+2", context="math", answer="4").with_inputs("question", "context")]
        assert optimization._split_rows(rows, "trainset", None) == [
            {"inputs": {"question": "2+2", "context": "math"}, "labels": {"answer": "4"}}
        ]

    def test_each_row_keeps_its_own_split(self):
        # An optional input one row omits stays omitted, and a field that is an input in
        # one row and a label in another is carried as stated.
        rows = [
            dspy.Example(question="q1", hint="h", answer="a1").with_inputs("question", "hint"),
            dspy.Example(question="q2", answer="a2").with_inputs("question", "hint"),
            dspy.Example(question="q3", answer="a3").with_inputs("question", "answer"),
        ]
        assert optimization._split_rows(rows, "trainset", None) == [
            {"inputs": {"question": "q1", "hint": "h"}, "labels": {"answer": "a1"}},
            {"inputs": {"question": "q2"}, "labels": {"answer": "a2"}},
            {"inputs": {"question": "q3", "answer": "a3"}, "labels": {}},
        ]

    def test_input_fields_splits_plain_dicts_and_unsplit_examples(self):
        rows = [{"question": "q1", "answer": "a1"}, dspy.Example(question="q2", answer="a2")]
        assert optimization._split_rows(rows, "valset", ["question"]) == [
            {"inputs": {"question": "q1"}, "labels": {"answer": "a1"}},
            {"inputs": {"question": "q2"}, "labels": {"answer": "a2"}},
        ]

    def test_a_row_that_states_no_split_is_refused_naming_the_row(self):
        rows = [dspy.Example(question="q1", answer="a1").with_inputs("question"), {"question": "q2", "answer": "a2"}]
        with pytest.raises(ValueError) as refused:
            optimization._split_rows(rows, "trainset", None)
        message = str(refused.value)
        assert "trainset row 2 states no input fields" in message
        assert '.with_inputs("question")' in message
        assert "input_fields=" in message

    def test_input_fields_that_disagree_with_a_stated_split_are_refused(self):
        rows = [dspy.Example(question="q", context="c", answer="a").with_inputs("question", "context")]
        with pytest.raises(ValueError) as refused:
            optimization._split_rows(rows, "trainset", ["question"])
        message = str(refused.value)
        assert "input_fields=['question'] disagrees with trainset row 1" in message
        assert "['context', 'question']" in message

    def test_input_fields_that_agree_with_a_stated_split_are_accepted(self):
        rows = [dspy.Example(question="q", answer="a").with_inputs("question")]
        assert optimization._split_rows(rows, "trainset", ["question"]) == [
            {"inputs": {"question": "q"}, "labels": {"answer": "a"}}
        ]

    def test_the_authored_file_has_no_input_fields_argument_to_suggest(self):
        with pytest.raises(ValueError) as refused:
            optimization._split_rows([{"question": "q"}], "trainset", None, argument=False)
        assert "input_fields=" not in str(refused.value)
        assert ".with_inputs(" in str(refused.value)


class TestTheBundleCarriesTheSplit:
    def test_both_datasets_hold_split_rows(self):
        train = optimization._split_rows(
            [dspy.Example(question="2+2", answer="4").with_inputs("question")], "trainset", None
        )
        val = optimization._split_rows([{"question": "3+3", "answer": "6"}], "valset", ["question"])
        blob = optimization._build_optimization_bundle(train, val, feedback_metric)
        assert _rows(blob, "trainset.ndjson") == [{"inputs": {"question": "2+2"}, "labels": {"answer": "4"}}]
        assert _rows(blob, "valset.ndjson") == [{"inputs": {"question": "3+3"}, "labels": {"answer": "6"}}]


class TestRefusedBeforeTheNetwork:
    def test_an_unstated_split_sends_nothing(self, monkeypatch):
        sent: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(500)

        def new_client(**kwargs):
            return httpx.Client(transport=httpx.MockTransport(handler))

        monkeypatch.setattr(_http, "new_client", new_client)
        client = cmpnd.Client(api_key="ct_test", endpoint="http://serve.test")
        with pytest.raises(ValueError, match="trainset row 1 states no input fields"):
            client.optimize_deployment(
                "d_dep",
                trainset=[{"question": "q", "answer": "a"}],
                valset=[{"question": "q", "answer": "a"}],
                metric=feedback_metric,
                max_metric_calls=10,
            )
        assert sent == []
