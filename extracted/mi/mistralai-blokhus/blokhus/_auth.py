import os
from urllib.parse import urlsplit

try:
    from blokhus_internal import defaults
except ModuleNotFoundError as error:
    if error.name != "blokhus_internal":
        raise
    INTERNAL = False
else:
    INTERNAL = True

_MISTRAL_API_HOST = "api.mistral.ai"
_PUBLIC_API_URL = f"https://{_MISTRAL_API_HOST}/v1/blokhus"


def regional_routing() -> bool:
    value = os.environ.get("BLOKHUS_REGIONAL_ROUTING")
    if value is None:
        return INTERNAL and defaults.regional_gateway_resolves()
    return value == "1"


def default_api_url() -> str:
    return defaults.api_url(regional_routing()) if INTERNAL else _PUBLIC_API_URL


def _mistral_env(base_url: str, name: str) -> str | None:
    url = urlsplit(base_url)
    mistral = (
        url.scheme == "https"
        and url.hostname == _MISTRAL_API_HOST
        and "\\" not in base_url
    )
    if INTERNAL and not mistral:
        return None
    return os.environ.get(name) or None


def default_api_key(base_url: str) -> str | None:
    if _mistral_env(base_url, "MISTRAL_SA_TOKEN_PATH"):
        return None
    return _mistral_env(base_url, "MISTRAL_API_KEY")
