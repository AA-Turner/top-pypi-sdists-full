"""Harbor agent adapters for CosmosForge execution backends."""

CODEX = "cosmosforge.core.agents.codex:StdinCodex"
PI = "cosmosforge.core.agents.pi:RuntimePi"


def harbor_agent(harness, model, kwargs, env, *, import_path=None):
    config = {"name": harness, "model_name": model, "kwargs": kwargs, "env": env}
    if import_path:
        config.update(name=None, import_path=import_path)
    return config
