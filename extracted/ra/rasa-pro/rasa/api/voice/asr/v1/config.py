"""Base configuration for Mantle ASR engines."""

from typing import ClassVar, Dict, FrozenSet, List, Optional, TypeVar
from urllib.parse import urlparse

import structlog
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
    model_validator,
)

from rasa.api.voice._constants import ENGINE_SELECTOR_FIELDS, WEBSOCKET_SCHEMES
from rasa.api.voice.asr.v1.exceptions import ASRConfigError
from rasa.api.voice.reconnect.v1.config import ReconnectConfig
from rasa.shared.utils.io import raise_deprecation_warning, raise_warning

T = TypeVar("T", bound="ASREngineConfig")
logger = structlog.get_logger(__name__)


class ASRLanguageMapEntry(BaseModel):
    """Entry in the language_map mapping Rasa language to ASR settings.

    Attributes:
        language: ASR-specific language code (e.g., 'en-US' for Azure).
            Optional for engines that do not use a language query parameter
            (e.g. Deepgram v2/Flux, which infers language from the model).
        model: Optional model identifier for engines that support multiple models.
    """

    language: Optional[str] = None
    model: Optional[str] = None


class ASREngineConfig(BaseModel):
    """Base configuration for ASR engines.

    Attributes:
        keep_alive_interval: Interval in seconds for keep-alive messages. Must be
            positive: the voice channel sleeps this long between messages.
        language_map: Maps Rasa language codes to ASR-specific settings.
            Each ASR engine should provide sensible defaults via get_default_config().
        language: Deprecated. Use ``language_map`` instead.
        model: Deprecated. Use ``language_map`` instead.
        api_key: Optional ``${ENV_VAR}`` sent instead of the engine's default
            environment variable. A literal value is rejected.
        reconnect: How to reconnect after the provider connection drops
            mid-call. Defaults to 3 attempts with a short backoff.
        endpoint: Optional provider URL that replaces the engine's default.
            Must be a URL with a host and one of ``endpoint_schemes``, checked
            when the config loads so a wrong URL fails at startup rather than
            on the first call.
        endpoint_schemes: Schemes ``endpoint`` may use, ``ws`` and ``wss`` by
            default. A config for an engine that connects another way
            overrides it, for example with ``frozenset({"http", "https"})``.
    """

    endpoint_schemes: ClassVar[FrozenSet[str]] = WEBSOCKET_SCHEMES
    # Older Deepgram configs give a bare host, which the engine expands.
    _endpoint_allows_bare_host: ClassVar[bool] = False

    # Deprecated: set these inside language_map instead
    language: Optional[str] = None
    model: Optional[str] = None
    api_key: Optional[str] = None
    keep_alive_interval: int = Field(default=5, gt=0)
    reconnect: ReconnectConfig = Field(default_factory=ReconnectConfig)
    language_map: Optional[Dict[str, ASRLanguageMapEntry]] = None
    endpoint: Optional[str] = None

    model_config = ConfigDict(extra="allow")

    def merge(self: T, other: Optional[T]) -> T:
        """Merges two configs while dropping None values of the second config."""
        if other is None:
            return self
        other_dict = other.model_dump()
        other_dict_clean = {k: v for k, v in other_dict.items() if v is not None}
        merged = {**self.model_dump(), **other_dict_clean}
        return self.__class__.model_validate(merged, context={"merging": True})

    def apply_deprecated_fields(self, rasa_language: str) -> "ASREngineConfig":
        """Fold top-level deprecated fields into language_map[rasa_language].

        Moves ``language`` or ``model`` values set at the top level into the
        language_map entry for ``rasa_language``. The DeprecationWarning is
        emitted earlier, during model validation.
        """
        updates = {
            k: v
            for k, v in [("language", self.language), ("model", self.model)]
            if v is not None
        }
        if not updates:
            # No deprecated fields to apply, return self unmodified
            return self

        existing_map = dict(self.language_map or {})
        existing_entry = existing_map.get(rasa_language)
        if existing_entry is not None:
            existing_map[rasa_language] = existing_entry.model_copy(update=updates)
        else:
            # If ASR doesn't have a language map in default config
            existing_map[rasa_language] = ASRLanguageMapEntry(**updates)

        return self.model_copy(
            update={"language": None, "model": None, "language_map": existing_map}
        )

    def validate_language_map_keys(
        self,
        rasa_language: Optional[str],
        additional_languages: Optional[List[str]] = None,
    ) -> None:
        """Validate that rasa_language and allowed languages match language_map keys.

        Checks that:
        1. rasa_language is provided
        2. rasa_language exists in language_map
        3. All language_map keys are in the set of allowed languages
           (rasa_language + additional_languages)
        """
        if rasa_language is None:
            raise ASRConfigError(
                "A language key must be provided in config.yml, "
                "this key is used to determine which language "
                "to use from the language_map."
            )

        if self.language_map is None:
            raise ASRConfigError(
                "No language_map is configured. "
                f"Please add '{rasa_language}' to the language_map configuration."
            )
        if rasa_language not in self.language_map:
            available_languages = (
                list(self.language_map.keys()) if self.language_map else []
            )
            raise ASRConfigError(
                f"Language '{rasa_language}' not found in language_map. "
                f"Available languages: {available_languages}. "
                f"Please add '{rasa_language}' to the language_map configuration."
            )

        # Validate that language_map keys are subset of allowed languages
        allowed_languages = {rasa_language}
        if additional_languages:
            allowed_languages.update(additional_languages)

        language_map_keys = (
            set(self.language_map.keys()) if self.language_map else set()
        )
        invalid_keys = language_map_keys - allowed_languages
        if invalid_keys:
            raise ASRConfigError(
                f"language_map contains invalid language keys: {sorted(invalid_keys)}. "
                f"Allowed languages are: {sorted(allowed_languages)}. "
                f"These must match 'language' and 'additional_languages' in config.yml."
            )

        missing_keys = allowed_languages - language_map_keys
        if missing_keys:
            logger.warning(
                "asr_engine_config.missing_language_map_keys",
                message="language_map is "
                f"missing key(s): {', '.join(sorted(missing_keys))}. "
                "These must match 'language' and 'additional_languages' in config.yml.",
            )

    @field_validator("endpoint")
    @classmethod
    def _validate_endpoint(cls, endpoint: Optional[str]) -> Optional[str]:
        """Reject an endpoint whose scheme the engine cannot connect with.

        Raises:
            ValueError: If the endpoint has no host or a scheme outside
                ``endpoint_schemes``.
        """
        if endpoint is None:
            return endpoint
        if cls._endpoint_allows_bare_host and "://" not in endpoint:
            return endpoint
        parsed = urlparse(endpoint)
        if parsed.scheme not in cls.endpoint_schemes or not parsed.netloc:
            schemes = " or ".join(
                f"{scheme}://" for scheme in sorted(cls.endpoint_schemes)
            )
            raise ValueError(
                f"ASR endpoint must be a {schemes} URL with a host, got '{endpoint}'."
            )
        return endpoint

    @model_validator(mode="after")
    def _validate_language_fields(self, info: ValidationInfo) -> "ASREngineConfig":
        """Validate mutual exclusivity of deprecated fields and language_map.

        Skipped during merge(), which intentionally combines a user config
        (potentially with deprecated fields) with a default config (which always
        has language_map). apply_deprecated_fields() folds them together after.
        """
        if info.context and info.context.get("merging"):
            return self

        if self.model_extra:
            unknown_keys = sorted(
                key for key in self.model_extra if key not in ENGINE_SELECTOR_FIELDS
            )
            if unknown_keys:
                unknown = ", ".join(f"'{key}'" for key in unknown_keys)
                raise_warning(
                    f"Unknown ASR config field(s) {unknown} will be ignored. "
                    "Please check the documentation for valid configuration options."
                )

        has_deprecated = self.language is not None or self.model is not None
        has_language_map = self.language_map is not None

        if has_deprecated and has_language_map:
            raise ValueError(
                "Cannot specify both top-level 'language'/'model' and 'language_map'. "
                "Remove 'language' and 'model' and configure 'language_map' only."
            )

        if has_deprecated:
            used_fields = sorted(
                f for f in ("language", "model") if getattr(self, f) is not None
            )
            field_list = ", ".join(f"'{f}'" for f in used_fields)
            raise_deprecation_warning(
                f"Top-level ASR config field(s) {field_list} are deprecated. "
                "Use 'language_map' instead."
            )

        return self
