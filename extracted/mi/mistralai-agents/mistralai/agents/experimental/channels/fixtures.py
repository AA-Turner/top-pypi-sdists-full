"""Mock events for tests of inbounds: ``channels.fixtures.webhook(...)`` for a custom inbound.

Experimental: a minor release may change it.
"""

import temporalio.workflow

with temporalio.workflow.unsafe.imports_passed_through():
    from mistralai.vibe_agents.sdk.authoring.channels.fixtures import WebhookEvent, webhook

__all__ = ["WebhookEvent", "webhook"]
