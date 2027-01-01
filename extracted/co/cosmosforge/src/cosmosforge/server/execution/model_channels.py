"""Operator-declared model availability and credential admission checks."""

import os

from cosmosforge.core.providers.channels import unavailable
from cosmosforge.core.providers.deepseek import BACKUP, BACKUP_KEY, ROLLOUT, backup_base
from cosmosforge.core.providers.qwen import QWEN_MODEL, qwen_settings


def require_credentials(model):
    if model == "kimi-k3.1-pro":
        from cosmosforge.core.environment.metto_proxy import kimi_settings
        kimi_settings()
    elif model == QWEN_MODEL:
        qwen_settings()
    else:
        key = BACKUP_KEY if model in {BACKUP, ROLLOUT} else "DEEPSEEK_API_KEY"
        if not os.environ.get(key, "").strip():
            raise ValueError(f"{key} is required for {model}; request was not queued")
        if key == BACKUP_KEY:
            backup_base()


def require_channel(model, backend):
    if reason := unavailable(model, backend):
        raise ValueError(reason + "; request was not queued")
