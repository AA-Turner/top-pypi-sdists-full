from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class TranscriptionMode(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    TRANSCRIPTION_MODE_UNSPECIFIED: _ClassVar[TranscriptionMode]
    TRANSCRIPTION_MODE_WRITTEN: _ClassVar[TranscriptionMode]
    TRANSCRIPTION_MODE_VERBATIM: _ClassVar[TranscriptionMode]
    TRANSCRIPTION_MODE_TAGGED: _ClassVar[TranscriptionMode]

class LanguageSource(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    LANGUAGE_SOURCE_UNSPECIFIED: _ClassVar[LanguageSource]
    LANGUAGE_SOURCE_SELECTED: _ClassVar[LanguageSource]
    LANGUAGE_SOURCE_DETECTED: _ClassVar[LanguageSource]

class StreamingOutputContract(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    STREAMING_OUTPUT_CONTRACT_UNSPECIFIED: _ClassVar[StreamingOutputContract]
    STREAMING_OUTPUT_CONTRACT_APPEND_FRAGMENTS: _ClassVar[StreamingOutputContract]
    STREAMING_OUTPUT_CONTRACT_REVISED_HYPOTHESES: _ClassVar[StreamingOutputContract]
TRANSCRIPTION_MODE_UNSPECIFIED: TranscriptionMode
TRANSCRIPTION_MODE_WRITTEN: TranscriptionMode
TRANSCRIPTION_MODE_VERBATIM: TranscriptionMode
TRANSCRIPTION_MODE_TAGGED: TranscriptionMode
LANGUAGE_SOURCE_UNSPECIFIED: LanguageSource
LANGUAGE_SOURCE_SELECTED: LanguageSource
LANGUAGE_SOURCE_DETECTED: LanguageSource
STREAMING_OUTPUT_CONTRACT_UNSPECIFIED: StreamingOutputContract
STREAMING_OUTPUT_CONTRACT_APPEND_FRAGMENTS: StreamingOutputContract
STREAMING_OUTPUT_CONTRACT_REVISED_HYPOTHESES: StreamingOutputContract

class TranscriptionOptions(_message.Message):
    __slots__ = ("language", "mode", "context_terms")
    LANGUAGE_FIELD_NUMBER: _ClassVar[int]
    MODE_FIELD_NUMBER: _ClassVar[int]
    CONTEXT_TERMS_FIELD_NUMBER: _ClassVar[int]
    language: str
    mode: TranscriptionMode
    context_terms: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, language: _Optional[str] = ..., mode: _Optional[_Union[TranscriptionMode, str]] = ..., context_terms: _Optional[_Iterable[str]] = ...) -> None: ...

class ResolvedLanguage(_message.Message):
    __slots__ = ("tag", "source")
    TAG_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FIELD_NUMBER: _ClassVar[int]
    tag: str
    source: LanguageSource
    def __init__(self, tag: _Optional[str] = ..., source: _Optional[_Union[LanguageSource, str]] = ...) -> None: ...

class TranscriptionRequest(_message.Message):
    __slots__ = ("audio", "options")
    AUDIO_FIELD_NUMBER: _ClassVar[int]
    OPTIONS_FIELD_NUMBER: _ClassVar[int]
    audio: bytes
    options: TranscriptionOptions
    def __init__(self, audio: _Optional[bytes] = ..., options: _Optional[_Union[TranscriptionOptions, _Mapping]] = ...) -> None: ...

class TranscriptionResponse(_message.Message):
    __slots__ = ("text", "language")
    TEXT_FIELD_NUMBER: _ClassVar[int]
    LANGUAGE_FIELD_NUMBER: _ClassVar[int]
    text: str
    language: ResolvedLanguage
    def __init__(self, text: _Optional[str] = ..., language: _Optional[_Union[ResolvedLanguage, _Mapping]] = ...) -> None: ...

class StreamingConfig(_message.Message):
    __slots__ = ("language", "mode", "output_contract", "context_terms")
    LANGUAGE_FIELD_NUMBER: _ClassVar[int]
    MODE_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_CONTRACT_FIELD_NUMBER: _ClassVar[int]
    CONTEXT_TERMS_FIELD_NUMBER: _ClassVar[int]
    language: str
    mode: TranscriptionMode
    output_contract: StreamingOutputContract
    context_terms: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, language: _Optional[str] = ..., mode: _Optional[_Union[TranscriptionMode, str]] = ..., output_contract: _Optional[_Union[StreamingOutputContract, str]] = ..., context_terms: _Optional[_Iterable[str]] = ...) -> None: ...

class StreamingTranscriptionRequest(_message.Message):
    __slots__ = ("config", "audio")
    CONFIG_FIELD_NUMBER: _ClassVar[int]
    AUDIO_FIELD_NUMBER: _ClassVar[int]
    config: StreamingConfig
    audio: bytes
    def __init__(self, config: _Optional[_Union[StreamingConfig, _Mapping]] = ..., audio: _Optional[bytes] = ...) -> None: ...

class StreamingTranscriptionResponse(_message.Message):
    __slots__ = ("delta", "done", "accepted", "hypothesis")
    DELTA_FIELD_NUMBER: _ClassVar[int]
    DONE_FIELD_NUMBER: _ClassVar[int]
    ACCEPTED_FIELD_NUMBER: _ClassVar[int]
    HYPOTHESIS_FIELD_NUMBER: _ClassVar[int]
    delta: TranscriptionDelta
    done: TranscriptionDone
    accepted: StreamingAccepted
    hypothesis: TranscriptionHypothesis
    def __init__(self, delta: _Optional[_Union[TranscriptionDelta, _Mapping]] = ..., done: _Optional[_Union[TranscriptionDone, _Mapping]] = ..., accepted: _Optional[_Union[StreamingAccepted, _Mapping]] = ..., hypothesis: _Optional[_Union[TranscriptionHypothesis, _Mapping]] = ...) -> None: ...

class StreamingAccepted(_message.Message):
    __slots__ = ("output_contract", "language")
    OUTPUT_CONTRACT_FIELD_NUMBER: _ClassVar[int]
    LANGUAGE_FIELD_NUMBER: _ClassVar[int]
    output_contract: StreamingOutputContract
    language: ResolvedLanguage
    def __init__(self, output_contract: _Optional[_Union[StreamingOutputContract, str]] = ..., language: _Optional[_Union[ResolvedLanguage, _Mapping]] = ...) -> None: ...

class TranscriptionDelta(_message.Message):
    __slots__ = ("text",)
    TEXT_FIELD_NUMBER: _ClassVar[int]
    text: str
    def __init__(self, text: _Optional[str] = ...) -> None: ...

class TranscriptionHypothesis(_message.Message):
    __slots__ = ("text", "revision")
    TEXT_FIELD_NUMBER: _ClassVar[int]
    REVISION_FIELD_NUMBER: _ClassVar[int]
    text: str
    revision: int
    def __init__(self, text: _Optional[str] = ..., revision: _Optional[int] = ...) -> None: ...

class TranscriptionDone(_message.Message):
    __slots__ = ("text", "language", "revision")
    TEXT_FIELD_NUMBER: _ClassVar[int]
    LANGUAGE_FIELD_NUMBER: _ClassVar[int]
    REVISION_FIELD_NUMBER: _ClassVar[int]
    text: str
    language: ResolvedLanguage
    revision: int
    def __init__(self, text: _Optional[str] = ..., language: _Optional[_Union[ResolvedLanguage, _Mapping]] = ..., revision: _Optional[int] = ...) -> None: ...

class SpeechWebSocketRequest(_message.Message):
    __slots__ = ("start", "audio", "end", "cancel")
    START_FIELD_NUMBER: _ClassVar[int]
    AUDIO_FIELD_NUMBER: _ClassVar[int]
    END_FIELD_NUMBER: _ClassVar[int]
    CANCEL_FIELD_NUMBER: _ClassVar[int]
    start: StreamingConfig
    audio: bytes
    end: SpeechWebSocketEnd
    cancel: SpeechWebSocketCancel
    def __init__(self, start: _Optional[_Union[StreamingConfig, _Mapping]] = ..., audio: _Optional[bytes] = ..., end: _Optional[_Union[SpeechWebSocketEnd, _Mapping]] = ..., cancel: _Optional[_Union[SpeechWebSocketCancel, _Mapping]] = ...) -> None: ...

class SpeechWebSocketEnd(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class SpeechWebSocketCancel(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class SpeechWebSocketResponse(_message.Message):
    __slots__ = ("started", "delta", "done", "error", "cancelled", "hypothesis")
    STARTED_FIELD_NUMBER: _ClassVar[int]
    DELTA_FIELD_NUMBER: _ClassVar[int]
    DONE_FIELD_NUMBER: _ClassVar[int]
    ERROR_FIELD_NUMBER: _ClassVar[int]
    CANCELLED_FIELD_NUMBER: _ClassVar[int]
    HYPOTHESIS_FIELD_NUMBER: _ClassVar[int]
    started: SpeechWebSocketStarted
    delta: TranscriptionDelta
    done: TranscriptionDone
    error: SpeechWebSocketError
    cancelled: SpeechWebSocketCancelled
    hypothesis: TranscriptionHypothesis
    def __init__(self, started: _Optional[_Union[SpeechWebSocketStarted, _Mapping]] = ..., delta: _Optional[_Union[TranscriptionDelta, _Mapping]] = ..., done: _Optional[_Union[TranscriptionDone, _Mapping]] = ..., error: _Optional[_Union[SpeechWebSocketError, _Mapping]] = ..., cancelled: _Optional[_Union[SpeechWebSocketCancelled, _Mapping]] = ..., hypothesis: _Optional[_Union[TranscriptionHypothesis, _Mapping]] = ...) -> None: ...

class SpeechWebSocketStarted(_message.Message):
    __slots__ = ("request_id", "accepted")
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    ACCEPTED_FIELD_NUMBER: _ClassVar[int]
    request_id: str
    accepted: StreamingAccepted
    def __init__(self, request_id: _Optional[str] = ..., accepted: _Optional[_Union[StreamingAccepted, _Mapping]] = ...) -> None: ...

class SpeechWebSocketError(_message.Message):
    __slots__ = ("kind", "message", "request_id")
    KIND_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    kind: str
    message: str
    request_id: str
    def __init__(self, kind: _Optional[str] = ..., message: _Optional[str] = ..., request_id: _Optional[str] = ...) -> None: ...

class SpeechWebSocketCancelled(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...
