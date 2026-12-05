"""Test inbounds in-process: ``channels.testing.hub(agent)``, and the deliveries it returns.

Experimental: a minor release may change it.
"""

import temporalio.workflow

with temporalio.workflow.unsafe.imports_passed_through():
    from mistralai.vibe_agents.sdk.channels_testing import Delivery, DeliveryOutcome, Hub, hub

__all__ = ["Delivery", "DeliveryOutcome", "Hub", "hub"]
