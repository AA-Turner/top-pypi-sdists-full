"""The webhook payload models validate what the platform documents it sends."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

import pytest

from composio_client import webhooks

SPEC = json.loads((Path(__file__).resolve().parents[2] / "spec" / "openapi-webhooks.json").read_text())


def _payload_name(key: str) -> str:
    """``composio.trigger.message.v2`` -> ``ComposioTriggerMessageV2WebhookPayload``."""
    return "".join(part[:1].upper() + part[1:] for part in re.split(r"[^A-Za-z0-9]+", key)) + "WebhookPayload"


def _example(key: str) -> Any:
    return SPEC["webhooks"][key]["post"]["requestBody"]["content"]["application/json"]["example"]


@pytest.mark.parametrize("key", sorted(SPEC["webhooks"]))
def test_every_documented_example_validates(key: str) -> None:
    model = getattr(webhooks, _payload_name(key))

    model.model_validate(_example(key))


def test_public_names_are_exactly_one_per_webhook() -> None:
    assert sorted(webhooks.__all__) == sorted(_payload_name(key) for key in SPEC["webhooks"])


def test_trigger_message_accepts_a_null_user_id() -> None:
    body = copy.deepcopy(_example("composio.trigger.message"))
    body["metadata"]["user_id"] = None

    payload = webhooks.ComposioTriggerMessageWebhookPayload.model_validate(body)

    assert payload.metadata.user_id is None
    assert payload.metadata.toolkit_slug == body["metadata"]["toolkit_slug"]
