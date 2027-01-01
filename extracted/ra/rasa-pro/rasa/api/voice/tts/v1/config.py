"""Configuration models shared by all TTS engines."""

from dataclasses import dataclass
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
from rasa.api.voice.reconnect.v1.config import ReconnectConfig
from rasa.api.voice.tts.v1.exceptions import TTSConfigError
from rasa.shared.utils.io import raise_deprecation_warning, raise_warning

logger = structlog.get_logger(__name__)


T = TypeVar("T", bound="TTSEngineConfig")


class TTSLanguageMapEntry(BaseModel):
    """Entry in the language_map mapping Rasa language to TTS settings.

    Usually a TTS Engine will require at least a language code and voice
    identifier to be able to synthesize speech. This class can be extended with
    additional fields as needed for specific engines.

    Attributes:
        language: Optional TTS-specific language code (e.g., 'en-US' for Azure).
        voice: Optional TTS-specific voice identifier.
        model: Optional model identifier for engines that support multiple models.
    """

    language: Optional[str] = None
    voice: Optional[str] = None
    model: Optional[str] = None


class TTSEngineConfig(BaseModel):
    """Base configuration for TTS engines.

    Attributes:
        timeout: Request timeout in seconds. Must be positive: zero or less
            would time out at once or turn the timeout off, depending on the
            engine.
        language_map: Maps Rasa language codes to TTS-specific settings.
            Each TTS engine should provide sensible defaults.
        language: Deprecated. Use ``language_map`` instead.
        voice: Deprecated. Use ``language_map`` instead.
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

    # Deprecated: set these inside language_map instead
    language: Optional[str] = None
    voice: Optional[str] = None
    model: Optional[str] = None
    api_key: Optional[str] = None
    timeout: int = Field(default=30, gt=0)
    reconnect: ReconnectConfig = Field(default_factory=ReconnectConfig)
    language_map: Optional[Dict[str, TTSLanguageMapEntry]] = None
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

    def apply_deprecated_fields(self, rasa_language: str) -> "TTSEngineConfig":
        """Fold top-level deprecated fields into language_map[rasa_language].

        Moves ``language``, ``voice``, or ``model`` values set at the top level
        into the language_map entry for ``rasa_language``. The FutureWarning is
        is emitted earlier, during model validation.
        """
        updates = {
            k: v
            for k, v in [
                ("language", self.language),
                ("voice", self.voice),
                ("model", self.model),
            ]
            if v is not None
        }
        if not updates:
            return self

        existing_map = dict(self.language_map or {})
        existing_entry = existing_map.get(rasa_language, TTSLanguageMapEntry())
        existing_map[rasa_language] = existing_entry.model_copy(update=updates)
        return self.model_copy(
            update={
                "language": None,
                "voice": None,
                "model": None,
                "language_map": existing_map,
            }
        )

    def validate_language_map_keys(
        self,
        rasa_language: Optional[str],
        additional_languages: Optional[List[str]] = None,
    ) -> None:
        """Validate that language_map is configured and contains valid languages.

        Checks that:
        1. language_map is not empty
        2. rasa_language is provided
        3. rasa_language exists in language_map
        4. All language_map keys are in the set of allowed languages
           (rasa_language + additional_languages)
        """
        if not self.language_map:
            raise TTSConfigError(
                "TTS configuration requires 'language_map' to be set. "
                "The language_map should map Rasa language codes to TTS settings."
            )

        if rasa_language is None:
            raise TTSConfigError(
                "A language key must be provided in config.yml, "
                "this key is used to determine which language and "
                "voice to use from the language_map."
            )

        if rasa_language not in self.language_map:
            available_languages = list(self.language_map.keys())
            raise TTSConfigError(
                f"Language '{rasa_language}' not found in language_map. "
                f"Available languages: {available_languages}. "
                f"Please add '{rasa_language}' to the language_map configuration."
            )

        # Validate that language_map keys are subset of allowed languages
        allowed_languages = {rasa_language}
        if additional_languages:
            allowed_languages.update(additional_languages)

        language_map_keys = set(self.language_map.keys())
        invalid_keys = language_map_keys - allowed_languages
        if invalid_keys:
            raise TTSConfigError(
                f"language_map contains invalid language keys: {sorted(invalid_keys)}. "
                f"Allowed languages are: {sorted(allowed_languages)}. "
                "These must match 'language' and 'additional_languages' in config.yml."
            )

        missing_keys = allowed_languages - language_map_keys
        if missing_keys:
            logger.warning(
                "tts_engine_config.missing_language_map_keys",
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
        parsed = urlparse(endpoint)
        if parsed.scheme not in cls.endpoint_schemes or not parsed.netloc:
            schemes = " or ".join(
                f"{scheme}://" for scheme in sorted(cls.endpoint_schemes)
            )
            raise ValueError(
                f"TTS endpoint must be a {schemes} URL with a host, got '{endpoint}'."
            )
        return endpoint

    @model_validator(mode="after")
    def _validate_language_fields(self, info: ValidationInfo) -> "TTSEngineConfig":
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
                    f"Unknown TTS config field(s) {unknown} will be ignored. "
                    "Please check the documentation for valid configuration options."
                )

        has_deprecated = (
            self.language is not None
            or self.voice is not None
            or self.model is not None
        )
        has_language_map = self.language_map is not None

        if has_deprecated and has_language_map:
            raise ValueError(
                "Cannot specify both top-level 'language'/'voice'/'model' and "
                "'language_map'. Remove 'language', 'voice', and 'model' and "
                "configure 'language_map' only."
            )

        if has_deprecated:
            used_fields = sorted(
                f
                for f in ("language", "model", "voice")
                if getattr(self, f) is not None
            )
            field_list = ", ".join(f"'{f}'" for f in used_fields)
            raise_deprecation_warning(
                f"Top-level TTS config field(s) {field_list} are deprecated. "
                "Use 'language_map' instead."
            )

        return self


@dataclass
class StreamingConfig:
    """Configuration for streaming.

    Attributes:
        response_text_contains_ssml: Whether the response text contains SSML tags.
    """

    response_text_contains_ssml: bool = False
