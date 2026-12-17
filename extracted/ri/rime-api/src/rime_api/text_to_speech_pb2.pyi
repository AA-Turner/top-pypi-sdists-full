from google.protobuf import duration_pb2 as _duration_pb2
from google.rpc import status_pb2 as _status_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class SplitStrategy(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    SPLIT_STRATEGY_UNSPECIFIED: _ClassVar[SplitStrategy]
    SPLIT_STRATEGY_SENTENCE: _ClassVar[SplitStrategy]
    SPLIT_STRATEGY_NONE: _ClassVar[SplitStrategy]
    SPLIT_STRATEGY_ACCUMULATE_SENTENCE: _ClassVar[SplitStrategy]

class SpeakerGender(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    SPEAKER_GENDER_UNSPECIFIED: _ClassVar[SpeakerGender]
    SPEAKER_GENDER_MALE: _ClassVar[SpeakerGender]
    SPEAKER_GENDER_FEMALE: _ClassVar[SpeakerGender]
    SPEAKER_GENDER_NON_BINARY: _ClassVar[SpeakerGender]

class SpeakerAge(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    SPEAKER_AGE_UNSPECIFIED: _ClassVar[SpeakerAge]
    SPEAKER_AGE_YOUNG_ADULT: _ClassVar[SpeakerAge]
    SPEAKER_AGE_ADULT: _ClassVar[SpeakerAge]
    SPEAKER_AGE_ELDER: _ClassVar[SpeakerAge]
SPLIT_STRATEGY_UNSPECIFIED: SplitStrategy
SPLIT_STRATEGY_SENTENCE: SplitStrategy
SPLIT_STRATEGY_NONE: SplitStrategy
SPLIT_STRATEGY_ACCUMULATE_SENTENCE: SplitStrategy
SPEAKER_GENDER_UNSPECIFIED: SpeakerGender
SPEAKER_GENDER_MALE: SpeakerGender
SPEAKER_GENDER_FEMALE: SpeakerGender
SPEAKER_GENDER_NON_BINARY: SpeakerGender
SPEAKER_AGE_UNSPECIFIED: SpeakerAge
SPEAKER_AGE_YOUNG_ADULT: SpeakerAge
SPEAKER_AGE_ADULT: SpeakerAge
SPEAKER_AGE_ELDER: SpeakerAge

class StreamingSynthesisRequest(_message.Message):
    __slots__ = ("header", "text_chunk", "end", "stop")
    HEADER_FIELD_NUMBER: _ClassVar[int]
    TEXT_CHUNK_FIELD_NUMBER: _ClassVar[int]
    END_FIELD_NUMBER: _ClassVar[int]
    STOP_FIELD_NUMBER: _ClassVar[int]
    header: SynthesisRequest
    text_chunk: str
    end: StreamingSynthesisEnd
    stop: StreamingSynthesisStop
    def __init__(self, header: _Optional[_Union[SynthesisRequest, _Mapping]] = ..., text_chunk: _Optional[str] = ..., end: _Optional[_Union[StreamingSynthesisEnd, _Mapping]] = ..., stop: _Optional[_Union[StreamingSynthesisStop, _Mapping]] = ...) -> None: ...

class StreamingSynthesisEnd(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class StreamingSynthesisStop(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class SynthesisRequest(_message.Message):
    __slots__ = ("language", "speaker", "text", "audio_parameters", "split_strategy", "coda_parameters", "mist_parameters", "timestamps", "custom_lexicon")
    LANGUAGE_FIELD_NUMBER: _ClassVar[int]
    SPEAKER_FIELD_NUMBER: _ClassVar[int]
    TEXT_FIELD_NUMBER: _ClassVar[int]
    AUDIO_PARAMETERS_FIELD_NUMBER: _ClassVar[int]
    SPLIT_STRATEGY_FIELD_NUMBER: _ClassVar[int]
    CODA_PARAMETERS_FIELD_NUMBER: _ClassVar[int]
    MIST_PARAMETERS_FIELD_NUMBER: _ClassVar[int]
    TIMESTAMPS_FIELD_NUMBER: _ClassVar[int]
    CUSTOM_LEXICON_FIELD_NUMBER: _ClassVar[int]
    language: str
    speaker: str
    text: str
    audio_parameters: AudioParameters
    split_strategy: SplitStrategy
    coda_parameters: CodaParameters
    mist_parameters: MistParameters
    timestamps: TimestampOptions
    custom_lexicon: _containers.RepeatedCompositeFieldContainer[PronunciationEntry]
    def __init__(self, language: _Optional[str] = ..., speaker: _Optional[str] = ..., text: _Optional[str] = ..., audio_parameters: _Optional[_Union[AudioParameters, _Mapping]] = ..., split_strategy: _Optional[_Union[SplitStrategy, str]] = ..., coda_parameters: _Optional[_Union[CodaParameters, _Mapping]] = ..., mist_parameters: _Optional[_Union[MistParameters, _Mapping]] = ..., timestamps: _Optional[_Union[TimestampOptions, _Mapping]] = ..., custom_lexicon: _Optional[_Iterable[_Union[PronunciationEntry, _Mapping]]] = ...) -> None: ...

class PronunciationEntry(_message.Message):
    __slots__ = ("spelling", "pronunciation")
    SPELLING_FIELD_NUMBER: _ClassVar[int]
    PRONUNCIATION_FIELD_NUMBER: _ClassVar[int]
    spelling: str
    pronunciation: str
    def __init__(self, spelling: _Optional[str] = ..., pronunciation: _Optional[str] = ...) -> None: ...

class SynthesisResponseStream(_message.Message):
    __slots__ = ("audio", "trailer")
    AUDIO_FIELD_NUMBER: _ClassVar[int]
    TRAILER_FIELD_NUMBER: _ClassVar[int]
    audio: bytes
    trailer: SynthesisResponseTrailer
    def __init__(self, audio: _Optional[bytes] = ..., trailer: _Optional[_Union[SynthesisResponseTrailer, _Mapping]] = ...) -> None: ...

class SynthesisResponseTrailer(_message.Message):
    __slots__ = ("timestamps",)
    TIMESTAMPS_FIELD_NUMBER: _ClassVar[int]
    timestamps: Timestamps
    def __init__(self, timestamps: _Optional[_Union[Timestamps, _Mapping]] = ...) -> None: ...

class AudioParameters(_message.Message):
    __slots__ = ("audio_format", "sampling_rate", "time_scale_factor")
    AUDIO_FORMAT_FIELD_NUMBER: _ClassVar[int]
    SAMPLING_RATE_FIELD_NUMBER: _ClassVar[int]
    TIME_SCALE_FACTOR_FIELD_NUMBER: _ClassVar[int]
    audio_format: str
    sampling_rate: int
    time_scale_factor: float
    def __init__(self, audio_format: _Optional[str] = ..., sampling_rate: _Optional[int] = ..., time_scale_factor: _Optional[float] = ...) -> None: ...

class CodaParameters(_message.Message):
    __slots__ = ("text_lookahead_tokens",)
    TEXT_LOOKAHEAD_TOKENS_FIELD_NUMBER: _ClassVar[int]
    text_lookahead_tokens: int
    def __init__(self, text_lookahead_tokens: _Optional[int] = ...) -> None: ...

class MistParameters(_message.Message):
    __slots__ = ("pause_between_brackets", "phonemize_between_brackets", "inline_time_scale_factors", "save_oovs")
    PAUSE_BETWEEN_BRACKETS_FIELD_NUMBER: _ClassVar[int]
    PHONEMIZE_BETWEEN_BRACKETS_FIELD_NUMBER: _ClassVar[int]
    INLINE_TIME_SCALE_FACTORS_FIELD_NUMBER: _ClassVar[int]
    SAVE_OOVS_FIELD_NUMBER: _ClassVar[int]
    pause_between_brackets: bool
    phonemize_between_brackets: bool
    inline_time_scale_factors: _containers.RepeatedScalarFieldContainer[float]
    save_oovs: bool
    def __init__(self, pause_between_brackets: bool = ..., phonemize_between_brackets: bool = ..., inline_time_scale_factors: _Optional[_Iterable[float]] = ..., save_oovs: bool = ...) -> None: ...

class TimestampOptions(_message.Message):
    __slots__ = ("enable",)
    ENABLE_FIELD_NUMBER: _ClassVar[int]
    enable: bool
    def __init__(self, enable: bool = ...) -> None: ...

class SpanTimestamp(_message.Message):
    __slots__ = ("text", "start", "end")
    TEXT_FIELD_NUMBER: _ClassVar[int]
    START_FIELD_NUMBER: _ClassVar[int]
    END_FIELD_NUMBER: _ClassVar[int]
    text: str
    start: _duration_pb2.Duration
    end: _duration_pb2.Duration
    def __init__(self, text: _Optional[str] = ..., start: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ..., end: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...) -> None: ...

class Timestamps(_message.Message):
    __slots__ = ("status", "spans")
    STATUS_FIELD_NUMBER: _ClassVar[int]
    SPANS_FIELD_NUMBER: _ClassVar[int]
    status: _status_pb2.Status
    spans: _containers.RepeatedCompositeFieldContainer[SpanTimestamp]
    def __init__(self, status: _Optional[_Union[_status_pb2.Status, _Mapping]] = ..., spans: _Optional[_Iterable[_Union[SpanTimestamp, _Mapping]]] = ...) -> None: ...

class NormalizeTextRequest(_message.Message):
    __slots__ = ("text", "language", "custom_lexicon")
    TEXT_FIELD_NUMBER: _ClassVar[int]
    LANGUAGE_FIELD_NUMBER: _ClassVar[int]
    CUSTOM_LEXICON_FIELD_NUMBER: _ClassVar[int]
    text: str
    language: str
    custom_lexicon: _containers.RepeatedCompositeFieldContainer[PronunciationEntry]
    def __init__(self, text: _Optional[str] = ..., language: _Optional[str] = ..., custom_lexicon: _Optional[_Iterable[_Union[PronunciationEntry, _Mapping]]] = ...) -> None: ...

class NormalizeTextResponse(_message.Message):
    __slots__ = ("normalized_text", "normalized_sentences")
    NORMALIZED_TEXT_FIELD_NUMBER: _ClassVar[int]
    NORMALIZED_SENTENCES_FIELD_NUMBER: _ClassVar[int]
    normalized_text: str
    normalized_sentences: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, normalized_text: _Optional[str] = ..., normalized_sentences: _Optional[_Iterable[str]] = ...) -> None: ...

class GetSupportedLanguagesRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class GetSupportedLanguagesResponse(_message.Message):
    __slots__ = ("languages",)
    LANGUAGES_FIELD_NUMBER: _ClassVar[int]
    languages: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, languages: _Optional[_Iterable[str]] = ...) -> None: ...

class GetSupportedSpeakersRequest(_message.Message):
    __slots__ = ("language",)
    LANGUAGE_FIELD_NUMBER: _ClassVar[int]
    language: str
    def __init__(self, language: _Optional[str] = ...) -> None: ...

class GetSupportedSpeakersResponse(_message.Message):
    __slots__ = ("speakers", "details", "snapshot_uuid")
    SPEAKERS_FIELD_NUMBER: _ClassVar[int]
    DETAILS_FIELD_NUMBER: _ClassVar[int]
    SNAPSHOT_UUID_FIELD_NUMBER: _ClassVar[int]
    speakers: _containers.RepeatedScalarFieldContainer[str]
    details: _containers.RepeatedCompositeFieldContainer[SpeakerDetail]
    snapshot_uuid: str
    def __init__(self, speakers: _Optional[_Iterable[str]] = ..., details: _Optional[_Iterable[_Union[SpeakerDetail, _Mapping]]] = ..., snapshot_uuid: _Optional[str] = ...) -> None: ...

class SpeakerDetail(_message.Message):
    __slots__ = ("name", "locales", "flagship", "gender", "age", "accent", "demographic", "description", "styles")
    NAME_FIELD_NUMBER: _ClassVar[int]
    LOCALES_FIELD_NUMBER: _ClassVar[int]
    FLAGSHIP_FIELD_NUMBER: _ClassVar[int]
    GENDER_FIELD_NUMBER: _ClassVar[int]
    AGE_FIELD_NUMBER: _ClassVar[int]
    ACCENT_FIELD_NUMBER: _ClassVar[int]
    DEMOGRAPHIC_FIELD_NUMBER: _ClassVar[int]
    DESCRIPTION_FIELD_NUMBER: _ClassVar[int]
    STYLES_FIELD_NUMBER: _ClassVar[int]
    name: str
    locales: _containers.RepeatedScalarFieldContainer[str]
    flagship: bool
    gender: SpeakerGender
    age: SpeakerAge
    accent: str
    demographic: str
    description: str
    styles: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, name: _Optional[str] = ..., locales: _Optional[_Iterable[str]] = ..., flagship: bool = ..., gender: _Optional[_Union[SpeakerGender, str]] = ..., age: _Optional[_Union[SpeakerAge, str]] = ..., accent: _Optional[str] = ..., demographic: _Optional[str] = ..., description: _Optional[str] = ..., styles: _Optional[_Iterable[str]] = ...) -> None: ...

class WebSocketRequest(_message.Message):
    __slots__ = ("context_id", "config", "start", "text", "end", "stop", "cancel")
    CONTEXT_ID_FIELD_NUMBER: _ClassVar[int]
    CONFIG_FIELD_NUMBER: _ClassVar[int]
    START_FIELD_NUMBER: _ClassVar[int]
    TEXT_FIELD_NUMBER: _ClassVar[int]
    END_FIELD_NUMBER: _ClassVar[int]
    STOP_FIELD_NUMBER: _ClassVar[int]
    CANCEL_FIELD_NUMBER: _ClassVar[int]
    context_id: str
    config: WebSocketConfig
    start: SynthesisRequest
    text: str
    end: WebSocketEnd
    stop: WebSocketStop
    cancel: WebSocketCancel
    def __init__(self, context_id: _Optional[str] = ..., config: _Optional[_Union[WebSocketConfig, _Mapping]] = ..., start: _Optional[_Union[SynthesisRequest, _Mapping]] = ..., text: _Optional[str] = ..., end: _Optional[_Union[WebSocketEnd, _Mapping]] = ..., stop: _Optional[_Union[WebSocketStop, _Mapping]] = ..., cancel: _Optional[_Union[WebSocketCancel, _Mapping]] = ...) -> None: ...

class WebSocketConfig(_message.Message):
    __slots__ = ("authorization", "license", "defaults")
    AUTHORIZATION_FIELD_NUMBER: _ClassVar[int]
    LICENSE_FIELD_NUMBER: _ClassVar[int]
    DEFAULTS_FIELD_NUMBER: _ClassVar[int]
    authorization: str
    license: str
    defaults: SynthesisRequest
    def __init__(self, authorization: _Optional[str] = ..., license: _Optional[str] = ..., defaults: _Optional[_Union[SynthesisRequest, _Mapping]] = ...) -> None: ...

class WebSocketEnd(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class WebSocketStop(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class WebSocketCancel(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class WebSocketResponse(_message.Message):
    __slots__ = ("context_id", "ready", "started", "audio", "done", "cancelled", "error")
    CONTEXT_ID_FIELD_NUMBER: _ClassVar[int]
    READY_FIELD_NUMBER: _ClassVar[int]
    STARTED_FIELD_NUMBER: _ClassVar[int]
    AUDIO_FIELD_NUMBER: _ClassVar[int]
    DONE_FIELD_NUMBER: _ClassVar[int]
    CANCELLED_FIELD_NUMBER: _ClassVar[int]
    ERROR_FIELD_NUMBER: _ClassVar[int]
    context_id: str
    ready: WebSocketReady
    started: WebSocketStarted
    audio: bytes
    done: WebSocketDone
    cancelled: WebSocketCancelled
    error: WebSocketError
    def __init__(self, context_id: _Optional[str] = ..., ready: _Optional[_Union[WebSocketReady, _Mapping]] = ..., started: _Optional[_Union[WebSocketStarted, _Mapping]] = ..., audio: _Optional[bytes] = ..., done: _Optional[_Union[WebSocketDone, _Mapping]] = ..., cancelled: _Optional[_Union[WebSocketCancelled, _Mapping]] = ..., error: _Optional[_Union[WebSocketError, _Mapping]] = ...) -> None: ...

class WebSocketReady(_message.Message):
    __slots__ = ("protocol", "languages", "default_language")
    PROTOCOL_FIELD_NUMBER: _ClassVar[int]
    LANGUAGES_FIELD_NUMBER: _ClassVar[int]
    DEFAULT_LANGUAGE_FIELD_NUMBER: _ClassVar[int]
    protocol: int
    languages: _containers.RepeatedScalarFieldContainer[str]
    default_language: str
    def __init__(self, protocol: _Optional[int] = ..., languages: _Optional[_Iterable[str]] = ..., default_language: _Optional[str] = ...) -> None: ...

class WebSocketStarted(_message.Message):
    __slots__ = ("request_id",)
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    request_id: str
    def __init__(self, request_id: _Optional[str] = ...) -> None: ...

class WebSocketDone(_message.Message):
    __slots__ = ("timestamps",)
    TIMESTAMPS_FIELD_NUMBER: _ClassVar[int]
    timestamps: Timestamps
    def __init__(self, timestamps: _Optional[_Union[Timestamps, _Mapping]] = ...) -> None: ...

class WebSocketCancelled(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class WebSocketError(_message.Message):
    __slots__ = ("kind", "message", "request_id")
    KIND_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    kind: str
    message: str
    request_id: str
    def __init__(self, kind: _Optional[str] = ..., message: _Optional[str] = ..., request_id: _Optional[str] = ...) -> None: ...
