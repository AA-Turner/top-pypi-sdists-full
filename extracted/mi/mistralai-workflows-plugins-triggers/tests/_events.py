from pathlib import Path
from typing import Any

# The webhook deliveries are mistralai-webhook-events' fixtures: that package owns the models.
FIXTURES = Path(__file__).parents[2] / "webhook-events" / "tests" / "fixtures"


def trigger(event_id: str, provider: str) -> dict[str, str]:
    return {"id": "trg-1", "creator_id": "u-1", "webhook_id": "wh-1", "event_id": event_id, "provider": provider}


def slack_event(event_id: str, event: dict[str, Any], provider: str = "slack") -> dict[str, Any]:
    body = {"type": "event_callback", "event_id": event_id, "team_id": "T1", "event": event}
    return {"method": "POST", "headers": {}, "body": body, "trigger": trigger(event_id, provider)}


def message(event_id: str, text: str = "hi", provider: str = "slack") -> dict[str, Any]:
    return slack_event(event_id, {"type": "message", "channel": "C1", "ts": "1.0", "text": text}, provider)


def untriggered() -> dict[str, Any]:
    return {key: value for key, value in message("m").items() if key != "trigger"}
