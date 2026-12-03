from . import _core, models
from .errors import TokenRefusalReason


def token_refusals(config: models.ClientConfig) -> dict[TokenRefusalReason, int] | None:
    """The requests the fence of `config`'s client (`required_subject`) did not
    send, by reason; None for a config without a fence. The SDK keeps one engine
    client per configuration: these are its counts, which start again at zero if
    it is evicted from that cache."""
    return _core.client(config).token_refusals()
