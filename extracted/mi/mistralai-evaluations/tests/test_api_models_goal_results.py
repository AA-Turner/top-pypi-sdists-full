"""TDD RED tests: SDK api_models must parse goal_results and passed fields."""

from typing import Any
from uuid import uuid4

from mistralai.evaluations.api_models import (
    EvaluationRunGenerationResponse,
    EvaluationRunOutputRecordResponse,
    EvaluationRunResponse,
    ListEvaluationRunRecordsResponse,
)


class TestSDKApiModelsParseGoalResults:
    def test_evaluation_run_response_parses_goal_results_and_passed(self) -> None:
        raw: dict[str, Any] = {
            "id": str(uuid4()),
            "name": "run",
            "evaluators": [
                {"id": str(uuid4()), "name": "accuracy", "num_scores": 1, "status": "success"},
            ],
            "statistics": {
                "accuracy": {"type": "numeric", "avg": 1.0, "min": 1.0, "max": 1.0, "std": 0.0, "count": 5},
            },
            "goal_results": {
                "accuracy": {
                    "passed": True,
                    "results": [
                        {
                            "metric": "avg",
                            "operator": "gte",
                            "target": 0.8,
                            "actual": 1.0,
                            "passed": True,
                        }
                    ],
                }
            },
            "passed": True,
        }
        parsed = EvaluationRunResponse.model_validate(raw)
        assert parsed.passed is True
        assert "accuracy" in parsed.goal_results
        assert parsed.goal_results["accuracy"].passed is True

    def test_evaluation_run_response_without_goal_results_defaults(self) -> None:
        raw: dict[str, Any] = {
            "id": str(uuid4()),
            "name": "run",
            "evaluators": [],
            "statistics": {},
        }
        parsed = EvaluationRunResponse.model_validate(raw)
        assert parsed.goal_results == {}
        assert parsed.passed is None

    def test_generation_response_parses_goal_results(self) -> None:
        raw: dict[str, Any] = {
            "output": "answer",
            "status": "success",
            "statistics": {},
            "goal_results": {
                "accuracy": {
                    "passed": True,
                    "results": [
                        {
                            "metric": "avg",
                            "operator": "gte",
                            "target": 0.5,
                            "actual": 1.0,
                            "passed": True,
                        }
                    ],
                }
            },
        }
        parsed = EvaluationRunGenerationResponse.model_validate(raw)
        assert "accuracy" in parsed.goal_results

    def test_output_record_response_parses_goal_results(self) -> None:
        raw: dict[str, Any] = {
            "statistics": {},
            "goal_results": {
                "accuracy": {
                    "passed": True,
                    "results": [{"metric": "avg", "operator": "gte", "target": 0.7, "actual": 1.0, "passed": True}],
                }
            },
        }
        parsed = EvaluationRunOutputRecordResponse.model_validate(raw)
        assert "accuracy" in parsed.goal_results

    def test_list_evaluation_run_records_response_parses_goal_results(self) -> None:
        raw: dict[str, Any] = {
            "records": {
                "results": [
                    {
                        "id": str(uuid4()),
                        "input": {"q": "test"},
                        "output_record": {
                            "statistics": {},
                            "goal_results": {
                                "accuracy": {
                                    "passed": True,
                                    "results": [
                                        {
                                            "metric": "avg",
                                            "operator": "gte",
                                            "target": 0.7,
                                            "actual": 1.0,
                                            "passed": True,
                                        }
                                    ],
                                }
                            },
                            "generations": [
                                {
                                    "output": "answer",
                                    "status": "success",
                                    "statistics": {},
                                    "goal_results": {
                                        "accuracy": {
                                            "passed": True,
                                            "results": [
                                                {
                                                    "metric": "avg",
                                                    "operator": "gte",
                                                    "target": 0.5,
                                                    "actual": 1.0,
                                                    "passed": True,
                                                }
                                            ],
                                        }
                                    },
                                }
                            ],
                        },
                    }
                ],
                "count": 1,
            }
        }
        parsed = ListEvaluationRunRecordsResponse.model_validate(raw)
        record = parsed.records.results[0]
        assert record.output_record is not None
        assert "accuracy" in record.output_record.goal_results
        gen = record.output_record.generations[0]
        assert "accuracy" in gen.goal_results
