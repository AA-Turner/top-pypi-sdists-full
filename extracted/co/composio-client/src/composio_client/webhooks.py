# Manufactured by packages/codegen (`pnpm generate`) — edit the generator, not this file.
"""The payload model of every webhook Composio sends.

One model per webhook in ``spec/openapi-webhooks.json``, named as the TypeScript
type is in ``@composio/client/webhooks``. Validate a delivery's JSON body with
``<Name>WebhookPayload.model_validate_json(body)``.
"""

from __future__ import annotations

from ._generated.webhooks import pydantic_gen as _g

ComposioConnectedAccountActivatedWebhookPayload = _g.ComposioConnectedAccountActivatedBody
ComposioConnectedAccountExpiredWebhookPayload = _g.ComposioConnectedAccountExpiredBody
ComposioSessionHookAfterExecuteWebhookPayload = _g.ComposioSessionHookAfterExecuteBody
ComposioSessionHookBeforeExecuteWebhookPayload = _g.ComposioSessionHookBeforeExecuteBody
ComposioTriggerDisabledWebhookPayload = _g.ComposioTriggerDisabledBody
ComposioTriggerMessageV1WebhookPayload = _g.ComposioTriggerMessageV1Body
ComposioTriggerMessageV2WebhookPayload = _g.ComposioTriggerMessageV2Body
ComposioTriggerMessageWebhookPayload = _g.ComposioTriggerMessageBody

__all__ = [
    "ComposioConnectedAccountActivatedWebhookPayload",
    "ComposioConnectedAccountExpiredWebhookPayload",
    "ComposioSessionHookAfterExecuteWebhookPayload",
    "ComposioSessionHookBeforeExecuteWebhookPayload",
    "ComposioTriggerDisabledWebhookPayload",
    "ComposioTriggerMessageV1WebhookPayload",
    "ComposioTriggerMessageV2WebhookPayload",
    "ComposioTriggerMessageWebhookPayload",
]
