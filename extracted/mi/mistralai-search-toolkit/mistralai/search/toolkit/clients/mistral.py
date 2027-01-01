from collections.abc import Callable
from pathlib import Path
from typing import Any

from mistralai.client import Mistral
from pydantic import SecretStr, model_validator
from pydantic.fields import FieldInfo
from pydantic_settings import BaseSettings, InitSettingsSource, PydanticBaseSettingsSource, SettingsConfigDict

_DEFAULT_API_URL = "https://api.mistral.ai"
_CREDENTIAL_FIELDS = ("api_key", "sa_token_path")


class _WithoutCredentials(PydanticBaseSettingsSource):
    """Another settings source, minus its credential fields."""

    def __init__(self, source: PydanticBaseSettingsSource) -> None:
        super().__init__(source.settings_cls)
        self._source = source

    def get_field_value(self, field: FieldInfo, field_name: str) -> tuple[Any, str, bool]:
        return None, field_name, False

    def __call__(self) -> dict[str, Any]:
        return {name: value for name, value in self._source().items() if name not in _CREDENTIAL_FIELDS}


class MistralClientConfig(BaseSettings):
    """Where a default Mistral client finds its credential and server, from ``MISTRAL_*`` variables.

    Attributes:
        api_key: An API key (``MISTRAL_API_KEY``).
        sa_token_path: A service-account token file (``MISTRAL_SA_TOKEN_PATH``), as the platform
            mounts on every managed deployment. It wins over ``api_key``.
        api_url: The API server (``MISTRAL_API_URL``), ``https://api.mistral.ai`` by default.

    A credential passed to the constructor wins over every credential from the environment, and an
    empty variable counts as unset.
    """

    model_config = SettingsConfigDict(env_prefix="MISTRAL_", extra="ignore", env_ignore_empty=True)

    api_key: SecretStr | None = None
    sa_token_path: Path | None = None
    api_url: str | None = None

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        # A caller's explicit key must not be replaced by a token file the environment mounts.
        explicit = isinstance(init_settings, InitSettingsSource) and any(
            init_settings.init_kwargs.get(name) is not None for name in _CREDENTIAL_FIELDS
        )
        if not explicit:
            return init_settings, env_settings, dotenv_settings, file_secret_settings
        return (
            init_settings,
            _WithoutCredentials(env_settings),
            _WithoutCredentials(dotenv_settings),
            _WithoutCredentials(file_secret_settings),
        )

    @model_validator(mode="after")
    def _default_api_url(self) -> "MistralClientConfig":
        if self.api_url is None:
            self.api_url = _DEFAULT_API_URL
        return self


def _token_file_reader(path: Path) -> Callable[[], str]:
    def read() -> str:
        token = path.read_text().strip()
        if not token:
            raise RuntimeError(f"The service-account token file {path} is empty")
        return token

    return read


def build_mistral_client(config: MistralClientConfig | None = None) -> Mistral:
    """A Mistral client authenticated as the environment says.

    A service-account token file wins over an API key, as in the Workflows SDK: a managed deployment
    mounts one and sets no key. The client reads the file again for every request, so it picks up a
    rotated token; it reads it once here too, so a missing or empty file fails at startup.

    Raises:
        RuntimeError: Neither credential is set, or the token file is empty.
    """
    if config is None:
        config = MistralClientConfig()
    if config.sa_token_path is not None:
        read_token = _token_file_reader(config.sa_token_path)
        read_token()
        return Mistral(api_key=read_token, server_url=config.api_url)
    if config.api_key is None:
        raise RuntimeError("Neither MISTRAL_SA_TOKEN_PATH nor MISTRAL_API_KEY is set")
    return Mistral(api_key=config.api_key.get_secret_value(), server_url=config.api_url)
