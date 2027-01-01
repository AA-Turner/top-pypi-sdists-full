"""Operator-declared channel availability for admission and review retries."""

import json
import os
from pathlib import Path

from cosmosforge import config


def unavailable(model, backend):
    path = Path(os.environ.get("COSMOSFORGE_MODEL_CHANNELS",
                               config.SERVER_ROOT / "model-channels.json"))
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    if not isinstance(data, dict):
        raise ValueError("Model channels configuration must be an object")  # noqa: TRY004 - invalid file contents
    for name, channels in data.items():
        if not isinstance(channels, dict) or set(channels) - {"docker", "k8s"}:
            raise ValueError(f"Invalid model channels configuration for {name}")
        for kind, channel in channels.items():
            if (not isinstance(channel, dict) or set(channel) - {"available", "reason"}
                    or type(channel.get("available")) is not bool
                    or not isinstance(channel.get("reason", ""), str)):
                raise ValueError(f"Invalid model channel configuration for {name}/{kind}")
    channel = data.get(model, {}).get(backend, {})
    if channel.get("available") is False:
        reason = channel.get("reason") or "disabled by operator"
        return f"{model} on {backend} is unavailable: {reason}"
    return None
