"""Base classes for ASR engines.

``ASREngine`` (``engine``) is the contract every engine implements.
``WebSocketASREngine`` (``websocket_engine``) adds the connection handling for
providers that stream over one websocket. Both are importable from here and
from ``rasa.api.voice.asr.v1``, as are the keys of the dict
``ASREngine.vendor_metadata`` returns.
"""

from rasa.api.voice.asr.v1.base.engine import (
    ASR_METADATA_PROVIDER_KEY,
    ASR_METADATA_REQUEST_ID_KEY,
    ASREngine,
    E,
    T,
)
from rasa.api.voice.asr.v1.base.websocket_engine import WebSocketASREngine

__all__ = [
    "ASR_METADATA_PROVIDER_KEY",
    "ASR_METADATA_REQUEST_ID_KEY",
    "ASREngine",
    "E",
    "T",
    "WebSocketASREngine",
]
