"""What the platform under test can and cannot do, as skip marks.

This suite runs against several targets: a local stack, a review app, a staging
install. Some of what it asserts needs a capability a target may not have, so these
marks say what a test needs, and the LANE says what its target lacks. Read that
direction round: a test declares a requirement, rather than a target being
special-cased in a test.

A review app has every capability here (CMP-1643). It runs an optimizer, and every LM
call it makes reaches its fake-provider through a ``cmpnd-fake`` credential the
app seals at each start. Staging and production hold no such credential. A local serve with no
optimizer, such as ``just dev-wasm``, cannot optimize.

No variable is set by default, so every target runs everything.
"""

from __future__ import annotations

import os

import pytest

# The target runs no optimizer. Serve then routes optimize to the wasm worker, which
# does not implement it, so ``POST /optimize/{optimizer}`` answers 502.
NO_OPTIMIZER = os.environ.get("CMPND_E2E_NO_OPTIMIZER") == "1"

# The target's models are fakes, as a review app's fake-provider is. A fake follows
# demos but does not produce every adapter's shape: a ReAct signature asking for
# ``[next_thought, next_tool_name, next_tool_args]`` gets ``[[ ## completed ## ]]``.
FAKE_LM = os.environ.get("CMPND_E2E_FAKE_LM") == "1"

# Whether the target answers the ``cmpnd-fake/`` models the suite deploys. A review app
# does: at each start it seals a ``cmpnd-fake`` credential at its fake-provider and makes
# it the org's default. Staging and production hold no such credential, so egress refuses
# every call on those models.
#
# ``PLATFORM_WASM_WORKER=1`` marks the staging and production lanes, so it implies this
# and the lanes need not set a second variable. ``CMPND_E2E_NO_FAKE_MODEL_CREDENTIAL=1``
# declares it for any other target.
NO_FAKE_MODEL_CREDENTIAL = (
    os.environ.get("CMPND_E2E_NO_FAKE_MODEL_CREDENTIAL") == "1" or os.environ.get("PLATFORM_WASM_WORKER") == "1"
)

needs_the_fake_model_credential = pytest.mark.skipif(
    NO_FAKE_MODEL_CREDENTIAL,
    reason="target holds no credential for the cmpnd-fake models, so a program deployed on one "
    "has no reachable destination",
)

needs_an_optimizer = pytest.mark.skipif(
    NO_OPTIMIZER,
    reason="target runs no optimizer, so it cannot serve /optimize",
)

needs_a_real_lm = pytest.mark.skipif(
    FAKE_LM,
    reason="target answers LM calls with a fake that does not produce every adapter's shape",
)
