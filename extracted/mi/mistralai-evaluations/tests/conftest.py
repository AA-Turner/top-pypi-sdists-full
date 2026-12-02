from collections.abc import Iterator
from random import choice
from unittest.mock import MagicMock, patch

import pytest
import pytest_asyncio
import structlog

from mistralai.evaluations._managers import _EvaluationManager
from mistralai.evaluations.models import EvaluationRun, Evaluator


async def _create_sample_complex_run() -> EvaluationRun:
    records = [
        {"input": "Is 2+2=4?", "expected": "oui"},
        {"input": "Is 3+3=5?", "expected": "non"},
    ]
    accuracy_evaluator = Evaluator(
        name="acc",
        tags=["v1.0"],
        scorer=lambda input_record, output: 1 if input_record["expected"] in output else 0,
        num_scores=2,
    )
    conciseness_evaluator = Evaluator(
        name="conciseness",
        tags=["v1.0"],
        scorer=lambda input_record, output: round(
            len(input_record["expected"]) / len(output) if input_record["expected"] in output else 0.0, 1
        ),
        num_scores=3,
    )
    binary_classification_evaluator = Evaluator(
        name="binary_classif",
        tags=["v1.0"],
        scorer=lambda input_record, output: 1 if input_record["expected"] in output else 0,
        num_scores=1,
    )

    with patch("mistralai.evaluations._managers._ObservabilityAPI"):
        manager = _EvaluationManager(MagicMock())
    return await manager.run(
        dataset=records,
        name="Demo run v1",
        task=lambda input_record: choice(["oui", "non", "answer: oui"]),
        evaluators=[accuracy_evaluator, conciseness_evaluator, binary_classification_evaluator],
        tags=["v1.0"],
        num_generations=3,
        metadata={"run_id": "demo-001", "config": "default"},
    )


@pytest_asyncio.fixture
async def sample_complex_run() -> EvaluationRun:
    return await _create_sample_complex_run()


# The Agents SDK configures structlog for the process when it is imported (a deployed AgentSystem imports it
# when installed), which would drop the debug logs later tests capture: put the configuration back.
_STRUCTLOG_CONFIG = structlog.get_config()


@pytest.fixture(autouse=True)
def _keep_structlog_config() -> Iterator[None]:
    yield
    structlog.configure(**_STRUCTLOG_CONFIG)
