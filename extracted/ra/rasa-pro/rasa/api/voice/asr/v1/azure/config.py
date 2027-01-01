"""Azure ASR engine — configuration model."""

from typing import Any, ClassVar, FrozenSet, Optional

from pydantic import model_validator

from rasa.api.voice.asr.v1.config import WEBSOCKET_SCHEMES, ASREngineConfig
from rasa.api.voice.asr.v1.exceptions import ASRConfigError
from rasa.shared.utils.io import raise_deprecation_warning

DEPRECATED_ENDPOINT_FIELD = "speech_endpoint"


class AzureASRConfig(ASREngineConfig):
    """Configuration for Azure ASR.

    Attributes:
        speech_region: Azure speech service region.
        speech_host: Custom host URL.
        endpoint: Custom endpoint URL, ``wss://`` or ``https://`` as the
            Speech SDK accepts. ``speech_endpoint`` is its deprecated name.
    """

    endpoint_schemes: ClassVar[FrozenSet[str]] = WEBSOCKET_SCHEMES | {
        "http",
        "https",
    }

    speech_region: Optional[str] = None
    speech_host: Optional[str] = None

    @property
    def speech_endpoint(self) -> Optional[str]:
        """Return ``endpoint``; kept for code that reads the old field name."""
        return self.endpoint

    @model_validator(mode="before")
    @classmethod
    def _rename_speech_endpoint(cls, data: Any) -> Any:
        """Move the deprecated ``speech_endpoint`` value to ``endpoint``.

        Raises:
            ValueError: If both ``speech_endpoint`` and ``endpoint`` are set.
        """
        if not isinstance(data, dict) or DEPRECATED_ENDPOINT_FIELD not in data:
            return data
        data = dict(data)
        speech_endpoint = data.pop(DEPRECATED_ENDPOINT_FIELD)
        if speech_endpoint is None:
            return data
        if data.get("endpoint") is not None:
            raise ValueError(
                "Cannot specify both 'speech_endpoint' and 'endpoint' in the "
                "Azure ASR config. Keep 'endpoint' only."
            )
        raise_deprecation_warning(
            "The Azure ASR config field 'speech_endpoint' is deprecated. "
            "Use 'endpoint' instead."
        )
        data["endpoint"] = speech_endpoint
        return data

    @model_validator(mode="after")
    def _validate_language_map_has_language(self) -> "AzureASRConfig":
        """Enforce that every language_map entry specifies a language code.

        Azure requires an explicit language code (e.g. 'en-US') for each
        entry;

        Raises:
            ASRConfigError: When any language_map entry is missing a language.
        """
        for rasa_lang, entry in (self.language_map or {}).items():
            if not entry.language:
                raise ASRConfigError(
                    f"Azure ASR language_map entry for '{rasa_lang}' is missing "
                    f"a 'language' value (e.g. 'en-US'). Azure requires an explicit "
                    f"language code for each entry."
                )
        return self
