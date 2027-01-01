"""Azure ASR engine package.

Public surface
--------------
- :class:`AzureASR` — the engine class registered under the ``"azure"`` key.
- :class:`AzureASRConfig` — configuration model for the Azure ASR engine.

Internal modules
----------------
- :mod:`.constants` — shared constants (``DEFAULT_LANGUAGE``).
- :mod:`.config` — Pydantic configuration model.
- :mod:`.engine` — ``AzureASR`` implementation.
"""

from rasa.api.voice.asr.v1.azure.config import AzureASRConfig
from rasa.api.voice.asr.v1.azure.engine import AzureASR

__all__ = [
    "AzureASR",
    "AzureASRConfig",
]
