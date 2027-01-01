"""Operator-owned provider preferences, reloaded at admission and trial start."""

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

PROVIDERS = ("deepseek", "bingxing")
WORKLOADS = ("review", "rollout")


def config_path():
    return Path(os.environ.get("COSMOSFORGE_DEEPSEEK_CONFIG") or
                Path(os.environ.get("COSMOSFORGE_ROOT", "/data/cosmosforge")) / "deepseek-provider.json")


def validate(data):
    if (not isinstance(data, dict) or set(data) != set(WORKLOADS)
            or any(value not in PROVIDERS for value in data.values())):
        raise ValueError("DeepSeek config requires review and rollout, each 'deepseek' or 'bingxing'")
    return data


def load():
    path = config_path()
    try:
        content = path.read_text()
    except FileNotFoundError:
        if not os.environ.get("COSMOSFORGE_DEEPSEEK_CONFIG"):
            return None
        raise ValueError(f"DeepSeek configuration is missing at {path}") from None
    try:
        return validate(json.loads(content))
    except json.JSONDecodeError:
        raise ValueError(f"Invalid DeepSeek JSON configuration at {path}") from None


def save(data):
    path = config_path()
    validate(data)
    with NamedTemporaryFile(mode="w", dir=path.parent, prefix=".deepseek-", delete=False) as f:
        tmp = Path(f.name)
        try:
            json.dump(data, f, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
