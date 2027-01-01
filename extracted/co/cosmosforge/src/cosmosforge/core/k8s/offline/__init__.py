"""Admission for offline Compose rollouts with a controller-hosted model bridge."""
from cosmosforge.core.k8s.isolation.model_egress import eligible
from cosmosforge.core.providers.deepseek import MESSAGES_MODELS

CONFIG_KEY = 'offline_compose_rollout'


def supported(config, task, side, harness, model):
    bridge = config.get('model_bridge', {})
    return (config.get(CONFIG_KEY) is True and eligible(task) and side is not None
            and side.name != 'model-bridge' and harness == 'claude-code' and model in MESSAGES_MODELS
            and isinstance(bridge, dict) and bool(bridge.get('image')))
