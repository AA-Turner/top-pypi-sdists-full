from . import _core, models


async def whoami(*, config: models.ClientConfig | None = None) -> models.Caller:
    """Return who the API authenticates this client as."""
    payload = await _core.client(config).whoami(_core.headers())
    return models.Caller.model_validate_json(payload)
