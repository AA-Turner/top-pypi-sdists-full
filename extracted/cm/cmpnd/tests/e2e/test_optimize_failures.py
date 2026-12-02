"""E2E: a metric ``dspy.GEPA`` refuses is refused client-side, not stalled on.

The SDK applies ``dspy.GEPA``'s own metric check: a metric that cannot take five
arguments, and a value that is not a callable at all, both raise DSPy's ``TypeError``
before any network call.

The 4xx surfaces that only occur on a ``reuse`` step (409 no-data /
metric-family mismatch) aren't reachable through ``optimize_deployment()``'s public loop —
step 0 always uploads a fresh bundle, and reuse only targets result programs
that *do* carry data. Those are covered at the unit layer
(``tests/test_optimize.py::test_initiate_409_raises_optimize_error``).
"""

from __future__ import annotations

from typing import Any, cast

import dspy
import pytest

from tests.e2e import committee_task
from tests.e2e.helpers import named_program, platform_client

pytestmark = pytest.mark.e2e


@pytest.fixture(scope="module")
def deployed_program():
    """Deploy program A once (on the session fake LM) for the failure cases."""
    program = dspy.Predict(committee_task.ExtractCommittee)
    return platform_client().deploy_program(
        named_program("test_optimize_failures", program), metric=committee_task.committee_scalar_metric, timeout=180
    )


class TestOptimizeFailures:
    def test_scalar_metric_rejected_client_side(self, deployed_program):
        """A 3-arg metric fails ``dspy.GEPA``'s own check, before any network call."""
        trainset, valset = committee_task.load_examples()
        with pytest.raises(TypeError, match="GEPA metric must accept five arguments"):
            platform_client().optimize_deployment(
                str(deployed_program),
                optimizer="gepa",
                trainset=trainset,
                valset=valset,
                metric=committee_task.committee_scalar_metric,
            )

    def test_unreadable_metric_rejected_client_side(self, deployed_program):
        """A non-callable metric fails ``dspy.GEPA``'s own check too."""
        trainset, valset = committee_task.load_examples()
        with pytest.raises(TypeError, match="GEPA metric must accept five arguments"):
            platform_client().optimize_deployment(
                str(deployed_program),
                optimizer="gepa",
                trainset=trainset,
                valset=valset,
                metric=cast("Any", "not a callable at all"),
            )
